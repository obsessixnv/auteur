//! State of a world that is not a body: named values, views and the outcome
//! (docs/decisions/0012), and named inputs per player (0013).

use kernel::{Edit, Input, InputLog, Kernel, Scene, Snapshot};

const WORLD: &str = "\
gravity 0 -9.81 0
body 1 static box 20 1 20 at 0 -0.5 0
body 10 dynamic ball 0.5 at 0 0.5 0 driven 0.05
body 11 dynamic ball 0.5 at 3 0.5 0 driven 0.05 player 2
body 12 dynamic box 1 1 1 at -3 4 0
value turns 3
value speed 0.25
view 50 45 at 3 11 12 target 4 0 0
";

fn scene() -> Scene {
    Scene::parse(WORLD).unwrap()
}

fn edit(text: &str) -> Edit {
    Edit::parse(text, 1).unwrap()
}

#[test]
fn a_scene_with_values_views_and_an_outcome_reads_back_the_same() {
    let mut scene = scene();
    scene.apply(&edit("outcome won 12")).unwrap();
    let text = scene.to_text();
    assert!(text.contains("value turns 3\n"), "{text}");
    assert!(
        text.contains("view 50 45 at 3 11 12 target 4 0 0\n"),
        "{text}"
    );
    assert!(text.contains("outcome won 12\n"), "{text}");
    assert!(text.contains("driven 0.05 player 2"), "{text}");
    assert_eq!(Scene::parse(&text).unwrap(), scene);
    // Every edit reads back from its own text.
    for e in [
        "value turns 4",
        "declare lives 3",
        "undeclare turns",
        "view 50 30 at 1 2 3 target 4 5 6",
        "outcome lost 0.5",
        "set 11 player 3",
    ] {
        assert_eq!(edit(e).to_text(), e);
    }
}

#[test]
fn bad_values_views_and_outcomes_are_refused() {
    for bad in [
        "value Turns 1",
        "value 9lives 1",
        "value turns",
        "value turns nan",
        "view 50 45 at 0 0 0",
        "view 50 0 at 0 1 0 target 0 0 0",
        "outcome Won 1",
        "outcome won",
        "body 9 dynamic ball 1 at 0 0 0 player 0",
    ] {
        assert!(Scene::parse(bad).is_err(), "`{bad}` was read");
    }
    // A view may not have the ID of a body, and a value is declared once.
    assert!(Scene::parse(&format!("{WORLD}view 10 45 at 0 1 0 target 0 0 0\n")).is_err());
    assert!(Scene::parse(&format!("{WORLD}value turns 4\n")).is_err());
}

#[test]
fn a_value_must_be_declared_before_it_is_set() {
    let mut kernel = Kernel::new(&scene());
    let before = kernel.state_hash();
    let err = kernel
        .apply(&[edit("value lives 2")])
        .unwrap_err()
        .to_string();
    assert!(err.contains("lives"), "{err}");
    // One bad edit refuses all of them.
    assert!(
        kernel
            .apply(&[edit("value turns 9"), edit("value lives 2")])
            .is_err()
    );
    assert_eq!(kernel.state_hash(), before);
    assert_eq!(kernel.structure().values["turns"], 3.0);

    kernel
        .apply(&[edit("declare lives 2"), edit("value lives 1")])
        .unwrap();
    assert_eq!(kernel.structure().values["lives"], 1.0);
    kernel.apply(&[edit("undeclare lives")]).unwrap();
    assert!(!kernel.structure().values.contains_key("lives"));
    assert!(kernel.apply(&[edit("undeclare lives")]).is_err());
}

