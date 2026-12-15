//! M3 pass test: a one-line rule change in TypeScript is running within one
//! second of saving.

use std::{
    io::{BufRead, BufReader, Write},
    path::{Path, PathBuf},
    process::{Child, ChildStdin, ChildStdout, Command, Stdio},
    time::Duration,
};

const SCENE: &str = "../../scenes/m1_chaos.scene";
const INPUTS: &str = "../../scenes/m1_inputs_a.log";
const RULES: &str = "../../scenes/m3_rules";
/// Hashes of `eng run` with the scene, inputs and rules above.
const REFERENCE: &str = "../../scenes/m3_hashes.txt";

const OLD_LINE: &str = "  const scale = Math.fround(0.02);";
const NEW_LINE: &str = "  const scale = Math.fround(0.2);";

/// Inside the engine, reading the changed file through the first tick. It covers
/// the type check, the compile, loading the rules and one tick.
const RELOAD_BUDGET: Duration = Duration::from_secs(1);

fn tmp(name: &str) -> PathBuf {
    Path::new(env!("CARGO_TARGET_TMPDIR")).join(name)
}

fn eng(args: &[&str]) {
    let out = Command::new(env!("CARGO_BIN_EXE_eng"))
        .args(args)
        .output()
        .unwrap();
    assert!(
        out.status.success(),
        "eng {args:?} failed: {}",
        String::from_utf8_lossy(&out.stderr)
    );
}

/// A copy of the rule files that a test can change.
fn rules_dir(name: &str) -> PathBuf {
    let dir = tmp(name);
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).unwrap();
    for entry in std::fs::read_dir(RULES).unwrap() {
        let path = entry.unwrap().path();
        std::fs::copy(&path, dir.join(path.file_name().unwrap())).unwrap();
    }
    dir
}

struct Live {
    child: Child,
    stdin: ChildStdin,
    stdout: BufReader<ChildStdout>,
    timings: PathBuf,
}

impl Live {
    fn start(rules: &Path) -> Self {
        // `eng live` keeps a world file in step; the rules are next to it.
        let world = rules.with_extension("world");
        eng(&["convert", SCENE, "--out", world.to_str().unwrap()]);
        let timings = PathBuf::from(&world).with_extension("timings");
        let mut child = Command::new(env!("CARGO_BIN_EXE_eng"))
            .args(["live", world.to_str().unwrap()])
            .args(["--inputs", INPUTS])
            .arg("--rules")
            .arg(rules)
            .arg("--timings")
            .arg(&timings)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        Live {
            stdin: child.stdin.take().unwrap(),
            stdout: BufReader::new(child.stdout.take().unwrap()),
            child,
            timings,
        }
    }

    /// Sends one command and returns the lines of the answer. The last line
    /// starts with `ok` or `error`.
    fn ask(&mut self, command: &str) -> Vec<String> {
        writeln!(self.stdin, "{command}").unwrap();
        let mut answer = Vec::new();
        loop {
            let mut line = String::new();
            assert_ne!(
                self.stdout.read_line(&mut line).unwrap(),
                0,
                "eng live ended"
            );
            let line = line.trim_end().to_string();
            let last = line.starts_with("ok") || line.starts_with("error");
            answer.push(line);
            if last {
                return answer;
            }
        }
    }

    /// Like `ask`, for a command that must succeed with nothing to list.
    fn ok(&mut self, command: &str) -> String {
        let answer = self.ask(command);
        assert_eq!(answer.len(), 1, "`{command}` answered {answer:?}");
        assert!(answer[0].starts_with("ok tick "), "{answer:?}");
        answer[0].clone()
    }

    fn last_step_time(&self) -> Duration {
        let times = std::fs::read_to_string(&self.timings).unwrap();
        let ns = times
            .lines()
            .last()
            .unwrap()
            .strip_suffix(" step 1")
            .unwrap();
        Duration::from_nanos(ns.parse().unwrap())
    }

    fn quit(mut self) {
        writeln!(self.stdin, "quit").unwrap();
        assert!(self.child.wait().unwrap().success());
    }
}

/// Runs 100 ticks, changes one line of a rule if `change`, runs to tick 600.
/// Returns the answers at ticks 101 and 600 and a snapshot taken at tick 101.
fn session(name: &str, change: bool) -> (String, String, PathBuf) {
    let dir = rules_dir(&format!("{name}_rules"));
    let mut live = Live::start(&dir);
    let pid = live.child.id();
    live.ok("step 100");

    let at_101 = if change {
        let file = dir.join("drive.ts");
        let text = std::fs::read_to_string(&file).unwrap();
        assert_eq!(text.matches(OLD_LINE).count(), 1);
        std::fs::write(&file, text.replace(OLD_LINE, NEW_LINE)).unwrap();
        let answer = live.ask("step 1");
        let took = live.last_step_time();
        assert!(!took.is_zero());
        // The answer names the file that changed, and the world went on in
        // the same process.
        assert_eq!(answer.len(), 2, "{answer:?}");
        assert_eq!(answer[0], "rules drive.ts");
        assert_eq!(live.child.id(), pid);
        assert!(
            took < RELOAD_BUDGET,
            "reload took {took:?}, budget is {RELOAD_BUDGET:?}"
        );
        println!("engine reload and first tick in {took:?}");
        answer[1].clone()
    } else {
        live.ok("step 1")
    };
    assert!(at_101.starts_with("ok tick 101 hash "), "{at_101}");

    let snapshot = tmp(&format!("{name}.snap"));
    live.ok(&format!("snapshot {}", snapshot.display()));
    let at_600 = live.ok("step 499");
    assert!(at_600.starts_with("ok tick 600 hash "), "{at_600}");
    live.quit();
    (at_101, at_600, snapshot)
}

