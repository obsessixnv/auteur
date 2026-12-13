//! Direction must move a real character. Do not score a proposed
//! footprint, a target motor angle or a rule's claim to be finished.
use kernel::{BodyKind, BodyState, Edit, Input, Kernel};
use std::path::Path;
use store::timeline::Timeline;

const TICKS: u64 = 660;

fn up(body: BodyState) -> f32 {
    let [x, _, z, _] = body.rotation;
    1. - 2. * (x * x + z * z)
}

fn wrist(arm: BodyState, chest: BodyState) -> f32 {
    arm.position[1] - 0.17 * up(arm) - chest.position[1]
}

fn trial(seed: u32, world: &store::World, rules: &[(String, String)], scratch: &Path) -> bool {
    let mut random = seed;
    let mut draw = |bound: u32| {
        random = random.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
        (random >> 8) % bound
    };
    let side = if seed.is_multiple_of(2) { -1. } else { 1. };
    let gaze = if (seed / 2).is_multiple_of(2) {
        -1.
    } else {
        1.
    };
    let x = side * (0.18 + (draw(201) as f32) / 1000.);
    let z = 1.05 + (draw(371) as f32) / 1000.;
    let y = 1.65 + gaze * (1.05 + (draw(151) as f32) / 1000.);
    let far = z + 3.5 + (draw(2001) as f32) / 1000.;
    let when = 338 + u64::from(draw(45));
    let end = when + 162;
    let sheet = scratch.join(format!("{seed}.timeline"));
    std::fs::write(&sheet,format!(
        "timeline 1\nwalk_to 0 330 1 {x:.3} {z:.3}\nlook_at 285 570 1 {x:.3} {y:.3} {far:.3}\ngesture {when} {end} 1 wave\ntimeline.complete\n"
    )).unwrap();
    let track = Timeline::load(&sheet, &world.scene, &world.sounds).unwrap();
    let mut k = Kernel::new(&world.scene);
    k.keep_edits();
    let mut watch = judges::Watch::new();
    let mut code = script::Rules::load(rules).unwrap();
    let mut worst_stop = 0f32;
    let mut gaze_error = 0f32;
    let mut ray_error = 0f32;
    let mut min_pitch = 1f32;
    let mut highest = -1f32;
    let mut lowest = 2f32;
    let mut straight = 1f32;
    let mut after = 0f32;
    let mut peak_torque = 0f32;
    let mut at_rest = None;
    let mut swings = [0f32; 3];
    for tick in 1..=TICKS {
        let mut input = Input::default();
        track.apply(tick - 1, &mut input);
        code.run(&mut k, &input).unwrap();
        k.step(input);
        for edit in k.take_edits() {
            let allowed = match &edit {
                Edit::Motor(..) | Edit::BallMotor(..) | Edit::View(_) => true,
                Edit::Value(name, v) => {
                    (name.starts_with("p1_") || name == "neck")
                        && world.scene.values.contains_key(name)
                        && v.is_finite()
                }
                _ => false,
            };
            assert!(allowed, "seed {seed} tick {tick} forbidden edit {edit:?}");
        }
        assert_eq!(k.disturbed_at(), None);
        let torques = k.motor_torques();
        assert_eq!(torques.len(), 12);
        for ((id, m), j) in torques.into_iter().zip(&world.scene.joints) {
            assert_eq!(id, j.id);
            let cap = j
                .motor
                .map(|m| m.max_torque)
                .or_else(|| j.ball_motor.map(|m| m.max_torque))
                .unwrap();
            assert!(
                m.is_finite() && m.abs() <= cap,
                "seed {seed} tick {tick} motor {id}"
            );
            peak_torque = peak_torque.max(m.abs() / cap);
        }
        watch.observe(&mut k, world);
        let all = k.bodies();
        let body = |id| *all.iter().find(|b| b.id == id).unwrap();
        let chest = body(10);
        let hip = body(12).position;
        let head = body(11);
        let forearm = body(34);
        let h = wrist(forearm, chest);
        let rest = *at_rest.get_or_insert(h);
        assert!(
            h.is_finite() && hip.iter().all(|n| n.is_finite()) && chest.position[1].is_finite()
        );
        lowest = lowest.min(chest.position[1]);
        straight = straight.min(up(chest));
        if tick >= 330 {
            worst_stop = worst_stop.max((hip[0] - x).hypot(hip[2] - z));
        }
        if (390..=530).contains(&tick) {
            let [a, b, c, d] = head.rotation;
            let pitch = (2. * (b * c - a * d)).asin();
            let [px, py, pz] = head.position;
            let target = (y - py).atan2((x - px).hypot(far - pz));
            assert!(pitch.is_finite() && target.is_finite());
            min_pitch = min_pitch.min(pitch * gaze);
            gaze_error = gaze_error.max((pitch - target).abs());
            // The forward ray of the visor must actually meet the
            // requested direction. Matching altitude alone misses yaw.
            let forward = [
                2. * (a * c + b * d),
                2. * (b * c - a * d),
                1. - 2. * (a * a + b * b),
            ];
            let aim = [x - px, y - py, far - pz];
            let norm = |v: [f32; 3]| v[0].hypot(v[1]).hypot(v[2]);
            let dot = forward.iter().zip(aim).map(|(a, b)| a * b).sum::<f32>();
            let angle = (dot / (norm(forward) * norm(aim))).clamp(-1., 1.).acos();
            assert!(angle.is_finite());
            ray_error = ray_error.max(angle);
        }
        if (when..end).contains(&tick) {
            highest = highest.max(h - rest);
            // Each sample is on a different half cycle of the greeting.
            for (i, s) in swings.iter_mut().enumerate() {
                if tick == when + 57 + 16 * (i as u64) {
                    let [a, b, c, d] = forearm.rotation;
                    *s = 2. * (a * d + b * c);
                }
            }
        }
        if tick >= end + 65 {
            after = after.max((h - rest).abs());
        }
    }
    let joints = watch.verdicts();
    let good = joints.len() == 12 && joints.iter().all(|v| v.pass && v.measured == TICKS);
    let wave = (swings[1] - swings[0]) * (swings[1] - swings[2]) > 0.015;
    let ok = good
        && worst_stop <= 0.25
        && lowest > 1.
        && straight > 0.8
        && min_pitch > 0.1
        && gaze_error < 0.10
        && ray_error < 0.10
        && highest >= 0.35
        && after <= 0.10
        && wave;
    println!(
        "seed {seed} goal {x:.3} {z:.3} height {y:.3} start {when} stop {worst_stop:.4} pitch {min_pitch:.3} error {gaze_error:.3} ray {ray_error:.4} lift {highest:.3} return {after:.3} flick {swings:.2?} chest {lowest:.3} up {straight:.4} max_cap {peak_torque:.4} joints {good} held {ok}"
    );
    if !good {
        for v in joints {
            println!("{v}");
        }
    }
    ok
}

#[test]
fn the_actor_honours_twenty_different_marks_gaze_points_and_waves() {
    let root = Path::new("../../scenes/body/post");
    let world = store::load(&root.join("game.world")).unwrap();
    let plain = store::load(&root.join("../helm/game.world")).unwrap();
    assert_eq!(world.scene.joints, plain.scene.joints);
    assert_eq!(world.joint_tolerance, plain.joint_tolerance);
    for b in &world.scene.bodies {
        if b.kind == BodyKind::Dynamic {
            assert!(plain.scene.bodies.contains(b));
        }
    }
    assert_eq!(
        world
            .scene
            .bodies
            .iter()
            .filter(|b| b.kind == BodyKind::Dynamic)
            .count(),
        13
    );
    let tmp = Path::new(env!("CARGO_TARGET_TMPDIR")).join("story-direction");
    std::fs::create_dir_all(&tmp).unwrap();
    let rules = script::compile(&root.join("rules"), &tmp.join("js")).unwrap();
    let mut errors = vec![];
    for seed in 52101..=52120 {
        if !trial(seed, &world, &rules, &tmp) {
            errors.push(seed);
        }
    }
    println!("held {} of 20, failed seeds {errors:?}", 20 - errors.len());
    assert!(errors.is_empty());
}
