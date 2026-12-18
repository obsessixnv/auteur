use kernel::{InputLog, Kernel, Scene, Snapshot};

fn scene() -> Scene {
    Scene::load("../../scenes/m1_chaos.scene".as_ref()).unwrap()
}

fn inputs() -> InputLog {
    InputLog::load("../../scenes/m1_inputs_a.log".as_ref()).unwrap()
}

fn run(k: &mut Kernel, inputs: &InputLog, to_tick: u64) -> Vec<u64> {
    let mut hashes = Vec::new();
    while k.tick() < to_tick {
        k.step(inputs.at(k.tick()));
        hashes.push(k.state_hash());
    }
    hashes
}

#[test]
fn scene_text_round_trips() {
    let s = scene();
    assert_eq!(Scene::parse(&s.to_text()).unwrap(), s);
}

#[test]
fn snapshot_at_tick_0_is_the_scene() {
    let s = scene();
    assert_eq!(Kernel::new(&s).snapshot().scene, s);
}

#[test]
fn consuming_a_world_keeps_the_exact_snapshot() {
    let tape = inputs();
    for epoch in [0, 12] {
        let mut game = Kernel::with_epoch_ticks(&scene(), epoch);
        run(&mut game, &tape, 15);
        game.apply(&[kernel::Edit::Declare("counter".into(), Some(4.))])
            .unwrap();
        run(&mut game, &tape, 17);
        let expected = game.snapshot();
        let hash = game.state_hash();
        let history = game.into_snapshot();
        assert_eq!(history, expected);
        assert_eq!(Kernel::restore(&history).unwrap().state_hash(), hash);
    }
}

/// With and without epochs, a snapshot restores, through text, to a world
/// that tracks the original exactly.
#[test]
fn restored_world_tracks_the_original() {
    let inputs = inputs();
    for (epoch, at) in [(0, 0), (0, 300), (60, 0), (60, 37), (60, 300), (60, 359)] {
        let mut a = Kernel::with_epoch_ticks(&scene(), epoch);
        run(&mut a, &inputs, at);
        let snap = a.snapshot();
        assert_eq!(snap.world_tick(), at);
        let mut b = Kernel::restore(&Snapshot::parse(&snap.to_text()).unwrap()).unwrap();
        assert_eq!(b.tick(), at);
        assert_eq!(a.state_hash(), b.state_hash(), "epoch {epoch} at tick {at}");
        assert_eq!(
            run(&mut a, &inputs, at + 130),
            run(&mut b, &inputs, at + 130),
            "epoch {epoch} from tick {at}"
        );
    }
}

/// Why a snapshot holds inputs to replay. A world rebuilt from positions and
/// velocities leaves the original on the first tick, because Avian carries
/// solver state between ticks that it does not expose. If this test fails,
/// Avian no longer does, and decision 0002 should be reviewed.
#[test]
fn a_world_rebuilt_from_body_state_alone_diverges() {
    let inputs = inputs();
    let mut a = Kernel::with_epoch_ticks(&scene(), 0);
    let mut with_epochs = Kernel::with_epoch_ticks(&scene(), 60);
    run(&mut a, &inputs, 300);
    run(&mut with_epochs, &inputs, 300);
    // The scene lines of a snapshot at an epoch boundary are the world at that tick.
    let mut rebuilt_scene = with_epochs.snapshot().scene;
    for (b, s) in rebuilt_scene.bodies.iter_mut().zip(a.bodies()) {
        b.position = s.position;
        b.rotation = s.rotation;
        b.linear_velocity = s.linear_velocity;
        b.angular_velocity = s.angular_velocity;
    }
    let mut b = Kernel::with_epoch_ticks(&rebuilt_scene, 0);
    assert_eq!(a.state_hash(), b.state_hash());
    a.step(inputs.at(300));
    b.step(inputs.at(300));
    assert_ne!(a.state_hash(), b.state_hash());
}

/// A cold fork is a new world from body state at a tick: equal to the
/// original at that tick, a timeline of its own after it, and a snapshot of
/// it starts at the fork (decision 0002).
#[test]
fn a_cold_fork_starts_a_new_timeline_at_its_tick() {
    let inputs = inputs();
    let mut original = Kernel::new(&scene());
    assert_eq!(original.disturbed_at(), None);
    run(&mut original, &inputs, 300);
    let mut fork = original.cold_fork();
    assert_eq!((fork.tick(), fork.disturbed_at()), (300, Some(300)));
    assert_eq!(fork.state_hash(), original.state_hash());
    assert_eq!(
        original.disturbed_at(),
        None,
        "forking does not touch the original"
    );

    // No history: the snapshot is the bodies at tick 300 and nothing to replay.
    let snapshot = fork.snapshot();
    assert_eq!(snapshot.world_tick(), 300);
    let text = snapshot.to_text();
    assert!(!text.contains("\ninput "), "a fork carries no inputs");
    let mut restored = Kernel::restore(&kernel::Snapshot::parse(&text).unwrap()).unwrap();
    assert_eq!(restored.disturbed_at(), Some(300));

    // The fork and its restored snapshot are one timeline; the original is
    // another.
    let forked = run(&mut fork, &inputs, 400);
    assert_eq!(run(&mut restored, &inputs, 400), forked);
    assert_ne!(run(&mut original, &inputs, 400), forked);
}
