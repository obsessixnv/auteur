//! Player protocol on a campaign with a checkpoint and two corner buttons.
use std::{
    fs,
    io::Write,
    path::Path,
    process::{Command, Output, Stdio},
};

fn engine(dir: &Path, mode: &str) -> Command {
    let mut cmd = Command::new(env!("CARGO_BIN_EXE_eng"));
    cmd.current_dir(dir).args([
        mode,
        "play.world",
        "--levels",
        "game.levels",
        "--rules",
        "rules",
        "--ticks",
        "608",
    ]);
    cmd
}

fn play(dir: &Path, out: &str, extra: &[&str], input: &str) -> Output {
    let mut child = engine(dir, "player")
        .args(["--out", out, "--size", "320x180", "--render", "pbr"])
        .args(extra)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    child
        .stdin
        .take()
        .unwrap()
        .write_all(input.as_bytes())
        .unwrap();
    child.wait_with_output().unwrap()
}

#[test]
fn fresh_pointer_trial_replays_as_an_ordinary_take() {
    let dir = Path::new(env!("CARGO_TARGET_TMPDIR")).join(format!("player-{}", std::process::id()));
    fs::create_dir_all(dir.join("rules")).unwrap();
    let write = |name: &str, text: &str| fs::write(dir.join(name), text).unwrap();
    write(
        "play.world",
        "1.view 40\n1.position 0 0 6\n1.target 0 0 0\nvalue.mark 0\nworld.complete\n",
    );
    write(
        "game.levels",
        "levels 1\nlevel dock play.world\ncheckpoint dock mark\nlevels.complete\n",
    );
    write(
        "rules/test.ts",
        r#"
rule("corners", w => {
    if (w.button("go","GO",{x:560,y:320,width:80,height:40})) w.set("mark",1);
    if (w.button("end","END",{x:0,y:0,width:80,height:40}) && w.value("mark") === 1) w.report("won",7);
});
"#,
    );
    write("progress.save", "private");
    for extra in [
        ["--progress", "progress.save"],
        ["--audio", "muted"],
        ["--pause", "unknown"],
        ["--trace", "trace"],
        ["--ticks", "999"],
    ] {
        let rejected = play(&dir, "trial", &extra, "");
        assert!(!rejected.status.success());
        assert!(rejected.stdout.is_empty());
    }
    let trial = play(
        &dir,
        "trial",
        &[],
        "wait 1\nclick 639 359 3\nwait 1\nclick 0 0 3\nwait 600\nfinish\n",
    );
    let err = String::from_utf8_lossy(&trial.stderr);
    if err.contains("no graphics adapter for player") {
        println!("SKIPPED: no graphics adapter for player");
        fs::remove_dir_all(dir).unwrap();
        return;
    }
    assert!(trial.status.success(), "{err}");
    assert_eq!(
        trial.stdout,
        b"ready 0\npicture 1\npicture 4\npicture 5\npicture 8\npicture 608\ndone 608\n"
    );
    for tick in [1, 4, 5, 8, 608] {
        let png = fs::read(dir.join(format!("trial/tick_{tick:06}.png"))).unwrap();
        assert_eq!(&png[..8], b"\x89PNG\r\n\x1a\n");
    }
    assert!(!dir.join("trial/tick_000001.wav").exists());
    let rejected = play(&dir, "trial", &[], "finish\n");
    assert!(!rejected.status.success() && rejected.stdout.is_empty());
    assert_eq!(
        fs::read_to_string(dir.join("progress.save")).unwrap(),
        "private"
    );
    assert_eq!(
        fs::read_to_string(dir.join("trial/take.log")).unwrap(),
        "1 1 +pointer_inside +pointer_x=639 +pointer_y=359\n2 1 +pointer_click\n3 1 -pointer_click\n5 1 -pointer_x -pointer_y\n6 1 +pointer_click\n7 1 -pointer_click\n"
    );
    let replay = engine(&dir, "run")
        .args(["--inputs", "trial/take.log", "--hashes", "plain"])
        .output()
        .unwrap();
    assert!(
        replay.status.success(),
        "{}",
        String::from_utf8_lossy(&replay.stderr)
    );
    assert!(String::from_utf8_lossy(&replay.stdout).contains("outcome won 7"));
    let hashes = fs::read_to_string(dir.join("trial/hashes")).unwrap();
    assert_eq!(hashes.lines().count(), 609);
    assert_eq!(hashes, fs::read_to_string(dir.join("plain")).unwrap());

    // A checked replay can recover the participant's pictures and tick zero
    // without producing the hundreds of intervening frames.
    let sparse = |list: &str| {
        engine(&dir, "run")
            .args([
                "--inputs",
                "trial/take.log",
                "--hashes",
                "sparse.hashes",
                "--pictures",
                list,
                "--out",
                "selected",
                "--render",
                "pbr",
                "--size",
                "320x180",
            ])
            .output()
            .unwrap()
    };
    for bad in ["", "+1", "1,", "1, 2", "1,1", "5,2", "0,1,2,3,4,5,6", "609"] {
        let rejected = sparse(bad);
        assert!(!rejected.status.success());
        assert!(String::from_utf8_lossy(&rejected.stderr).contains("--pictures"));
        assert!(!dir.join("selected").exists());
    }
    let frames = sparse("0,1,4,5,8,608");
    assert!(
        frames.status.success(),
        "{}",
        String::from_utf8_lossy(&frames.stderr)
    );
    assert_eq!(frames.stdout, replay.stdout);
    assert_eq!(
        fs::read_to_string(dir.join("sparse.hashes")).unwrap(),
        hashes
    );
    assert_eq!(fs::read_dir(dir.join("selected")).unwrap().count(), 6);
    assert!(dir.join("selected/tick_000000.png").is_file());
    for tick in [1, 4, 5, 8, 608] {
        let png =
            |folder: &str| fs::read(dir.join(folder).join(format!("tick_{tick:06}.png"))).unwrap();
        assert_eq!(png("selected"), png("trial"), "picture {tick}");
    }

    // Take over just after the checkpoint, with the pointer at the first
    // corner. The old recording clicks the other corner at input tick 6.
    for extra in [
        vec!["--takeover", "2"],
        vec![
            "--inputs",
            "trial/take.log",
            "--handoff",
            "4",
            "--keys",
            "play.keys",
            "--takeover",
            "5",
        ],
        vec!["--inputs", "trial/take.log"],
        vec!["--handoff", "4"],
        vec!["--inputs", "trial/take.log", "--handoff", "608"],
    ] {
        let rejected = play(&dir, "invalid-start", &extra, "finish\n");
        assert!(!rejected.status.success());
        assert!(rejected.stdout.is_empty());
    }
    let branch = play(
        &dir,
        "branch",
        &[
            "--inputs",
            "trial/take.log",
            "--handoff",
            "4",
            "--audio",
            "on",
        ],
        "wait 4\nfinish\n",
    );
    assert!(
        branch.status.success(),
        "{}",
        String::from_utf8_lossy(&branch.stderr)
    );
    assert_eq!(branch.stdout, b"ready 4\npicture 8\ndone 8\n");
    assert_eq!(
        fs::read(dir.join("branch/tick_000004.png")).unwrap(),
        fs::read(dir.join("trial/tick_000004.png")).unwrap()
    );
    assert!(!dir.join("branch/tick_000004.wav").exists());
    let silence = fs::read(dir.join("branch/tick_000008.wav")).unwrap();
    assert_eq!(&silence[..4], b"RIFF");
    assert_eq!(silence.len(), 44 + 5 * 800 * 4);
    assert!(silence[44..].iter().all(|byte| *byte == 0));
    let prefix = fs::read_to_string(dir.join("branch/hashes")).unwrap();
    assert!(prefix.lines().take(5).eq(hashes.lines().take(5)));
    assert_eq!(prefix.lines().count(), 9);
    assert_eq!(
        fs::read_to_string(dir.join("branch/take.log")).unwrap(),
        "1 1 +pointer_inside +pointer_x=639 +pointer_y=359\n2 1 +pointer_click\n3 1 -pointer_click\n"
    );
    assert!(!dir.join("branch/tick_000001.png").exists());
    assert_eq!(
        fs::read_to_string(dir.join("progress.save")).unwrap(),
        "private"
    );

    // Player one still clicks at tick 6. Player two presses a keyboard
    // chord including keys for both seats. Only their own binding survives.
    write("play.keys", "w push\nenter lift 2\n");
    let seat = [
        "--inputs",
        "trial/take.log",
        "--handoff",
        "4",
        "--keys",
        "play.keys",
        "--takeover",
        "2",
    ];
    let paired = play(&dir, "paired", &seat, "hold 3 w enter\nwait 1\nfinish\n");
    assert!(
        paired.status.success(),
        "{}",
        String::from_utf8_lossy(&paired.stderr)
    );
    assert_eq!(
        fs::read_to_string(dir.join("paired/take.log")).unwrap(),
        "1 1 +pointer_inside +pointer_x=639 +pointer_y=359\n2 1 +pointer_click\n3 1 -pointer_click\n4 2 +lift\n5 1 -pointer_x -pointer_y\n6 1 +pointer_click\n7 1 -pointer_click\n7 2 -lift\n"
    );
    let forbidden = play(&dir, "forbidden", &seat, "click 1 1 3\n");
    assert!(!forbidden.status.success());
    assert_eq!(forbidden.stdout, b"ready 4\n");
    assert!(!dir.join("forbidden/take.log").exists());

    let interrupted = play(&dir, "invalid", &[], "wait 10\nwait 599\nfinish\n");
    assert!(!interrupted.status.success());
    assert_eq!(interrupted.stdout, b"ready 0\npicture 10\n");
    for name in ["take.log", "hashes", "tick_000609.png"] {
        assert!(!dir.join("invalid").join(name).exists());
    }
    // A six-tick room resets itself. A click stays atomic and its audio
    // covers actual time only, even when the press straddles the reset.
    write(
        "game.levels",
        "levels 1\nlevel dock play.world\nexit dock mark dock\nlevels.complete\n",
    );
    write(
        "rules/test.ts",
        r#"rule("again", w => { if(w.tick === 5) w.set("mark",1); });"#,
    );
    let stops = play(
        &dir,
        "stops",
        &["--pause", "exit", "--audio", "on"],
        "wait 200\nwait 4\nclick 0 0 100\nwait 40\nfinish\n",
    );
    assert!(
        stops.status.success(),
        "{}",
        String::from_utf8_lossy(&stops.stderr)
    );
    assert_eq!(
        stops.stdout,
        b"ready 0\npicture 6\npicture 10\npicture 13\npicture 18\ndone 18\n"
    );
    assert_eq!(
        fs::metadata(dir.join("stops/tick_000013.wav"))
            .unwrap()
            .len(),
        44 + 3 * 800 * 4
    );
    let continuous = play(&dir, "continuous", &[], "wait 18\nfinish\n");
    assert_eq!(continuous.stdout, b"ready 0\npicture 18\ndone 18\n");
    fs::remove_dir_all(dir).unwrap();
}
