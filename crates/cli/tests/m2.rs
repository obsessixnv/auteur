//! M2 pass test: a value changed in a text file updates the running world with
//! no restart, and the diff shows only that value.
//!
//! Each test talks to one `eng live` process through its standard input and
//! output, and edits the world file the process was started on.

use std::{
    io::{BufRead, BufReader, Write},
    path::PathBuf,
    process::{Child, ChildStdin, ChildStdout, Command, Stdio},
    time::Duration,
};

const SCENE: &str = "../../scenes/m1_chaos.scene";
const INPUTS: &str = "../../scenes/m1_inputs_a.log";
/// Hashes of the same scene and inputs with no change, one line per tick.
const REFERENCE: &str = "../../scenes/m1_hashes_a.txt";

const OLD_LINE: &str = "world.gravity 0 -9.81 0";
const NEW_LINE: &str = "world.gravity 0 -1.62 0";

/// Inside the engine, reading the edited file through the first updated tick.
const UPDATE_BUDGET: Duration = Duration::from_secs(1);

fn tmp(name: &str) -> String {
    let dir = PathBuf::from(env!("CARGO_TARGET_TMPDIR"));
    dir.join(name).to_str().unwrap().to_string()
}

fn eng(args: &[&str]) -> String {
    let out = Command::new(env!("CARGO_BIN_EXE_eng"))
        .args(args)
        .output()
        .unwrap();
    assert!(
        out.status.success(),
        "eng {args:?} failed: {}",
        String::from_utf8_lossy(&out.stderr)
    );
    String::from_utf8(out.stdout).unwrap()
}

/// The test scene as a world file of its own, and the file's text.
fn world_file(name: &str) -> (String, String) {
    let path = tmp(name);
    eng(&["convert", SCENE, "--out", &path]);
    let text = std::fs::read_to_string(&path).unwrap();
    assert_eq!(text.matches(OLD_LINE).count(), 1);
    (path, text)
}

fn reference_hash(tick: usize) -> String {
    let text = std::fs::read_to_string(REFERENCE).unwrap();
    let line = text.lines().nth(tick).unwrap();
    let (t, hash) = line.split_once(' ').unwrap();
    assert_eq!(t, tick.to_string());
    hash.to_string()
}

struct Live {
    child: Child,
    stdin: ChildStdin,
    stdout: BufReader<ChildStdout>,
    timings: PathBuf,
}

