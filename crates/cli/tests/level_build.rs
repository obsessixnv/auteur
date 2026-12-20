//! A relocated game must use the levels, assets and rules it shipped.
#![cfg(all(
    target_arch = "x86_64",
    any(target_os = "linux", target_os = "windows")
))]

use std::{
    fs,
    path::Path,
    process::{Command, Stdio},
    time::{Duration, Instant},
};

const LEVELS: &str = "\
levels 1
level valley first.world
level ridge upper/last.world
carry points
checkpoint valley mark
exit valley leave ridge
timeline ridge upper/arrival.timeline
dialogue ridge upper/guide.dialogue
levels.complete
";

const RULES: &str = r#"
rule("trip", w => {
    if (w.outcome) return;
    const p = w.player(1);
    if (w.value("altitude") === 1) {
        if (p.pressed("pack")) {
            w.set("points", p.value("pack"));
        }
        w.set("mark", p.pressed("pack") ? 1 : 0);
        if (p.pressed("depart")) w.set("leave", 1);
    } else if (w.value("answer") !== 0) {
        w.report(w.value("answer") === 1 ? "won" : "lost", w.value("points"));
    }
});
"#;

fn fixture(src: &Path) {
    fs::create_dir_all(src.join("upper")).unwrap();
    fs::create_dir(src.join("rules")).unwrap();
    let write = |name: &str, data: &str| fs::write(src.join(name), data).unwrap();
    write("trip.levels", LEVELS);
    write("rules/trip.ts", RULES);
    write("play.keys", "space pack\nenter ok\n");
    let view = "20.view 40\n20.position 0 0 6\n20.target 0 0 0\nvalue.points 0\n";
    write(
        "first.world",
        &format!("{view}value.altitude 1\nvalue.mark 0\nvalue.leave 0\nworld.complete\n"),
    );
    write(
        "upper/last.world",
        &format!("{view}value.altitude 2\nvalue.answer 0\nsound.high high.wav\nworld.complete\n"),
    );
    fs::copy("../../scenes/sound/high.wav", src.join("upper/high.wav")).unwrap();
    write(
        "upper/arrival.timeline",
        "timeline 1\nsound 0 high\nsubtitle 0 2 title\ntimeline.complete\n",
    );
    write("upper/arrival.strings", "title At the ridge\n");
    write(
        "upper/guide.dialogue",
        "dialogue 1\nstart 2 1 ask\nnode ask guide question\nchoice left end answer 1\nchoice right end answer 2\ndialogue.complete\n",
    );
    write(
        "upper/guide.strings",
        "guide Guide\nquestion Which way?\nleft Left\nright Right\n",
    );
}

fn run(cmd: &mut Command, error: Option<&str>) -> String {
    let mut child = cmd
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    let deadline = Instant::now() + Duration::from_secs(90);
    while child.try_wait().unwrap().is_none() {
        if Instant::now() >= deadline {
            let _ = child.kill();
            let _ = child.wait();
            panic!("exceeded 90 seconds: {cmd:?}");
        }
        std::thread::sleep(Duration::from_millis(5));
    }
    let result = child.wait_with_output().unwrap();
    let stderr = String::from_utf8_lossy(&result.stderr);
    let stdout = String::from_utf8(result.stdout).unwrap();
    if let Some(reason) = error {
        assert_eq!(result.status.code(), Some(1), "{cmd:?} {stderr} {stdout}");
        assert!(stderr.contains(reason), "{cmd:?} {stderr}");
        assert!(stdout.is_empty(), "{cmd:?} {stdout}");
    } else {
        assert!(result.status.success(), "{cmd:?} {stderr} {stdout}");
    }
    stdout
}

struct Trial {
    seed: u32,
    arrival: u32,
    ticks: u32,
    won: bool,
    input: String,
    rest: String,
    hashes: String,
    trace: String,
}

