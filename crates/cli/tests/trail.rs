//! A3. The walking rule is blind to these measurements. The contact history,
//! independent course geometry and measured headings establish the route.
use kernel::{BodyKind, BodyState, Edit, Input, Kernel, Shape};
use std::path::Path;

const MARKS: [(f32, f32, f32); 5] = [
    (0.6, 1.03923, 30.),
    (0.6, 3.07923, 0.),
    (-0.171345, 3.998484, -40.),
    (-0.171345, 5.338484, 0.),
    (0.516947, 6.321466, 35.),
];
const RAMP: f32 = 1.4792305;
const TOP: f32 = 2.6392305;
const STEP: f32 = 4.668484;

fn ground(z: f32) -> f32 {
    (z.clamp(RAMP, TOP) - RAMP) * 10_f32.to_radians().tan() + if z >= STEP { 0.15 } else { 0. }
}

fn horizontal(a: &BodyState, b: &BodyState) -> f32 {
    (a.position[0] - b.position[0]).hypot(a.position[2] - b.position[2])
}

fn heading(body: &BodyState) -> f32 {
    let [x, y, z, w] = body.rotation;
    (2. * (w * y + x * z)).atan2(1. - 2. * (x * x + y * y))
}

fn height(body: &BodyState) -> f32 {
    body.position[1] - ground(body.position[2])
}

#[path = "support/sole.rs"]
mod sole;
use sole::skid;

#[derive(Default, Debug)]
struct Walk {
    last: Option<(u64, BodyState)>,
    left: Option<BodyState>,
    peak: f32,
    travel: f32,
    slide: f32,
    count: u32,
    held: [u32; 4],
    step: bool,
    last_board: u64,
}

impl Walk {
    fn observe(&mut self, foot: BodyState, on: Option<u64>, gap: f32) -> bool {
        if let Some(board) = on {
            self.held[board as usize - 1] += 1;
            let mut landing = false;
            if let Some((old, first)) = self.last {
                self.slide += skid(&first, &foot, old);
            } else if let Some(prev) = self.left.take() {
                let d = horizontal(&prev, &foot);
                if self.peak >= 0.025 && d >= 0.14 {
                    self.count += 1;
                    self.travel += d;
                    landing = true;
                    self.step |= self.last_board == 3
                        && board == 4
                        && foot.position[1] - prev.position[1] > 0.10;
                }
            }
            self.peak = 0.;
            self.last_board = board;
            self.last = Some((board, foot));
            landing
        } else {
            if let Some((_, b)) = self.last.take() {
                self.left = Some(b);
            }
            self.peak = self.peak.max(gap);
            false
        }
    }
}

fn along(shift: f32, origin: f32, code: &[(String, String)]) {
    course(shift, origin, false, code);
}

