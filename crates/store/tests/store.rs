//! World file format and the diff between two world files.

use kernel::{Edit, Scene};
use store::{World, changes, edits, parse, to_text};

fn chaos() -> World {
    World::of(Scene::load("../../scenes/m1_chaos.scene".as_ref()).unwrap())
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
        (
            "1.shape box 1 1 1\n",
            "no `1.body`, `1.joint`, `1.intent` or `1.fixed`",
        ),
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
        let steps = edits(&old.scene, &new.scene);
        assert_eq!(steps.len(), 1, "{want}");
        let mut patched = old.clone();
        patched.scene.apply(&steps[0]).unwrap();
        assert_eq!(patched, new, "{want}");
    }
}

#[test]
fn edits_add_and_remove_things_in_a_valid_order() {
    let old = chaos();
    let new = old.clone();
    // Remove a chain link with its joints, add a body and hang it on a new joint.
    let (old, mut new) = (old.scene, new.scene);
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
    let new = World::of(new);
    assert!(changes(&new, &new).is_empty());
}

#[test]
fn intents_and_tolerances_round_trip_and_show_in_the_diff() {
    let mut text = to_text(&chaos());
    text.push_str("\n900.intent hold 300 301\n900.anchor1 0 0 0.5\n900.tolerance 0.02\n");
    text.push_str("901.intent touch 100 101\n901.tolerance 0.005\nworld.joint_tolerance 0.05\n");
    let world = parse(&text).unwrap();
    assert_eq!(world.intents.len(), 2);
    assert_eq!(world.intents[0].anchor1, [0.0, 0.0, 0.5]);
    assert_eq!(world.joint_tolerance, 0.05);
    assert_eq!(parse(&to_text(&world)).unwrap(), world);

    // An intent is not simulated: changing one is a change with no edit.
    let new = parse(&text.replace("900.tolerance 0.02", "900.tolerance 0.1")).unwrap();
    let listed: Vec<String> = changes(&world, &new)
        .iter()
        .map(|c| c.to_string())
        .collect();
    assert_eq!(listed, ["~ 900.tolerance 0.02 -> 0.1"]);
    assert!(edits(&world.scene, &new.scene).is_empty());

    for (bad, want) in [
        ("900.intent hold 300 301\n", "has no `900.tolerance`"),
        (
            "900.intent grab 300 301\n900.tolerance 1\n",
            "unknown intent `grab`",
        ),
        (
            "900.intent hold 300 77\n900.tolerance 1\n",
            "missing body 77",
        ),
        (
            "900.intent hold 300 301\n900.tolerance 0\n",
            "must be greater than 0",
        ),
        ("300.intent hold 300 301\n300.tolerance 1\n", "300"),
    ] {
        let err = parse(&format!("{}{bad}", to_text(&chaos())))
            .unwrap_err()
            .to_string();
        assert!(err.contains(want), "`{err}` should contain `{want}`");
    }
}

#[test]
fn fixed_lines_round_trip_and_mark_values_as_the_directors() {
    let mut text = to_text(&chaos());
    text.push_str("900.intent hold 300 301\n900.tolerance 0.02\n");
    text.push_str("950.fixed 300.position 301 900.anchor1 world.gravity\n");
    let world = parse(&text).unwrap();
    assert_eq!(world.fixed.len(), 1);
    assert_eq!(parse(&to_text(&world)).unwrap(), world);

    for (key, want) in [
        ("300.position", Some("fixed by 950")),
        ("300.rotation", None),
        ("301.shape", Some("fixed by 950")),
        ("301.body", Some("fixed by 950")),
        ("900.anchor1", Some("fixed by 950")),
        ("900.anchor2", None),
        ("world.gravity", Some("fixed by 950")),
        ("900.tolerance", Some("a tolerance")),
        ("world.joint_tolerance", Some("a tolerance")),
        ("950.fixed", Some("a list of fixed values")),
        ("302.position", None),
    ] {
        assert_eq!(world.owned_by_director(key).as_deref(), want, "{key}");
    }

    for (bad, want) in [
        (
            "951.fixed 4242.position\n",
            "names `4242.position`, which is not a value",
        ),
        ("951.fixed 300.colour\n", "names `300.colour`"),
        ("951.fixed 300.\n", "names `300.`"),
        (
            "951.fixed world.joint_tolerance\n",
            "names `world.joint_tolerance`",
        ),
        ("951.fixed\n", "names no value"),
        (
            "951.fixed 300\n951.shape ball 1\n",
            "cannot be with `951.fixed`",
        ),
        ("300.fixed 301\n", "300"),
        ("900.fixed 301\n", "900"),
    ] {
        let err = parse(&format!("{text}{bad}")).unwrap_err().to_string();
        assert!(
            err.contains(want),
            "`{bad}`: `{err}` should contain `{want}`"
        );
    }
}