impl Trial {
    fn record(seed: u32, mut engine: Command, room: &Path) -> Self {
        let n = seed.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
        // Include transitions and endings on both sides of the one-second
        // replay proofs, and exactly at tick 60.
        let depart = 4 + (n >> 9) % 73;
        let arrival = depart + 1;
        let delay = 3 + (n >> 17) % 64;
        let won = seed.is_multiple_of(2);
        let answer = |at: u32| {
            let mut keys = String::new();
            if !won {
                keys.push_str(&format!("{at} 1 +down\n{} 1 -down\n", at + 1));
            }
            keys + &format!("{} 1 +ok\n", at + 2)
        };
        let input =
            format!("0 1 +pack={seed}\n1 1 -pack\n{depart} 1 +depart\n{arrival} 1 -depart\n")
                + &answer(arrival + delay);
        let ticks = arrival + delay + 3;
        fs::write(room.join("input.log"), &input).unwrap();
        run(
            engine.args([
                "--rules",
                "../source/rules",
                "--inputs",
                "input.log",
                "--ticks",
                &ticks.to_string(),
                "--hashes",
                "source.hashes",
                "--trace",
                "source.tsv",
                "--progress",
                &format!("{seed}.author.save"),
            ]),
            None,
        );
        let hashes = fs::read_to_string(room.join("source.hashes")).unwrap();
        let trace = fs::read_to_string(room.join("source.tsv")).unwrap();
        assert_eq!(hashes.lines().count(), ticks as usize + 1);
        assert!(
            trace.contains("At the ridge") && trace.contains("high"),
            "{trace}"
        );
        Self {
            seed,
            arrival,
            ticks,
            won,
            input,
            rest: answer(delay),
            hashes,
            trace,
        }
    }

    fn compare(self, verify: &impl Fn(u32) -> Command, room: &Path) {
        let Self {
            seed,
            arrival,
            ticks,
            won,
            input,
            rest,
            hashes,
            trace,
        } = self;
        let expected = format!("outcome {} {seed}", if won { "won" } else { "lost" });
        fs::write(room.join("input.log"), input).unwrap();
        let result = run(&mut verify(ticks), None);
        assert!(
            result.lines().any(|line| line == expected),
            "{seed} {result}"
        );
        assert_eq!(
            fs::read_to_string(room.join("game.hashes")).unwrap(),
            hashes
        );
        assert_eq!(fs::read_to_string(room.join("game.tsv")).unwrap(), trace);

        let slot = format!("{seed}.save");
        run(verify(arrival).args(["--progress", &slot]), None);
        let checkpoint = fs::read(room.join(&slot)).unwrap();
        fs::write(room.join("input.log"), rest).unwrap();
        let resumed = run(verify(ticks - arrival).args(["--progress", &slot]), None);
        assert!(resumed.contains(&format!("resumed ridge tick {arrival} local 0")));
        assert!(
            resumed.lines().any(|line| line == expected),
            "{seed} {resumed}"
        );
        assert_eq!(
            fs::read_to_string(room.join("game.hashes"))
                .unwrap()
                .lines()
                .collect::<Vec<_>>(),
            hashes.lines().skip(arrival as usize).collect::<Vec<_>>(),
            "{seed}"
        );
        let rows = fs::read_to_string(room.join("game.tsv")).unwrap();
        assert!(
            rows.lines()
                .skip(1)
                .eq(trace.lines().skip(1 + arrival as usize)),
            "{seed}"
        );
        let final_save = fs::read(room.join(slot)).unwrap();
        assert_eq!(final_save != checkpoint, won);
        assert_eq!(
            final_save,
            fs::read(room.join(format!("{seed}.author.save"))).unwrap()
        );
        println!("{seed} arrival {arrival} ticks {ticks} {expected} matched full and resumed");
    }
}