fn course(shift: f32, origin: f32, in_decimal: bool, code: &[(String, String)]) {
    let dir = Path::new("../../scenes/body");
    let mut world = store::load(&dir.join("trail.world")).unwrap();
    let original = store::load(&dir.join("walk.world")).unwrap().scene;
    assert_eq!(
        store::parse(&store::to_text(&world)).unwrap().scene,
        world.scene
    );
    world.scene.bodies[0].position[2] += shift;
    for b in world
        .scene
        .bodies
        .iter_mut()
        .filter(|b| b.kind == BodyKind::Dynamic)
    {
        if in_decimal {
            // Match a shift in the authored file, where the original
            // positions have integer millimetres. Shifting after f32
            // conversion misses the second fall found by the critic.
            let mm = (f64::from(b.position[0]) * 1000.).round();
            b.position[0] = ((mm * 1000. + (f64::from(origin) * 1e6).round()) / 1e6) as f32;
        } else {
            b.position[0] += origin;
        }
    }
    let scene = &world.scene;
    assert_eq!(scene.gravity, [0., -9.81, 0.]);
    let bodies = &scene.bodies;
    assert_eq!(
        bodies
            .iter()
            .filter(|b| b.kind == BodyKind::Dynamic)
            .count(),
        13
    );
    for b in bodies.iter().filter(|b| b.kind == BodyKind::Dynamic) {
        let adult = original.bodies.iter().find(|r| r.id == b.id).unwrap();
        assert_eq!((b.mass, b.shape), (adult.mass, adult.shape));
        assert_eq!(b.linear_velocity, [0.; 3]);
        assert_eq!(b.angular_velocity, [0.; 3]);
        assert!(b.driven.is_none() && b.load.is_none());
        assert_eq!(b.position[2], 0.);
    }
    let board = |id| bodies.iter().find(|b| b.id == id).unwrap();
    for (id, lo, hi) in [
        (1, -2., RAMP),
        (2, RAMP, TOP),
        (3, TOP, STEP),
        (4, STEP, 9.),
    ] {
        let b = board(id);
        assert_eq!(b.kind, BodyKind::Static);
        let Shape::Box([width, h, d]) = b.shape else {
            panic!("missing board")
        };
        let [x, y, z, w] = b.rotation;
        assert!(width >= 6. && y == 0. && z == 0.);
        let angle = 2. * x.atan2(w);
        assert!((angle.to_degrees() - if id == 2 { -10. } else { 0. }).abs() < 1e-4);
        for (f, u) in [(-1., lo), (1., hi)] {
            let end_y = b.position[1] + (h * angle.cos() - f * d * angle.sin()) * 0.5;
            let end_z = b.position[2] + (h * angle.sin() + f * d * angle.cos()) * 0.5;
            let y = if id == 3 && f > 0. {
                ground(STEP) - 0.15
            } else {
                ground(u)
            };
            assert!(
                (end_y - y).abs() < 1e-5
                    && (end_z - u - if id == 1 { shift } else { 0. }).abs() < 1e-5
            );
        }
    }
    let mut limits = std::collections::BTreeMap::new();
    assert_eq!(scene.joints.len(), original.joints.len());
    for (j, ref_j) in scene.joints.iter().zip(&original.joints) {
        assert_eq!(
            (j.id, j.body1, j.body2),
            (ref_j.id, ref_j.body1, ref_j.body2)
        );
        let cap = j
            .motor
            .map(|m| m.max_torque)
            .or_else(|| j.ball_motor.map(|m| m.max_torque))
            .unwrap();
        assert!(cap <= ref_j.motor.unwrap().max_torque);
        limits.insert(j.id, cap);
    }
    let mut k = Kernel::new(scene);
    k.keep_edits();
    let mut rules = script::Rules::load(code).unwrap();
    let mut judges = judges::Watch::new();
    let mut feet = [Walk::default(), Walk::default()];
    let mut events = vec![];
    let mut marks = vec![];
    let mut closest = [f32::INFINITY; 5];
    let mut low = 2_f32;
    let mut upright = 1_f32;
    let (mut flight, mut run, mut longest) = (0, 0, 0);
    let mut invalid = None;
    let mut last_distance = 0_f32;
    let duration =
        (scene.values["ready"] + scene.values["period"] * scene.values["end5"]) as u64 + 150;
    assert!(duration <= 3600);
    println!(
        "floor {shift:+.3} m, start X {origin:+.6} m, decimal {in_decimal}, trial {duration} ticks"
    );
    for tick in 1..=duration {
        rules.run(&mut k, &Input::default()).unwrap();
        for edit in k.take_edits() {
            assert!(
                matches!(edit, Edit::Motor(..) | Edit::BallMotor(..) | Edit::View(_)),
                "unexpected drive {edit:?}"
            );
        }
        k.step(Input::default());
        assert!(k.disturbed_at().is_none());
        let torques = k.motor_torques();
        assert_eq!(torques.len(), limits.len());
        for (id, m) in torques {
            assert!(
                m.is_finite() && m <= limits[&id],
                "tick {tick}: drive {id} gave {m} N m"
            );
        }
        judges.observe(&mut k, &world);
        let bodies = k.bodies();
        let body = |id| bodies.iter().find(|b| b.id == id).unwrap();
        let chest = body(10);
        let pelvis = body(12);
        let [x, _, z] = pelvis.position;
        low = low.min(height(chest));
        let [a, _, c, _] = chest.rotation;
        upright = upright.min(1. - 2. * (a * a + c * c));
        for (i, (mx, mz, yaw)) in MARKS.into_iter().enumerate() {
            if (heading(pelvis).to_degrees() - yaw).abs() < 10.
                && (heading(chest).to_degrees() - yaw).abs() < 10.
            {
                closest[i] = closest[i].min((x - mx).hypot(z - mz));
            }
        }
        if let Some(&(mx, mz, yaw)) = MARKS.get(marks.len()) {
            let distance = (x - mx).hypot(z - mz);
            let actual = heading(pelvis).to_degrees();
            if distance < 0.22
                && (actual - yaw).abs() < 11.
                && (heading(chest).to_degrees() - yaw).abs() < 12.
            {
                marks.push((tick, distance, actual));
                println!(
                    "flag {} at {tick}: {x:.3} {z:.3} distance {distance:.3} m heading {actual:.1} deg",
                    marks.len()
                );
            }
        }
        if tick > duration - 60 {
            last_distance = last_distance.max((x - MARKS[4].0).hypot(z - MARKS[4].1));
        }
        let contacts = k.touching();
        for &(lo, hi) in &contacts {
            if invalid.is_none() && ((lo <= 4 && ![22, 32].contains(&hi)) || hi >= 100) {
                invalid = Some((tick, lo, hi));
            }
        }
        let mut supported = false;
        for (i, id) in [22, 32].into_iter().enumerate() {
            let mut nearest = f32::INFINITY;
            let mut on = None;
            for floor in 1..=4 {
                let gap = k.gap(floor, id).unwrap();
                nearest = nearest.min(gap);
                if contacts.contains(&(floor, id)) && gap <= judges::TOUCHING {
                    on = Some(floor);
                }
            }
            supported |= on.is_some();
            if feet[i].observe(*body(id), on, nearest) {
                events.push(id);
            }
        }
        if supported {
            run = 0;
        } else {
            flight += 1;
            run += 1;
            longest = longest.max(run);
        }
        if tick % 300 == 0 {
            println!(
                "{tick} pelvis {x:.3} {:.3} {z:.3} yaw {:.1}",
                pelvis.position[1],
                heading(pelvis).to_degrees()
            );
        }
    }
    let changes = events.windows(2).filter(|p| p[0] != p[1]).count();
    let verdicts = judges.verdicts();
    println!(
        "low {low:.3} m, up {upright:.3}, changes {changes}, airborne {flight} longest {longest}, other contacts {invalid:?}, last {last_distance:.3} m"
    );
    for f in &feet {
        println!(
            "{} swings, lifted {:.3} m, skid {:.3} m, board ticks {:?}, stepped {}",
            f.count, f.travel, f.slide, f.held, f.step
        );
    }
    for v in &verdicts {
        if !v.pass {
            println!("{v}");
        }
    }
    println!("tick {duration} hash {:016x}", k.state_hash());
    println!("closest while facing each mark {closest:.4?} m");
    assert_eq!(marks.len(), 5);
    assert!(closest.iter().all(|&d| d <= 0.10));
    assert!(low > 1.0 && upright > 0.8 && invalid.is_none() && last_distance < 0.25);
    assert!(flight <= 12 && longest <= 2 && changes >= 16);
    for f in feet {
        assert!(f.count >= 9 && f.travel >= 5.75 && f.slide <= 1.50);
        assert!(f.held.into_iter().all(|n| n > 30) && f.step);
    }
    assert_eq!(verdicts.len(), scene.joints.len());
    assert!(verdicts.iter().all(|v| v.pass && v.measured == duration));
}

#[test]
fn turn_and_walk_over_the_ramp_and_step_to_five_flags() {
    let code = script::compile(
        Path::new("../../scenes/body/trek"),
        &Path::new(env!("CARGO_TARGET_TMPDIR")).join("trail"),
    )
    .unwrap();
    for offset in [0., 0.001, -0.001] {
        along(offset, 0., &code);
    }
    for origin in [0.001, -0.001] {
        along(0., origin, &code);
    }
}

#[test]
fn stay_upright_after_small_changes_in_starting_position() {
    let code = script::compile(
        Path::new("../../scenes/body/trek"),
        &Path::new(env!("CARGO_TARGET_TMPDIR")).join("trail-shifted"),
    )
    .unwrap();
    // Two critic cases, then the turn before the step in a wider sweep.
    along(0., -0.00001, &code);
    course(0., -0.0005, true, &code);
    along(0., 0.0002, &code);
}
