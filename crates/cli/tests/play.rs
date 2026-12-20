//! Play mode (docs/decisions/0015): `eng play` opens a window. These tests
//! need a display; on a machine without one the first says SKIPPED.

use std::{
    fs,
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
fn play_hashes_need_their_own_new_file_and_input_record() {
    let dir = std::env::temp_dir().join(format!("eng-evidence-{}", std::process::id()));
    fs::create_dir(&dir).unwrap();
    let file = dir.join("hashes");
    let alias = dir.join(".").join("hashes");
    let file = file.to_str().unwrap();
    let alias = alias.to_str().unwrap();
    let reject = |extra: &[&str], reason: &str| {
        let mut args = vec!["play", "../../fixtures/chase/game.world", "--hashes", file];
        args.extend(extra);
        let (ok, text) = eng(&args, "").unwrap();
        assert!(!ok && text.contains(reason), "{text}");
    };
    reject(&[], "missing --record");
    reject(&["--record", alias], "overlaps");
    fs::write(file, "previous session").unwrap();
    reject(&["--record", "unused.log"], "new path");
    assert_eq!(fs::read_to_string(file).unwrap(), "previous session");
    fs::remove_dir_all(dir).unwrap();
}

fn check_pacing(output: &str, first: u64, last: u64) {
    let field = |key: &str| {
        let mut words = output.split_whitespace();
        words.find(|&word| word == key).expect(output);
        words.next().unwrap().parse::<u64>().unwrap()
    };
    let opening = field("opening_intervals");
    let playing = field("play_intervals");
    assert!(opening > 0 && playing > 0, "{output}");
    assert_eq!(opening + playing, field("total"), "{output}");
    let from = field("from_tick");
    let to = field("to_tick");
    assert!(first <= from && from <= to && to <= last, "{output}");
}

#[test]
fn campaign_hashes_cover_the_seek_and_live_ticks_across_a_level_change() {
    if !has_display() {
        println!("SKIPPED: campaign playback needs a display");
        return;
    }
    let dir = std::env::temp_dir().join(format!("eng-handoff-{}", std::process::id()));
    fs::create_dir(&dir).unwrap();
    let source = dir.join("source.log");
    let win = fs::read_to_string("../../scenes/story/switchback/win.log").unwrap();
    // This unbound signal is held across the seek, takeover and level exit.
    // No event in the source log turns it back on when live control ends.
    fs::write(&source, format!("0 2 +signal=-41\n{win}")).unwrap();
    let record = dir.join("inputs.log");
    let hashes = dir.join("play.hashes");
    let replay = dir.join("run.hashes");
    let drive = |command, extra: &[&str]| {
        let mut args = vec![
            command,
            "../../scenes/story/switchback/pines.world",
            "--levels",
            "../../scenes/story/switchback/game.levels",
            "--rules",
            "../../scenes/story/switchback/rules",
        ];
        args.extend(extra);
        let (ok, text) = eng(&args, "").unwrap();
        assert!(ok, "{text}");
        text
    };
    let result = drive(
        "play",
        &[
            "--inputs",
            source.to_str().unwrap(),
            "--from",
            "502",
            "--takeover",
            "2",
            "--live-ticks",
            "7",
            "--for",
            "14",
            "--audio",
            "off",
            "--pacing",
            "summary",
            "--record",
            record.to_str().unwrap(),
            "--hashes",
            hashes.to_str().unwrap(),
        ],
    );
    assert!(result.contains("exit pines delivered gorge"), "{result}");
    check_pacing(&result, 502, 516);
    let original = kernel::InputLog::load(&source).unwrap();
    let played = kernel::InputLog::load(&record).unwrap();
    for tick in 0..516 {
        let expected = original.at(tick);
        let actual = played.at(tick);
        if (502..509).contains(&tick) {
            assert_eq!(actual.value(2, "signal"), 0, "tick {tick}");
            assert_eq!(actual.of(1), expected.of(1), "tick {tick}");
        } else {
            assert_eq!(actual, expected, "tick {tick}");
        }
    }
    drive(
        "run",
        &[
            "--ticks",
            "516",
            "--inputs",
            record.to_str().unwrap(),
            "--hashes",
            replay.to_str().unwrap(),
        ],
    );
    let trace = fs::read_to_string(hashes).unwrap();
    assert_eq!(trace.lines().count(), 517);
    assert_eq!(trace, fs::read_to_string(replay).unwrap());
    fs::remove_dir_all(dir).unwrap();
}

#[test]
fn live_ticks_require_a_bounded_takeover() {
    let reject = |extra: &[&str], reason: &str| {
        let mut args = vec![
            "play",
            "../../scenes/story/switchback/pines.world",
            "--levels",
            "../../scenes/story/switchback/game.levels",
            "--inputs",
            "../../scenes/story/switchback/win.log",
            "--from",
            "502",
        ];
        args.extend(extra);
        let (ok, text) = eng(&args, "").unwrap();
        assert!(!ok && text.contains(reason), "{text}");
    };
    reject(&["--live-ticks", "1", "--for", "2"], "requires --takeover");
    reject(
        &["--takeover", "all", "--live-ticks", "1"],
        "requires --for",
    );
    for invalid in ["0", "3"] {
        reject(
            &["--takeover", "2", "--live-ticks", invalid, "--for", "2"],
            "must be positive and no greater than --for",
        );
    }
}

#[test]
fn a_played_session_is_recorded_and_runs_again_to_the_same_world() {
    if !has_display() {
        println!("SKIPPED: this machine has no display, so no window was opened");
        return;
    }
    let record = std::env::temp_dir().join(format!("eng_play_{}.log", std::process::id()));
    let hashes = record.with_extension("hashes");
    let replay = record.with_extension("replay");
    let record = record.to_str().unwrap();
    let game = [
        "../../fixtures/chase/game.world",
        "--rules",
        "../../fixtures/chase/rules",
    ];
    let started = Instant::now();
    let mut args = vec!["play"];
    args.extend(game);
    args.extend([
        "--inputs",
        "../../fixtures/chase/win.log",
        "--for",
        "200",
        "--pacing",
        "summary",
        "--record",
        record,
        "--hashes",
        hashes.to_str().unwrap(),
    ]);
    let (ok, played) = eng(&args, "").expect("`eng play --for 200` ended within the budget");
    println!("play: {:?}", started.elapsed());
    assert!(ok, "{played}");
    assert!(played.contains("outcome won 153"), "{played}");
    check_pacing(&played, 0, 200);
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
    let mut args = vec!["run"];
    args.extend(game);
    args.extend([
        "--inputs",
        record,
        "--ticks",
        "200",
        "--hashes",
        replay.to_str().unwrap(),
    ]);
    let (ok, text) = eng(&args, "").unwrap();
    assert!(ok, "{text}");
    assert_eq!(fs::read(&hashes).unwrap(), fs::read(&replay).unwrap());
    fs::remove_file(hashes).unwrap();
    fs::remove_file(replay).unwrap();
    let _ = std::fs::remove_file(record);
}

#[cfg(all(unix, not(target_os = "macos")))]
#[test]
fn campaign_wait_for_checks_live_bindings_before_opening_a_display() {
    let check = |seat: &str, chord: &str, expected: &str| {
        let out = Command::new(env!("CARGO_BIN_EXE_eng"))
            .args([
                "play",
                "../../scenes/story/switchback/pines.world",
                "--levels",
                "../../scenes/story/switchback/game.levels",
                "--rules",
                "../../scenes/story/switchback/rules",
                "--inputs",
                "../../scenes/story/switchback/win.log",
                "--from",
                "502",
                "--keys",
                "../../scenes/last-post/play.keys",
                "--takeover",
                seat,
                "--wait-for",
                chord,
            ])
            .env_remove("WAYLAND_DISPLAY")
            .env_remove("DISPLAY")
            .output()
            .unwrap();
        let err = String::from_utf8_lossy(&out.stderr);
        assert!(
            !out.status.success() && err.contains(expected),
            "{chord}: {err}"
        );
    };
    // Both seats can grab, but only player one has a slow key.
    check("1", "1:grab,2:grab", "2:grab belongs to a recorded player");
    check("2", "2:grab,2:slow", "no binding for --wait-for 2:slow");
    // A valid chord gets as far as the display check, even on headless CI.
    check("2", "2:grab,2:forward", "play needs a display");
    check("all", "1:grab,2:grab", "play needs a display");
}

#[cfg(all(unix, not(target_os = "macos")))]
#[test]
fn without_a_display_play_says_so_and_opens_nothing() {
    let out = Command::new(env!("CARGO_BIN_EXE_eng"))
        .args([
            "play",
            "../../fixtures/chase/game.world",
            "--rules",
            "../../fixtures/chase/rules",
        ])
        .env_remove("WAYLAND_DISPLAY")
        .env_remove("DISPLAY")
        .output()
        .unwrap();
    assert!(!out.status.success());
    let err = String::from_utf8_lossy(&out.stderr);
    assert!(err.contains("play needs a display"), "{err}");
}

#[test]
fn two_windows_drive_their_own_bodies_and_end_on_the_hosts_outcome() {
    use std::{
        io::{BufRead, BufReader, Read},
        process::Child,
    };
    if !has_display() {
        println!("SKIPPED: this machine has no display for the two windows");
        return;
    }
    struct Host(Child);
    impl Drop for Host {
        fn drop(&mut self) {
            let _ = self.0.kill();
            let _ = self.0.wait();
        }
    }

    let record = std::path::Path::new(env!("CARGO_TARGET_TMPDIR")).join("two-player.log");
    let file = record.to_str().unwrap();
    let game = [
        "../../scenes/local.world",
        "--rules",
        "../../scenes/local_rules",
    ];
    let mut host = Host(
        Command::new(env!("CARGO_BIN_EXE_eng"))
            .arg("host")
            .args(game)
            .args([
                "--port",
                "0",
                "--inputs",
                "../../scenes/local_host.log",
                "--for",
                "180",
                "--record",
                file,
                "--size",
                "400x225",
                "--pad",
                "off",
            ])
            .stdout(Stdio::piped())
            .spawn()
            .unwrap(),
    );
    let mut reader = BufReader::new(host.0.stdout.take().unwrap());
    let (begin, listening) = mpsc::channel();
    let (finish, output) = mpsc::channel();
    std::thread::spawn(move || {
        let mut line = String::new();
        reader.read_line(&mut line).unwrap();
        if begin.send(line).is_err() {
            return;
        }
        let mut rest = String::new();
        reader.read_to_string(&mut rest).unwrap();
        let _ = finish.send(rest);
    });
    let line = listening.recv_timeout(BUDGET).expect("host did not start");
    let port = line
        .trim()
        .strip_prefix("listening 127.0.0.1:")
        .expect("loopback only");
    assert_ne!(port.parse::<u16>().unwrap(), 0);
    // The guest is given no world or rules. Its own log uses player 1
    // locally. The host must assign every one of those controls to player 2.
    let (ok, joined) = eng(
        &[
            "join",
            "--port",
            port,
            "--inputs",
            "../../scenes/local_join.log",
            "--size",
            "400x225",
            "--pad",
            "off",
        ],
        "",
    )
    .expect("join timed out");
    assert!(ok, "{joined}");
    let hosted = output
        .recv_timeout(BUDGET)
        .expect("host did not receive confirmation");
    assert!(host.0.wait().unwrap().success(), "{hosted}");
    println!("host\n{hosted}join\n{joined}");
    for text in [&hosted, &joined] {
        assert!(text.contains("outcome won 2\nok tick 180"), "{text}");
        assert!(text.contains("player 1 body 11 position [0."), "{text}");
        assert!(text.contains("player 2 body 12 position [-0."), "{text}");
    }
    assert_eq!(
        hosted.split_once("ok tick").unwrap().0,
        joined.split_once("ok tick").unwrap().0
    );
    let logged = std::fs::read_to_string(file).unwrap();
    assert!(logged.lines().next().unwrap().ends_with(": 180 ticks"));
    let log = kernel::InputLog::parse(&logged).unwrap();
    assert_eq!(log.at(0).value(1, "x"), 1);
    assert!((0..180).any(|t| log.at(t).value(2, "x") == -1));
    for t in 0..180 {
        assert!(log.at(t).value(1, "x") >= 0);
        assert!(log.at(t).value(2, "x") <= 0);
    }
    let mut args = vec!["live"];
    args.extend(game);
    args.extend(["--inputs", file]);
    let (ok, replayed) = eng(&args, "step 180\nquit\n").unwrap();
    let expected = hosted.lines().last().unwrap();
    assert!(
        ok && expected.starts_with("ok tick 180 hash ") && replayed.contains(expected),
        "{replayed}"
    );
}

#[test]
fn loading_art_does_not_spend_ticks_or_change_inputs_or_a_seek() {
    if !has_display() {
        println!("SKIPPED: loading windows need a display");
        return;
    }
    let dir = std::env::temp_dir().join(format!("auteur-opening-{}", std::process::id()));
    fs::create_dir(&dir).unwrap();
    let art = "../../scenes/body/post/models/inks.png";
    let scene = dir.join("scene.world");
    fs::write(&scene, "20.view 40\n20.position 0 0 6\n20.target 0 0 0\n1.body static\n1.shape ball .2\n1.position 0 0 0\nworld.complete\n").unwrap();
    let timeline = dir.join("scene.timeline");
    fs::write(&timeline, "timeline 1\ncut 0 20\ntimeline.complete\n").unwrap();
    for (name, source) in [
        (
            "raw",
            vec![
                scene.to_str().unwrap(),
                "--timeline",
                timeline.to_str().unwrap(),
            ],
        ),
        (
            "journey",
            vec![
                "../../scenes/story/switchback/pines.world",
                "--levels",
                "../../scenes/story/switchback/game.levels",
                "--rules",
                "../../scenes/story/switchback/rules",
            ],
        ),
    ] {
        let hashes = dir.join(format!("{name}.hashes"));
        let replay = dir.join(format!("{name}.replay"));
        let record = dir.join(format!("{name}.record"));
        let mut args = vec!["play"];
        args.extend_from_slice(&source);
        args.extend([
            "--cover",
            art,
            "--title",
            "A Winter Garden",
            "--size",
            "320x180",
            "--pad",
            "off",
            "--audio",
            "off",
            "--from",
            "3",
            "--for",
            "12",
            "--pacing",
            "summary",
            "--hashes",
            hashes.to_str().unwrap(),
            "--record",
            record.to_str().unwrap(),
        ]);
        let (ok, text) = eng(&args, "").expect("cover play window exceeded the play budget");
        assert!(ok, "{text}");
        assert_eq!(
            text.matches("pacing cover first_update_ms ").count(),
            1,
            "{text}"
        );
        check_pacing(&text, 3, 15);
        let mut args = vec!["run"];
        args.extend_from_slice(&source);
        args.extend([
            "--ticks",
            "15",
            "--inputs",
            record.to_str().unwrap(),
            "--hashes",
            replay.to_str().unwrap(),
        ]);
        let (ok, text) = eng(&args, "").unwrap();
        assert!(ok, "{text}");
        let got = fs::read_to_string(&hashes).unwrap();
        assert_eq!(got.lines().count(), 16);
        assert_eq!(got, fs::read_to_string(&replay).unwrap());
    }
    let record = dir.join("failed.record");
    fs::write(&scene, "broken loading fixture\n").unwrap();
    let (ok, text) = eng(
        &[
            "play",
            scene.to_str().unwrap(),
            "--cover",
            art,
            "--audio",
            "off",
            "--pad",
            "off",
            "--for",
            "2",
            "--record",
            record.to_str().unwrap(),
        ],
        "",
    )
    .unwrap();
    assert!(!ok && text.contains("world.complete"), "{text}");
    assert!(!record.exists());
    fs::remove_dir_all(dir).unwrap();
}
