//! Edits to a running world: they take effect, they are transactions, and a
//! snapshot carries them.

use kernel::{Edit, Input, Kernel, Scene, Snapshot};

fn chaos() -> Scene {
    Scene::load("../../scenes/m1_chaos.scene".as_ref()).unwrap()
}

fn step(k: &mut Kernel, ticks: u64) {
    for _ in 0..ticks {
        let t = k.tick() as i32;
        k.step(Input::xyz(t % 7 - 3, 0, t % 5 - 2));
    }
}

fn edit(text: &str) -> Edit {
    Edit::parse(text, 1).unwrap()
}

const EDITS: &[&str] = &[
    "gravity 0 -1.62 0",
    "body 7 dynamic box 1 2 1 at 0.5 30 0.25 rot 0 0 0 1 vel 0 -3 0 angvel 0 1 0 driven 0.5",
    "set 100 at 3 9 3",
    "set 100 rot 0 0.70710677 0 0.70710677",
    "set 100 vel 0 12 0 angvel 4 0 0",
    "set 104 box 2 1 2",
    "set 104 ball 0.75",
    "set 104 static",
    "set 10 undriven",
    "set 100 driven 0.25",
    "joint 500 revolute 300 301 anchor1 0 0 0 anchor2 0 0.9 0 axis 1 0 0 limits -0.1 0.1",
    "joint 9 distance 100 120 anchor1 0 0 0 anchor2 0 0 0 limits 0.5 4",
    "remove 500",
    "remove 199",
];

#[test]
fn edit_text_round_trips() {
    for text in EDITS {
        let e = edit(text);
        assert_eq!(Edit::parse(&e.to_text(), 1).unwrap(), e, "{text}");
    }
    assert_eq!(
        edit("set 3 at 1 2 3 undriven").to_text(),
        "set 3 at 1 2 3 undriven"
    );
}

/// Every kind of edit changes where the world goes, and a world restored from
/// a snapshot taken after the edit is the same world.
#[test]
fn an_edit_changes_the_world_and_a_snapshot_carries_it() {
    for epoch in [0, 60] {
        let mut control = Kernel::with_epoch_ticks(&chaos(), epoch);
        step(&mut control, 150);
        let control = control.state_hash();
        for text in EDITS {
            let mut a = Kernel::with_epoch_ticks(&chaos(), epoch);
            step(&mut a, 90);
            a.apply(&[edit(text)]).unwrap();
            step(&mut a, 10);
            let snap = Snapshot::parse(&a.snapshot().to_text()).unwrap();
            let mut b = Kernel::restore(&snap).unwrap();
            assert_eq!(a.state_hash(), b.state_hash(), "epoch {epoch}, `{text}`");
            step(&mut a, 50);
            step(&mut b, 50);
            assert_eq!(a.state_hash(), b.state_hash(), "epoch {epoch}, `{text}`");
            assert_ne!(
                a.state_hash(),
                control,
                "epoch {epoch}, `{text}` had no effect"
            );
        }
    }
}

#[test]
fn a_transaction_with_one_bad_edit_changes_nothing() {
    let bad = [
        vec!["gravity 0 5 0", "set 77777 at 0 0 0"],
        vec!["gravity 0 5 0", "body 100 dynamic ball 1"],
        vec!["gravity 0 5 0", "remove 300"],
        vec!["gravity 0 5 0", "joint 9 distance 100 77777 limits 0 1"],
        vec!["gravity 0 5 0", "remove 77777"],
        // Joint 500 is between bodies 300 and 301; both static is not a world.
        vec!["set 300 static", "set 301 static"],
    ];
    let mut control = Kernel::new(&chaos());
    step(&mut control, 60);
    for edits in bad {
        let edits: Vec<Edit> = edits.into_iter().map(edit).collect();
        let mut k = Kernel::new(&chaos());
        step(&mut k, 30);
        assert!(k.apply(&edits).is_err());
        step(&mut k, 30);
        assert_eq!(k.state_hash(), control.state_hash());
        assert!(k.snapshot().edits.is_empty());
    }
}

