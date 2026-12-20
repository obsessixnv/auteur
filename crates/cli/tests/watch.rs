//! A focused campaign trace is a projection of the native trace. Preserve
//! the journey hash, raw held input and local clock across a level change.
use mcp::mix::wav;
use std::{fs, path::PathBuf, process::Command};

struct Game(PathBuf);

impl Game {
    fn new(name: &str) -> Self {
        let path = PathBuf::from(env!("CARGO_TARGET_TMPDIR"))
            .join(format!("watch-{name}-{}", std::process::id()));
        fs::create_dir(&path).unwrap();
        let game = Self(path);
        fs::create_dir(game.0.join("rules")).unwrap();
        let mut bytes = wav::header(1).unwrap();
        wav::samples(&mut bytes, &[1000, -1000]).unwrap();
        fs::write(game.0.join("bell.wav"), bytes).unwrap();
        let camera = "1.view 50\n1.position 0 2 4\n1.target 0 0 0\n";
        for (stage, extra) in [("east", "value.a 9.5"), ("west", "value.b 43")] {
            fs::write(
                game.0.join(format!("{stage}.world")),
                format!(
                    "{camera}value.go 0\nvalue.counter 0\nvalue.other 12\n{extra}\nsound.bell bell.wav\nworld.complete\n"
                ),
            )
            .unwrap();
        }
        fs::write(game.0.join("game.levels"),"levels 1\nlevel east east.world\nlevel west west.world\nexit east go west\nlevels.complete\n").unwrap();
        fs::write(
            game.0.join("rules/press.ts"),
            "
rule('press', w => {
    w.set('counter', w.tick + 1)
    if (!w.tick) w.sound('bell')
    if (w.tick === 1) w.soundAt('bell', {x: 1, y: 1, z: 2})
    if (w.player(1).pressed('exit')) w.set('go', 1)
})
",
        )
        .unwrap();
        fs::write(
            game.0.join("take.log"),
            "0 1 +run\n1 2 +input=-5\n2 1 +exit\n3 1 -exit\n4 1 -run\n5 2 -input\n",
        )
        .unwrap();
        game
    }
    fn run(&self, args: &[&str], ok: bool) {
        let out = Command::new(env!("CARGO_BIN_EXE_eng"))
            .current_dir(&self.0)
            .args([
                "run",
                "east.world",
                "--rules",
                "rules",
                "--levels",
                "game.levels",
                "--ticks",
                "6",
                "--inputs",
                "take.log",
                "--hashes",
                "state",
            ])
            .args(args)
            .output()
            .unwrap();
        assert_eq!(
            out.status.success(),
            ok,
            "{args:?} {}",
            String::from_utf8_lossy(&out.stderr)
        );
        if !ok {
            let error = String::from_utf8_lossy(&out.stderr);
            assert!(
                error.contains("--watch") || error.contains("--trace"),
                "{error}"
            )
        }
    }
    fn text(&self, file: &str) -> String {
        fs::read_to_string(self.0.join(file)).unwrap()
    }
}

impl Drop for Game {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.0).unwrap();
    }
}