#[test]
fn the_hash_covers_values_and_the_outcome_but_not_views() {
    let mut kernel = Kernel::new(&scene());
    let start = kernel.state_hash();
    kernel
        .apply(&[edit("view 50 30 at 1 2 3 target 4 5 6")])
        .unwrap();
    assert_eq!(
        kernel.state_hash(),
        start,
        "a view is how the world is seen, not the world"
    );
    kernel.apply(&[edit("value turns 4")]).unwrap();
    let turned = kernel.state_hash();
    assert_ne!(turned, start);
    kernel.apply(&[edit("value turns 3")]).unwrap();
    assert_eq!(kernel.state_hash(), start);
    kernel.apply(&[edit("outcome won 1")]).unwrap();
    let won = kernel.state_hash();
    assert_ne!(won, start);
    kernel.apply(&[edit("outcome won 2")]).unwrap();
    assert_ne!(kernel.state_hash(), won);
    kernel.apply(&[edit("outcome lost 2")]).unwrap();
    assert_ne!(kernel.state_hash(), won);
    // Two values with their numbers swapped are not the same world.
    let mut a = Kernel::new(&Scene::parse("value a 1\nvalue b 2\n").unwrap());
    let mut b = Kernel::new(&Scene::parse("value a 2\nvalue b 1\n").unwrap());
    assert_ne!(a.state_hash(), b.state_hash());
}

#[test]
fn snapshots_and_forks_carry_values_views_and_the_outcome() {
    let mut kernel = Kernel::with_epoch_ticks(&scene(), 40);
    for tick in 0..100 {
        if tick == 30 {
            kernel
                .apply(&[
                    edit("value turns 7"),
                    edit("view 50 30 at 1 2 3 target 4 5 6"),
                ])
                .unwrap();
        }
        if tick == 70 {
            kernel
                .apply(&[edit("outcome won 7"), edit("declare lives 2")])
                .unwrap();
        }
        kernel.step(Input::xyz(1, 0, 0));
    }
    let snapshot = Snapshot::parse(&kernel.snapshot().to_text()).unwrap();
    let mut restored = Kernel::restore(&snapshot).unwrap();
    let mut fork = kernel.cold_fork();
    for other in [&mut restored, &mut fork] {
        assert_eq!(other.structure().values, kernel.structure().values);
        assert_eq!(other.structure().views, kernel.structure().views);
        assert_eq!(other.structure().outcome, kernel.structure().outcome);
        assert_eq!(other.structure().values["turns"], 7.0);
        assert_eq!(other.structure().outcome.as_ref().unwrap().result, "won");
        assert_eq!(other.structure().views[0].fov, 30.0);
    }
    assert_eq!(restored.state_hash(), kernel.state_hash());
    for _ in 0..50 {
        kernel.step(Input::xyz(0, 0, 1));
        restored.step(Input::xyz(0, 0, 1));
    }
    assert_eq!(restored.state_hash(), kernel.state_hash());
}

#[test]
fn touching_is_what_the_physics_found_in_the_last_step() {
    let mut kernel = Kernel::new(&scene());
    assert!(
        kernel.touching().is_empty(),
        "nothing touches before the first step"
    );
    kernel.step(Input::default());
    // The two balls rest on the floor; the box is in the air.
    assert_eq!(kernel.touching(), [(1, 10), (1, 11)]);
    for _ in 0..120 {
        kernel.step(Input::default());
    }
    assert_eq!(kernel.touching(), [(1, 10), (1, 11), (1, 12)]);
    // A body that has gone to sleep still touches.
    for _ in 0..600 {
        kernel.step(Input::default());
    }
    assert_eq!(kernel.touching(), [(1, 10), (1, 11), (1, 12)]);
}