/// A body at rest goes to sleep. An edit must still reach it.
#[test]
fn an_edit_wakes_a_sleeping_body() {
    let scene = Scene::parse(
        "body 1 static box 20 1 20 at 0 -0.5 0\nbody 2 dynamic box 1 1 1 at 0 0.5 0\n",
    )
    .unwrap();
    let height = |k: &mut Kernel| k.bodies()[1].position[1];
    let mut k = Kernel::new(&scene);
    step(&mut k, 600);
    let before = k.state_hash();
    step(&mut k, 60);
    assert_eq!(k.state_hash(), before, "the box should be at rest");
    let resting = height(&mut k);

    k.apply(&[edit("set 2 box 1 3 1")]).unwrap();
    step(&mut k, 120);
    let taller = height(&mut k);
    assert!(
        (taller - 1.5).abs() < 0.05,
        "a box 3 high rests with its centre at 1.5, got {taller} (was {resting})"
    );
}

/// A sleeping body tied to a fixed body follows when the fixed body is moved.
#[test]
fn moving_a_fixed_body_wakes_the_sleeping_bodies_tied_to_it() {
    let scene = Scene::parse(
        "gravity 0 -9.81 0\n\
         body 1 static box 1 0.2 1 at 0 5 0\n\
         body 2 dynamic ball 0.2 at 0 4 0\n\
         joint 3 distance 1 2 anchor1 0 0 0 anchor2 0 0 0 limits 0 1\n",
    )
    .unwrap();
    let mut kernel = Kernel::new(&scene);
    let height = |k: &mut Kernel| k.bodies().iter().find(|b| b.id == 2).unwrap().position[1];
    let run = |k: &mut Kernel, ticks: u32| (0..ticks).for_each(|_| k.step(Input::default()));
    run(&mut kernel, 600);
    let (before, hash) = (height(&mut kernel), kernel.state_hash());
    run(&mut kernel, 60);
    assert_eq!(hash, kernel.state_hash(), "the ball hangs at rest, asleep");

    kernel
        .apply(&[Edit::parse("set 1 at 0 8 0", 1).unwrap()])
        .unwrap();
    run(&mut kernel, 600);
    let after = height(&mut kernel);
    println!("ball height {before} -> {after}");
    assert!((after - before - 3.0).abs() < 0.05, "{before} -> {after}");
}

/// A body that has gone to sleep and is then pushed moves in that same tick.
/// (It used to keep its place for one tick: Avian wakes an edited body late
/// in a step, after the solver has run.)
///
/// Tolerance: with no gravity and nothing near, a body given 1.2 m/s is
/// 1.2/60 m further after one tick, within 1e-6 m. A box that rests on the
/// ground under gravity and is given 3 m/s has moved more than 4 cm of the
/// 5 cm (friction takes some).
#[test]
fn a_sleeping_body_that_is_pushed_moves_in_that_tick() {
    let alone = "gravity 0 0 0\nbody 2 dynamic ball 0.3 at 0 1 0\n";
    let resting =
        "body 1 static box 20 1 20 at 0 -0.5 0\nbody 2 dynamic box 0.4 0.4 0.4 at 0 0.2 0\n";
    for (scene, velocity, least, most) in [
        (alone, 1.2f32, 0.02 - 1e-6, 0.02 + 1e-6),
        (resting, 3.0, 0.04, 0.05 + 1e-6),
    ] {
        let mut k = Kernel::new(&Scene::parse(scene).unwrap());
        // Three seconds at rest: long enough to fall asleep.
        step_still(&mut k, 180);
        let before = k.bodies()[k.bodies().len() - 1];
        assert_eq!(before.id, 2);
        k.apply(&[edit(&format!("set 2 vel {velocity} 0 0"))])
            .unwrap();
        k.step(Input::default());
        let after = k.bodies()[k.bodies().len() - 1];
        let moved = after.position[0] - before.position[0];
        println!("moved {moved} m in the tick of the push");
        assert!((least..=most).contains(&moved), "moved {moved} m");
    }
}

fn step_still(k: &mut Kernel, ticks: u64) {
    for _ in 0..ticks {
        k.step(Input::default());
    }
}