#[test]
fn m3_a_one_line_rule_change_is_running_within_a_second() {
    let (same_101, same_600, _) = session("m3_same", false);
    let (new_101, new_600, snapshot) = session("m3_new", true);
    // The new rule ran in the very next tick.
    assert_ne!(new_101, same_101, "the change had no effect");
    assert_ne!(new_600, same_600);

    // A world restored from a snapshot goes on with the changed rule to
    // the same end.
    let rules = tmp("m3_new_rules");
    let hashes = tmp(&format!("m3_resumed.txt"));
    eng(&[
        "resume",
        snapshot.to_str().unwrap(),
        "--ticks",
        "499",
        "--inputs",
        INPUTS,
        "--rules",
        rules.to_str().unwrap(),
        "--hashes",
        hashes.to_str().unwrap(),
    ]);
    let resumed = std::fs::read_to_string(&hashes).unwrap();
    let last = resumed.lines().last().unwrap();
    assert_eq!(format!("ok tick {}", last.replace(' ', " hash ")), new_600);
}

#[test]
fn m3_a_rule_file_with_an_error_is_rejected_and_the_old_rules_go_on() {
    let (_, same_600, _) = session("m3_ref", false);
    let dir = rules_dir("m3_bad_rules");
    let mut live = Live::start(&dir);
    live.ok("step 100");

    let file = dir.join("drive.ts");
    let text = std::fs::read_to_string(&file).unwrap();
    std::fs::write(&file, text.replace("ball.push(", "ball.shove(")).unwrap();
    let answer = live.ask("step 500");
    assert_eq!(answer.len(), 1, "{answer:?}");
    assert!(
        answer[0].starts_with("error")
            && answer[0].contains("drive.ts(")
            && answer[0].contains("'shove' does not exist on type 'Body'"),
        "{answer:?}"
    );

    // The world did not step. With the file put right it goes on to the
    // same end as a session where nothing happened.
    std::fs::write(&file, &text).unwrap();
    assert_eq!(live.ok("step 500"), same_600);
    live.quit();
}

/// The M1 tests again with rules in the world: two runs are equal, and equal
/// to the recorded file. CI runs this on three systems, so
/// it is also the cross-machine test for rules.
#[test]
fn m3_runs_with_rules_repeat_and_match_the_recorded_hashes() {
    let reference = std::fs::read_to_string(REFERENCE).unwrap();
    for run in ["a", "b"] {
        let out = tmp(&format!("m3_run_{run}.txt"));
        eng(&[
            "run",
            SCENE,
            "--ticks",
            "600",
            "--inputs",
            INPUTS,
            "--rules",
            RULES,
            "--hashes",
            out.to_str().unwrap(),
        ]);
        let hashes = std::fs::read_to_string(&out).unwrap();
        let differs = hashes.lines().zip(reference.lines()).find(|(a, b)| a != b);
        if let Some((got, want)) = differs {
            panic!("hashes differ from the recorded ones first at `{got}` vs `{want}`");
        }
        assert_eq!(hashes.lines().count(), 601);
    }
}

#[test]
fn m3_refused_files_preserve_both_rules_and_world_in_the_running_session() {
    let dir = rules_dir("m3_atomic");
    let mut live = Live::start(&dir);
    let unchanged = live.ok("step 10");
    let file = dir.join("drive.ts");
    let world = dir.with_extension("world");
    let good = std::fs::read_to_string(&world).unwrap();
    let status = live.ask("status");
    for source in [
        "let i = 0; rule('count', w => w.body(10)?.push(++i, 0, 0));",
        "rule('clock', w => w.body(10)?.push(Date.now(), 0, 0));",
    ] {
        std::fs::write(&file, source).unwrap();
        let reply = live.ask("step 1");
        assert!(
            reply[0].starts_with("error") && reply[0].contains("drive.ts"),
            "{reply:?}"
        );
        println!("{}", reply[0]);
        assert_eq!(live.ask("status"), status);
    }
    std::fs::write(&file, "rule('new', w => w.body(10)?.push(1, 0, 0));").unwrap();
    std::fs::write(&world, "").unwrap();
    assert!(live.ask("sync")[0].contains("world.complete"));
    assert_eq!(live.ask("status"), status);
    std::fs::write(&world, good).unwrap();
    assert_eq!(live.ask("sync"), ["rules drive.ts", &unchanged]);
    assert!(live.ask("status").iter().any(|l| l == "rules new sway"));
    live.quit();
}

#[test]
fn successful_and_refused_compiles_release_private_workspaces() {
    let rules = rules_dir("m3_temporary_rules");
    let scratch = rules.join("scratch");
    std::fs::create_dir(&scratch).unwrap();
    let scratch = scratch.canonicalize().unwrap();
    for success in [true, false] {
        if !success {
            std::fs::write(rules.join("bad.ts"), "const invalid: number = false;").unwrap();
        }
        let output = Command::new(env!("CARGO_BIN_EXE_eng"))
            .args(["run", SCENE, "--ticks", "1", "--rules"])
            .arg(&rules)
            .arg("--hashes")
            .arg(tmp("m3_temporary_hashes"))
            .env("TMPDIR", &scratch)
            .env("TEMP", &scratch)
            .env("TMP", &scratch)
            .output()
            .unwrap();
        let err = String::from_utf8_lossy(&output.stderr);
        assert_eq!(output.status.success(), success, "{err}");
        if !success {
            assert!(err.contains("bad.ts"), "{err}");
        }
        for item in std::fs::read_dir(&scratch).unwrap() {
            let item = item.unwrap();
            assert!(
                !item.file_name().to_string_lossy().starts_with("eng-rules-"),
                "{item:?}"
            );
        }
    }
}
