//! Night 5 A1. Supply only the current held controls. Score the actual
//! bodies, contact history and joint readings, never a planned footprint.
#[path = "support/helm_measure.rs"]
mod measure;
#[path = "support/shoe.rs"]
mod shoe;
#[path = "support/sole.rs"]
mod sole;

use kernel::{BodyKind, BodyState, ContactMode, Input, Kernel, Shape};
use measure::{Evidence, advance, turn};
use std::path::Path;
use std::sync::{LazyLock, Mutex};

const DIR: &str = "../../scenes/body/helm";
const MINUTE: u64 = 60 * 60;
const RANDOM_TICKS: u64 = 5 * MINUTE;

fn fixture() -> store::World {
    let dir = Path::new(DIR);
    let world = store::load(&dir.join("game.world")).unwrap();
    let trail = store::load(&dir.join("../trail.world")).unwrap();
    let scene = &world.scene;
    assert_eq!(kernel::TICKS_PER_SECOND, 60);
    assert_eq!(scene.contacts, ContactMode::Fresh);
    assert_eq!(scene.gravity, [0., -9.81, 0.]);
    assert_eq!(scene.substeps, trail.scene.substeps);
    assert_eq!(world.joint_tolerance, trail.joint_tolerance);
    assert_eq!(scene.joints.len(), 12);
    assert_eq!(scene.joints, trail.scene.joints);
    for key in ["world.gravity", "world.substeps", "world.contacts"] {
        assert!(world.fixed_by(key).is_some());
    }
    for j in &scene.joints {
        assert!(world.fixed_by(&format!("{}.joint", j.id)).is_some());
    }

    assert_eq!(scene.bodies.len(), 14);
    let floor = &scene.bodies[0];
    assert_eq!((floor.id, floor.kind), (1, BodyKind::Static));
    let Shape::Box([_, h, _]) = floor.shape else {
        panic!("expected one flat floor");
    };
    assert_eq!(floor.position, [0., -h / 2., 0.]);
    assert_eq!(floor.rotation, [0., 0., 0., 1.]);
    for b in &scene.bodies {
        assert!(world.fixed_by(&format!("{}.body", b.id)).is_some());
        assert_eq!(b.linear_velocity, [0.; 3]);
        assert_eq!(b.angular_velocity, [0.; 3]);
        assert!(b.load.is_none() && b.driven.is_none());
        if b.id != 1 {
            assert_eq!(b.kind, BodyKind::Dynamic);
            assert!(trail.scene.bodies.contains(b), "changed body {}", b.id);
        }
    }
    world
}

struct Stream(u32);

impl Stream {
    fn draw(&mut self, bound: u32) -> u32 {
        self.0 = self.0.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
        (self.0 >> 8) % bound
    }

    fn shift(&mut self, world: &mut store::World) -> [i32; 4] {
        let start = std::array::from_fn(|_| self.draw(16_001) as i32 - 8_000);
        let [x, z, fx, fz] = start;
        // Round the authored coordinates to their original millimetres
        // before adding the displacement, as for loading a fresh text file.
        for b in &mut world.scene.bodies {
            let [dx, dz] = if b.id == 1 { [fx, fz] } else { [x, z] };
            for (i, offset) in [(0, dx), (2, dz)] {
                b.position[i] = ((b.position[i] * 1000.).round() + offset as f32) / 1000.;
            }
        }
        for i in 0..=10 {
            for (axis, mm) in [('x', x), ('z', z)] {
                let key = format!("p1_{axis}{i}");
                *world.scene.values.get_mut(&key).unwrap() = f64::from(mm) / 1000.;
            }
        }
        start
    }
}

fn held(actions: &[&str]) -> Input {
    let mut keys = Input::default();
    for &action in actions {
        if !action.is_empty() {
            keys.hold(1, action, 1);
        }
    }
    keys
}

struct Trial<'a> {
    world: &'a store::World,
    k: Kernel,
    rules: script::Rules,
    evidence: Evidence,
}