/// An edit of where a body is holds whenever it is made: at tick 0, in the
/// middle of an epoch, and at the first tick of a world that was just built
/// again (an epoch, a fork, a restore).
#[test]
fn a_body_that_is_placed_is_there_whenever_it_is_placed() {
    let scene = Scene::parse(
        "gravity 0 0 0
         body 1 static box 1 1 1 at 0 -5 0
         body 10 dynamic ball 0.5 at 0 0 0 vel 1.2 0 0",
    )
    .unwrap();
    let place = [Edit::parse("set 10 at 5 6 7", 1).unwrap()];
    let x_after = |kernel: &mut Kernel| {
        kernel.apply(&place).unwrap();
        kernel.step(Input::default());
        let b = kernel.bodies().into_iter().find(|b| b.id == 10).unwrap();
        // Put there, then one tick at 1.2 m/s.
        assert!((b.position[0] - 5.02).abs() < 1e-4, "{:?}", b.position);
        assert_eq!([b.position[1], b.position[2]], [6.0, 7.0]);
    };
    // At tick 0.
    x_after(&mut Kernel::new(&scene));
    // In the middle of an epoch.
    let mut kernel = Kernel::with_epoch_ticks(&scene, 10);
    for _ in 0..5 {
        kernel.step(Input::default());
    }
    x_after(&mut kernel);
    // At the first tick of an epoch.
    for _ in 0..4 {
        kernel.step(Input::default());
    }
    assert_eq!(kernel.tick(), 10);
    x_after(&mut kernel);
    // In a fork and a restored world.
    x_after(&mut kernel.cold_fork());
    let snapshot = kernel.snapshot();
    x_after(&mut Kernel::restore(&snapshot).unwrap());
    // An edit made with one step to go before the epoch ends.
    for _ in 0..8 {
        kernel.step(Input::default());
    }
    assert_eq!(kernel.tick(), 19);
    x_after(&mut kernel);
}

const MIXED_SCENE: &str = "\
gravity 0 0 0
body 1 static box 1 1 1 collision off
body 2 dynamic ball 0.25 at 5 0 0 driven 0.1
value count 0
";

#[test]
fn mixed_poses_keep_order_and_survive_rollback() {
    let mut batch = Kernel::with_epoch_ticks(&Scene::parse(MIXED_SCENE).unwrap(), 17);
    batch.keep_edits();
    step(&mut batch, 1);
    let mut single = batch.checkpoint().restore().unwrap();
    let edits = [
        "set 1 at 1 2 3",
        "value count 1",
        "effect 1 sparks 1 2 3 0 1 0",
        "set 2 at 4 5 6",
        "control entry 1 0 0 80 20 1 1 41 field 42",
        "view 9 40 at 0 0 5 target 0 0 0",
        "set 1 rot 0 1 0 0",
        "declare extra 2",
        "effect 1 dust 4 5 6 1 0 0",
        "value count 3",
        "set 1 at 7 8 9",
        "outcome won 3",
    ]
    .map(edit);
    batch.apply(&edits).unwrap();
    for e in &edits {
        single.apply(std::slice::from_ref(e)).unwrap();
    }
    let saved = batch.checkpoint();
    let history = batch.snapshot();
    let world = batch.world();
    assert_eq!(batch.disturbed_at(), Some(1));
    assert_eq!(batch.take_edits(), edits);
    assert_eq!(history, single.snapshot());
    assert_eq!(world, single.world());
    // Through epoch changes and both effect expiries.
    for age in 1..=43 {
        step(&mut batch, 1);
        step(&mut single, 1);
        assert_eq!(batch.world(), single.world(), "age {age}");
        assert_eq!(batch.state_hash(), single.state_hash(), "age {age}");
    }

    // The final scene lacks body 1. Its pose must still be applied first.
    batch
        .apply(&[
            edit("set 1 at 9 8 7"),
            edit("dismiss entry"),
            edit("remove 1"),
        ])
        .unwrap();
    assert_eq!(batch.bodies().len(), 1);
    let mut restored = saved.restore().unwrap();
    assert_eq!(restored.take_edits(), edits);
    assert_eq!(restored.disturbed_at(), Some(1));
    assert_eq!(restored.snapshot().to_text(), history.to_text());
    assert_eq!(restored.world(), world);
    step(&mut restored, 43);
    assert_eq!(restored.state_hash(), single.state_hash());
}

