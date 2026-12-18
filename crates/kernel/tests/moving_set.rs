//! Compare a compact replay of moving scenery against individual edits,
//! including sleeping contacts, dynamic bodies and a change of epoch.
use kernel::{BodyPatch, Edit, Input, Kernel, Scene, Shape, Snapshot};

#[test]
fn static_props_keep_their_poses_when_contacts_return() {
    let id = |i: u64| 17 + (i << 35);
    let mut text = "gravity 0 -9.81 0\nvalue cursor 0\n".to_string();
    for i in 0..96 {
        text += &format!("body {} static box 1 1 1 collision off\n", id(i));
    }
    let scene = Scene::parse(&text).unwrap();
    let mut props = Kernel::with_epoch_ticks(&scene, 5);
    let mut general = Kernel::with_epoch_ticks(&scene, 5);
    props.keep_edits();
    for frame in 0..12 {
        let mut edits = Vec::new();
        for i in (0..96).rev() {
            let pose = BodyPatch {
                position: Some([i as f32 * 2., frame as f32 * 0.125, 0.]),
                rotation: (i % 3 == 0).then_some([0., 1., 0., 0.]),
                ..Default::default()
            };
            edits.push(Edit::Set(id(i), pose));
        }
        edits.push(Edit::Value("cursor".into(), frame as f64));
        edits.push(Edit::Set(
            id(0),
            BodyPatch {
                position: Some([0.; 3]),
                ..Default::default()
            },
        ));
        edits.push(Edit::Set(
            id(1),
            BodyPatch {
                rotation: Some([1., 0., 0., 0.]),
                ..Default::default()
            },
        ));
        if frame == 3 {
            let old = props.snapshot();
            let mut failed = edits.clone();
            failed.push(Edit::Set(
                id(97),
                BodyPatch {
                    position: Some([0.; 3]),
                    ..Default::default()
                },
            ));
            assert!(props.apply(&failed).is_err());
            assert_eq!(props.snapshot(), old);
            assert!(props.take_edits().is_empty());
        }
        props.apply(&edits).unwrap();
        assert_eq!(props.disturbed_at(), Some(props.tick()));
        assert_eq!(props.take_edits(), edits);
        // Reasserting the same gravity forces the full transaction and wake.
        edits.push(Edit::Gravity(scene.gravity));
        general.apply(&edits).unwrap();
        assert_eq!(props.world(), general.world());
        let mut restored = props.checkpoint().restore().unwrap();
        for game in [&mut props, &mut general, &mut restored] {
            game.step(Input::default());
        }
        assert_eq!(props.state_hash(), general.state_hash());
        assert_eq!(props.state_hash(), restored.state_hash());
        assert_eq!(props.bodies(), general.bodies());
    }
    // Make the platform physical, drop a ball on it, then remove its support.
    let ball = Scene::parse("body 8 dynamic ball 0.25 at 0 2 0\n")
        .unwrap()
        .bodies
        .remove(0);
    for game in [&mut props, &mut general] {
        game.apply(&[
            Edit::Set(
                id(0),
                BodyPatch {
                    collision: Some(true),
                    ..Default::default()
                },
            ),
            Edit::Body(ball.clone()),
        ])
        .unwrap();
    }
    for tick in 0..240 {
        for game in [&mut props, &mut general] {
            if tick == 160 {
                assert!((game.bodies()[0].position[1] - 0.75).abs() < 0.05);
                game.apply(&[Edit::Set(
                    id(0),
                    BodyPatch {
                        position: Some([10., 0., 0.]),
                        ..Default::default()
                    },
                )])
                .unwrap();
            }
            game.step(Input::default());
        }
        assert_eq!(
            props.state_hash(),
            general.state_hash(),
            "physical tick {tick}"
        );
    }
    assert!(props.bodies()[0].position[1] < -1.);
}

