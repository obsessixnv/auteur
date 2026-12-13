//! A2. A supported walk and stop. All locomotion must come through a
//! limited internal drive on the same adult as in the force trial.
#[path = "support/shoe.rs"]
mod shoe;
use kernel::{BodyKind, BodyState, Edit, Input, Kernel};
use std::path::Path;

#[derive(Default)]
struct Foot {
    last: Option<BodyState>,
    planted: usize,
    released: f32,
    peak: f32,
    step_count: u32,
    carried: f32,
    slide: f32,
    ground_ticks: usize,
}

// Where a local point on the sole is in the horizontal plane.
fn sole(f: &BodyState, a: f32, b: f32) -> [f32; 2] {
    let [x, y, z, w] = f.rotation;
    [
        f.position[0] + a * (1. - 2. * (y * y + z * z)) - 0.09 * (x * y - z * w)
            + 2. * b * (x * z + y * w),
        f.position[2] + 2. * a * (x * z - y * w) - 0.09 * (y * z + x * w)
            + b * (1. - 2. * (x * x + y * y)),
    ]
}

// Follow the same material point through both poses. As a toe or
// outside edge rolls, the centre of the shoe need not be stationary.
fn skid(first: &BodyState, now: &BodyState) -> f32 {
    let [x, y, z, w] = first.rotation;
    let a = -0.0725 * (x * y + z * w).signum();
    let b = -0.143 * (y * z - x * w).signum();
    let (a, b) = (sole(first, a, b), sole(now, a, b));
    (a[0] - b[0]).hypot(a[1] - b[1])
}

impl Foot {
    fn sample(&mut self, f: &BodyState, down: bool, gap: f32) -> bool {
        if down {
            self.ground_ticks += 1;
            self.planted += 1;
            let mut landing = false;
            if let Some(prev) = self.last {
                self.slide += skid(&prev, f);
            } else if self.peak >= 0.03 && f.position[2] - self.released >= 0.30 {
                self.step_count += 1;
                self.carried += f.position[2] - self.released;
                landing = true;
            }
            self.last = Some(*f);
            self.peak = 0.;
            landing
        } else {
            if let Some(prev) = self.last.take() {
                self.released = prev.position[2];
                self.planted = 0;
            }
            self.peak = self.peak.max(gap);
            false
        }
    }
}

#[test]
fn ten_metres_in_ten_seconds_then_two_seconds_still() {
    let dir = Path::new("../../scenes/body");
    let world = store::load(&dir.join("walk.world")).unwrap();
    let compiled = script::compile(
        &dir.join("stride"),
        &Path::new(env!("CARGO_TARGET_TMPDIR")).join("stride"),
    )
    .unwrap();
    let report = walk(&world, &compiled, true);
    println!("{report}");
}

