//! Bevy 0.20.1 uses expect(GPU_NOT_FOUND_ERROR_MESSAGE) when enumeration
//! returns no adapter. This is the one expected failure of an optional view.
use std::{
    any::Any,
    panic::{self, AssertUnwindSafe},
    sync::{Arc, Mutex},
    thread,
};

fn missing(payload: &(dyn Any + Send)) -> bool {
    let message = payload
        .downcast_ref::<String>()
        .map(String::as_str)
        .or_else(|| payload.downcast_ref::<&str>().copied());
    message.is_some_and(|s| s.starts_with("Unable to find a GPU!"))
}

pub(super) fn adapter<T>(open: impl FnOnce() -> T) -> Option<T> {
    static PROBE: Mutex<()> = Mutex::new(());
    let result = {
        let _guard = PROBE.lock().unwrap();
        let owner = thread::current().id();
        let previous = Arc::new(panic::take_hook());
        let forward = Arc::clone(&previous);
        panic::set_hook(Box::new(move |info| {
            if thread::current().id() != owner || !missing(info.payload()) {
                forward(info);
            }
        }));
        let result = panic::catch_unwind(AssertUnwindSafe(open));
        drop(panic::take_hook());
        // The temporary hook has finished. Restore the original rather
        // than wrapping one extra closure around it per view.
        panic::set_hook(
            Arc::try_unwrap(previous).unwrap_or_else(|hook| Box::new(move |info| hook(info))),
        );
        result
    };
    match result {
        Ok(device) => Some(device),
        Err(payload) if missing(&*payload) => None,
        Err(payload) => panic::resume_unwind(payload),
    }
}

#[test]
fn failed_probes_do_not_hide_other_panics() {
    // Isolate panic output from other tests in the Rust harness.
    const CHILD: &str = "AUTEUR_DIAGNOSTIC_CHILD";
    if std::env::var_os(CHILD).is_some() {
        let absent = adapter(|| {
            let worker = thread::spawn(|| panic!("diagnostic from a different thread"));
            assert!(worker.join().is_err());
            panic!("Unable to find a GPU! simulated absence");
        });
        assert_eq!(absent, None::<()>);
        assert!(panic::catch_unwind(|| adapter(|| panic!("unexpected adapter error"))).is_err());
        assert_eq!(adapter(|| 7), Some(7));
        assert!(panic::catch_unwind(|| panic!("after the probe")).is_err());
        return;
    }
    let run = std::process::Command::new(std::env::current_exe().unwrap())
        .args([
            "--exact",
            "probe::failed_probes_do_not_hide_other_panics",
            "--nocapture",
        ])
        .env(CHILD, "1")
        .output()
        .unwrap();
    let log = String::from_utf8_lossy(&run.stderr);
    assert!(run.status.success(), "{log}");
    for expected in [
        "diagnostic from a different thread",
        "unexpected adapter error",
        "after the probe",
    ] {
        assert!(log.contains(expected), "{log}");
    }
    assert!(!log.contains("simulated absence"), "{log}");
}