impl Trial<'_> {
    fn play(&mut self, ticks: u64, keys: Input) {
        let idle = keys.iter().all(|(_, action, _)| action == "slow");
        for _ in 0..ticks {
            self.rules
                .run(&mut self.k, &keys)
                .unwrap_or_else(|e| panic!("input tick {}: {e}", self.k.tick()));
            self.k.step(keys.clone());
            self.evidence.observe(&mut self.k, self.world, idle);
        }
    }

    fn random(&mut self, rng: &mut Stream) -> String {
        let mut changes = 0;
        let mut last_change = None;
        let mut quickest = u64::MAX;
        let mut combinations = 0;
        let mut rests = 0;
        let mut paces = [0; 2];
        let mut response = [0_f32; 4];
        while self.k.tick() < RANDOM_TICKS {
            let start = self.k.tick();
            let ticks = (1 + u64::from(rng.draw(179))).min(RANDOM_TICKS - start);
            let walk = ["", "forward", "back", "forward", "back"][rng.draw(5) as usize];
            let steer = ["", "left", "right", "", ""][rng.draw(5) as usize];
            let slow = rng.draw(3) == 0;
            let keys = held(&[walk, steer, if slow { "slow" } else { "" }]);
            if self.k.last_input() != &keys {
                changes += 1;
                if let Some(last) = last_change.replace(start) {
                    quickest = quickest.min(start - last);
                }
            }
            if !walk.is_empty() {
                paces[slow as usize] += 1;
                combinations += usize::from(!steer.is_empty());
            }
            rests += usize::from(keys.is_empty());
            self.play(ticks, keys);

            // Include curved travel. A long hold leaves a second after
            // the prior swing to measure the response to the new input.
            if ticks >= 120 {
                let a = self.evidence.at(start + 60);
                let b = self.evidence.at(start + ticks);
                match walk {
                    "forward" => response[0] += advance(a, b, a),
                    "back" => response[1] -= advance(a, b, a),
                    _ => {}
                }
                match steer {
                    "left" => response[2] += turn(a, b),
                    "right" => response[3] -= turn(a, b),
                    _ => {}
                }
            }
        }
        assert_eq!(self.k.tick(), RANDOM_TICKS);
        assert!(changes > 0 && quickest <= 6 && combinations > 0 && rests > 0);
        assert!(paces.iter().all(|&n| n > 0));
        self.evidence.check(
            response.iter().all(|&v| v > 0.),
            RANDOM_TICKS,
            "wrong response to sustained control",
        );
        for end in (MINUTE..=RANDOM_TICKS).step_by(MINUTE as usize) {
            self.evidence.check_steps(end - MINUTE, end, false);
        }
        format!(
            "changes {changes} quickest {quickest} combined {combinations} rests {rests} paces {paces:?} response_m_deg {response:.3?}"
        )
    }

    fn release(&mut self, rng: &mut Stream) {
        self.play(180 + u64::from(rng.draw(36)), Input::default());
    }

    fn walk(&mut self, actions: &[&str], ticks: u32, facing: BodyState, target: f32) -> f32 {
        let start = self.k.tick();
        let back = actions.contains(&"back");
        self.play(u64::from(ticks), held(actions));
        let end = self.k.tick();
        let d = advance(self.evidence.at(start), self.evidence.at(end), facing);
        let distance = if back { -d } else { d };
        self.evidence.check(distance >= target, end, "short travel");
        self.evidence.check_steps(start, end, back);
        distance
    }

    fn directed(&mut self, seed: u32, rng: &mut Stream) -> String {
        let initial = self.evidence.at(0);
        let fast = self.walk(&["forward"], 300, initial, 1.);
        self.release(rng);
        let slow = self.walk(&["forward", "slow"], 300, initial, 0.35);
        self.evidence
            .check(fast >= 1.35 * slow, self.k.tick(), "speed ratio");
        self.release(rng);

        let (key, sign) = if seed % 2 == 1 {
            ("left", 1.)
        } else {
            ("right", -1.)
        };
        let from = self.evidence.at(self.k.tick());
        self.play(240 + u64::from(rng.draw(36)), held(&[key]));
        let yaw = turn(from, self.evidence.at(self.k.tick()));
        self.evidence
            .check(yaw * sign >= 45., self.k.tick(), "turn");
        self.release(rng);
        let facing = self.evidence.at(self.k.tick());
        self.evidence.check(
            turn(from, facing) * sign >= 45.,
            self.k.tick(),
            "turn lost after release",
        );

        // Both directions use the same measured heading. Reversing
        // the body and walking forward cannot count as backing up.
        let forward = self.walk(&["forward"], 240 + rng.draw(60), facing, 0.65);
        self.release(rng);
        let back = self.walk(&["back"], 240 + rng.draw(60), facing, 0.65);
        self.release(rng);
        assert_eq!(self.evidence.stops, 5);
        format!("fast {fast:.4} slow {slow:.4} turn {yaw:.2} forward {forward:.4} back {back:.4}")
    }
}

