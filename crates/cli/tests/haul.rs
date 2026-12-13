//! A5. A carrier earns credit through motion and measured upward force.
//! The trial never uses named values, controller state or a self-reported win.
#[path = "support/anchors.rs"]
mod anchors;
#[path = "support/shoe.rs"]
mod shoe;
use shoe::sole_height;
#[path = "support/sole.rs"]
mod sole;
use kernel::{BodyKind, BodyState, Edit, Input, Kernel, Shape};
use std::collections::{BTreeMap, VecDeque};
use std::fmt::Write;
use std::path::Path;

const START: u64 = 300;
const END: u64 = 2340;
const LAST: u64 = 2910;
const BOX: u64 = 4;
const TABLE: f32 = 1.075;
const REST: f32 = TABLE + 0.115;

fn up(b: &BodyState) -> f32 {
    let [x, _, z, _] = b.rotation;
    1. - 2. * (x * x + z * z)
}

fn norm([x, y, z]: [f32; 3]) -> f32 {
    x.hypot(y).hypot(z)
}

#[derive(Default)]
struct Foot {
    last: Option<BodyState>,
    left: Option<f32>,
    peak: f32,
    steps: usize,
    lifted: f32,
    slip: f32,
}

impl Foot {
    fn sample(&mut self, foot: BodyState, on: bool, gap: f32, walking: bool) -> bool {
        if on {
            if let Some(last) = self.last {
                self.slip += sole::skid(&last, &foot, 1);
            }
            self.last = Some(foot);
            let across = self
                .left
                .take()
                .map_or(0., |start| foot.position[2] - start);
            let swing = walking && across >= 0.14 && self.peak >= 0.025;
            if swing {
                self.lifted += across;
                self.steps += 1;
            }
            self.peak = 0.;
            swing
        } else {
            if let Some(prev) = self.last.take() {
                self.left = Some(prev.position[2]);
            }
            self.peak = self.peak.max(gap);
            false
        }
    }
}

#[derive(Default)]
struct Carrier {
    feet: [Foot; 2],
    air: u64,
    consecutive: u64,
    longest: u64,
    landings: Vec<usize>,
    forearms: [f64; 2],
    loads: VecDeque<f32>,
    total: f64,
    walk_start: f32,
    walk_end: f32,
    final_position: f32,
    least: Option<f32>,
    highest: f32,
}

impl Carrier {
    fn pressure(&mut self, k: &Kernel, base: u64) {
        // Count forces in both directions. A downward push subtracts.
        let mut force = 0.;
        for (i, id) in [24, 34].into_iter().enumerate() {
            let forearm = k.impulse_on(BOX, base + id).unwrap()[1] * 60.;
            self.forearms[i] += f64::from(forearm);
            force += forearm + k.impulse_on(BOX, base + id - 1).unwrap()[1] * 60.;
        }
        self.total += f64::from(force);
        self.loads.push_back(force);
        if self.loads.len() == 30 {
            let mean = self.loads.iter().sum::<f32>() / 30.;
            self.least = Some(self.least.unwrap_or(mean).min(mean));
            self.highest = self.highest.max(mean);
            self.loads.pop_front();
        }
    }

    fn walk(&mut self, k: &mut Kernel, all: &[BodyState], base: u64, contacts: &[(u64, u64)]) {
        let t = k.tick();
        let walking = (START..=END).contains(&t);
        let body = |id| all.iter().find(|b| b.id == id + base).unwrap();
        let chest = body(10);
        let z = body(12).position[2];
        assert!(
            up(chest) > 0.85 && chest.position[1] > 1.,
            "tick {t} body {base} fell {chest:?}"
        );
        if t == START {
            self.walk_start = z;
        }
        if t == END {
            self.walk_end = z;
        }
        if t == LAST {
            self.final_position = z;
        }
        let mut standing = false;
        for (i, id) in [22, 32].into_iter().enumerate() {
            let foot = body(id);
            let gap = k.gap(1, foot.id).unwrap();
            let support = contacts.contains(&(1, foot.id)) && gap <= judges::TOUCHING;
            standing |= support;
            if self.feet[i].sample(*foot, support, gap, walking) {
                self.landings.push(i);
            }
        }
        if standing {
            self.consecutive = 0;
        } else {
            self.air += 1;
            self.consecutive += 1;
            self.longest = self.longest.max(self.consecutive);
        }
        if walking {
            self.pressure(k, base);
        }
    }

