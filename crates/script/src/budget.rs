//! One sleeping watchdog per V8 isolate. The mutex serializes termination
//! with disarming, so a late wakeup cannot interrupt a later script.
//! Deadlines abort failed work only. Simulation time still comes from ticks.

use kernel::Result;
use std::{
    cell::RefCell,
    rc::{Rc, Weak},
    sync::{Arc, Condvar, Mutex},
    thread::{self, JoinHandle},
    time::{Duration, Instant, SystemTime, UNIX_EPOCH},
};

const RULE: Duration = Duration::from_millis(250);
const LOAD: Duration = Duration::from_secs(2);

#[derive(Default)]
struct State {
    deadline: Option<Instant>,
    // The worker can keep an earlier alarm through a disarm and rearm.
    // None means it needs a notification even for a long host guard.
    wake_at: Option<Instant>,
    name: String,
    budget: Duration,
    expired: Option<(Duration, &'static str, SystemTime)>,
    shutdown: bool,
}

impl State {
    fn schedule(&mut self, deadline: Instant) -> bool {
        self.deadline = Some(deadline);
        self.wake_at.is_none_or(|alarm| deadline < alarm)
    }

    // Record the first observation only, before V8 unwinds. The interval
    // includes scheduling delays and any host work under this guard.
    fn expire(&mut self, now: Instant, source: &'static str) -> bool {
        let Some(deadline) = self.deadline.filter(|&d| now >= d) else {
            return false;
        };
        // Sample wall time only after the monotonic deadline has failed.
        // Timestamp detection here, since V8 can finish unwinding much later.
        self.expired = Some((self.budget + (now - deadline), source, SystemTime::now()));
        self.deadline = None;
        true
    }
}

#[derive(Default)]
struct Signal {
    state: Mutex<State>,
    wake: Condvar,
}

pub(super) struct Watchdog {
    signal: Arc<Signal>,
    worker: Option<JoinHandle<()>>,
    handle: v8::IsolateHandle,
}

impl Watchdog {
    pub(super) fn acquire(handle: v8::IsolateHandle) -> Rc<Self> {
        WATCH.with_borrow_mut(|slot| {
            if let Some(watch) = slot.upgrade() {
                return watch;
            }
            let watch = Rc::new(Self::new(handle));
            *slot = Rc::downgrade(&watch);
            watch
        })
    }

    pub(super) fn run<T>(&self, name: &str, execute: impl FnOnce() -> Result<T>) -> Result<T> {
        self.arm(name.to_owned(), LOAD);
        let result = execute();
        self.finish()?;
        result
    }

    fn new(handle: v8::IsolateHandle) -> Self {
        let signal = Arc::new(Signal::default());
        let background = signal.clone();
        let interrupt = handle.clone();
        let worker = thread::spawn(move || {
            let mut state = background.state.lock().unwrap();
            while !state.shutdown {
                let now = Instant::now();
                if state.expire(now, "worker") {
                    interrupt.terminate_execution();
                }
                // Publish the next wake while holding the same mutex as
                // arm. Always check the live deadline on waking.
                state.wake_at = state.deadline;
                if let Some(deadline) = state.wake_at {
                    state = background
                        .wake
                        .wait_timeout(state, deadline - now)
                        .unwrap()
                        .0;
                } else {
                    state = background.wake.wait(state).unwrap();
                }
            }
        });
        Self {
            signal,
            worker: Some(worker),
            handle,
        }
    }

    fn arm(&self, name: String, budget: Duration) {
        let mut state = self.signal.state.lock().unwrap();
        if state.expired.is_some() {
            return;
        }
        let now = Instant::now();
        if state.expire(now, "rearm") {
            self.handle.terminate_execution();
            return;
        }
        state.name = name;
        state.budget = budget;
        if state.schedule(now + budget) {
            self.signal.wake.notify_one();
        }
    }