#[test]
fn moving_sets_restore_exactly_without_hiding_invalid_edits() {
    let mut cases = 0;
    for seed in 93001_u64..93025 {
        let n = 4 + seed % 9;
        let mut scene = String::from("gravity 0 -9.81 0\nvalue cursor 0\n");
        for i in 1..=n {
            scene += &format!("body {i} static box 1.95 1 4 at {} -0.5 0\n", 2 * i);
            scene += &format!(
                "body {} dynamic ball 0.3 at {} 0.35 0 driven .002\n",
                i + n,
                2 * i
            );
        }
        let epoch = if seed % 2 == 0 { 53 } else { 0 };
        let mut individual = Kernel::with_epoch_ticks(&Scene::parse(&scene).unwrap(), epoch);
        for _ in 0..(110 + seed % 20) {
            individual.step(Input::default());
        }
        let mut rng = seed;
        let mut sample = || {
            rng = rng.wrapping_mul(6364136223846793005).wrapping_add(1);
            ((rng >> 48) as f32 - 32768.) / 32768.
        };
        for t in 0..=7 {
            let item = |id, x, y| {
                Edit::Set(
                    id,
                    BodyPatch {
                        position: Some([x, y, 0.]),
                        rotation: (id % 3 == 0).then_some([0., 1., 0., 0.]),
                        ..Default::default()
                    },
                )
            };
            for id in 1..=n {
                let x = 2. * id as f32 + 0.03 * sample();
                let y = -0.5 + 0.02 * sample();
                individual.apply(&[item(id, x, y)]).unwrap();
            }
            // Repeated ID, decreasing ID, and a non-pose edit split runs.
            individual.apply(&[item(n, 2. * n as f32, -0.48)]).unwrap();
            individual.apply(&[item(1, 2., -0.51)]).unwrap();
            individual
                .apply(&[Edit::Value("cursor".into(), t as f64)])
                .unwrap();
            for id in n + 1..=n + 2 {
                individual
                    .apply(&[item(id, 2. * (id - n) as f32, 0.32 + 0.01 * sample())])
                    .unwrap();
            }
            if t < 7 {
                individual.step(Input::xyz(t - 4, 0, (seed % 3) as i32 - 1));
            }
        }
        let original = individual.snapshot().to_text();
        let mut snap = Snapshot::parse(&original).unwrap();
        let mut replay = Kernel::restore(&snap).unwrap();
        assert_eq!(original, replay.snapshot().to_text());
        for tick in 0..=60 {
            assert_eq!(
                individual.state_hash(),
                replay.state_hash(),
                "seed {seed} +{tick}"
            );
            assert_eq!(individual.bodies(), replay.bodies());
            let input = Input::xyz(1, 0, (sample() * 4.) as i32);
            individual.step(input.clone());
            replay.step(input);
            cases += 1;
        }
        let last = snap.replay.len();
        let bad = |kg| {
            (
                last,
                Edit::Set(
                    n,
                    BodyPatch {
                        mass: Some(Some(kg)),
                        position: Some([1., 2., 3.]),
                        ..Default::default()
                    },
                ),
            )
        };
        snap.edits.extend([bad(-1.), bad(1.)]);
        assert!(
            Kernel::restore(&snap)
                .err()
                .unwrap()
                .to_string()
                .contains("positive")
        );
        snap.edits.truncate(snap.edits.len() - 2);
        snap.edits.push((
            last,
            Edit::Set(
                2 * n + 1,
                BodyPatch {
                    position: Some([0.; 3]),
                    ..Default::default()
                },
            ),
        ));
        assert!(
            Kernel::restore(&snap)
                .err()
                .unwrap()
                .to_string()
                .contains("no body")
        );
    }
    println!(
        "24 moving sets matched individual edits at {cases} ticks. All 48 malformed replays refused."
    );
}

#[test]
fn large_transactions_follow_stable_ids_through_replacement_and_rejection() {
    // Sparse IDs and mixed archetypes force a different query order.
    let id = |i: u64| 1 + (i << 33);
    let mut text = "gravity 0 0 0\nvalue cursor 0\n".to_string();
    for i in 0..96 {
        let kind = if i % 3 == 0 { "dynamic" } else { "static" };
        text += &format!("body {} {kind} ball .2 at {} 0 0\n", id(i), i * 2);
    }
    let scene = Scene::parse(&text).unwrap();
    let mut batch = Kernel::new(&scene);
    let mut individual = Kernel::new(&scene);
    let set = |i, height| {
        Edit::Set(
            id(i),
            BodyPatch {
                position: Some([(i * 2) as f32, height, 0.]),
                ..Default::default()
            },
        )
    };
    let patches = |height| (0..96).rev().map(|i| set(i, height)).collect::<Vec<_>>();
    let before = batch.snapshot().to_text();
    for invalid in [
        set(106, 0.),
        Edit::Set(
            id(9),
            BodyPatch {
                mass: Some(Some(-1.)),
                ..Default::default()
            },
        ),
        Edit::Body(scene.bodies[2].clone()),
    ] {
        let mut edits = patches(2.);
        edits.push(invalid);
        assert!(batch.apply(&edits).is_err());
        assert_eq!(batch.snapshot().to_text(), before);
        assert_eq!(batch.bodies(), individual.bodies());
    }

    let mut mixed = patches(1.);
    mixed.insert(7, Edit::Value("cursor".into(), 9.));
    mixed.insert(
        18,
        Edit::Set(
            id(5),
            BodyPatch {
                shape: Some(Shape::Box([0.6; 3])),
                ..Default::default()
            },
        ),
    );
    mixed.push(set(5, 2.));
    mixed.push(set(5, 3.));
    let mut changes = patches(4.);
    changes.push(Edit::Remove(id(5)));
    changes.push(Edit::Body(scene.bodies[5].clone()));
    changes.push(set(5, 5.));
    for edits in [mixed, changes, patches(6.)] {
        batch.apply(&edits).unwrap();
        for edit in &edits {
            individual.apply(std::slice::from_ref(edit)).unwrap();
        }
        let snapshot = Snapshot::parse(&batch.snapshot().to_text()).unwrap();
        let mut restored = Kernel::restore(&snapshot).unwrap();
        for _ in 0..4 {
            assert_eq!(batch.bodies(), individual.bodies());
            assert_eq!(batch.state_hash(), individual.state_hash());
            assert_eq!(batch.state_hash(), restored.state_hash());
            batch.step(Input::default());
            individual.step(Input::default());
            restored.step(Input::default());
        }
    }
}
