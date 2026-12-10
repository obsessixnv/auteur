//! World file format and the diff between two world files.

use kernel::{Edit, Scene};
use store::{World, changes, director_text, edits, parse, parse_files, to_text};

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
            "no `1.body`, `1.joint`, `1.intent` or `1.view`",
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

const INTENTS: &str =
    "\n900.intent hold 300 301\n900.anchor1 0 0 0.5\n\n901.intent touch 100 101\n";
const DIRECTOR: &str = "world.joint_tolerance 0.05\n900.tolerance 0.02\n901.tolerance 0.005\n";

#[test]
fn intents_are_in_the_world_file_and_their_tolerances_in_the_directors() {
    let text = format!("{}{INTENTS}", to_text(&chaos()));
    let world = parse_files(&text, DIRECTOR).unwrap();
    assert_eq!(world.intents.len(), 2);
    assert_eq!(world.intents[0].anchor1, [0.0, 0.0, 0.5]);
    assert_eq!(
        (world.intents[0].tolerance, world.intents[1].tolerance),
        (0.02, 0.005)
    );
    assert_eq!(world.joint_tolerance, 0.05);
    // Each file is written back as it was, and nothing of one is in the other.
    assert_eq!(to_text(&world), text);
    assert_eq!(director_text(&world), DIRECTOR);
    assert_eq!(
        parse_files(&to_text(&world), &director_text(&world)).unwrap(),
        world
    );

    // An intent is not simulated: changing one is a change with no edit.
    let new = parse_files(
        &text.replace("900.anchor1 0 0 0.5", "900.anchor1 0 0 0.4"),
        DIRECTOR,
    )
    .unwrap();
    let listed: Vec<String> = (changes(&world, &new).iter())
        .map(|c| c.to_string())
        .collect();
    assert_eq!(listed, ["~ 900.anchor1 0 0 0.5 -> 0 0 0.4"]);
    assert!(edits(&world.scene, &new.scene).is_empty());
    // A tolerance is not a value of the world file: it is in no diff of it.
    let looser = parse_files(&text, &DIRECTOR.replace("0.02", "0.5")).unwrap();
    assert!(changes(&world, &looser).is_empty());

    // What the world file may not hold, and what the two files must agree on.
    for (bad_world, director, want) in [
        (
            "900.tolerance 0.5\n",
            DIRECTOR,
            "`900.tolerance` is the director's and is not taken from the world file",
        ),
        (
            "world.joint_tolerance 3\n",
            DIRECTOR,
            "`world.joint_tolerance` is the director's",
        ),
        ("950.fixed 300\n", DIRECTOR, "`950.fixed` is the director's"),
        (
            "902.intent hold 300 301\n",
            DIRECTOR,
            "intent 902 has no `902.tolerance` in the director's file",
        ),
        (
            "",
            "900.tolerance 0.02\n",
            "intent 901 has no `901.tolerance`",
        ),
        (
            "",
            "900.tolerance 0.02\n901.tolerance 0.005\n902.tolerance 1\n",
            "`902.tolerance` is for an intent that is not in the world file",
        ),
        (
            "",
            "900.tolerance 0\n901.tolerance 0.005\n",
            "must be greater than 0",
        ),
        (
            "",
            "900.tolerance 0.02\n901.tolerance 0.005\n300.position 0 0 0\n",
            "`300.position` is not a tolerance or a `fixed` line",
        ),
        (
            "",
            "900.tolerance 0.02\n900.tolerance 0.03\n901.tolerance 1\n",
            "`900.tolerance` is given twice",
        ),
        (
            "902.intent grab 300 301\n",
            "900.tolerance 1\n901.tolerance 1\n902.tolerance 1\n",
            "unknown intent `grab`",
        ),
        (
            "902.intent hold 300 77\n",
            "900.tolerance 1\n901.tolerance 1\n902.tolerance 1\n",
            "missing body 77",
        ),
        (
            "300.intent hold 300 301\n",
            "900.tolerance 1\n901.tolerance 1\n300.tolerance 1\n",
            "300",
        ),
    ] {
        let err = parse_files(&format!("{text}{bad_world}"), director)
            .unwrap_err()
            .to_string();
        assert!(err.contains(want), "`{err}` should contain `{want}`");
    }
    // A world file alone is enough only if it asks nothing of the director.
    assert!(
        parse(&text)
            .unwrap_err()
            .to_string()
            .contains("in the director's file")
    );
}

#[test]
fn fixed_lines_mark_values_of_the_world_file() {
    let text = format!("{}{INTENTS}", to_text(&chaos()));
    let director = format!("{DIRECTOR}950.fixed 300.position 301 900.anchor1 world.gravity\n");
    let world = parse_files(&text, &director).unwrap();
    assert_eq!(world.fixed.len(), 1);
    assert_eq!(director_text(&world), director);

    for (key, want) in [
        ("300.position", Some("fixed by 950")),
        ("300.rotation", None),
        ("301.shape", Some("fixed by 950")),
        ("301.body", Some("fixed by 950")),
        ("900.anchor1", Some("fixed by 950")),
        ("900.anchor2", None),
        ("world.gravity", Some("fixed by 950")),
        ("302.position", None),
    ] {
        assert_eq!(world.fixed_by(key).as_deref(), want, "{key}");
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
        ("300.fixed 301\n", "300"),
        ("900.fixed 301\n", "900"),
    ] {
        let err = parse_files(&text, &format!("{director}{bad}"))
            .unwrap_err()
            .to_string();
        assert!(
            err.contains(want),
            "`{bad}`: `{err}` should contain `{want}`"
        );
    }
}

#[test]
fn a_view_is_data_in_the_world_file() {
    let text = format!(
        "{}\n960.view 45\n960.position 0 2 6\n960.target 0 0.5 0\n",
        to_text(&chaos())
    );
    let world = parse(&text).unwrap();
    assert_eq!(world.views.len(), 1);
    assert_eq!(
        (
            world.views[0].fov,
            world.views[0].position,
            world.views[0].target
        ),
        (45.0, [0.0, 2.0, 6.0], [0.0, 0.5, 0.0])
    );
    assert_eq!(to_text(&world), text);
    // Moving a view is a change with nothing for the simulation to do.
    let moved = parse(&text.replace("960.position 0 2 6", "960.position 1 2 6")).unwrap();
    let listed: Vec<String> = changes(&world, &moved)
        .iter()
        .map(|c| c.to_string())
        .collect();
    assert_eq!(listed, ["~ 960.position 0 2 6 -> 1 2 6"]);
    assert!(edits(&world.scene, &moved.scene).is_empty());
    // The director can fix it like any other value.
    let fixed = parse_files(&text, "961.fixed 960.position\n").unwrap();
    assert_eq!(
        fixed.fixed_by("960.position").as_deref(),
        Some("fixed by 961")
    );

    for (bad, want) in [
        (
            "961.view 45\n961.position 0 0 1\n",
            "view 961 has no `961.target`",
        ),
        (
            "961.view 0\n961.position 0 0 1\n961.target 0 0 0\n",
            "more than 0 and less than 180",
        ),
        (
            "961.view 45\n961.position 0 0 1\n961.target 0 0 1\n",
            "looks from and at the same point",
        ),
        (
            "961.view 45\n961.position 0 0 1\n961.target 0 0 0\n961.shape ball 1\n",
            "`961.shape` is not a value of a view",
        ),
        ("300.view 45\n", "300"),
    ] {
        let err = parse(&format!("{text}{bad}")).unwrap_err().to_string();
        assert!(err.contains(want), "`{err}` should contain `{want}`");
    }
}