    fn finish(&self) -> Result<()> {
        let mut state = self.signal.state.lock().unwrap();
        state.expire(Instant::now(), "finish");
        state.deadline = None;
        if let Some((elapsed, source, detected)) = state.expired.take() {
            self.handle.cancel_terminate_execution();
            let unix_ms = match detected.duration_since(UNIX_EPOCH) {
                Ok(d) => d.as_millis() as i128,
                Err(e) => -(e.duration().as_millis() as i128),
            };
            return Err(format!(
                "{} exceeded its {} ms budget (guarded {:.3} ms, detected by {source}) pid={} detected_unix_ms={unix_ms}",
                state.name,
                state.budget.as_millis(),
                elapsed.as_secs_f64() * 1000.0,
                std::process::id(),
            )
            .into());
        }
        Ok(())
    }
}

impl Drop for Watchdog {
    fn drop(&mut self) {
        self.signal.state.lock().unwrap().shutdown = true;
        self.signal.wake.notify_one();
        self.worker.take().unwrap().join().unwrap();
    }
}

thread_local! {
    // Only the live contexts own the worker. On Windows the OS can stop
    // other threads before the main thread's local destructors run, which
    // makes joining here too late. The callback only needs a lookup.
    static WATCH: RefCell<Weak<Watchdog>> = const { RefCell::new(Weak::new()) };
}

/// Captured only by the prelude. Each callback gets its own deadline.
pub fn enter(
    scope: &mut v8::PinScope<'_, '_>,
    args: v8::FunctionCallbackArguments,
    _: v8::ReturnValue,
) {
    let name = args.get(0).to_rust_string_lossy(scope);
    let watch = WATCH
        .with_borrow(Weak::upgrade)
        .expect("live script context");
    watch.arm(format!("rule \"{name}\""), RULE);
}

#[test]
fn wake_an_idle_worker_or_shorten_its_wait_but_keep_earlier_alarms() {
    let mut state = State::default();
    let start = Instant::now();
    assert!(state.schedule(start + LOAD));
    state.wake_at = state.deadline;
    assert!(!state.schedule(start + LOAD));
    assert!(state.schedule(start + RULE));
    state.wake_at = state.deadline;
    let alarm = start + RULE;
    // A fast sequence of complete ticks must not wake the worker on
    // every transition from the longer host budget to the rule budget.
    for offset in 1..=100 {
        state.deadline = None;
        let next = start + Duration::from_millis(offset);
        assert!(!state.schedule(next + LOAD));
        assert!(!state.schedule(next + RULE));
        assert_eq!(state.wake_at, Some(alarm));
        assert_eq!(state.deadline, Some(next + RULE));
    }
    assert!(!state.expire(alarm, "worker"));
    state.deadline = None;
    assert!(!state.expire(start + LOAD, "worker"));
}

#[test]
fn reaching_the_deadline_at_any_check_records_only_the_first_expiry() {
    let deadline = Instant::now() + RULE;
    for source in ["worker", "rearm", "finish"] {
        let mut state = State {
            budget: RULE,
            ..Default::default()
        };
        state.schedule(deadline);
        assert!(!state.expire(deadline - Duration::from_nanos(1), source));
        let late = if source == "worker" {
            Duration::ZERO
        } else {
            Duration::from_millis(17)
        };
        assert!(state.expire(deadline + late, source));
        let first = state.expired.unwrap();
        assert_eq!((first.0, first.1), (RULE + late, source));
        assert!(!state.expire(deadline + LOAD, "finish"));
        assert_eq!(state.expired, Some(first));
        assert_eq!(state.deadline, None);
    }
}

#[test]
fn interrupt_each_of_twenty_rules_and_reuse_the_same_context_after_every_hang() {
    use crate::v8_runtime::V8;

    let mut runtime = V8::new();
    let surfaces = std::rc::Rc::new(kernel::Kernel::new(&kernel::Scene::default()).surfaces());
    runtime.eval("prelude.js", crate::PRELUDE).unwrap();
    let mut expected = Vec::new();
    for i in 1..=20 {
        let js = format!(
            "rule('test{i:02}', w => {{
                if (w.tick === {i}) {{ try {{ for (;;) {{}} }} catch (e) {{}} }}
                w.report('ok', {i});
            }});"
        );
        runtime.eval("rules.js", &js).unwrap();
        expected.push(format!("report ok {i}"));
    }
    runtime.eval("seal", "__seal([])").unwrap();
    let expected = (expected.join("\n"), Vec::<u8>::new());
    // Shuffle without replacement so the failing callback occupies every
    // position exactly once, with a reproducible sequence of prior failures.
    let mut ticks: Vec<u64> = (1..=20).collect();
    let mut seed = 52116_u32;
    for i in (1..ticks.len()).rev() {
        seed = seed.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
        ticks.swap(i, (seed >> 8) as usize % (i + 1));
    }
    let mut longest = Duration::ZERO;
    for tick in ticks {
        assert_eq!(
            runtime
                .tick(&[], 0, [0.; 3], "", false, surfaces.clone())
                .unwrap(),
            expected
        );
        let start = Instant::now();
        let err = runtime
            .tick(&[], tick, [0.; 3], "", false, surfaces.clone())
            .unwrap_err()
            .to_string();
        let elapsed = start.elapsed();
        assert!(
            (RULE..LOAD).contains(&elapsed),
            "{err}, elapsed {elapsed:?}"
        );
        longest = longest.max(elapsed);
        assert!(
            err.starts_with(&format!(
                "rule \"test{tick:02}\" exceeded its {} ms budget",
                RULE.as_millis()
            )),
            "{err}"
        );
        assert!(err.contains("detected by worker"), "{err}");
        let marker = format!(" pid={} detected_unix_ms=", std::process::id());
        let (_, detected) = err.split_once(&marker).expect("missing expiry stamp");
        assert!(detected.parse::<i128>().is_ok(), "{err}");
        assert_eq!(
            runtime
                .tick(&[], tick + 20, [0.; 3], "", false, surfaces.clone())
                .unwrap(),
            expected
        );
    }
    println!("20 named interrupts and 40 clean ticks, longest interrupt {longest:?}");

    // The earlier rule alarm must not terminate a new, longer load.
    let start = Instant::now();
    let err = runtime
        .eval("loop.js", "for (;;) {}")
        .unwrap_err()
        .to_string();
    assert!(start.elapsed() >= LOAD, "{err}");
    assert!(
        err.starts_with(&format!(
            "loop.js exceeded its {} ms budget",
            LOAD.as_millis()
        )),
        "{err}"
    );
    assert!(err.contains("detected by worker"), "{err}");
    assert_eq!(
        runtime.tick(&[], 0, [0.; 3], "", false, surfaces).unwrap(),
        expected
    );
    println!("{err}, then recovered");
}