#[test]
fn rejected_mixed_edits_leave_pending_history_and_live_poses_alone() {
    let mut kernel = Kernel::new(&Scene::parse(MIXED_SCENE).unwrap());
    kernel.keep_edits();
    let pending = [edit("value count 7")];
    kernel.apply(&pending).unwrap();
    step(&mut kernel, 1);
    let before = kernel.snapshot();
    let world = kernel.world();
    for bad in [
        "effect 0 dust 1 2 3 0 1 0",
        "value missing 9",
        "set 99 at 0 0 0",
        "view 2 40 at 0 0 5 target 0 0 0",
        "set 1 dynamic", // Final validation rejects collision off on a dynamic body.
    ] {
        let changes = [
            "set 2 at 8 9 10",
            "control entry 1 0 0 80 20 1 1 41 field 42",
            "effect 1 sparks 1 2 3 0 1 0",
            "value count 0",
            bad,
        ]
        .map(edit);
        assert!(kernel.apply(&changes).is_err(), "{bad}");
        assert_eq!(kernel.snapshot(), before, "{bad}");
        assert_eq!(kernel.world(), world, "{bad}");
        assert_eq!(kernel.disturbed_at(), None, "{bad}");
    }
    assert_eq!(kernel.take_edits(), pending);
    let mut control = Kernel::restore(&before).unwrap();
    step(&mut kernel, 1);
    step(&mut control, 1);
    assert_eq!(kernel.state_hash(), control.state_hash());
}

#[test]
fn pose_and_value_batch_keeps_contacts_replay_and_effect_order() {
    let scene = Scene::parse(
        "body 1 static box 20 1 20 at 0 -0.5 0
         body 2 dynamic ball 0.25 at 0 0.25 0
         value n 0
         view 9 45 at 0 0 1 target 0 0 0",
    )
    .unwrap();
    let mut batch = Kernel::with_epoch_ticks(&scene, 211);
    step_still(&mut batch, 180);
    assert_eq!(batch.touching(), [(1, 2)]);
    let mut copy = batch.checkpoint().restore().unwrap();
    batch.keep_edits();
    let edits = [
        "set 2 at 0 2 0",
        "value n 1",
        "effect 180 sparks 1 2 3 0 1 0",
        "set 1 rot 0 1 0 0",
        "view 9 40 at 3 0 0 target 0 0 0",
        "set 2 at 0 0.8 0",
        "view 9 48 at 4 0 0 target 0 0 0",
        "effect 180 dust 4 5 6 1 0 0",
        "value n 2",
    ]
    .map(edit);
    let mut rejected = edits.to_vec();
    rejected.push(edit("effect 179 dust 0 0 0 0 1 0"));
    assert!(batch.apply(&rejected).is_err());
    assert_eq!(batch.world(), copy.world());
    assert_eq!(batch.snapshot(), copy.snapshot());
    assert_eq!(batch.touching(), copy.touching());
    assert_eq!(batch.disturbed_at(), None);

    batch.apply(&edits).unwrap();
    assert_eq!(batch.take_edits(), edits);
    assert_eq!(batch.disturbed_at(), Some(180));
    // Redeclaring the initial value forces the copy path without changing
    // the initial value, the order of the body edits or any contacts.
    let mut copied = vec![edit("declare n 0")];
    copied.extend(edits);
    copy.apply(&copied).unwrap();
    let history = batch.snapshot().to_text();
    let mut replay = Kernel::restore(&Snapshot::parse(&history).unwrap()).unwrap();
    assert_eq!(history, replay.snapshot().to_text());
    // Drop back onto the support, cross the epoch and retire both launches.
    for age in 0..=43 {
        for other in [&mut copy, &mut replay] {
            assert_eq!(batch.world(), other.world(), "age {age}");
            assert_eq!(batch.state_hash(), other.state_hash(), "age {age}");
            assert_eq!(batch.touching(), other.touching(), "age {age}");
            other.step(Input::default());
        }
        batch.step(Input::default());
    }
    assert_eq!(batch.snapshot(), copy.snapshot());
}