#[test]
fn select_values_from_the_resulting_stage_in_request_order() {
    let game = Game::new("order");
    game.run(&["--trace", "all"], true);
    let reference = game.text("state");
    game.run(
        &["--trace", "selected", "--watch", "counter,b,absent,a"],
        true,
    );
    assert_eq!(reference, game.text("state"));
    let text = game.text("selected");
    let mut rows = text.lines();
    assert_eq!(rows.next(), Some("tick\thash\tlevel\tlocal\traw\tvalues"));
    let full = game.text("all");
    let mut native = full.lines().skip(1);
    for (i, state) in reference.lines().enumerate() {
        let v: Vec<_> = rows.next().unwrap().split('\t').collect();
        let f: Vec<_> = native.next().unwrap().split('\t').collect();
        assert_eq!(v.len(), 6);
        assert_eq!(state, format!("{} {}", v[0], v[1]));
        assert_eq!(&v[..5], [f[0], f[1], f[10], f[11], f[14]]);
        assert_eq!(v[2], if i < 3 { "east" } else { "west" });
        let value = if i < 3 {
            format!("counter={i} a=9.5")
        } else {
            format!("counter={} b=43", i - 3)
        };
        assert_eq!(v[5], value);
        if i == 3 {
            assert!(v[4].contains("1:exit") && v[4].contains("2:input=-5"));
        }
    }
    assert!(rows.next().is_none());
    game.run(&["--trace", "buttons", "--watch", "-"], true);
    let buttons = game.text("buttons");
    assert_eq!(buttons.lines().count(), 8);
    for (short, long) in buttons.lines().skip(1).zip(text.lines().skip(1)) {
        assert_eq!(short, format!("{}\t", long.rsplit_once('\t').unwrap().0));
    }
}

#[test]
fn selected_events_and_cues_follow_the_full_trace_through_an_exit() {
    let game = Game::new("events");
    game.run(&["--trace", "all"], true);
    game.run(
        &[
            "--trace",
            "short",
            "--watch",
            "counter",
            "--details",
            "events",
        ],
        true,
    );
    let full = game.text("all");
    let selected = game.text("short");
    let mut rows = selected.lines();
    assert_eq!(
        rows.next(),
        Some("tick\thash\tlevel\tlocal\traw\tvalues\tevent\tsounds")
    );
    let mut seen = false;
    let mut heard = 0;
    for row in full.lines().skip(1) {
        let native: Vec<_> = row.split('\t').collect();
        let watch: Vec<_> = rows.next().unwrap().split('\t').collect();
        assert_eq!(
            &watch[..5],
            [native[0], native[1], native[10], native[11], native[14]]
        );
        assert_eq!(watch[5], format!("counter={}", native[11]));
        assert_eq!(&watch[6..], [native[13], native[4]]);
        seen |= watch[6].starts_with("exit ");
        heard += usize::from(watch[7].contains("bell"));
    }
    assert!(seen);
    assert_eq!(heard, 4);
    assert_eq!(rows.next(), None);
}

#[test]
fn selected_bodies_include_fixed_poses_and_forget_removed_or_absent_ids() {
    let game = Game::new("poses");
    let props = "8.body static\n8.shape ball .2\n8.position 1 1 1\n8.collision off\n9.body dynamic\n9.shape ball .2\n9.position 3 6 1\n";
    let east = game
        .text("east.world")
        .replace("world.complete", &format!("{props}world.complete"));
    fs::write(game.0.join("east.world"), east).unwrap();
    fs::write(
        game.0.join("rules/props.ts"),
        "
rule('props', w => {
    if (w.tick === 1 && w.body(8)) w.remove(8)
})
",
    )
    .unwrap();
    game.run(&["--trace", "all"], true);
    let states = game.text("state");
    game.run(
        &[
            "--trace",
            "short",
            "--watch",
            "body:8,counter,body:9,body:10",
            "--details",
            "events",
        ],
        true,
    );
    assert_eq!(game.text("state"), states);
    let trace = game.text("short");
    let mut rows = trace.lines();
    assert_eq!(
        rows.next().unwrap(),
        "tick\thash\tlevel\tlocal\traw\tvalues\tevent\tsounds\tposes"
    );
    for (i, full) in game.text("all").lines().skip(1).enumerate() {
        let short = rows.next().unwrap().split('\t').collect::<Vec<_>>();
        let dynamic = full.split('\t').nth(6).unwrap();
        let fixed = if i < 2 { "8 1 1 1 0 0 0 1 " } else { "" };
        assert_eq!(short[8], format!("{fixed}{dynamic}"), "picture {i}");
        assert_eq!(dynamic.is_empty(), i >= 3);
    }
    assert!(rows.next().is_none());
    game.run(&["--trace", "body", "--watch", "body:8"], true);
    let body = game.text("body");
    assert_eq!(
        body.lines().nth(1).unwrap().split('\t').nth(6),
        Some("8 1 1 1 0 0 0 1")
    );
}