fn walk(world: &store::World, compiled: &[(String, String)], verbose: bool) -> String {
    let dir = Path::new("../../scenes/body");
    let standing = store::load(&dir.join("brace.world")).unwrap().scene;
    let scene = &world.scene;
    assert_eq!(scene.gravity, [0., -9.81, 0.]);
    assert_eq!(
        scene
            .bodies
            .iter()
            .filter(|b| b.kind == BodyKind::Dynamic)
            .count(),
        13
    );
    for b in scene.bodies.iter().filter(|b| b.kind == BodyKind::Dynamic) {
        let adult = standing.bodies.iter().find(|r| r.id == b.id).unwrap();
        assert_eq!((b.mass, b.shape), (adult.mass, adult.shape));
        assert_eq!(b.linear_velocity, [0.; 3]);
        assert_eq!(b.angular_velocity, [0.; 3]);
        assert_eq!(b.position[2], 0.);
        assert!(b.load.is_none() && b.driven.is_none());
    }
    assert_eq!(scene.joints.len(), standing.joints.len());
    for (a, b) in scene.joints.iter().zip(&standing.joints) {
        assert_eq!(
            (a.id, a.body1, a.body2, a.kind, a.motor),
            (b.id, b.body1, b.body2, b.kind, b.motor)
        );
    }
    let mut rules = script::Rules::load(compiled).unwrap();
    let mut k = Kernel::new(scene);
    k.keep_edits();
    k.watch_contacts();
    let mut trace = kernel::Fnv64::new();
    trace.write_u64(k.state_hash());
    let mut deepest = 0_f32;
    let mut bump = 0_f32;
    let mut watch = judges::Watch::new();
    let mut feet = [Foot::default(), Foot::default()];
    let mut landings = Vec::new();
    let (mut arrived, mut flight, mut run, mut longest) = (0, 0, 0, 0);
    let (mut low, mut up, mut end, mut speed, mut path) = (2_f32, 1_f32, 0_f32, 0_f32, 0_f32);
    let mut other = Vec::new();
    for tick in 1..=780 {
        step(&mut k, &mut rules, world, &mut watch, &mut trace);
        let all = k.bodies();
        let body = |id| all.iter().find(|b| b.id == id).unwrap();
        let torso = body(10);
        let [x, y, z] = body(12).position;
        let [rx, _, rz, _] = torso.rotation;
        low = low.min(torso.position[1]);
        up = up.min(1. - 2. * (rx * rx + rz * rz));
        path = path.max(x.abs());
        if arrived == 0 && z >= 10. {
            arrived = tick;
        }
        if tick > 660 {
            for seg in [10, 12] {
                let b = body(seg);
                let [vx, _, vz] = b.linear_velocity;
                speed = speed.max(vx.hypot(vz));
                end = end.max(b.position[0].hypot(b.position[2] - 10.));
            }
        }
        let contacts = k.touching();
        if other.is_empty() {
            other.extend(
                contacts
                    .iter()
                    .copied()
                    .filter(|&(a, b)| a == 1 && ![22, 32].contains(&b) || b >= 100),
            );
        }
        let mut support = 0;
        for (i, id) in [22, 32].into_iter().enumerate() {
            let gap = k.gap(1, id).unwrap();
            let corner = shoe::sole_height(body(id));
            assert!(corner.is_finite());
            deepest = deepest.max(-corner);
            let down = contacts.contains(&(1, id)) && gap <= judges::TOUCHING;
            if down {
                support += 1;
            }
            if feet[i].sample(body(id), down, gap) {
                landings.push((tick, id));
            }
        }
        if support == 0 {
            flight += 1;
            run += 1;
            longest = longest.max(run);
        } else {
            run = 0;
        }
        let [f, g, h] = k.impulse_on(22, 32).unwrap();
        assert!(f.hypot(g).hypot(h).is_finite());
        bump = bump.max(f.hypot(g).hypot(h));
        if verbose && tick % 60 == 0 {
            println!("{tick} pelvis {x:.3} {y:.3} {z:.3} upright {up:.3} support {support}");
        }
    }
    if verbose {
        println!(
            "10 m at tick {arrived}, low {low:.3}, up {up:.3}, path +/-{path:.3}, end {end:.4} m speed {speed:.4} m/s, airborne {flight} longest {longest}, other contacts {other:?}"
        );
        println!("landings {landings:?}");
        for (i, f) in feet.iter().enumerate() {
            println!(
                "foot {i}: {} strides, airborne travel {:.3} m, contact skid {:.3} m, supported {} ticks, terminal stance {} ticks",
                f.step_count, f.carried, f.slide, f.ground_ticks, f.planted
            );
        }
    }
    let judged = watch.verdicts();
    for v in &judged {
        if !v.pass {
            println!("{v}");
        }
    }
    let [a, b] = &feet;
    let alternations = landings.windows(2).filter(|p| p[0].1 != p[1].1).count();
    let summary = format!(
        "arrived {arrived} low {low:.4} up {up:.4} lane {path:.5} end {end:.5} speed {speed:.5} flight {flight} longest {longest} changes {alternations} steps {} {} carried {:.5} {:.5} skid {:.5} {:.5} down {} {} planted {} {} sink {deepest:.6} bump {bump:.7} hash780 {:016x}",
        a.step_count,
        b.step_count,
        a.carried,
        b.carried,
        a.slide,
        b.slide,
        a.ground_ticks,
        b.ground_ticks,
        a.planted,
        b.planted,
        k.state_hash()
    );
    assert!((1..=600).contains(&arrived), "{summary}");
    assert!(end <= 0.50 && speed < 0.15, "{summary}");
    assert!(low > 1.0 && up > 0.80 && path < 0.50, "{summary}");
    assert!(
        other.is_empty() && flight <= 12 && longest <= 2,
        "{summary} {other:?}"
    );
    assert!(
        landings
            .windows(2)
            .filter(|pair| pair[0].1 != pair[1].1)
            .count()
            >= 16,
        "{summary}"
    );
    for f in &feet {
        assert!(
            f.step_count >= 8 && f.carried >= 8.5 && f.slide <= 1.50,
            "{summary}"
        );
        assert!(f.ground_ticks >= 300 && f.planted >= 120, "{summary}");
    }
    assert_eq!(judged.len(), scene.joints.len());
    assert!(judged.iter().all(|v| v.pass && v.measured == 780));
    if verbose {
        println!(
            "mean to target {:.3} m/s, {} joints measured at every tick, hash {:016x}",
            600. / arrived as f64,
            judged.len(),
            k.state_hash()
        );
    }

    // Only measure the longer stop after all checks at 780. Later
    // support, progress or deceleration cannot rescue a shortfall.
    let mut drift = 0_f32;
    let mut motion = 0_f32;
    for tick in 781..=1380 {
        step(&mut k, &mut rules, world, &mut watch, &mut trace);
        let all = k.bodies();
        let body = |id| all.iter().find(|b| b.id == id).unwrap();
        let contacts = k.touching();
        let [rx, _, rz, _] = body(10).rotation;
        assert!(body(10).position[1] > 1.0 && 1. - 2. * (rx * rx + rz * rz) > 0.80);
        for id in [10, 12] {
            let b = body(id);
            let [x, _, z] = b.position;
            let [vx, _, vz] = b.linear_velocity;
            let distance = x.hypot(z - 10.);
            let speed = vx.hypot(vz);
            assert!(
                distance <= 0.50 && speed < 0.15,
                "tick {tick}, part {id}, {distance} m, {speed} m/s"
            );
            drift = drift.max(distance);
            motion = motion.max(speed);
        }
        assert!(
            !contacts
                .iter()
                .any(|&(a, b)| a == 1 && ![22, 32].contains(&b) || b >= 100)
        );
        for (i, id) in [22, 32].into_iter().enumerate() {
            let gap = k.gap(1, id).unwrap();
            assert!(
                contacts.contains(&(1, id)) && gap <= judges::TOUCHING,
                "foot {id} lifted at {tick}"
            );
            feet[i].sample(body(id), true, gap);
            let corner = shoe::sole_height(body(id));
            assert!(corner.is_finite());
            deepest = deepest.max(-corner);
        }
    }
    assert!(feet.iter().all(|f| f.slide <= 1.50 && f.planted >= 720));
    let judged = watch.verdicts();
    assert_eq!(judged.len(), scene.joints.len());
    assert!(judged.iter().all(|v| v.pass && v.measured == 1380));
    format!(
        "{summary} hold_sink {deepest:.6} hold_error {drift:.5} hold_speed {motion:.5} hash1380 {:016x} trace {:016x}",
        k.state_hash(),
        trace.finish()
    )
}

fn step(
    k: &mut Kernel,
    rules: &mut script::Rules,
    world: &store::World,
    watch: &mut judges::Watch,
    trace: &mut kernel::Fnv64,
) {
    rules.run(k, &Input::default()).unwrap();
    for edit in k.take_edits() {
        assert!(
            matches!(edit, Edit::Motor(..) | Edit::View(_)),
            "unexpected drive {edit:?}"
        );
    }
    k.step(Input::default());
    assert!(k.disturbed_at().is_none());
    watch.observe(k, world);
    trace.write_u64(k.state_hash());
    let scene = &world.scene;
    let tick = k.tick();
    let torques = k.motor_torques();
    assert_eq!(torques.len(), scene.joints.len());
    for ((id, m), joint) in torques.into_iter().zip(&scene.joints) {
        assert_eq!(id, joint.id);
        let limit = joint.motor.unwrap().max_torque;
        assert!(
            m.is_finite() && m.abs() <= limit,
            "drive {id} gave {m} N m at tick {tick}"
        );
    }
}