    fn check(&self, share: f32, record: &mut String) {
        let ticks = (END - START + 1) as f64;
        let hands = self.forearms.map(|p| (p / ticks) as f32);
        let mean = (self.total / ticks) as f32;
        let low = self.least.unwrap();
        let d = self.walk_end - self.walk_start;
        let steps = self.landings.windows(2).filter(|s| s[0] != s[1]).count();
        writeln!(
            record,
            "pelvis {d:.3} m, {} alternations, {} ticks airborne, longest {}, stepped back {:.3} m",
            steps,
            self.air,
            self.longest,
            self.walk_end - self.final_position
        )
        .unwrap();
        writeln!(record,
            "load {mean:.2} N of {share:.2} N, forearms {hands:.2?} N, rolling 30 ticks {low:.2}..{:.2} N",
            self.highest
        ).unwrap();
        for f in &self.feet {
            writeln!(
                record,
                "{} steps, carried through air {:.3} m, contact skid {:.3} m",
                f.steps, f.lifted, f.slip
            )
            .unwrap();
        }
        assert!(d >= 10. && self.walk_end - self.final_position >= 0.05);
        assert!(self.air <= 12 && self.longest <= 2 && steps >= 28);
        assert!(low >= 0.6 * share && mean >= 0.8 * share);
        assert!(hands.iter().all(|&n| n >= 0.10 * share));
        assert!(hands[0] + hands[1] >= 0.80 * share);
        for f in &self.feet {
            assert!(f.steps >= 15 && f.lifted >= 8.5 && f.slip <= 1.50);
        }
    }
}

fn fixture(world: &store::World, bases: &[u64], kg: f32) -> BTreeMap<u64, f32> {
    let s = &world.scene;
    assert_eq!(s.contacts, kernel::ContactMode::Fresh);
    assert_eq!(
        world.fixed_by("world.contacts").as_deref(),
        Some("fixed by 80")
    );
    let adult = store::load(Path::new("../../scenes/body/trail.world"))
        .unwrap()
        .scene;
    assert_eq!(s.gravity, [0., -9.81, 0.]);
    assert_eq!(s.substeps, adult.substeps);
    assert_eq!(s.bodies.len(), 4 + bases.len() * 16);
    assert_eq!(s.joints.len(), 12 * bases.len());
    assert_eq!(world.joint_tolerance, 0.01);
    let at = |id| s.bodies.iter().find(|b| b.id == id).unwrap();
    let cargo = at(BOX);
    assert_eq!(cargo.mass, Some(kg));
    assert_eq!(cargo.kind, BodyKind::Dynamic);
    assert_eq!(cargo.position, [0., REST, 0.322]);
    assert_eq!(
        cargo.shape,
        Shape::Box([if kg == 5. { 1.24 } else { 2.23 }, 0.23, 0.256])
    );
    for b in &s.bodies {
        assert_eq!(b.linear_velocity, [0.; 3]);
        assert_eq!(b.angular_velocity, [0.; 3]);
        assert_eq!(b.rotation, [0., 0., 0., 1.]);
        assert!(b.load.is_none() && b.driven.is_none());
        if b.id != BOX && (b.id < 10 || b.id == 71) {
            assert_eq!(b.kind, BodyKind::Static);
        }
    }
    for id in [2, 3] {
        assert_eq!(at(id).shape, Shape::Box([0.105, TABLE, 0.3]));
        assert_eq!(at(id).position[1], TABLE / 2.);
        assert_eq!(at(id).position[2], 0.322);
        assert!(at(id).position[0].abs() >= 0.55);
    }
    assert_eq!(at(1).shape, Shape::Box([6., 0.12, 16.]));
    assert_eq!(at(1).position[1], -0.06);
    let mut limits = BTreeMap::new();
    for &base in bases {
        let offset = if kg == 5. {
            0.
        } else if base == 0 {
            -0.495
        } else {
            0.495
        };
        let top = at(if base == 0 { 5 } else { 8 });
        assert_eq!(top.shape, Shape::Box([0.32, 0.065, 0.48]));
        assert_eq!(top.position, [offset, 1.0425, 11.]);
        for b in adult.bodies.iter().filter(|b| b.kind == BodyKind::Dynamic) {
            let actual = at(base + b.id);
            assert_eq!(actual.kind, b.kind);
            assert_eq!((actual.mass, actual.shape), (b.mass, b.shape));
            let [x, y, z] = b.position;
            assert_eq!([actual.position[1], actual.position[2]], [y, z]);
            assert!((actual.position[0] - x - offset).abs() < 1e-6);
        }
        for reference in &adult.joints {
            let mut j = reference.clone();
            j.id += base;
            j.body1 += base;
            j.body2 += base;
            assert!(s.joints.contains(&j));
            limits.insert(
                j.id,
                j.motor
                    .map(|m| m.max_torque)
                    .or_else(|| j.ball_motor.map(|m| m.max_torque))
                    .unwrap(),
            );
        }
    }
    limits
}

