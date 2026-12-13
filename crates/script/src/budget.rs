//! One sleeping watchdog per V8 isolate. The mutex serializes termination
//! with disarming, so a late wakeup cannot interrupt a later script.
//! Deadlines abort failed work only. Simulation time still comes from ticks.

use kernel::Result;
use std::{
    cell::RefCell,
    rc::{Rc, Weak},
    sync::{Arc, Condvar, Mutex},
    thread::{self, JoinHandle},
    time::{Duration, Instant},
};

const RULE: Duration = Duration::from_millis(250);
const LOAD: Duration = Duration::from_secs(2);

#[derive(Default)]
struct State {
    deadline: Option<Instant>,
    name: String,
    budget: Duration,
    expired: bool,
    shutdown: bool,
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
                if let Some(deadline) = state.deadline {
                    if let Some(left) = deadline.checked_duration_since(Instant::now()) {
                        state = background.wake.wait_timeout(state, left).unwrap().0;
                    } else {
                        state.expired = true;
                        state.deadline = None;
                        interrupt.terminate_execution();
                    }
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
        if state.expired {
            return;
        }
        let now = Instant::now();
        if state.deadline.is_some_and(|d| now >= d) {
            state.expired = true;
            state.deadline = None;
            self.handle.terminate_execution();
            return;
        }
        state.name = name;
        state.budget = budget;
        state.deadline = Some(now + budget);
        self.signal.wake.notify_one();
    }

    fn finish(&self) -> Result<()> {
        let mut state = self.signal.state.lock().unwrap();
        let late = state.deadline.take().is_some_and(|d| Instant::now() >= d);
        if state.expired || late {
            self.handle.cancel_terminate_execution();
            state.expired = false;
            return Err(format!(
                "{} exceeded its {} ms budget",
                state.name,
                state.budget.as_millis()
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