#[test]
fn the_last_context_joins_the_worker_before_thread_exit() {
    use crate::v8_runtime::V8;

    let mut old = V8::new();
    old.eval("first", "1").unwrap();
    let worker = WATCH.with_borrow(|watch| Arc::downgrade(&watch.upgrade().unwrap().signal));
    let mut replacement = V8::new();
    replacement.eval("reload", "2").unwrap();
    drop(old);
    assert!(worker.upgrade().is_some(), "reload still needs the worker");
    assert_eq!(replacement.eval("tick", "2 + 3").unwrap(), "5");
    drop(replacement);
    assert!(
        worker.upgrade().is_none(),
        "worker survived the last context"
    );

    let mut fresh = V8::new();
    assert_eq!(fresh.eval("restart", "2 + 4").unwrap(), "6");
}

#[test]
fn dispose_the_native_isolate_while_the_process_can_still_run_workers() {
    use crate::v8_runtime::V8;

    // The pinned V8 handle reports false from cancel_terminate_execution
    // only after the actual native isolate has been disposed.
    fn current() -> v8::IsolateHandle {
        WATCH.with_borrow(|watch| watch.upgrade().unwrap().handle.clone())
    }
    let old = V8::new();
    let handle = current();
    let mut second = V8::new();
    drop(old);
    assert!(handle.cancel_terminate_execution(), "premature disposal");
    assert_eq!(second.eval("second", "3 + 4").unwrap(), "7");
    drop(second);
    assert!(
        !handle.cancel_terminate_execution(),
        "native V8 isolate survived the final context"
    );

    let mut next = V8::new();
    let replacement = current();
    assert_eq!(next.eval("third", "3 + 6").unwrap(), "9");
    assert!(
        !handle.cancel_terminate_execution(),
        "reused expired handle"
    );
    drop(next);
    assert!(!replacement.cancel_terminate_execution());
}