fn run(world: &store::World, bases: &[u64], kg: f32, code: &[(String, String)]) {
    print!("{}", run_at(world, bases, kg, code, 0));
}

fn run_at(
    original: &store::World,
    bases: &[u64],
    kg: f32,
    code: &[(String, String)],
    half_mm: i32,
) -> String {
    let mut record = String::new();
    // Check the authored scene before moving only the crate. Round the
    // complete decimal coordinate once, just as a world reader would.
    let limits = fixture(original, bases, kg);
    let mut shifted = original.clone();
    assert!(half_mm.abs() + 256 <= 300, "overhang on the rack");
    let rest_z = (644 + half_mm) as f32 / 2000.;
    let cargo = shifted
        .scene
        .bodies
        .iter_mut()
        .find(|b| b.id == BOX)
        .unwrap();
    if half_mm == 0 {
        assert_eq!(cargo.position[2], rest_z);
    } else {
        cargo.position[2] = rest_z;
    }
    let world = &shifted;
    let mut k = Kernel::new(&world.scene);
    k.watch_contacts();
    k.keep_edits();
    let mut trace = kernel::Fnv64::new();
    trace.write_u64(k.state_hash());
    let mut rules = script::Rules::load(code).unwrap();
    let mut carriers: Vec<_> = bases.iter().map(|_| Carrier::default()).collect();
    let mut judges = judges::Watch::new();
    let mut last_velocity = [0.; 3];
    let mut lift = 0_f32;
    let mut lowest = 2_f32;
    let mut start = 0_f32;
    let mut end = 0_f32;
    let mut momentum_error = 0_f32;
    let mut worst_gap = 0_f32;
    let mut first_set = None;
    let mut final_gap = 1_f32;
    let mut first_other = None;
    let mut peak_torque = BTreeMap::new();
    let tables: &[u64] = if kg == 5. { &[5] } else { &[5, 8] };
    let mut elevated = 0;
    let mut sole = 1_f32;
    let mut bump = 0_f32;
    for tick in 1..=LAST {
        let walking = (START..=END).contains(&tick);
        rules.run(&mut k, &Input::default()).unwrap();
        for edit in k.take_edits() {
            assert!(
                matches!(edit, Edit::Motor(..) | Edit::BallMotor(..) | Edit::View(_)),
                "unexpected drive {edit:?}"
            );
        }
        k.step(Input::default());
        trace.write_u64(k.state_hash());
        assert_eq!(k.disturbed_at(), None);
        let torques = k.motor_torques();
        assert_eq!(torques.len(), limits.len());
        for (id, m) in torques {
            assert!(
                m.is_finite() && m.abs() <= limits[&id],
                "tick {tick}: drive {id} gave {m} N m"
            );
            let peak = peak_torque.entry(id % 100).or_insert(0_f32);
            *peak = peak.max(m.abs());
        }
        judges.observe(&mut k, world);
        let all = k.bodies();
        let body = |id| all.iter().find(|b| b.id == id).unwrap();
        for j in &world.scene.joints {
            let gap = anchors::separation(j, body(j.body1), body(j.body2));
            assert!(gap.is_finite());
            worst_gap = worst_gap.max(gap);
        }
        let contacts = k.touching();
        let b = body(BOX);
        let [x, y, z] = b.position;
        assert!(
            b.position
                .iter()
                .chain(&b.rotation)
                .chain(&b.linear_velocity)
                .all(|v| v.is_finite())
        );
        if tick == START {
            start = z;
        }
        if tick == END {
            end = z;
        }
        for &(lo, hi) in &contacts {
            let allowed = if lo == 1 {
                matches!(hi % 100, 22 | 32)
            } else if hi == BOX {
                matches!(lo, 2 | 3) && tick < START
            } else if lo == BOX {
                (tables.contains(&hi) && tick > END)
                    || (matches!(hi % 100, 23 | 24 | 33 | 34) && tick > 60 && tick <= LAST - 60)
            } else {
                lo >= 10 && lo != 71 && hi != 71 && lo / 100 == hi / 100
            };
            // Speculative broad contacts can precede physical support.
            if !allowed && first_other.is_none() {
                let p = k.impulse_on(hi, lo).unwrap();
                let gap = k.gap(lo, hi).unwrap();
                if gap <= judges::TOUCHING || norm(p) > 1e-6 {
                    first_other = Some((tick, lo, hi, gap, p));
                }
            }
        }
        if tick <= 60 {
            assert!((y - REST).abs() < 0.001 && (z - rest_z).abs() < 0.001);
            for rack in [2, 3] {
                assert!(contacts.contains(&(rack, BOX)) && k.gap(rack, BOX).unwrap() <= 0.001);
            }
            for &base in bases {
                for arm in [23, 24, 33, 34] {
                    assert!(k.gap(base + arm, BOX).unwrap() > 0.10);
                }
            }
        }
        if tick <= START {
            lift = lift.max(y - REST);
        }
        if walking {
            lowest = lowest.min(y);
            assert!(up(b) > 0.97, "crate tipped at tick {tick}");
            let mut residual = b.linear_velocity;
            for i in 0..3 {
                residual[i] =
                    kg * (residual[i] - last_velocity[i] + if i == 1 { 9.81 / 60. } else { 0. });
            }
            for &base in bases {
                for arm in [23, 24, 33, 34] {
                    for (r, impulse) in residual
                        .iter_mut()
                        .zip(k.impulse_on(BOX, base + arm).unwrap())
                    {
                        *r -= impulse;
                    }
                }
            }
            let error = norm(residual);
            assert!(error.is_finite());
            momentum_error = momentum_error.max(error);
            elevated += 1;
        }
        if first_set.is_none()
            && tables
                .iter()
                .any(|&table| k.impulse_on(BOX, table).unwrap()[1] > 1e-5)
        {
            first_set = Some((tick, norm(last_velocity), x, y, z));
        }
        last_velocity = b.linear_velocity;
        if tick > LAST - 60 {
            for &table in tables {
                assert!(
                    contacts.contains(&(BOX, table)) && k.gap(BOX, table).unwrap() <= 0.001,
                    "lost the table at tick {tick}"
                );
            }
            assert!(
                x.abs() <= 0.15
                    && (z - 11.).abs() <= 0.20
                    && (y - REST).abs() <= 0.001
                    && up(b) >= 0.999
            );
            assert!(norm(b.linear_velocity) < 0.01 && norm(b.angular_velocity) < 0.02);
            for part in all.iter().filter(|p| p.id >= 10 && p.id != 71) {
                final_gap = final_gap.min(k.gap(part.id, BOX).unwrap());
            }
        }
        for (&base, carrier) in bases.iter().zip(&mut carriers) {
            carrier.walk(&mut k, &all, base, &contacts);
            let left = body(base + 22);
            let right = body(base + 32);
            let corner = sole_height(left).min(sole_height(right));
            let hit = norm(k.impulse_on(left.id, right.id).unwrap());
            assert!(
                corner >= -0.01,
                "tick {tick}: carrier {base} shoe below floor {corner} m"
            );
            assert!(
                hit <= 0.0001,
                "tick {tick}: carrier {base} shoes collided {hit} N s"
            );
            sole = sole.min(corner);
            bump = bump.max(hit);
        }
        if [1, START, 900, 1500, END, LAST].contains(&tick) {
            writeln!(record, "{tick:4} box {x:.4} {y:.4} {z:.4}").unwrap();
        }
    }
    let (release, speed, x, y, z) = first_set.expect("no measured table support");
    let distance = end - start;
    writeln!(
        record,
        "{elevated} ticks, rise {lift:.4} m, min rise in transit {:.4} m, advance {distance:.4} m",
        lowest - REST
    )
    .unwrap();
    writeln!(record,
        "first table impulse {release} at {speed:.4} m/s, {x:.4} {y:.4} {z:.4}, final clearance {final_gap:.4} m"
    ).unwrap();
    writeln!(record,
        "other contacts {first_other:?}, max momentum residual {momentum_error:.6} N s, anchor gap {worst_gap:.5} m"
    ).unwrap();
    writeln!(record, "peak motor readings in N m {peak_torque:.2?}").unwrap();
    writeln!(record, "tick {LAST} hash {:016x}", k.state_hash()).unwrap();
    writeln!(record, "ticks 0..={LAST} digest {:016x}", trace.finish()).unwrap();
    writeln!(
        record,
        "lowest shoe corner {sole:.6} m, peak shoe collision {bump:.7} N s"
    )
    .unwrap();
    let verdicts = judges.verdicts();
    for v in &verdicts {
        if !v.pass {
            writeln!(record, "{v}").unwrap();
        }
    }
    let mut supported = 0_f64;
    for carrier in &carriers {
        carrier.check(kg * 9.81 / bases.len() as f32, &mut record);
        supported += carrier.total;
    }
    assert_eq!(elevated, END - START + 1);
    assert!((supported / (elevated as f64) - (kg * 9.81) as f64).abs() < 0.2);
    assert!(release > END && release < LAST - 120 && speed <= 0.35 && final_gap >= 0.10);
    assert!(distance >= 10. && lift >= 0.10 && lowest >= REST + 0.05);
    assert!(momentum_error < 0.003 && worst_gap <= 0.01 && first_other.is_none());
    assert_eq!(verdicts.len(), limits.len());
    assert!(verdicts.iter().all(|v| v.pass && v.measured == LAST));
    record
}

