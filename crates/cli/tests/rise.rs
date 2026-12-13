//! A4. No knowledge of the recovery phases or chosen joint angles.
//! Time zero is the first tick of the blow, before the fall.
#[path = "support/anchors.rs"]
mod anchors;
use kernel::{BodyKind, Edit, Input, InputLog, Kernel};
use std::path::Path;
const HITS: [(u64, i32); 10] = [
    (72, 430),
    (105, 490),
    (97, 580),
    (66, 450),
    (90, 520),
    (121, 610),
    (114, 470),
    (82, 540),
    (128, 560),
    (79, 505),
];

// Collider distance is zero throughout penetration. Project the whole
// shape on world Y to catch a toe or palm going through the floor.
fn bottom(state: &kernel::BodyState, shape: kernel::Shape) -> f32 {
    let [x, y, z, w] = state.rotation;
    let u = (2. * (x * y + w * z)).abs();
    let v = (1. - 2. * (x * x + z * z)).abs();
    let t = (2. * (y * z - w * x)).abs();
    let below = match shape {
        kernel::Shape::Ball(r) => r,
        kernel::Shape::Box([a, b, c]) => 0.5 * (u * a + v * b + t * c),
        kernel::Shape::Capsule { radius, length } => radius + 0.5 * v * length,
    };
    state.position[1] - below
}

fn trial(
    world: &store::World,
    files: &[(String, String)],
    start: u64,
    force: i32,
    active: bool,
) -> bool {
    let dir = Path::new("../../scenes/body");
    let source = store::load(&dir.join("brace.world")).unwrap();
    let scene = &world.scene;
    assert_eq!(scene.bodies.len(), 14);
    assert_eq!(scene.gravity, [0., -9.81, 0.]);
    assert_eq!(scene.substeps, source.scene.substeps);
    assert_eq!(scene.joints, source.scene.joints);
    assert_eq!(scene.joints.len(), 12);
    assert_eq!(world.joint_tolerance, 0.01);
    for b in &scene.bodies {
        if b.id == 1 {
            assert_eq!(b.kind, BodyKind::Static);
            assert_eq!(b.position, [0., -0.06, 0.]);
            assert_eq!(b.shape, kernel::Shape::Box([8., 0.12, 14.]));
            assert_eq!(b.rotation, [0., 0., 0., 1.]);
        } else {
            assert_eq!(
                b,
                source.scene.bodies.iter().find(|r| r.id == b.id).unwrap()
            );
            assert_eq!(b.load, (b.id == 10).then_some(2));
            assert!(b.driven.is_none());
        }
    }
    let mut k = Kernel::new(scene);
    let mut rules = script::Rules::load(files).unwrap();
    episode(world, &mut k, &mut rules, start, force, active)
}

