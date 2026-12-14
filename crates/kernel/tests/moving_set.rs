//! Compare a compact replay of moving scenery against individual edits,
//! including sleeping contacts, dynamic bodies and a change of epoch.
use kernel::{BodyPatch, Edit, Input, Kernel, Scene, Snapshot};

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
