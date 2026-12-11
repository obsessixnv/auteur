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