fn episode(
    world: &store::World,
    k: &mut Kernel,
    rules: &mut script::Rules,
    start: u64,
    force: i32,
    active: bool,
) -> bool {
    let dir = Path::new("../../scenes/body");
    let scene = &world.scene;
    let base = k.tick();
    k.keep_edits();
    let mut judges = judges::Watch::new();
    let recorded = InputLog::load(&dir.join("hit.log")).unwrap();
    let (mut low, mut down, mut first, mut flat, mut latest) = (2.0_f32, 0, None, 0, start);
    let (mut stand, mut impulse, mut hardest, mut free, mut left) = (0, 0, 0_f32, 0, 0_f32);
    let mut limit = 0_f32;
    let mut deep = 0_f32;
    let mut gap = 0_f32;
    let ticks = start + 720;
    for t in 0..ticks {
        let mut input = Input::default();
        if (start..start + 15).contains(&t) {
            input.hold(2, "force_z", force);
        }
        if (start, force) == (90, 520) {
            assert_eq!(input, recorded.at(t));
        }
        impulse += input.value(2, "force_z");
        if active {
            rules.run(k, &input).unwrap();
        }
        for e in k.take_edits() {
            match e {
                Edit::Motor(_, _, _) => assert!(first.is_some(), "premature reaction at {t}"),
                Edit::Value(name, _) => assert_eq!(name, "down"),
                _ => panic!("a recovery may only ask for joint goals, got {e:?}"),
            }
        }
        k.step(input);
        assert_eq!(k.tick(), base + t + 1);
        assert!(k.disturbed_at().is_none());
        let readings = k.motor_torques();
        assert_eq!(readings.len(), 12);
        for (id, m) in readings {
            let cap = scene
                .joints
                .iter()
                .find(|j| j.id == id)
                .unwrap()
                .motor
                .unwrap()
                .max_torque;
            assert!(
                m.is_finite() && m >= 0. && m <= cap,
                "joint {id} gave {m} N m on tick {t}"
            );
            limit = limit.max(m / cap);
        }
        judges.observe(k, world);
        let all = k.bodies();
        let body = |id| all.iter().find(|b| b.id == id).unwrap();
        for joint in &scene.joints {
            gap = gap.max(anchors::separation(
                joint,
                body(joint.body1),
                body(joint.body2),
            ));
        }
        let chest = body(10);
        let y = chest.position[1];
        let [a, _, c, _] = chest.rotation;
        let up = 1. - 2. * (a * a + c * c);
        let speed = chest
            .linear_velocity
            .iter()
            .map(|x| x * x)
            .sum::<f32>()
            .sqrt();
        let contacts = k.touching();
        let mut on = |id| contacts.contains(&(1, id)) && k.gap(1, id).unwrap() <= judges::TOUCHING;
        let soles = on(22) && on(32);
        let upright = soles
            && y > 1.22
            && body(12).position[1] > 0.93
            && body(11).position[1] > 1.58
            && up > 0.96
            && speed < 0.16;
        if t < start {
            if t >= 30 {
                assert!(upright, "must stand first at {t}");
            }
            continue;
        }
        if t < start + 15 {
            hardest = hardest.max(chest.linear_velocity[2]);
        }
        low = low.min(y);
        // Hitting the ground must follow loss of balance. Returning
        // to the same posture at the instant of the blow cannot count.
        if y < 0.30 && up.abs() < 0.38 && on(10) {
            first.get_or_insert(t + 1);
            down += 1;
        }
        if y < 0.30 && up.abs() < 0.38 {
            flat += 1;
        }
        if let Some(at) = first
            && t > at + 36
        {
            // Avian can remember a contact after the hand starts
            // lifting. Require fresh geometric support as well.
            if !contacts.iter().any(|&(a, b)| a == 1 && on(b)) {
                free += 1;
            }
            for part in scene.bodies.iter().filter(|b| b.id != 1) {
                deep = deep.max(-bottom(body(part.id), part.shape));
            }
        }
        if t >= ticks - 60 {
            left = left.max(speed);
        }
        if upright && first.is_some() {
            if stand == 0 {
                latest = t + 1;
            }
            stand += 1;
        } else {
            stand = 0;
        }
    }
    let verdicts = judges.verdicts();
    let all_pass = verdicts.len() == 12 && verdicts.iter().all(|v| v.pass && v.measured == ticks);
    for v in verdicts.iter().filter(|v| !v.pass) {
        println!("hit {force} {v}");
    }
    let recovered = stand >= 120 && latest <= start + 600;
    println!(
        "{force} N, tick {}, contact {:?}, low {low:.3}, down {down}/{flat}, chest vz {hardest:.2}, stand {:?}, final {stand} ticks, peak speed last second {left:.4}, peak fraction {limit:.4}, airborne {free}, worst overlap {deep:.4}, gap {gap:.6}, joints {all_pass}, hash {:016x}",
        base + start,
        first.map(|t| t - start),
        recovered.then_some(latest - start),
        k.state_hash()
    );
    assert_eq!(impulse, force * 15);
    assert!(hardest > 1. && first.is_some_and(|t| t > start + 15 && t < start + 150));
    assert!(low < 0.22 && down >= 15 && flat >= 30);
    if active {
        recovered && all_pass && free == 0 && deep < 0.025 && gap < 0.01
    } else {
        recovered
    }
}

fn run(name: &str) -> (store::World, Vec<(String, String)>) {
    let dir = Path::new("../../scenes/body");
    let world = store::load(&dir.join("rise.world")).unwrap();
    let code = script::compile(
        &dir.join("recover"),
        &Path::new(env!("CARGO_TARGET_TMPDIR")).join(name),
    )
    .unwrap();
    (world, code)
}