#[derive(Clone, Copy)]
enum Case {
    Random,
    Directed,
}

fn trial(
    case: Case,
    seed: u32,
    mut world: store::World,
    code: &[(String, String)],
) -> (String, bool) {
    let mut rng = Stream(seed);
    let start = rng.shift(&mut world);
    let mut k = Kernel::new(&world.scene);
    k.keep_edits();
    let evidence = Evidence::new(&mut k);
    let mut trial = Trial {
        world: &world,
        k,
        rules: script::Rules::load(code).unwrap(),
        evidence,
    };
    let notes = match case {
        Case::Random => trial.random(&mut rng),
        Case::Directed => trial.directed(seed, &mut rng),
    };
    let (record, pass) = trial.evidence.finish(&mut trial.k, &world);
    (format!("{record} start_mm {start:?} {notes}"), pass)
}

fn check_all(case: Case) {
    // The limit applies across both tests even if libtest runs them in parallel.
    static BATCH: Mutex<()> = Mutex::new(());
    static CODE: LazyLock<Vec<(String, String)>> = LazyLock::new(|| {
        script::compile(
            &Path::new(DIR).join("rules"),
            &Path::new(env!("CARGO_TARGET_TMPDIR")).join("helm"),
        )
        .unwrap()
    });
    let _batch = BATCH.lock().unwrap_or_else(|err| err.into_inner());
    let world = &fixture();
    let code = &*CODE;
    let jobs = std::env::var("AUTEUR_HELM_JOBS").map_or(2, |v| v.parse::<usize>().unwrap());
    assert!((1..=20).contains(&jobs));
    let name = match case {
        Case::Random => "random",
        Case::Directed => "directed",
    };
    let mut failures = vec![];
    let seeds: Vec<_> = (50101..=50120).collect();
    for batch in seeds.chunks(jobs) {
        std::thread::scope(|s| {
            let workers: Vec<_> = batch
                .iter()
                .map(|&seed| s.spawn(move || trial(case, seed, world.clone(), code)))
                .collect();
            for (&seed, worker) in batch.iter().zip(workers) {
                let (record, pass) = worker
                    .join()
                    .unwrap_or_else(|_| ("worker panicked".into(), false));
                println!("{name} seed {seed} {record}");
                if !pass {
                    failures.push(seed);
                }
            }
        });
    }
    println!(
        "{name} passed {} of {}",
        seeds.len() - failures.len(),
        seeds.len()
    );
    assert!(failures.is_empty(), "{name} failed seeds {failures:?}");
}

#[test]
fn five_minutes_of_random_steering() {
    check_all(Case::Random);
}

#[test]
fn two_speeds_turn_reverse_and_stop_on_both_feet() {
    check_all(Case::Directed);
}