#[test]
fn move_the_game_and_resume_at_the_next_level_without_the_source() {
    let root = Path::new(env!("CARGO_TARGET_TMPDIR")).join(format!("trip-{}", std::process::id()));
    let src = root.join("source");
    let room = root.join("empty room");
    let player = root.join("Moved game");
    fs::create_dir_all(env!("CARGO_TARGET_TMPDIR")).unwrap();
    fs::create_dir(&root).unwrap();
    fs::create_dir(&room).unwrap();
    fixture(&src);
    let engine = |mode: &str| {
        let mut cmd = Command::new(env!("CARGO_BIN_EXE_eng"));
        cmd.current_dir(&room)
            .env("TMPDIR", &src)
            .env("TMP", &src)
            .env("TEMP", &src)
            .args([
                mode,
                "../source/first.world",
                "--levels",
                "../source/trip.levels",
            ]);
        cmd
    };
    let build = || {
        let mut cmd = engine("build");
        cmd.args(["--target", "native", "--out", "../built"]);
        cmd
    };
    for key in ["--view", "--timeline", "--dialogue", "--strings"] {
        run(
            build().args([key, "bad"]),
            Some("cannot be used with --levels"),
        );
    }
    run(
        build().args(["--levels", "other.levels"]),
        Some("give --levels only once"),
    );
    run(&mut build(), Some("at least one game rule"));
    assert!(!root.join("built").exists());
    run(
        build().args(["--rules", "../source/rules", "--size", "320x180"]),
        None,
    );
    fs::rename(root.join("built").join(std::env::consts::OS), &player).unwrap();
    let game = || {
        let mut cmd = Command::new(player.join(format!("game{}", std::env::consts::EXE_SUFFIX)));
        cmd.current_dir(&room)
            .env_remove("ENG_TSC")
            .env("PATH", &room)
            .env("HOME", &room);
        cmd
    };
    let data = player.join("data");
    assert_eq!(
        fs::read(data.join("play.keys")).unwrap(),
        fs::read(src.join("play.keys")).unwrap()
    );
    assert!(!data.join("world/rules").exists());
    let trials: Vec<_> = (77101..=77120)
        .map(|seed| Trial::record(seed, engine("run"), &room))
        .collect();
    fs::remove_dir_all(&src).unwrap();
    let verify = |ticks: u32| {
        let mut cmd = game();
        cmd.args([
            "--verify",
            &ticks.to_string(),
            "--inputs",
            "input.log",
            "--hashes",
            "game.hashes",
            "--trace",
            "game.tsv",
        ]);
        cmd
    };
    // Verification must ignore even a damaged save beside the executable.
    let default_save = player.join("progress.save");
    // A packaged window must protect its implicit save even before it exists.
    if std::env::var_os("DISPLAY").is_some() || std::env::var_os("WAYLAND_DISPLAY").is_some() {
        run(
            game().args([
                "--record",
                "play.log",
                "--hashes",
                "../Moved game/progress.save",
                "--for",
                "0",
                "--audio",
                "off",
            ]),
            Some("--hashes overlaps --progress"),
        );
        assert!(!default_save.exists() && !room.join("play.log").exists());
    }
    fs::write(&default_save, "unrelated profile").unwrap();
    for trial in trials {
        trial.compare(&verify, &room);
    }
    assert_eq!(
        fs::read_to_string(default_save).unwrap(),
        "unrelated profile"
    );
    // A missing or validly edited later world must stop even a tick-zero launch.
    fs::remove_file(room.join("game.hashes")).unwrap();
    fs::remove_file(room.join("game.tsv")).unwrap();
    let world = data.join("world/upper/last.world");
    let original = fs::read_to_string(&world).unwrap();
    fs::remove_file(&world).unwrap();
    let damage = Some("missing, changed or unexpected game data");
    run(&mut verify(0), damage);
    fs::write(&world, original.replace("altitude 2", "altitude 3")).unwrap();
    run(&mut verify(0), damage);
    fs::write(&world, &original).unwrap();
    #[cfg(unix)]
    {
        use std::os::unix::fs::symlink;
        let outside = room.join("detour.world");
        fs::rename(&world, &outside).unwrap();
        symlink(&outside, &world).unwrap();
        run(&mut verify(0), Some("expected a plain game file or folder"));
        fs::remove_file(&world).unwrap();
        fs::rename(outside, &world).unwrap();
        symlink(data.join("world"), room.join("alias")).unwrap();
        run(
            verify(0).args(["--progress", "alias/new.save"]),
            Some("outside the game's data folder"),
        );
    }
    run(
        verify(0).args(["--levels", "other.levels"]),
        Some("unknown option --levels"),
    );
    run(
        verify(0).args(["--progress", "one.save", "--progress", "two.save"]),
        Some("give --progress only once"),
    );
    run(
        verify(0).arg("--progress").arg(data.join("world/new.save")),
        Some("outside the game's data folder"),
    );
    assert!(!room.join("game.hashes").exists() && !room.join("game.tsv").exists());
    run(&mut verify(0), None);
    // The last child has exited, but Windows can still hold a sharing
    // lock on its executable. Only cleanup may wait for that handle.
    let deadline = Instant::now() + Duration::from_secs(2);
    loop {
        match fs::remove_dir_all(&root) {
            Ok(()) => break,
            Err(e)
                if cfg!(windows) && e.raw_os_error() == Some(32) && Instant::now() < deadline =>
            {
                std::thread::sleep(Duration::from_millis(25));
            }
            Err(e) => panic!("clean up {}: {e}", root.display()),
        }
    }
}