#[test]
fn the_blow_alone_puts_the_character_on_the_floor() {
    let (world, files) = run("rise-control");
    assert!(!trial(&world, &files, 90, 520, false));
}

#[test]
fn recover_ten_times_from_distinct_knockdowns() {
    let (world, files) = run("rise");
    let mut pass = 0;
    for (start, force) in HITS {
        pass += usize::from(trial(&world, &files, start, force, true));
    }
    println!("{pass}/10 recoveries");
    assert_eq!(pass, 10);
}

#[test]
fn the_same_character_can_get_up_again_without_resetting_the_world() {
    let (mut world, files) = run("rise-repeat");
    // All ten blows are in the same direction. Extend the runway so
    // we never need to put the figure back at the start.
    let floor = world.scene.bodies.iter_mut().find(|b| b.id == 1).unwrap();
    floor.shape = kernel::Shape::Box([8., 0.12, 34.]);
    let mut k = Kernel::new(&world.scene);
    let mut rules = script::Rules::load(&files).unwrap();
    for (n, (start, force)) in HITS.into_iter().enumerate() {
        assert!(
            episode(&world, &mut k, &mut rules, start, force, true),
            "lost balance on blow {}",
            n + 1
        );
        assert_eq!(k.structure().values["down"], -1.);
        println!(
            "series {} {force} {} {:016x}",
            n + 1,
            k.tick(),
            k.state_hash()
        );
    }
    println!(
        "10/10 recoveries in one world, {} ticks, hash {:016x}",
        k.tick(),
        k.state_hash()
    );
}

#[test]
fn off_centre_hand_contacts_and_harder_blows() {
    // Four misses from two earlier position sweeps, three more from
    // straight-ahead approaches, and the slowest to settle at tick 440.
    // Rotate the initial character, leave the blow in world Z.
    let (source, files) = run("rise-offset");
    for (force, offset, yaw) in [
        (490, 0.85, 0.05_f32),
        (490, 4.7, 0.05),
        (520, 0.85, -0.03),
        (520, 1.9, 0.025),
        (444, 0., 0.),
        (475, 0., 0.),
        (604, 0., 0.),
        (620, 0., 0.),
    ] {
        offset_trial(&source, &files, force, offset, yaw);
    }
}

#[test]
fn original_press_failures_on_both_lengths_of_floor() {
    // All ten misses from the wider grid plus the additional failure
    // exposed by fully straightening the elbow in the first repair.
    let (mut source, files) = run("rise-press");
    for (force, offset, yaw) in [
        (580, 0.8, 0.03),
        (580, 3.2, 0.15),
        (610, 1.6, 0.2),
        (610, 4., 0.105),
        (610, 4.7, 0.2),
    ] {
        offset_trial(&source, &files, force, offset, yaw);
    }
    source
        .scene
        .bodies
        .iter_mut()
        .find(|b| b.id == 1)
        .unwrap()
        .shape = kernel::Shape::Box([8., 0.12, 34.]);
    for (force, offset, yaw) in [
        (450, 9.3, -0.2),
        (610, 2.5, 0.2),
        (610, 6.1, 0.2),
        (610, 7.8, 0.26),
        (610, 9.3, 0.1),
        (610, 9.3, 0.26),
    ] {
        offset_trial(&source, &files, force, offset, yaw);
    }
}

fn offset_trial(
    source: &store::World,
    files: &[(String, String)],
    force: i32,
    offset: f32,
    yaw: f32,
) {
    let mut world = source.clone();
    let (s, c) = yaw.sin_cos();
    let (u, w) = (yaw / 2.).sin_cos();
    for b in world.scene.bodies.iter_mut().filter(|b| b.id != 1) {
        let [x, y, z] = b.position;
        b.position = [c * x + s * z, y, offset + c * z - s * x];
        b.rotation = [0., u, 0., w];
    }
    let mut k = Kernel::new(&world.scene);
    let mut rules = script::Rules::load(files).unwrap();
    println!("initial displacement {offset} m, turn {yaw} rad");
    assert!(
        episode(&world, &mut k, &mut rules, 90, force, true),
        "lost balance at {offset} m and {yaw} rad"
    );
}
