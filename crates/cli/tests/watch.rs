//! A focused campaign trace is a projection of the native trace. Preserve
//! the journey hash, raw held input and local clock across a level change.
use std::{fs, path::PathBuf, process::Command};

struct Game(PathBuf);

impl Game {
    fn new(name: &str) -> Self {
        let path = PathBuf::from(env!("CARGO_TARGET_TMPDIR"))
            .join(format!("watch-{name}-{}", std::process::id()));
        fs::create_dir(&path).unwrap();
        let game = Self(path);
        fs::create_dir(game.0.join("rules")).unwrap();
        let camera = "1.view 50\n1.position 0 2 4\n1.target 0 0 0\n";
        for (stage, extra) in [("east", "value.a 9.5"), ("west", "value.b 43")] {
            fs::write(
                game.0.join(format!("{stage}.world")),
                format!(
                    "{camera}value.go 0\nvalue.counter 0\nvalue.other 12\n{extra}\nworld.complete\n"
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
fn invalid_selections_do_not_overwrite_the_output() {
    let game = Game::new("reject");
    game.run(&["--watch", "counter"], false);
    fs::write(game.0.join("kept"), "original").unwrap();
    let long = "a".repeat(64);
    let many = (0..25)
        .map(|i| format!("k{i}"))
        .collect::<Vec<_>>()
        .join(",");
    for bad in ["", "a,", "a,b,a", "9", "x:1", "a b", "a,-", &long, &many] {
        game.run(&["--trace", "kept", "--watch", bad], false);
    }
    for (arg, value) in [("--details", "full"), ("--physics", "peaks")] {
        game.run(&["--trace", "kept", "--watch", "a", arg, value], false);
    }
    assert_eq!(game.text("kept"), "original");
}
