//! One sleeping watchdog per V8 isolate. The mutex serializes termination
//! with disarming, so a late wakeup cannot interrupt a later script.
//! Deadlines abort failed work only. Simulation time still comes from ticks.

use kernel::Result;
use std::{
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

struct Watchdog {
    signal: Arc<Signal>,
    worker: Option<JoinHandle<()>>,
    handle: v8::IsolateHandle,
}

impl Watchdog {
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
    static WATCH: Watchdog = super::v8_runtime::ISOLATE.with_borrow(|i| Watchdog::new(i.thread_safe_handle()));
}

pub fn run<T>(name: &str, execute: impl FnOnce() -> Result<T>) -> Result<T> {
    WATCH.with(|watch| {
        watch.arm(name.to_owned(), LOAD);
        let result = execute();
        watch.finish()?;
        result
    })
}

/// Captured only by the prelude. Each callback gets its own deadline.
pub fn enter(
    scope: &mut v8::PinScope<'_, '_>,
    args: v8::FunctionCallbackArguments,
    _: v8::ReturnValue,
) {
    let name = args.get(0).to_rust_string_lossy(scope);
    WATCH.with(|watch| watch.arm(format!("rule \"{name}\""), RULE));
}