#[test]
fn the_input_log_holds_named_actions_per_player() {
    let log = InputLog::parse(
        "# tick player changes
         0 1 +right
         30 1 -right +jump
         31 1 -jump
         31 2 +aim=110 +fire
         40 2 -fire +aim=-5
         # the first format: for one tick
         50 3 0 -2
        ",
    )
    .unwrap();
    assert!(log.at(0).held(1, "right") && log.at(29).held(1, "right"));
    assert!(!log.at(30).held(1, "right") && log.at(30).held(1, "jump"));
    assert!(!log.at(31).is_empty() && !log.at(31).held(1, "jump"));
    assert_eq!(log.at(31).value(2, "aim"), 110);
    assert_eq!(log.at(31).value(2, "fire"), 1);
    assert_eq!(log.at(1000).value(2, "aim"), -5, "what is held stays held");
    assert!(!log.at(1000).held(2, "fire"));
    assert_eq!(log.at(50).axes(1), [3, 0, -2]);
    assert_eq!(
        log.at(51).axes(1),
        [0, 0, 0],
        "a line of the first format is one tick"
    );
    assert_eq!(log.at(50).value(2, "aim"), -5);

    for bad in [
        "5 1 +jump\n4 1 -jump",
        "0 0 +jump",
        "0 1 jump",
        "0 1 +Jump",
        "0 1 +aim=0",
        "0 1 -aim=3",
        "0 1 +aim=x",
        "0 1",
        "x 1 +jump",
        "1 0 0 0\n1 0 0 0",
    ] {
        assert!(InputLog::parse(bad).is_err(), "`{bad}` was read");
    }
}

#[test]
fn an_input_reads_back_from_its_text() {
    let mut input = Input::xyz(3, 0, -2);
    assert_eq!(input.to_text(), "3 0 -2");
    assert_eq!(Input::parse("3 0 -2").unwrap(), input);
    assert_eq!(Input::default().to_text(), "0 0 0");
    assert_eq!(Input::parse("0 0 0").unwrap(), Input::default());
    input.hold(2, "jump", 1);
    input.hold(2, "aim", -40);
    assert_eq!(input.to_text(), "1:x=3 1:z=-2 2:aim=-40 2:jump");
    assert_eq!(Input::parse(&input.to_text()).unwrap(), input);
    assert_eq!(input.of(2).to_text(), "2:aim=-40 2:jump");
    for bad in ["1:jump=0", "0:jump", "jump", "1:Jump", "1:jump=x"] {
        assert!(Input::parse(bad).is_err(), "`{bad}` was read");
    }
}

#[test]
fn each_player_drives_the_body_the_world_gives_them() {
    let log = InputLog::parse("0 1 +x=2\n0 2 +z=-3\n60 1 -x\n60 2 -z").unwrap();
    let mut kernel = Kernel::with_epoch_ticks(&scene(), 50);
    for _ in 0..60 {
        kernel.step(log.at(kernel.tick()));
    }
    let at = |kernel: &mut Kernel, id: u64| {
        let b = kernel.bodies().into_iter().find(|b| b.id == id).unwrap();
        (b.position, b.linear_velocity)
    };
    let (one, one_goes) = at(&mut kernel, 10);
    let (two, two_goes) = at(&mut kernel, 11);
    assert!(
        one[0] > 1.0 && one[2].abs() < 1e-3,
        "player 1 goes along x: {one:?}"
    );
    assert!(
        two[2] < -1.5 && (two[0] - 3.0).abs() < 1e-3,
        "player 2 goes along -z: {two:?}"
    );
    assert!(one_goes[0] > 1.0 && two_goes[2] < -1.5);

    // A snapshot keeps who holds what, and the input of the step before it.
    let snapshot = Snapshot::parse(&kernel.snapshot().to_text()).unwrap();
    assert!(
        snapshot.to_text().contains("\nlast 1:x=2 2:z=-3\n"),
        "{}",
        snapshot.to_text()
    );
    let mut restored = Kernel::restore(&snapshot).unwrap();
    assert_eq!(restored.last_input(), kernel.last_input());
    assert_eq!(restored.state_hash(), kernel.state_hash());
    // The body of a player can be given to another.
    kernel.apply(&[edit("set 11 player 1")]).unwrap();
    kernel.step(Input::xyz(0, 0, 5));
    let (_, now) = at(&mut kernel, 11);
    assert!(now[2] > two_goes[2] + 0.1, "{now:?} after {two_goes:?}");
}