impl Live {
    fn start(world: &str, epoch: &str) -> Self {
        let timings = PathBuf::from(world).with_extension("timings");
        let mut child = Command::new(env!("CARGO_BIN_EXE_eng"))
            .args(["live", world, "--inputs", INPUTS, "--epoch", epoch])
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
    /// Returns the tick and the state hash.
    fn ok(&mut self, command: &str) -> (u64, String) {
        let answer = self.ask(command);
        assert_eq!(answer.len(), 1, "`{command}` answered {answer:?}");
        tick_and_hash(&answer[0])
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

fn tick_and_hash(ok_line: &str) -> (u64, String) {
    let w: Vec<&str> = ok_line.split(' ').collect();
    assert!(
        w.len() == 5 && w[0] == "ok" && w[1] == "tick" && w[3] == "hash",
        "unexpected answer `{ok_line}`"
    );
    (w[2].parse().unwrap(), w[4].to_string())
}

/// Runs to tick 300, changes one value in the file, runs to tick 600.
/// Returns the hashes at ticks 301 and 600 and a snapshot taken at tick 301.
fn run_with_change(name: &str, epoch: &str) -> (String, String, String) {
    let (path, text) = world_file(&format!("{name}.world"));
    let mut live = Live::start(&path, epoch);
    let pid = live.child.id();

    let (tick, before) = live.ok("step 300");
    assert_eq!(tick, 300);
    if epoch == "0" {
        // The world file gives the same world as the M1 scene it came from.
        assert_eq!(before, reference_hash(300));
    }

    std::fs::write(&path, text.replace(OLD_LINE, NEW_LINE)).unwrap();
    let answer = live.ask("step 1");
    let took = live.last_step_time();
    assert!(!took.is_zero());

    // The answer lists the one value that changed and nothing else.
    assert_eq!(answer.len(), 2, "{answer:?}");
    assert_eq!(answer[0], "~ world.gravity 0 -9.81 0 -> 0 -1.62 0");
    // The same world went on: one tick later, in the same process.
    let (tick, at_301) = tick_and_hash(&answer[1]);
    assert_eq!(tick, 301);
    assert_eq!(live.child.id(), pid);
    assert!(live.child.try_wait().unwrap().is_none(), "eng live ended");
    // The new value was used in that very tick.
    if epoch == "0" {
        assert_ne!(at_301, reference_hash(301));
    } else {
        // Audit 2.4. Compare with an unedited run using the very same epoch.
        let (control, _) = world_file(&format!("{name}_control.world"));
        let mut control = Live::start(&control, epoch);
        assert_eq!(control.ok("step 300"), (300, before));
        assert_ne!(at_301, control.ok("step 1").1);
        control.quit();
    }
    assert!(
        took < UPDATE_BUDGET,
        "update took {took:?}, budget is {UPDATE_BUDGET:?}"
    );
    println!("{name}: engine sync and first tick in {took:?}");

    let snapshot = tmp(&format!("{name}.snap"));
    live.ok(&format!("snapshot {snapshot}"));
    let (tick, at_600) = live.ok("step 299");
    assert_eq!(tick, 600);
    // Nothing changed in the file since, so a sync has nothing to apply.
    assert_eq!(live.ok("sync"), (600, at_600.clone()));
    live.quit();
    (at_301, at_600, snapshot)
}

#[test]
fn m2_a_changed_value_updates_the_running_world() {
    for epoch in ["0", "60"] {
        let (at_301, at_600, snapshot) = run_with_change(&format!("m2_a_{epoch}"), epoch);
        if epoch == "0" {
            assert_ne!(at_600, reference_hash(600));
        }

        // The change is part of the world's history. A second run with the
        // same change at the same tick is the same world,
        let (again_301, again_600, _) = run_with_change(&format!("m2_b_{epoch}"), epoch);
        assert_eq!((&at_301, &at_600), (&again_301, &again_600));

        // and so is a world restored in a new process from a snapshot taken
        // after the change.
        let hashes = tmp(&format!("m2_resumed_{epoch}.txt"));
        eng(&[
            "resume", &snapshot, "--ticks", "299", "--inputs", INPUTS, "--hashes", &hashes,
        ]);
        let resumed = std::fs::read_to_string(&hashes).unwrap();
        let resumed: Vec<&str> = resumed.lines().collect();
        assert_eq!(resumed[0], format!("301 {at_301}"));
        assert_eq!(resumed[299], format!("600 {at_600}"));
    }
}

#[test]
fn m2_the_diff_shows_only_that_value() {
    let (old, text) = world_file("m2_diff_old.world");
    let new_text = text.replace(OLD_LINE, NEW_LINE);
    let new = tmp("m2_diff_new.world");
    std::fs::write(&new, &new_text).unwrap();

    // In the file, one line differs.
    assert_eq!(text.lines().count(), new_text.lines().count());
    let differing: Vec<(&str, &str)> = text
        .lines()
        .zip(new_text.lines())
        .filter(|(a, b)| a != b)
        .collect();
    assert_eq!(differing, [(OLD_LINE, NEW_LINE)]);

    // `eng diff` shows that value and nothing else.
    assert_eq!(
        eng(&["diff", &old, &new]),
        "~ world.gravity 0 -9.81 0 -> 0 -1.62 0\n"
    );
    assert_eq!(eng(&["diff", &old, &old]), "");
}

#[test]
fn m2_a_bad_change_is_rejected_and_the_world_goes_on() {
    let (path, text) = world_file("m2_bad.world");
    let mut live = Live::start(&path, "0");
    live.ok("step 100");

    // One good change and one bad one: neither is applied.
    let bad = text
        .replace(OLD_LINE, NEW_LINE)
        .replace("10.shape ball 0.6", "10.shape ball zero");
    assert_ne!(bad.matches("ball zero").count(), 0);
    std::fs::write(&path, bad).unwrap();
    let answer = live.ask("step 200");
    assert_eq!(answer.len(), 1, "{answer:?}");
    assert!(
        answer[0].starts_with("error") && answer[0].contains("bad number `zero`"),
        "{answer:?}"
    );

    // The world did not step and did not change. With the file put right it
    // goes on as if nothing happened.
    std::fs::write(&path, &text).unwrap();
    assert_eq!(live.ok("step 200"), (300, reference_hash(300)));
    live.quit();
}

#[test]
fn m2_empty_or_cut_off_world_is_refused_without_losing_state() {
    let (path, text) = world_file("m2_incomplete.world");
    let mut live = Live::start(&path, "0");
    let before = live.ok("step 100");
    let (prefix, _) = text.split_once("100.body").unwrap();
    assert!(prefix.contains("10.shape"));
    for partial in ["", prefix, text.strip_suffix("world.complete\n").unwrap()] {
        std::fs::write(&path, partial).unwrap();
        let answer = live.ask("step 200");
        assert!(
            answer.len() == 1
                && answer[0].starts_with("error")
                && answer[0].contains("world.complete"),
            "{answer:?}"
        );
        println!("{}", answer[0]);
        std::fs::write(&path, &text).unwrap();
        assert_eq!(live.ok("sync"), before);
    }
    assert_eq!(live.ok("step 200"), (300, reference_hash(300)));
    live.quit();
}
