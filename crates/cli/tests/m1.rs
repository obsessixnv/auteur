//! M1 pass tests T1 to T3, run through the `eng` binary so that every run and
//! every restore is a new process.

use std::{path::PathBuf, process::Command};

const SCENE: &str = "../../scenes/m1_chaos.scene";
const INPUTS_A: &str = "../../scenes/m1_inputs_a.log";
/// Equal to `INPUTS_A` up to tick 299, different from tick 300 on.
const INPUTS_B: &str = "../../scenes/m1_inputs_b.log";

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

fn tmp(name: &str) -> String {
    let dir = PathBuf::from(env!("CARGO_TARGET_TMPDIR"));
    dir.join(name).to_str().unwrap().to_string()
}

fn lines(path: &str) -> Vec<String> {
    let text = std::fs::read_to_string(path).unwrap();
    text.lines().map(str::to_string).collect()
}

/// Asserts equality line by line and names the first tick that differs.
fn assert_same(a: &[String], b: &[String]) {
    assert_eq!(a.len(), b.len());
    if let Some((x, y)) = a.iter().zip(b).find(|(x, y)| x != y) {
        panic!("hashes differ first at `{x}` vs `{y}`");
    }
}

fn run(inputs: &str, epoch: &str, out: &str) -> Vec<String> {
    let out = tmp(out);
    eng(&[
        "run", SCENE, "--ticks", "600", "--inputs", inputs, "--epoch", epoch, "--hashes", &out,
    ]);
    let l = lines(&out);
    assert_eq!(l.len(), 601);
    l
}

fn snapshot(epoch: &str, at: &str, out: &str) -> String {
    let out = tmp(out);
    eng(&[
        "snapshot",
        SCENE,
        "--at-tick",
        at,
        "--inputs",
        INPUTS_A,
        "--epoch",
        epoch,
        "--out",
        &out,
    ]);
    out
}

fn resume(snapshot: &str, ticks: &str, inputs: &str, out: &str) -> Vec<String> {
    let out = tmp(out);
    eng(&[
        "resume", snapshot, "--ticks", ticks, "--inputs", inputs, "--hashes", &out,
    ]);
    lines(&out)
}

#[test]
fn t1_repeat() {
    for epoch in ["0", "60"] {
        let a = run(INPUTS_A, epoch, &format!("t1_a_{epoch}"));
        let b = run(INPUTS_A, epoch, &format!("t1_b_{epoch}"));
        assert_same(&a, &b);
        // The scene must actually be moving: every tick has its own hash.
        let mut unique = a
            .iter()
            .map(|l| l.split(' ').nth(1).unwrap())
            .collect::<Vec<_>>();
        unique.sort_unstable();
        unique.dedup();
        assert_eq!(unique.len(), 601);
    }
}

#[test]
fn t2_resume() {
    // 300 is on an epoch boundary of 60, 317 is inside an epoch.
    for (epoch, at, ticks) in [
        ("0", "300", "300"),
        ("60", "300", "300"),
        ("60", "317", "283"),
    ] {
        let full = run(INPUTS_A, epoch, &format!("t2_full_{epoch}_{at}"));
        let snap = snapshot(epoch, at, &format!("t2_snap_{epoch}_{at}"));
        let resumed = resume(&snap, ticks, INPUTS_A, &format!("t2_resumed_{epoch}_{at}"));
        assert_same(&full[at.parse().unwrap()..], &resumed);
    }
}

#[test]
fn t3_fork() {
    for epoch in ["0", "60"] {
        let snap = snapshot(epoch, "300", &format!("t3_snap_{epoch}"));
        let a1 = resume(&snap, "300", INPUTS_A, &format!("t3_a1_{epoch}"));
        let a2 = resume(&snap, "300", INPUTS_A, &format!("t3_a2_{epoch}"));
        let b = resume(&snap, "300", INPUTS_B, &format!("t3_b_{epoch}"));
        assert_same(&a1, &a2);
        // Same world at tick 300, different worlds at every tick after it.
        assert_eq!(a1[0], b[0]);
        assert!(a1[1..].iter().zip(&b[1..]).all(|(x, y)| x != y));
    }
}

/// T4: this machine gives the hashes recorded in the repository. CI runs this
/// on Linux x86-64, Windows x86-64 and macOS ARM64.
#[test]
fn t4_cross_machine() {
    let here = run(INPUTS_A, "0", "t4");
    let recorded = lines("../../scenes/m1_hashes_a.txt");
    assert_same(&recorded, &here);
}

/// A cold fork (decision 0002): `eng fork` writes the world at a tick as the
/// start of a new timeline. It is the original at that tick, repeats itself,
/// and is not the original afterwards.
#[test]
fn a_cold_fork_is_a_new_timeline() {
    let full = run(INPUTS_A, "0", "fork_full");
    let fork = tmp("fork_snap");
    eng(&[
        "fork",
        SCENE,
        "--at-tick",
        "300",
        "--inputs",
        INPUTS_A,
        "--out",
        &fork,
    ]);
    let text = std::fs::read_to_string(&fork).unwrap();
    assert!(text.contains("\ntick 300\n") && !text.contains("\nreplay "));
    let a1 = resume(&fork, "300", INPUTS_A, "fork_a1");
    let a2 = resume(&fork, "300", INPUTS_A, "fork_a2");
    assert_same(&a1, &a2);
    assert_eq!(a1[0], full[300]);
    assert_ne!(a1[300], full[600]);
}