#[test]
fn the_loading_card_travels_with_the_game_and_stays_out_of_replay() {
    let root = Path::new(env!("CARGO_TARGET_TMPDIR")).join(format!("cover-{}", std::process::id()));
    fs::create_dir_all(&root).unwrap();
    let scene = root.join("first.world");
    let source = root.join("loading card.png");
    fs::write(&scene, "20.view 40\n20.position 0 0 6\n20.target 0 0 0\n1.body static\n1.shape ball .2\n1.position 0 0 0\nworld.complete\n").unwrap();
    let out = root.join("build");
    let build = || {
        let mut cmd = Command::new(env!("CARGO_BIN_EXE_eng"));
        cmd.arg("build")
            .arg(&scene)
            .args(["--target", "native", "--out"])
            .arg(&out)
            .arg("--cover")
            .arg(&source);
        cmd
    };
    fs::write(&source, b"broken").unwrap();
    run(&mut build(), Some("PNG"));
    assert!(!out.exists());
    let bytes = fs::read("../../scenes/body/post/models/inks.png").unwrap();
    fs::write(&source, &bytes).unwrap();
    run(build().args(["--title", " "]), Some("single line"));
    run(
        build().args(["--title", "Window\nfiles"]),
        Some("invalid build option"),
    );
    run(build().args(["--title", "L’hiver oublié"]), None);
    fs::remove_file(source).unwrap();
    fs::remove_file(scene).unwrap();
    let moved = root.join("Another location");
    fs::rename(out.join(std::env::consts::OS), &moved).unwrap();
    let delivered = moved.join("data/cover.png");
    assert_eq!(fs::read(&delivered).unwrap(), bytes);
    let game = || Command::new(moved.join(format!("game{}", std::env::consts::EXE_SUFFIX)));
    let verify = || {
        let mut cmd = game();
        cmd.args(["--verify", "3", "--hashes"])
            .arg(root.join("trace.txt"));
        cmd
    };
    run(&mut verify(), None);
    run(
        game().args(["--cover", "other.png"]),
        Some("unknown option --cover"),
    );
    fs::remove_file(root.join("trace.txt")).unwrap();
    fs::write(&delivered, b"changed").unwrap();
    run(
        &mut verify(),
        Some("missing, changed or unexpected game data"),
    );
    fs::remove_dir_all(root).unwrap();
}
