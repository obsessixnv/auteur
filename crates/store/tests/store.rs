//! World file format and the diff between two world files.

use kernel::{Edit, Scene};
use store::{changes, edits, parse, to_text};

fn chaos() -> Scene {
    Scene::load("../../scenes/m1_chaos.scene".as_ref()).unwrap()
}

#[test]
fn world_file_round_trips() {
    let scene = chaos();
    let text = to_text(&scene);
    assert_eq!(parse(&text).unwrap(), scene);
    // Writing is canonical: text that was written reads and writes back the same.
    assert_eq!(to_text(&parse(&text).unwrap()), text);
}

#[test]
fn lines_may_come_in_any_order_with_comments() {
    let scene = chaos();
    let text = to_text(&scene);
    let mut lines: Vec<&str> = text.lines().collect();
    lines.reverse();
    let shuffled = format!("# a comment\n{}\n", lines.join("  # note\n"));
    assert_eq!(parse(&shuffled).unwrap(), scene);
}

#[test]
fn bad_files_are_rejected_with_the_line() {
    for (text, want) in [
        ("1.body dynamic\n", "has no `1.shape`"),
        ("1.shape box 1 1 1\n", "neither `1.body` nor `1.joint`"),
        (
            "1.body dynamic\n1.shape box 1 1 1\n1.shape ball 2\n",
            "line 3: `1.shape` is given twice",
        ),
        ("1.body dynamic\n1.shape box 1 1 x\n", "bad number `x`"),
        (
            "1.body dynamic\n1.shape box 1 1 1\n1.colour red\n",
            "line 3: `colour` is not a value of a body",
        ),
        (
            "1.body dynamic\n1.shape box 1 1 1\n1.rotation 0 0 0 2\n",
            "not a unit quaternion",
        ),
        (
            "1.body dynamic\n1.shape ball 1\n2.joint distance 1 3\n2.limits 0 1\n",
            "missing body 3",
        ),
        ("world.wind 1 0 0\n", "unknown world value `wind`"),
        ("gravity 0 1 0\n", "line 1: expected `owner.field value`"),
    ] {
        let err = parse(text).unwrap_err().to_string();
        assert!(err.contains(want), "`{err}` should contain `{want}`");
    }
}

/// For each one-line change to the file: the diff is that one line, and the
/// edits turn the old scene into the new one.
#[test]
fn one_changed_line_is_one_change() {
    let old = chaos();
    let text = to_text(&old);
    for (from, to, want) in [
        (
            "world.gravity 0 -9.81 0",
            "world.gravity 0 -1.62 0",
            "~ world.gravity 0 -9.81 0 -> 0 -1.62 0",
        ),
        (
            "10.shape ball 0.6",
            "10.shape ball 0.8",
            "~ 10.shape ball 0.6 -> ball 0.8",
        ),
        ("10.driven 0.02", "10.driven 0.5", "~ 10.driven 0.02 -> 0.5"),
        ("10.driven 0.02\n", "", "- 10.driven 0.02"),
        (
            "100.body dynamic",
            "100.body static",
            "~ 100.body dynamic -> static",
        ),
        (
            "100.body dynamic",
            "100.body dynamic\n100.velocity 0 5 0",
            "+ 100.velocity 0 5 0",
        ),
        (
            "500.limits -0.6 0.9",
            "500.limits -0.1 0.1",
            "~ 500.limits -0.6 0.9 -> -0.1 0.1",
        ),
    ] {
        assert!(text.contains(from), "the test scene has no line `{from}`");
        let new = parse(&text.replacen(from, to, 1)).unwrap();
        let listed: Vec<String> = changes(&old, &new).iter().map(|c| c.to_string()).collect();
        assert_eq!(listed, [want]);
        let steps = edits(&old, &new);
        assert_eq!(steps.len(), 1, "{want}");
        let mut patched = old.clone();
        patched.apply(&steps[0]).unwrap();
        assert_eq!(patched, new, "{want}");
    }
}

#[test]
fn edits_add_and_remove_things_in_a_valid_order() {
    let old = chaos();
    let mut new = old.clone();
    // Remove a chain link with its joints, add a body and hang it on a new joint.
    let link = new.joints[0].body2;
    new.joints.retain(|j| j.body1 != link && j.body2 != link);
    new.bodies.retain(|b| b.id != link);
    for line in [
        "body 7 dynamic ball 0.5 at 0 20 0",
        "joint 8 distance 7 100 limits 0.5 3",
    ] {
        new.apply(&Edit::parse(line, 1).unwrap()).unwrap();
    }
    let mut patched = old.clone();
    for e in edits(&old, &new) {
        patched.apply(&e).unwrap();
    }
    assert_eq!(patched, new);
    assert!(edits(&new, &new).is_empty());
    assert!(changes(&new, &new).is_empty());
}
