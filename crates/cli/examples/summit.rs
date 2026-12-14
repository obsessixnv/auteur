//! Measure a dynamic character without writing back into the world.
//! Invoke with a directory containing rules/ as argument. Stdin lines
//! specify "directory ticks [log=path] [value=value ...]". Per-case
//! directories hold game.world, game.director and play.log. A trace uses
//! the actual shoe corners and contacts, including the takeoff tick.
#[path = "../tests/support/anchors.rs"]
mod anchors;
#[path = "../tests/support/shoe.rs"]
mod shoe;

use kernel::{BodyState, Edit, Fnv64, InputLog, Kernel};
use std::fmt::Write;
use std::io::BufRead;
use std::path::{Path, PathBuf};

fn run(id: usize, code: &[(String, String)], args: &str, trace: u64) -> String {
    let mut args = args.split_whitespace();
    let dir = Path::new(args.next().unwrap());
    let ticks = args.next().unwrap().parse::<u64>().unwrap();
    let mut world = store::load(&dir.join("game.world")).unwrap();
    let mut path = dir.join("play.log");
    for item in args {
        let (key, value) = item.split_once('=').unwrap();
        if key == "log" {
            path = PathBuf::from(value);
        } else {
            *world
                .scene
                .values
                .get_mut(key)
                .unwrap_or_else(|| panic!("no value {key}")) = value.parse().unwrap();
        }
    }
    let log = InputLog::load(&path).unwrap();
    let mut rules = script::Rules::load(code).unwrap();
    let mut k = Kernel::new(&world.scene);
    k.keep_edits();
    let mut goals = 0usize;
    let details = std::env::var_os("MEASURE").is_some();
    let masks = std::env::var_os("MASKS").is_some();
    let mut watch = judges::Watch::new();
    let mut text = String::new();
    let mut digest = Fnv64::new();
    digest.write_u64(k.state_hash());
    let (mut air, mut streak, mut longest, mut launches, mut both) = (0, 0, 0, 0, 0);
    let (mut bad, mut height, mut upright) = (0, f32::INFINITY, 1_f32);
    let (mut furthest, mut peak_y, mut toe_y, mut peak_v, mut max_x) =
        (0_f32, 0_f32, 0_f32, 0_f32, 0_f32);
    let (mut peak_torque, mut anchor, mut quiet) = (0_f32, 0_f32, 0_f32);
    let (mut support, mut touched, mut travel) = ([0; 2], [0u32; 2], [0.; 3]);
    let mut landings = [0; 2];
    let mut last = [None::<(f32, u64)>; 2];
    if trace > 0 {
        let extra = if details {
            " chest_x chest_z chest_vx chest_vz lback lfront rback rfront goals chest_vy lqx lqy lqz lqw rqx rqy rqz rqw"
        } else {
            ""
        };
        let contacts = if masks { " lboards rboards" } else { "" };
        writeln!(text,"# id t px py pz vx vy vz pitch roll yaw chest_y up left right lx ly lz rx ry rz lsole rsole anchor torque cx cy cz cvx cvy cvz{extra}{contacts}").unwrap();
    }
    for t in 1..=ticks {
        let input = log.at(t - 1);
        rules
            .run(&mut k, &input)
            .unwrap_or_else(|e| panic!("case {id} tick {t} {e}"));
        k.step(input);
        for edit in k.take_edits() {
            if matches!(edit, Edit::Motor(..) | Edit::BallMotor(..)) {
                goals += 1;
            }
            assert!(
                matches!(
                    edit,
                    Edit::Motor(..) | Edit::BallMotor(..) | Edit::View(..) | Edit::Value(..)
                ),
                "tick {t} disallowed {edit:?}"
            );
        }
        assert_eq!(k.disturbed_at(), None);
        watch.observe(&mut k, &world);
        digest.write_u64(k.state_hash());
        let bodies = k.bodies();
        let body = |id| *bodies.iter().find(|b| b.id == id).unwrap();
        for b in &bodies {
            assert!(
                b.position
                    .iter()
                    .chain(&b.rotation)
                    .chain(&b.linear_velocity)
                    .chain(&b.angular_velocity)
                    .all(|v| v.is_finite()),
                "tick {t} nonfinite {b:?}"
            );
        }
        let all = k.touching();
        let feet = [body(22), body(32)];
        // A heel can still be on one board when a toe reaches the next.
        // Preserve the lowest contact for the original trace as well.
        let surfaces = feet.map(|f| {
            let mut mask = 0u32;
            for &(a, b) in &all {
                if a < 10 && b == f.id && k.gap(a, b).unwrap() <= judges::TOUCHING {
                    mask |= 1 << a;
                }
            }
            mask
        });
        let boards = surfaces.map(|b| if b == 0 { 0 } else { b.trailing_zeros() });
        let p = body(12);
        let [x, y, z] = p.position;
        let [vx, vy, vz] = p.linear_velocity;
        travel = p.position;
        let chest = body(10);
        let [a, _, b, _] = chest.rotation;
        let up = 1. - 2. * (a * a + b * b);
        height = height.min(chest.position[1]);
        upright = upright.min(up);
        max_x = max_x.max(x.abs());
        peak_y = peak_y.max(y);
        furthest = furthest.max(z);
        peak_v = peak_v.max(vz);
        let soles = feet.map(|b| shoe::sole_height(&b));
        toe_y = toe_y.max(soles[0].min(soles[1]));
        if boards == [0, 0] {
            air += 1;
            streak += 1;
            if streak == 2 {
                launches += 1;
            }
            longest = longest.max(streak);
        } else {
            streak = 0;
        }
        if boards[0] != 0 && boards[1] != 0 {
            both += 1;
        }
        for side in 0..2 {
            if boards[side] != 0 {
                support[side] += 1;
                touched[side] |= surfaces[side];
                if let Some((at, before)) = last[side]
                    && t - before > 2
                    && feet[side].position[2] - at > 0.14
                {
                    landings[side] += 1;
                }
                last[side] = Some((feet[side].position[2], t));
            }
        }
        let torques = k.motor_torques();
        assert_eq!(torques.len(), world.scene.joints.len());
        let (mut separation, mut fraction) = (0_f32, 0_f32);
        for (j, (joint, m)) in world.scene.joints.iter().zip(torques) {
            assert_eq!(j.id, joint);
            let limit = j
                .motor
                .map(|m| m.max_torque)
                .or_else(|| j.ball_motor.map(|m| m.max_torque))
                .unwrap();
            assert!(m.is_finite() && m.abs() <= limit);
            fraction = fraction.max(m.abs() / limit);
            separation = separation.max(anchors::separation(j, &body(j.body1), &body(j.body2)));
        }
        peak_torque = peak_torque.max(fraction);
        anchor = anchor.max(separation);
        if t + 60 > ticks {
            for b in [chest, p] {
                let [vx, vy, vz] = b.linear_velocity;
                quiet = quiet.max(vx.hypot(vz).hypot(vy));
            }
        }
        if bad == 0
            && (chest.position[1] < 0.82
                || up < 0.7
                || all.iter().any(|&(a, b)| a < 10 && !matches!(b, 22 | 32)))
        {
            bad = t;
        }
        if trace > 0 && (t % trace == 0 || t == ticks) {
            let [a, b, c, d] = p.rotation;
            let pitch = 2. * (d * a - b * c);
            let roll = 2. * (d * c + a * b);
            let yaw = (2. * (d * b + a * c)).atan2(1. - 2. * (a * a + b * b));
            let mut com = [0.; 6];
            for (id, m) in [
                (10, 22.),
                (11, 5.),
                (12, 10.),
                (20, 7.4),
                (21, 3.4),
                (22, 1.2),
                (23, 2.45),
                (24, 2.05),
                (30, 7.4),
                (31, 3.4),
                (32, 1.2),
                (33, 2.45),
                (34, 2.05),
            ] {
                let b: BodyState = body(id);
                for (value, at) in com
                    .iter_mut()
                    .zip(b.position.into_iter().chain(b.linear_velocity))
                {
                    *value += at * m / 70.;
                }
            }
            write!(
                text,
                "T {id} {t} {x} {y} {z} {vx} {vy} {vz} {pitch} {roll} {yaw} {} {up} {} {}",
                chest.position[1], boards[0], boards[1]
            )
            .unwrap();
            for v in feet[0]
                .position
                .into_iter()
                .chain(feet[1].position)
                .chain(soles)
                .chain([separation, fraction])
                .chain(com)
            {
                write!(text, " {v}").unwrap();
            }
            if details {
                let [cx, _, cz] = chest.position;
                let [cvx, cvy, cvz] = chest.linear_velocity;
                write!(text, " {cx} {cz} {cvx} {cvz}").unwrap();
                // Extrema of the entire oriented shoe along the course.
                for foot in feet {
                    let [a, b, c, d] = foot.rotation;
                    let span = 0.145 * (a * c - b * d).abs()
                        + 0.09 * (b * c + a * d).abs()
                        + 0.143 * (1. - 2. * (a * a + b * b)).abs();
                    let z = foot.position[2];
                    write!(text, " {} {}", z - span, z + span).unwrap();
                }
                // A planted toe can rotate about a fixed point while the shoe
                // centre moves. Keep both orientations so the independent
                // examiner can compare the same point on the moving sole.
                write!(text, " {goals} {cvy}").unwrap();
                for foot in feet {
                    for q in foot.rotation {
                        write!(text, " {q}").unwrap();
                    }
                }
            }
            if masks {
                write!(text, " {} {}", surfaces[0], surfaces[1]).unwrap();
            }
            text.push('\n');
        }
        if bad != 0 && std::env::var_os("EARLY").is_some() {
            break;
        }
    }
    if details {
        assert!(goals > 0, "missing motor edit log");
    }
    let failed = watch.verdicts().iter().filter(|v| !v.pass).count();
    let [x, y, z] = travel;
    let [left, right] = support;
    let [lstep, rstep] = landings;
    let [lb, rb] = touched;
    write!(text,"S {id} ticks {} bad {bad} judges {failed} height {height:.5} up {upright:.5} x {x:.5} y {y:.5} z {z:.5} max_x {max_x:.5} max_z {furthest:.5} max_y {peak_y:.5} peak_v {peak_v:.5} quiet {quiet:.5} air {air} longest {longest} flights {launches} both {both} left {left} right {right} ls {lstep} rs {rstep} lb {lb} rb {rb} clear {toe_y:.6} anchor {anchor:.6} torque {peak_torque:.6} hash {:016x} trace {:016x}",k.tick(),k.state_hash(),digest.finish()).unwrap();
    text
}

fn main() {
    let root = PathBuf::from(
        std::env::args()
            .nth(1)
            .expect("directory containing rules/"),
    );
    let scratch = Path::new("target").join(format!("summit-probe-{}", std::process::id()));
    let code = script::compile(&root.join("rules"), &scratch).unwrap();
    std::fs::remove_dir_all(scratch).unwrap();
    let jobs = std::env::var("JOBS").map_or(3, |s| s.parse::<usize>().unwrap());
    let trace = std::env::var("TRACE").map_or(0, |s| s.parse::<u64>().unwrap());
    assert!((1..=16).contains(&jobs));
    let lines = std::io::stdin()
        .lock()
        .lines()
        .map(Result::unwrap)
        .filter(|s| !s.trim().is_empty())
        .collect::<Vec<_>>();
    for (n, batch) in lines.chunks(jobs).enumerate() {
        std::thread::scope(|s| {
            let cases = batch
                .iter()
                .enumerate()
                .map(|(i, args)| {
                    let code = &code;
                    s.spawn(move || run(n * jobs + i, code, args, trace))
                })
                .collect::<Vec<_>>();
            for case in cases {
                println!("{}", case.join().unwrap())
            }
        });
    }
}
