//! Play mode (docs/decisions/0015): `eng play` opens a window. These tests
//! need a display; on a machine without one the first says SKIPPED.

use std::{
    process::{Command, Stdio},
    sync::mpsc,
    time::{Duration, Instant},
};

/// 200 ticks are 3.3 s of play. With the start of the window and the rules,
/// the whole run must end within this.
const BUDGET: Duration = Duration::from_secs(30);

fn has_display() -> bool {
    if cfg!(all(unix, not(target_os = "macos"))) {
        std::env::var_os("WAYLAND_DISPLAY").is_some() || std::env::var_os("DISPLAY").is_some()
    } else {
        // A CI machine of the other systems has no session to open a window in.
        std::env::var_os("CI").is_none()
    }
}

/// Runs `eng` and returns what it wrote, or `None` if it did not end in time.
fn eng(args: &[&str], stdin: &str) -> Option<(bool, String)> {
    use std::io::Write;
    let mut child = Command::new(env!("CARGO_BIN_EXE_eng"))
        .args(args)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    child
        .stdin
        .take()
        .unwrap()
        .write_all(stdin.as_bytes())
        .unwrap();
    let id = child.id();
    let (done, wait) = mpsc::channel();
    std::thread::spawn(move || {
        let _ = done.send(child.wait_with_output());
    });
    match wait.recv_timeout(BUDGET) {
        Ok(out) => {
            let out = out.unwrap();
            let text = String::from_utf8_lossy(&out.stdout) + String::from_utf8_lossy(&out.stderr);
            Some((out.status.success(), text.into_owned()))
        }
        Err(_) => {
            // Do not leave a window open on the machine.
            let kill = if cfg!(windows) { "taskkill" } else { "kill" };
            let args: Vec<String> = if cfg!(windows) {
                vec!["/F".into(), "/PID".into(), id.to_string()]
            } else {
                vec![id.to_string()]
            };
            let _ = Command::new(kill).args(args).status();
            None
        }
    }
}

#[test]
fn a_played_session_is_recorded_and_runs_again_to_the_same_world() {
    if !has_display() {
        println!("SKIPPED: this machine has no display, so no window was opened");
        return;
    }
    let record = std::env::temp_dir().join(format!("eng_play_{}.log", std::process::id()));
    let record = record.to_str().unwrap();
    let game = [
        "../../games/chase/game.world",
        "--rules",
        "../../games/chase/rules",
    ];
    let started = Instant::now();
    let mut args = vec!["play"];
    args.extend(game);
    args.extend([
        "--inputs",
        "../../games/chase/win.log",
        "--for",
        "200",
        "--record",
        record,
    ]);
    let (ok, played) = eng(&args, "").expect("`eng play --for 200` ended within the budget");
    println!("play: {:?}", started.elapsed());
    assert!(ok, "{played}");
    assert!(played.contains("outcome won 153"), "{played}");
    let last = played
        .lines()
        .rfind(|l| l.starts_with("ok tick 200 hash "))
        .expect(&played);

    // The record alone gives the same world without a window.
    let mut args = vec!["live"];
    args.extend(game);
    args.extend(["--inputs", record]);
    let (_, again) = eng(&args, "step 200\nquit\n").unwrap();
    assert!(again.contains(last), "window: {last}\nrecord:\n{again}");
    let _ = std::fs::remove_file(record);
}

#[cfg(all(unix, not(target_os = "macos")))]
#[test]
fn without_a_display_play_says_so_and_opens_nothing() {
    let out = Command::new(env!("CARGO_BIN_EXE_eng"))
        .args([
            "play",
            "../../games/chase/game.world",
            "--rules",
            "../../games/chase/rules",
        ])
        .env_remove("WAYLAND_DISPLAY")
        .env_remove("DISPLAY")
        .output()
        .unwrap();
    assert!(!out.status.success());
    let err = String::from_utf8_lossy(&out.stderr);
    assert!(err.contains("play needs a display"), "{err}");
}
