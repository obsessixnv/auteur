//! A scene without a campaign works even if no camera is authored.
use std::{path::Path, process::Command};

#[test]
fn endpoints_follow_the_pose_and_fail_on_malformed_measurements() {
    let path = Path::new(env!("CARGO_TARGET_TMPDIR")).join("measure.scene");
    std::fs::write(
        &path,
        "gravity 0 0 0
        body 2 dynamic ball 0.3 at 0 4 0 vel 6 0 0
        body 7 static box 1 1 1 at 3 -0.5 0
        body 8 static ball 1 at 3 2 0 collision off",
    )
    .unwrap();
    let run = |args: &[&str]| {
        Command::new(env!("CARGO_BIN_EXE_eng"))
            .arg("raycast")
            .arg(&path)
            .args(args)
            .output()
            .unwrap()
    };
    let cast = |at| {
        let out = run(&[
            "--origin",
            "body:2",
            "--target",
            "body:2@0,-5,0",
            "--ignore",
            "2",
            "--from",
            at,
        ]);
        assert!(
            out.status.success(),
            "{}",
            String::from_utf8_lossy(&out.stderr)
        );
        String::from_utf8(out.stdout).unwrap()
    };
    assert!(cast("0").ends_with(" miss\n"));
    let output = cast("30");
    let words: Vec<_> = output.split_whitespace().collect();
    assert_eq!(&words[0..2], &["raycast", "30"]);
    assert_eq!(&words[9..12], &["hit", "7", "4"]);
    assert_eq!(
        &words[15..],
        &["0", "1", "0", "static", "box", "1", "1", "1"]
    );
    for (endpoint, reason) in [
        ("camera", "no camera"),
        ("body:90", "body 90 missing"),
        ("body:2@5,4", "finite coordinates"),
        ("NaN,2,3", "finite coordinates"),
        ("1,2,3,4", "exactly three"),
        ("0,0,0", "distinct"),
    ] {
        let out = run(&["--origin", endpoint, "--target", "0,0,0"]);
        let message = String::from_utf8_lossy(&out.stderr);
        assert!(
            !out.status.success() && message.contains(reason),
            "{message}"
        );
    }
    let out = run(&[
        "--origin", "body:2", "--target", "0,0,0", "--ignore", "2,,7",
    ]);
    assert!(!out.status.success() && String::from_utf8_lossy(&out.stderr).contains("body ID"));
    let out = run(&[
        "--origin", "body:2", "--origin", "1,0,0", "--target", "0,0,0",
    ]);
    assert!(!out.status.success() && String::from_utf8_lossy(&out.stderr).contains("only once"));
}
