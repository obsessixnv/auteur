//! M3 pass test: a one-line rule change in TypeScript is running within one
//! second of saving. Run on both candidate script runtimes.

use std::{
    io::{BufRead, BufReader, Write},
    path::{Path, PathBuf},
    process::{Child, ChildStdin, ChildStdout, Command, Stdio},
    time::{Duration, Instant},
};

const SCENE: &str = "../../scenes/m1_chaos.scene";
const INPUTS: &str = "../../scenes/m1_inputs_a.log";
const RULES: &str = "../../scenes/m3_rules";
/// Hashes of `eng run` with the scene, inputs and rules above.
const REFERENCE: &str = "../../scenes/m3_hashes.txt";
const RUNTIMES: [&str; 2] = ["v8", "quickjs"];

const OLD_LINE: &str = "  const scale = Math.fround(0.02);";
const NEW_LINE: &str = "  const scale = Math.fround(0.2);";

/// Budget from saving the rule file to the answer of the next step. It covers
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
}

impl Live {
    fn start(rules: &Path, runtime: &str) -> Self {
        // `eng live` keeps a world file in step; the rules are next to it.
        let world = rules.with_extension("world");
        eng(&["convert", SCENE, "--out", world.to_str().unwrap()]);
        let mut child = Command::new(env!("CARGO_BIN_EXE_eng"))
            .args(["live", world.to_str().unwrap()])
            .args(["--inputs", INPUTS, "--runtime", runtime])
            .arg("--rules")
            .arg(rules)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        Live {
            stdin: child.stdin.take().unwrap(),
            stdout: BufReader::new(child.stdout.take().unwrap()),
            child,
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

    fn quit(mut self) {
        writeln!(self.stdin, "quit").unwrap();
        assert!(self.child.wait().unwrap().success());
    }
}

/// Runs 100 ticks, changes one line of a rule if `change`, runs to tick 600.
/// Returns the answers at ticks 101 and 600 and a snapshot taken at tick 101.
fn session(name: &str, runtime: &str, change: bool) -> (String, String, PathBuf) {
    let dir = rules_dir(&format!("{name}_rules"));
    let mut live = Live::start(&dir, runtime);
    let pid = live.child.id();
    live.ok("step 100");

    let at_101 = if change {
        let file = dir.join("drive.ts");
        let text = std::fs::read_to_string(&file).unwrap();
        assert_eq!(text.matches(OLD_LINE).count(), 1);
        let saved = Instant::now();
        std::fs::write(&file, text.replace(OLD_LINE, NEW_LINE)).unwrap();
        let answer = live.ask("step 1");
        let took = saved.elapsed();
        // The answer names the file that changed, and the world went on in
        // the same process.
        assert_eq!(answer.len(), 2, "{answer:?}");
        assert_eq!(answer[0], "rules drive.ts");
        assert_eq!(live.child.id(), pid);
        assert!(
            took < RELOAD_BUDGET,
            "{runtime}: reload took {took:?}, budget is {RELOAD_BUDGET:?}"
        );
        println!("{runtime}: from save to the new rule running in {took:?}");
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
    let mut results = Vec::new();
    for runtime in RUNTIMES {
        let (same_101, same_600, _) = session(&format!("m3_same_{runtime}"), runtime, false);
        let (new_101, new_600, snapshot) = session(&format!("m3_new_{runtime}"), runtime, true);
        // The new rule ran in the very next tick.
        assert_ne!(new_101, same_101, "{runtime}: the change had no effect");
        assert_ne!(new_600, same_600);

        // A world restored from a snapshot goes on with the changed rule to
        // the same end.
        let rules = tmp(&format!("m3_new_{runtime}_rules"));
        let hashes = tmp(&format!("m3_resumed_{runtime}.txt"));
        eng(&[
            "resume",
            snapshot.to_str().unwrap(),
            "--ticks",
            "499",
            "--inputs",
            INPUTS,
            "--rules",
            rules.to_str().unwrap(),
            "--runtime",
            runtime,
            "--hashes",
            hashes.to_str().unwrap(),
        ]);
        let resumed = std::fs::read_to_string(&hashes).unwrap();
        let last = resumed.lines().last().unwrap();
        assert_eq!(format!("ok tick {}", last.replace(' ', " hash ")), new_600);
        results.push((same_101, same_600, new_101, new_600));
    }
    // Both runtimes give the same worlds.
    assert_eq!(results[0], results[1]);
}

#[test]
fn m3_a_rule_file_with_an_error_is_rejected_and_the_old_rules_go_on() {
    for runtime in RUNTIMES {
        let (_, same_600, _) = session(&format!("m3_ref_{runtime}"), runtime, false);
        let dir = rules_dir(&format!("m3_bad_{runtime}_rules"));
        let mut live = Live::start(&dir, runtime);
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
}

/// The M1 tests again with rules in the world: two runs are equal, and equal
/// to the recorded file, on both runtimes. CI runs this on three systems, so
/// it is also the cross-machine test for rules.
#[test]
fn m3_runs_with_rules_repeat_and_match_the_recorded_hashes() {
    let reference = std::fs::read_to_string(REFERENCE).unwrap();
    for runtime in RUNTIMES {
        for run in ["a", "b"] {
            let out = tmp(&format!("m3_run_{runtime}_{run}.txt"));
            eng(&[
                "run",
                SCENE,
                "--ticks",
                "600",
                "--inputs",
                INPUTS,
                "--rules",
                RULES,
                "--runtime",
                runtime,
                "--hashes",
                out.to_str().unwrap(),
            ]);
            let hashes = std::fs::read_to_string(&out).unwrap();
            let differs = hashes.lines().zip(reference.lines()).find(|(a, b)| a != b);
            if let Some((got, want)) = differs {
                panic!(
                    "{runtime}: hashes differ from the recorded ones first at `{got}` vs `{want}`"
                );
            }
            assert_eq!(hashes.lines().count(), 601);
        }
    }
}