fn load(name: &str) -> store::World {
    store::load(&Path::new("../../scenes/body").join(format!("{name}.world"))).unwrap()
}

fn compile(work: &str) -> Vec<(String, String)> {
    script::compile(
        Path::new("../../scenes/body/haul"),
        &Path::new(env!("CARGO_TARGET_TMPDIR")).join(work),
    )
    .unwrap()
}

#[test]
fn the_team_lift_needs_both_people() {
    let code = compile("heavy");
    let world = load("tandem");
    for base in [0, 100] {
        let mut rules = script::Rules::load(&code).unwrap();
        let mut k = Kernel::new(&world.scene);
        let mut best = 0_f32;
        for _ in 1..=START {
            rules.run(&mut k, &Input::default()).unwrap();
            let neutral = [53, 54, 63, 64].map(|id| Edit::Motor(base + id, 0., 0.));
            k.apply(&neutral).unwrap();
            k.step(Input::default());
            let b = k.bodies().into_iter().find(|b| b.id == BOX).unwrap();
            if up(&b) > 0.97 && k.gap(BOX, 2).unwrap() > 0.05 && k.gap(BOX, 3).unwrap() > 0.05 {
                best = best.max(b.position[1] - REST);
            }
        }
        println!("carrier {base} arms neutral, best level lift clear of both supports {best:.4} m");
        assert!(best < 0.10);
    }
}

