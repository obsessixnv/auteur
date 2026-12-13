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
    let mut lines: Vec<&str> = text
        .strip_suffix("world.complete\n")
        .unwrap()
        .lines()
        .collect();
    lines.reverse();
    let shuffled = format!(
        "# a comment\n{}\nworld.complete\n",
        lines.join("  # note\n")
    );
    assert_eq!(parse(&shuffled).unwrap(), scene);
}

#[test]
fn bad_files_are_rejected_with_the_line() {
    for (text, want) in [
        ("1.body dynamic\n", "has no `1.shape`"),
        (
            "1.shape box 1 1 1\n",
            "no `1.body`, `1.joint`, `1.view` or `1.label`",
        ),
        (
            "1.body dynamic\n1.shape box 1 1 1\n1.shape ball 2\n",
            "line 3: `1.shape` is given twice",
        ),
        ("1.body dynamic\n1.shape box 1 1 x\n", "bad number `x`"),
        (
            "1.body dynamic\n1.shape box 1 1 1\n1.weight heavy\n",
            "line 3: `weight` is not a value of a body",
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
        let err = parse(&format!("{text}world.complete\n"))
            .unwrap_err()
            .to_string();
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

const INTENTS: &str = "900.intent hold 300 301\n900.anchor1 0 0 0.5\n901.intent touch 100 101\n";
const DIRECTOR: &str = "world.joint_tolerance 0.05\n900.intent hold 300 301\n900.anchor1 0 0 0.5\n901.intent touch 100 101\n900.tolerance 0.02\n901.tolerance 0.005\n";

#[test]
fn intents_anchors_and_tolerances_are_only_in_the_directors_file() {
    let text = to_text(&chaos());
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
        &text,
        &DIRECTOR.replace("900.anchor1 0 0 0.5", "900.anchor1 0 0 0.4"),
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

    // Intent lines, including a single anchor, cannot enter from the world.
    for bad_world in [
        "900.tolerance 0.5",
        "world.joint_tolerance 3",
        "950.fixed 300",
        "902.intent hold 300 301",
        "900.anchor1 0 0 0.4",
        "901.anchor2 0 0 1",
    ] {
        let err = parse_files(&format!("{bad_world}\n{text}"), DIRECTOR)
            .unwrap_err()
            .to_string();
        let key = bad_world.split_once(' ').unwrap().0;
        assert!(
            err.contains(&format!(
                "`{key}` is the director's and is not taken from the world file"
            )),
            "{err}"
        );
    }
    for (director, want) in [
        (
            "900.tolerance 1\n901.tolerance 1\n902.intent hold 300 301\n",
            "intent 902 has no `902.tolerance` in the director's file",
        ),
        ("900.tolerance 0.02\n", "intent 901 has no `901.tolerance`"),
        (
            "900.tolerance 0.02\n901.tolerance 0.005\n902.tolerance 1\n",
            "`902.tolerance` has no matching `902.intent`",
        ),
        (
            "900.tolerance 0\n901.tolerance 0.005\n",
            "must be greater than 0",
        ),
        (
            "900.tolerance 0.02\n901.tolerance 0.005\n300.position 0 0 0\n",
            "`300.position` is not a tolerance, intent, anchor or `fixed` line",
        ),
        (
            "900.tolerance 0.02\n900.tolerance 0.03\n901.tolerance 1\n",
            "`900.tolerance` is given twice",
        ),
        (
            "902.intent grab 300 301\n900.tolerance 1\n901.tolerance 1\n902.tolerance 1\n",
            "unknown intent `grab`",
        ),
        (
            "902.intent hold 300 77\n900.tolerance 1\n901.tolerance 1\n902.tolerance 1\n",
            "missing body 77",
        ),
        (
            "300.intent hold 300 301\n900.tolerance 1\n901.tolerance 1\n300.tolerance 1\n",
            "stable ID 300 is used twice",
        ),
        (
            "900.tolerance 1\n901.tolerance 1\n302.anchor1 1 1 1\n",
            "`302.anchor1` has no matching `302.intent`",
        ),
    ] {
        let err = parse_files(&text, &format!("{INTENTS}{director}"))
            .unwrap_err()
            .to_string();
        assert!(err.contains(want), "`{err}` should contain `{want}`");
    }
    assert!(
        parse(&format!("{INTENTS}{text}"))
            .unwrap_err()
            .to_string()
            .contains("in the director's file")
    );
    assert!(parse(&text).unwrap().intents.is_empty());
}

#[test]
fn fixed_lines_mark_values_of_the_world_file() {
    let text = to_text(&chaos());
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
        ("951.fixed 300.weight\n", "names `300.weight`"),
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
        "{}\n960.view 45\n960.position 0 2 6\n960.target 0 0.5 0\nworld.complete\n",
        to_text(&chaos()).strip_suffix("world.complete\n").unwrap()
    );
    let world = parse(&text).unwrap();
    assert_eq!(world.scene.views.len(), 1);
    assert_eq!(
        (
            world.scene.views[0].fov,
            world.scene.views[0].position,
            world.scene.views[0].target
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
    // The kernel is told, and no body is disturbed by it.
    let told = edits(&world.scene, &moved.scene);
    assert_eq!(told, [kernel::Edit::View(moved.scene.views[0].clone())]);
    assert!(told[0].leaves_bodies_in_place());
    let mut running = kernel::Kernel::new(&world.scene);
    let hash = running.state_hash();
    running.apply(&told).unwrap();
    assert_eq!(running.state_hash(), hash);
    assert_eq!(running.disturbed_at(), None);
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
        let err = parse(&format!("{bad}{text}")).unwrap_err().to_string();
        assert!(err.contains(want), "`{err}` should contain `{want}`");
    }
}

// ---- Values, labels, colours and players (docs/decisions/0012, 0013) ----

const GAME: &str = "\
world.gravity 0 -9.81 0

1.body static
1.shape box 10 1 10
1.position 0 -0.5 0

10.body dynamic
10.shape ball 0.4
10.position 0 0.4 0
10.driven 0.05
10.player 2
10.colour 0.9 0.2 0.1

value.turns 0
value.speed 2.5

50.view 45
50.position 0 5 10
50.target 0 0 0

60.label TURNS: {turns}
60.position 0 2 0
60.size 0.5

61.label SPEED {speed} OF {top}
61.position 0 3 0
world.complete
";

#[test]
fn values_labels_colours_and_players_are_data_in_the_world_file() {
    let world = parse(GAME).unwrap();
    assert_eq!(world.scene.values["turns"], 0.0);
    assert_eq!(world.scene.values["speed"], 2.5);
    assert_eq!(world.scene.bodies[1].player, 2);
    assert_eq!(world.colours[&10], [0.9, 0.2, 0.1]);
    assert_eq!(world.labels.len(), 2);
    assert_eq!((world.labels[0].id, world.labels[0].size), (60, 0.5));
    assert_eq!(world.labels[1].size, store::DEFAULT_LABEL_SIZE);
    // A label shows the values it names; a name the world does not have is
    // left as it is written.
    let mut values = world.scene.values.clone();
    assert_eq!(world.labels[0].shown(&values), "TURNS: 0");
    assert_eq!(world.labels[1].shown(&values), "SPEED 2.5 OF {top}");
    values.insert("turns".to_string(), 12.0);
    values.insert("speed".to_string(), -0.004);
    assert_eq!(world.labels[0].shown(&values), "TURNS: 12");
    assert_eq!(world.labels[1].shown(&values), "SPEED 0 OF {top}");
    // The file reads back the same, and what is written is canonical.
    let text = to_text(&world);
    assert_eq!(parse(&text).unwrap(), world);
    assert_eq!(to_text(&parse(&text).unwrap()), text);
    for line in [
        "value.turns 0",
        "10.player 2",
        "10.colour 0.9 0.2 0.1",
        "60.label TURNS: {turns}",
        "60.size 0.5",
    ] {
        assert!(
            text.lines().any(|l| l == line),
            "`{line}` is not in:\n{text}"
        );
    }
    assert!(!text.contains("61.size"), "the default size is not written");
}

#[test]
fn a_changed_value_label_or_colour_is_one_line_of_the_diff() {
    let world = parse(GAME).unwrap();
    let diff = |from: &str, to: &str| {
        let new = parse(&GAME.replace(from, to)).unwrap();
        let listed: Vec<String> = changes(&world, &new)
            .iter()
            .map(|c| c.to_string())
            .collect();
        (listed, edits(&world.scene, &new.scene))
    };
    // A value: the kernel is told, with the edit that declares it.
    let (listed, told) = diff("value.speed 2.5", "value.speed 3");
    assert_eq!(listed, ["~ value.speed 2.5 -> 3"]);
    assert_eq!(told, [Edit::parse("declare speed 3", 1).unwrap()]);
    let (listed, told) = diff("value.speed 2.5\n", "");
    assert_eq!(listed, ["- value.speed 2.5"]);
    assert_eq!(told, [Edit::parse("undeclare speed", 1).unwrap()]);
    let (listed, told) = diff("value.speed 2.5", "value.speed 2.5\nvalue.lives 3");
    assert_eq!(listed, ["+ value.lives 3"]);
    assert_eq!(told, [Edit::parse("declare lives 3", 1).unwrap()]);
    // The player of a body.
    let (listed, told) = diff("10.player 2", "10.player 3");
    assert_eq!(listed, ["~ 10.player 2 -> 3"]);
    assert_eq!(told, [Edit::parse("set 10 player 3", 1).unwrap()]);
    // A label and a colour are how the world is drawn: nothing for the kernel.
    let (listed, told) = diff("60.label TURNS: {turns}", "60.label MOVES: {turns}");
    assert_eq!(listed, ["~ 60.label TURNS: {turns} -> MOVES: {turns}"]);
    assert!(told.is_empty());
    let (listed, told) = diff("10.colour 0.9 0.2 0.1", "10.colour 0 0 1");
    assert_eq!(listed, ["~ 10.colour 0.9 0.2 0.1 -> 0 0 1"]);
    assert!(told.is_empty());
}

#[test]
fn bad_values_labels_and_colours_are_refused_with_the_line() {
    for (from, to, want) in [
        ("value.turns 0", "value.turns many", "line 14"),
        ("value.turns 0", "value.Turns 0", "line 14"),
        ("value.turns 0", "value.turns 0\nvalue.turns 1", "twice"),
        ("60.position 0 2 0\n", "", "label 60 has no `60.position`"),
        ("60.size 0.5", "60.size 0", "size"),
        (
            "60.size 0.5",
            "60.target 0 0 0",
            "`60.target` is not a value of a label",
        ),
        (
            "60.label TURNS: {turns}",
            "60.label",
            "label 60 has no text",
        ),
        ("61.label", "60.label", "twice"),
        ("61.label SPEED {speed} OF {top}", "10.label HERE", "10"),
        ("10.colour 0.9 0.2 0.1", "10.colour 0.9 0.2", "line 12"),
        (
            "10.colour 0.9 0.2 0.1",
            "10.colour 0.9 0.2 1.5",
            "each from 0 to 1",
        ),
        ("10.colour 0.9 0.2 0.1", "50.colour 1 0 0", "50"),
        ("10.player 2", "10.player 0", "players are numbered from 1"),
    ] {
        assert!(GAME.contains(from), "{from}");
        let err = parse(&GAME.replace(from, to)).unwrap_err().to_string();
        assert!(
            err.contains(want),
            "`{to}`: `{err}` should contain `{want}`"
        );
    }
    // The director can fix a value like any other line, and only a value
    // that is there.
    let fixed = parse_files(GAME, "70.fixed value.speed 60.label\n").unwrap();
    assert_eq!(
        fixed.fixed_by("value.speed").as_deref(),
        Some("fixed by 70")
    );
    assert_eq!(fixed.fixed_by("60.label").as_deref(), Some("fixed by 70"));
    assert!(parse_files(GAME, "70.fixed value.lives\n").is_err());
}

/// The audit's finding 4.2: an intent between a body and itself measures
/// nothing, so the file is refused.
#[test]
fn an_intent_that_names_one_body_twice_is_refused() {
    for kind in ["hold", "touch", "plant"] {
        let director = format!("80.intent {kind} 10 10\n80.tolerance 0.01\n");
        let err = parse_files(GAME, &director).unwrap_err().to_string();
        assert!(err.contains("intent 80 names body 10 twice"), "{err}");
    }
}

#[test]
fn the_end_marker_must_be_a_line_on_its_own_at_the_end() {
    for text in [
        "",
        "  ",
        "# world.complete",
        "1.body static\n1.shape ball 1\n",
        "world.complete yes",
        "world.complete\nvalue.a 0",
        "world.complete\nworld.complete",
    ] {
        assert!(parse(text).is_err(), "{text:?}");
    }
    assert_eq!(
        parse(GAME).unwrap(),
        parse(&GAME.replace('\n', "\r\n")).unwrap()
    );
    assert_eq!(
        parse("world.complete").unwrap(),
        World::of(Scene::default())
    );
}

#[test]
fn a_capsule_uses_the_same_length_for_the_world_and_the_contact_surface() {
    let source = "1.body static\n1.shape box 4 1 4\n1.position 0 -0.5 0\n\
                  2.body dynamic\n2.shape capsule 0.25 1\n2.position 0 1 0\nworld.complete\n";
    let w = parse(source).unwrap();
    assert_eq!(parse(&to_text(&w)).unwrap(), w);
    assert_eq!(Scene::parse(&w.scene.to_text()).unwrap(), w.scene);
    let mut k = kernel::Kernel::new(&w.scene);
    let gap = k.gap(1, 2).unwrap();
    assert!((gap - 0.25).abs() < 0.00001, "{gap}");
    for bad in [
        "capsule 0 1",
        "capsule 1 -0.02",
        "capsule inf 4",
        "capsule 1",
    ] {
        assert!(
            parse(&source.replace("capsule 0.25 1", bad)).is_err(),
            "{bad}"
        );
    }
}

#[test]
fn sounds_must_exist_and_use_valid_unique_names() {
    let base = std::path::Path::new("../../scenes/sound");
    let text = std::fs::read_to_string(base.join("game.world")).unwrap();
    let good = store::parse_in(base, &text, "12.fixed sound.high").unwrap();
    assert_eq!(good.sounds.len(), 2);
    assert_eq!(good.sounds["high"].rate.get(), 24_000);
    assert_eq!(
        good,
        store::parse_in(base, &to_text(&good), &director_text(&good)).unwrap()
    );
    for (from, to, want) in [
        ("high.wav", "absent.wav", "cannot open"),
        ("sound.high", "sound.low", "given twice"),
        ("sound.high", "sound.7", "invalid sound name"),
        ("low.wav", "../low.wav", "local relative"),
        ("high.wav", "game.world", "local .wav"),
    ] {
        let err = store::parse_in(base, &text.replace(from, to), "")
            .unwrap_err()
            .to_string();
        assert!(err.contains(want), "{err}");
    }
}

#[test]
fn the_director_can_drive_a_hold_without_publishing_a_second_copy() {
    let path = "../../scenes/stand.world".as_ref();
    let w = store::load(path).unwrap();
    let text = to_text(&w);
    let director = director_text(&w);
    assert!(!text.contains("drive ") && !text.contains("26.joint"));
    assert!(director.contains("30.drive 26\n"));
    assert_eq!(parse_files(&text, &director).unwrap(), w);
    let driven = w.scene.joints.iter().find(|j| j.id == 26).unwrap();
    assert_eq!((driven.body1, driven.body2), (14, 17));
    let grip = w.intents.iter().find(|i| i.id == 30).unwrap();
    assert_eq!(
        (driven.anchor1, driven.anchor2),
        (grip.anchor1, grip.anchor2)
    );
    assert!(parse_files(&format!("30.drive 26\n{text}"), &director).is_err());
    for bad in [
        "30.drive 20",
        "30.drive 10",
        "30.drive 30",
        "32.drive 26",
        "30.drive rotten",
    ] {
        let wrong = director.replace("30.drive 26", bad);
        assert!(parse_files(&text, &wrong).is_err(), "{bad}");
    }
}

#[test]
fn solver_resolution_is_bounded_editable_and_replayed() {
    use kernel::{Input, Kernel, Snapshot};
    let text =
        "world.substeps 24\n10.body dynamic\n10.shape ball 1\n10.position 0 3 0\nworld.complete\n";
    for bad in ["0", "49", "-1", "1.5", "3 4", "2\nworld.substeps 4"] {
        assert!(parse(&text.replace("24", bad)).is_err(), "{bad}");
    }
    let fine = parse(text).unwrap();
    let normal = parse(&text.replace("world.substeps 24\n", "")).unwrap();
    assert_eq!(changes(&normal, &fine)[0].key, "world.substeps");
    let mut game = Kernel::new(&normal.scene);
    game.step(Input::default());
    let edit = edits(&normal.scene, &fine.scene);
    assert_eq!(edit.len(), 1);
    game.apply(&edit).unwrap();
    assert_eq!(game.structure().substeps.count(), 24);
    game.step(Input::default());
    let snap = game.snapshot().to_text();
    assert!(snap.contains("edit 1 substeps 24"));
    let mut copy = Kernel::restore(&Snapshot::parse(&snap).unwrap()).unwrap();
    assert_eq!(copy.structure().substeps.count(), 24);
    assert_eq!(copy.state_hash(), game.state_hash());
    game.apply(&edits(&fine.scene, &normal.scene)).unwrap();
    assert_eq!(game.structure().substeps, normal.scene.substeps);
}

#[test]
fn an_edit_to_the_capsule_arm_survives_the_replay_format() {
    let w = store::load("../../scenes/stand.world".as_ref()).unwrap();
    let mut game = kernel::Kernel::new(&w.scene);
    game.apply(&[Edit::parse("set 12 capsule 0.071 0.54", 1).unwrap()])
        .unwrap();
    game.step(kernel::Input::default());
    let mut copy =
        kernel::Kernel::restore(&kernel::Snapshot::parse(&game.snapshot().to_text()).unwrap())
            .unwrap();
    assert_eq!(copy.structure(), game.structure());
    assert_eq!(copy.state_hash(), game.state_hash());
}

#[test]
fn roughness_is_a_visual_value_with_range_diff_and_director_protection() {
    let source = "2.body dynamic\n2.shape ball 1\n2.roughness 0.1875\nworld.complete\n";
    let w = parse_files(source, "3.fixed 2.roughness").unwrap();
    assert!(w.fixed_by("2.roughness").is_some());
    assert_eq!(parse_files(&to_text(&w), &director_text(&w)).unwrap(), w);
    for value in ["-0.01", "1.01", "inf", "NaN", "half", "0 1"] {
        let err = parse(&source.replace("0.1875", value))
            .unwrap_err()
            .to_string();
        assert!(
            err.contains("line 3") && err.contains("2.roughness"),
            "{err}"
        );
    }
    for value in ["0", "1"] {
        let next = parse_files(&source.replace("0.1875", value), "3.fixed 2.roughness").unwrap();
        let delta = changes(&w, &next);
        assert_eq!(delta.len(), 1);
        assert_eq!(
            delta[0].to_string(),
            format!("~ 2.roughness 0.1875 -> {value}")
        );
        assert!(edits(&w.scene, &next.scene).is_empty());
    }
    assert!(parse(&source.replace("2.roughness", "1.roughness")).is_err());
}

const CONTACT_FIXTURE: &str = "world.contacts fresh
1.body static
1.shape box 6 0.12 16
1.position 0 -0.06 5
2.body dynamic
2.shape box 0.145 0.09 0.286
2.mass 1.2
2.position 0 0.11 5
2.velocity 0.2 0 0.7
2.angular_velocity 1 0.25 1
world.complete
";

#[test]
fn contact_refresh_is_optional_protected_and_replayed() {
    use kernel::{ContactMode, Input, Kernel, Snapshot};
    let text = CONTACT_FIXTURE;
    for bad in [
        "",
        "smart",
        "0",
        "fresh cached",
        "fresh\nworld.contacts cached",
    ] {
        assert!(parse(&text.replace("fresh", bad)).is_err(), "{bad}");
    }
    let fresh = parse(text).unwrap();
    let normal = parse(&text.replace("world.contacts fresh\n", "")).unwrap();
    assert_eq!(parse(&text.replace("fresh", "cached")).unwrap(), normal);
    assert!(!to_text(&normal).contains("world.contacts"));
    assert_eq!(parse(&to_text(&fresh)).unwrap(), fresh);
    let locked = parse_files(text, "9.fixed world.contacts\n").unwrap();
    assert_eq!(
        locked.fixed_by("world.contacts").as_deref(),
        Some("fixed by 9")
    );
    let delta = changes(&normal, &fresh);
    assert_eq!(delta.len(), 1);
    assert_eq!(delta[0].key, "world.contacts");
    let mut old = Kernel::new(&normal.scene);
    let mut game = Kernel::new(&fresh.scene);
    let mut live = Kernel::new(&normal.scene);
    let mut back = Kernel::new(&fresh.scene);
    let on = edits(&normal.scene, &fresh.scene);
    let off = edits(&fresh.scene, &normal.scene);
    assert_eq!(on.len(), 1);
    assert_eq!(off.len(), 1);
    let mut different = 0;
    for tick in 1..=90 {
        if tick == 2 {
            live.apply(&on).unwrap();
            back.apply(&off).unwrap();
        }
        for k in [&mut old, &mut game, &mut live, &mut back] {
            k.step(Input::default());
        }
        assert_eq!(game.state_hash(), live.state_hash(), "on at {tick}");
        assert_eq!(old.state_hash(), back.state_hash(), "off at {tick}");
        different += usize::from(game.state_hash() != old.state_hash());
    }
    assert!(different > 0, "editing contacts changed no motion");
    for (world, kind, line) in [
        (&mut game, ContactMode::Fresh, "contacts fresh"),
        (&mut live, ContactMode::Fresh, "edit 1 contacts fresh"),
        (&mut back, ContactMode::Cached, "edit 1 contacts cached"),
    ] {
        let snap = world.snapshot().to_text();
        assert!(snap.contains(line));
        let mut copy = Kernel::restore(&Snapshot::parse(&snap).unwrap()).unwrap();
        assert_eq!(copy.structure().contacts, kind);
        for _ in 0..30 {
            assert_eq!(copy.state_hash(), world.state_hash());
            copy.step(Input::default());
            world.step(Input::default());
        }
    }
}

#[test]
fn switching_contacts_replays_the_moving_body_in_both_directions() {
    use kernel::{Input, Kernel, Snapshot};
    use std::collections::BTreeSet;

    let fresh = parse(CONTACT_FIXTURE).unwrap();
    let cached = parse(&CONTACT_FIXTURE.replace("fresh", "cached")).unwrap();
    for (before, after) in [(&fresh, &cached), (&cached, &fresh)] {
        let mut original = Kernel::new(&before.scene);
        let mut unchanged = Kernel::new(&before.scene);
        for _ in 0..9 {
            original.step(Input::default());
            unchanged.step(Input::default());
        }
        original.apply(&edits(&before.scene, &after.scene)).unwrap();
        for _ in 0..2 {
            original.step(Input::default());
            unchanged.step(Input::default());
        }
        let text = original.snapshot().to_text();
        let kind = after.scene.contacts;
        assert!(text.contains(&format!("edit 9 contacts {}", kind.word())));
        let mut copy = Kernel::restore(&Snapshot::parse(&text).unwrap()).unwrap();
        assert_eq!(copy.tick(), 11);
        assert_eq!(copy.structure().contacts, kind);
        let mut states = BTreeSet::new();
        let mut diverged = false;
        for tick in 11..=101 {
            assert_eq!(
                copy.state_hash(),
                original.state_hash(),
                "{kind:?} at {tick}"
            );
            states.insert(copy.state_hash());
            diverged |= unchanged.state_hash() != copy.state_hash();
            if tick < 101 {
                for k in [&mut original, &mut copy, &mut unchanged] {
                    k.step(Input::default());
                }
            }
        }
        println!(
            "{kind:?} reproduced 90 ticks, {} distinct states",
            states.len()
        );
        assert!(states.len() > 20, "replayed a stationary body");
        assert!(diverged, "editing contacts at tick 9 changed no motion");
    }
}
