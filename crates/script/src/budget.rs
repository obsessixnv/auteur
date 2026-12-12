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
    pub(super) fn acquire() -> Rc<Self> {
        WATCH.with_borrow_mut(|slot| {
            if let Some(watch) = slot.upgrade() {
                return watch;
            }
            let handle = super::v8_runtime::ISOLATE.with_borrow(|i| i.thread_safe_handle());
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