#[test]
fn pick_up_walk_ten_metres_share_the_load_and_set_it_down() {
    let code = compile("carry");
    for shift in [0., 0.001, -0.001] {
        for (name, kg, bases) in [("parcel", 5., &[0][..]), ("tandem", 20., &[0, 100][..])] {
            let mut world = load(name);
            world.scene.bodies[0].position[2] += shift;
            println!("\n{name}, {kg} kg, floor shift {shift:+.3} m");
            run(&world, bases, kg, &code);
        }
    }
}

#[test]
fn the_box_can_start_off_centre_on_its_rack() {
    let code = compile("rack");
    // Keep the critic's two starts, both edges, the near-side case and
    // the three mid-rack drops seen while testing the shorter lane.
    let mut offsets = vec![11, 20, -20, 22, -22, -6, 6, 17];
    if std::env::var_os("AUTEUR_SWEEP_RACK").is_some() {
        // Add every remaining integer millimetre including the centre.
        for mm in -22..=22 {
            if !offsets.contains(&mm) {
                offsets.push(mm);
            }
        }
    }
    let cases: Vec<_> = offsets.into_iter().map(|mm| (2 * mm, 0)).collect();
    deliveries(&code, &cases, false);
}

// Emit each block in case order, even while independent simulations run
// concurrently. A failed worker still counts as a failure. Never retry it
// under another label or stop before the remaining starts have been checked.
fn deliveries(code: &[(String, String)], shifts: &[(i32, i32)], combined: bool) {
    let count = std::env::var("AUTEUR_RACK_JOBS").map_or(1, |s| s.parse::<usize>().unwrap());
    assert!((1..=16).contains(&count));
    let cases: Vec<_> = shifts
        .iter()
        .flat_map(|&(half_mm, floor)| {
            [("tandem", 20., &[0, 100][..]), ("parcel", 5., &[0][..])]
                .map(|(name, kg, bases)| (half_mm, floor, name, kg, bases))
        })
        .collect();
    let mut failures = Vec::new();
    for batch in cases.chunks(count) {
        std::thread::scope(|s| {
            let jobs: Vec<_> = batch
                .iter()
                .map(|&(half_mm, floor, name, kg, bases)| {
                    s.spawn(move || {
                        let mut world = load(name);
                        let ground = &mut world.scene.bodies[0];
                        assert_eq!((ground.id, ground.position), (1, [0., -0.06, 5.]));
                        ground.position[2] = (5000 + floor) as f32 / 1000.;
                        run_at(&world, bases, kg, code, half_mm)
                    })
                })
                .collect();
            for (&(half_mm, floor, name, kg, _), job) in batch.iter().zip(jobs) {
                if combined {
                    println!(
                        "\n{name}, {kg} kg, box shift {:+.1} mm, floor shift {floor:+} mm",
                        half_mm as f32 / 2.
                    );
                } else {
                    assert_eq!((half_mm % 2, floor), (0, 0));
                    println!("\n{name}, {kg} kg, box shift {:+} mm", half_mm / 2);
                }
                match job.join() {
                    Ok(record) => print!("{record}"),
                    Err(_) => failures.push((name, half_mm, floor)),
                }
            }
        });
    }
    assert!(
        failures.is_empty(),
        "failed pickups (name, box half-mm, floor mm) {failures:?}"
    );
}

#[test]
fn the_team_recovers_fractional_and_combined_starts() {
    // The critic found the first two. The shifted floor in the other
    // direction also lost the first load on the short calibration lane.
    let mut cases = vec![(-13, 0), (-44, -1), (-13, 1)];
    if std::env::var_os("AUTEUR_SWEEP_RACK").is_some() {
        for half_mm in -44..=44 {
            for floor in -1..=1 {
                // The two existing series already run the centred box
                // on all floors and every integer mm on the original floor.
                if half_mm != 0
                    && (half_mm % 2 != 0 || floor != 0)
                    && !cases.contains(&(half_mm, floor))
                {
                    cases.push((half_mm, floor));
                }
            }
        }
        assert_eq!(cases.len(), 220);
    }
    deliveries(&compile("combined"), &cases, true);
}