#[test]
fn invalid_selections_do_not_overwrite_the_output() {
    let game = Game::new("reject");
    game.run(&["--watch", "counter"], false);
    fs::write(game.0.join("kept"), "original").unwrap();
    game.run(&["--trace", "kept", "--details", "events"], false);
    game.run(
        &[
            "--trace",
            "kept",
            "--watch",
            "-",
            "--details",
            "events",
            "--physics",
            "peaks",
        ],
        false,
    );
    let long = "a".repeat(64);
    let many = (0..25)
        .map(|i| format!("k{i}"))
        .collect::<Vec<_>>()
        .join(",");
    for bad in [
        "",
        "a,",
        "a,b,a",
        "9",
        "x:1",
        "a b",
        "a,-",
        &long,
        &many,
        "body:12,body:12",
        "body:1,body:01",
        "body:+1",
        "body:18446744073709551616",
        "body:4.2",
        "body:",
    ] {
        game.run(&["--trace", "kept", "--watch", bad], false);
    }
    for (arg, value) in [("--details", "full"), ("--physics", "peaks")] {
        game.run(&["--trace", "kept", "--watch", "a", arg, value], false);
    }
    assert_eq!(game.text("kept"), "original");
}

#[test]
fn report_columns_match_interface_checks_and_skip_unrequested_values() {
    let game = Game::new("checks");
    fs::write(
        game.0.join("rules/result.ts"),
        r#"rule("report", w => {
            w.button("yes", "Continue towards the bell", {x: 100, y: 120, width: 30, height: 24})
            if (w.tick === 2 && !w.player(1).pressed("exit")) w.report("won", 4)
        })"#,
    )
    .unwrap();
    game.run(&["--trace", "all", "--details", "interface"], true);
    let mut keys = (0..62).map(|i| format!("v{i}")).collect::<Vec<_>>();
    keys.extend(["a".into(), "counter".into()]);
    let names = keys.join(",");
    game.run(
        &["--trace", "table", "--watch", &names, "--details", "checks"],
        true,
    );
    let full = game.text("all");
    let table = game.text("table");
    let mut rows = table.lines();
    assert_eq!(
        rows.next().unwrap(),
        "tick\thash\tlevel\tlocal\traw\tvalues\tevent\tsounds\tsubtitle\tcontacts\toutcome\tcontrols\tclipped"
    );
    let mut seen = (false, false, false);
    for row in full.lines().skip(1) {
        let n: Vec<_> = row.split('\t').collect();
        let short: Vec<_> = rows.next().unwrap().split('\t').collect();
        assert_eq!(&short[..5], [n[0], n[1], n[10], n[11], n[14]]);
        let prefix = if n[10] == "east" { "a=9.5 " } else { "" };
        assert_eq!(short[5], format!("{prefix}counter={}", n[11]));
        assert_eq!(&short[6..9], [n[13], n[4], n[3]]);
        assert_eq!(&short[9..], &n[15..]);
        seen.0 |= short[10] == "won 4";
        seen.1 |= short[11] == "yes";
        seen.2 |= short[12].starts_with("yes:");
    }
    assert_eq!(seen, (true, true, true));
    assert_eq!(rows.next(), None);
    for bad in ["body:8", "a,body:8", "a,a", &format!("{names},extra")] {
        game.run(
            &["--trace", "table", "--watch", bad, "--details", "checks"],
            false,
        );
    }
    game.run(&["--trace", "table", "--details", "checks"], false);
    game.run(
        &["--trace", "table", "--watch", &names, "--details", "events"],
        false,
    );
    assert_eq!(game.text("table"), table);
}
