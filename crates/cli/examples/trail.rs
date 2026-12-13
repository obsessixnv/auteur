//! Calibrate part of the approach, with independent measurements at the shoes and pelvis.
//! One line per trial on stdin, "ticks gain=value ...". TRACE=N logs every Nth tick.
#[path = "../tests/support/sole.rs"]
mod sole;
use kernel::{Input, Kernel};
use std::io::Write;
use std::path::Path;
use std::sync::{Arc, Mutex};

fn preview(mut k: Kernel, rules: &mut script::Rules, steps: usize, trace: usize) -> String {
    let path: Vec<Vec<f64>> = include_str!("../../../scenes/body/trek/steps.ts")
        .lines()
        .filter_map(|s| s.trim().strip_prefix('['))
        .map(|s| {
            s.trim_end_matches("],")
                .split(',')
                .map(|x| x.trim().parse().unwrap())
                .collect()
        })
        .collect();
    let v = &k.structure().values;
    let [ready, duration, width] = ["ready", "period", "width"].map(|s| v[s]);
    let (mut cost, mut slip, mut flight, mut both) = (0., 0., 0, 0);
    let mut last = [None::<(u64, kernel::BodyState)>; 2];
    let mut worst = [0_f64; 2];
    let mut first_bad = None;
    let mut last_board = [None; 2];
    let mut ascent = [0_f32; 2];
    let mut peak = [0_f64; 2];
    let mut max_error = 0_f64;
    let mut extreme = 0_f64;
    if trace != 0 {
        println!(
            "tick phase   x     y     z     dx    dz    vx    vz     P     R     Y    dY  contacts   left (x y z)     right (x y z)    skid"
        );
    }
    for t in 1..=steps {
        rules.run(&mut k, &Input::default()).unwrap();
        k.step(Input::default());
        let all = k.bodies();
        let body = |id| all.iter().find(|b| b.id == id).unwrap();
        let pelvis = body(12);
        let [x, y, z] = pelvis.position.map(f64::from);
        let [vx, _, vz] = pelvis.linear_velocity.map(f64::from);
        let [a, b, c, w] = pelvis.rotation.map(f64::from);
        let pitch = 2. * (w * a - b * c);
        let roll = 2. * (w * c + a * b);
        let yaw = (2. * (w * b + a * c)).atan2(1. - 2. * (a * a + b * b));
        let phase = (t as f64 - ready) / duration;
        let u = phase.max(0.);
        let at = u as usize;
        let f = u - at as f64;
        let start = &path[at];
        let stance = &path[at + 1];
        let next = &path[at + 2];
        let mid = |j: usize| (stance[j] + (1. - f) * start[j] + f * next[j]) * 0.5;
        let dx = x - mid(0);
        let dz = z - mid(2);
        let turn = yaw - mid(3);
        let error = dx.hypot(dz);
        max_error = max_error.max(error);
        let contacts = k.touching();
        let feet = [body(22), body(32)];
        let board = feet.map(|f| {
            (1..=4).find(|s| {
                contacts.contains(&(*s, f.id)) && k.gap(*s, f.id).unwrap() <= judges::TOUCHING
            })
        });
        let touching = board.map(|b| b.is_some());
        if first_bad.is_none() {
            first_bad = contacts
                .iter()
                .copied()
                .find(|&(a, b)| (a <= 4 && ![22, 32].contains(&b)) || b >= 100);
        }
        flight += (!touching[0] && !touching[1]) as usize;
        both += (touching[0] && touching[1]) as usize;
        for i in 0..2 {
            if let Some(b) = board[i] {
                if let Some((3, y)) = last_board[i]
                    && b == 4
                {
                    ascent[i] = feet[i].position[1] - y;
                }
                last_board[i] = Some((b, feet[i].position[1]));
                if let Some((old, first)) = last[i] {
                    let delta = sole::skid(&first, feet[i], old) as f64;
                    slip += delta;
                    worst[i] += delta;
                }
                last[i] = Some((b, *feet[i]));
            } else {
                last[i] = None;
            }
            let [x, y, z, w] = feet[i].rotation.map(f64::from);
            peak[i] = peak[i].max(
                (2. * (w * x + y * z))
                    .atan2(1. - 2. * (x * x + z * z))
                    .abs(),
            );
        }
        let [lx, ly, lz] = feet[0].position;
        let [rx, ry, rz] = feet[1].position;
        let height = y - mid(1);
        extreme = extreme.max(roll.hypot(pitch));
        let tipping = height < 0.58
            || roll.abs() > 0.51
            || pitch.abs() > 0.55
            || turn.abs() > 0.88
            || error > 0.42;
        cost += 3. * error
            + pitch.abs()
            + 1.3 * roll.abs()
            + 0.6 * turn.abs()
            + 0.06 * (vx.abs() + vz.abs())
            + 0.9 * (height - 0.925).abs()
            + 1.3 * (error - width).max(0.);
        if trace != 0 && (t % trace == 0 || tipping || t == steps) {
            println!(
                "{t:4} {phase:5.2} {x:5.2} {y:5.2} {z:5.2} {dx:5.2} {dz:5.2} {vx:5.2} {vz:5.2} {pitch:5.2} {roll:5.2} {yaw:5.2} {turn:5.2}  {cl} {cr}  {lx:5.2} {ly:5.2} {lz:5.2}  {rx:5.2} {ry:5.2} {rz:5.2} {slip:.3}",
                cl = touching[0] as i32,
                cr = touching[1] as i32
            );
        }
        if t == steps || tipping {
            if trace > 0 {
                println!("other {first_bad:?} skid per foot {worst:.4?} foot pitch {peak:.3?}");
            }
            let score = (cost
                + 1.5 * flight as f64
                + 0.02 * both as f64
                + slip * 190.
                + worst[0].max(worst[1]) * 90.
                + (steps - t) as f64 * 3.)
                / steps as f64
                + 0.12 * max_error
                + 0.16 * extreme;
            return format!(
                "{score:.6} {t} {x:.4} {y:.4} {z:.4} {pitch:.4} {roll:.4} {yaw:.4} {slip:.4} {flight} {both} {max_error:.4} {extreme:.4} {:.4} {:.4}",
                ascent[0], ascent[1]
            );
        }
    }
    unreachable!()
}

fn main() {
    let dir = Path::new("scenes/body");
    let world = store::load(&dir.join("trail.world")).unwrap();
    let code = script::compile(&dir.join("trek"), Path::new("target/night4/trek")).unwrap();
    let threads = std::env::var("WORKERS").map_or(1, |s| s.parse::<usize>().unwrap());
    let trace = std::env::var("TRACE")
        .ok()
        .map_or(0, |s| s.parse().unwrap());
    let source = Arc::new(Mutex::new(
        std::iter::from_fn(|| {
            let mut line = String::new();
            (std::io::stdin().read_line(&mut line).unwrap() > 0).then_some(line)
        })
        .enumerate(),
    ));
    std::thread::scope(|s| {
        for _ in 0..threads {
            let input = source.clone();
            let scene = &world.scene;
            let code = &code;
            s.spawn(move || {
                let mut rules = script::Rules::load(code).unwrap();
                loop {
                    let Some((i, line)) = input.lock().unwrap().next() else {
                        break;
                    };
                    let mut words = line.split_whitespace();
                    let steps: usize = words.next().unwrap().parse().unwrap();
                    let mut scene = scene.clone();
                    for entry in words {
                        let (key, value) = entry.split_once('=').unwrap();
                        let x = value.parse().unwrap();
                        match key {
                            "shift" => scene.bodies[0].position[2] += x as f32,
                            "origin" | "decimal" => {
                                for b in
                                    scene.bodies.iter_mut().filter(|b| (10..40).contains(&b.id))
                                {
                                    if key == "decimal" {
                                        // Shift the authored millimetre positions before rounding to f32.
                                        b.position[0] = ((f64::from(b.position[0]) * 1000.).round()
                                            / 1000.
                                            + x)
                                            as f32;
                                    } else {
                                        b.position[0] += x as f32;
                                    }
                                }
                            }
                            "hip_k" | "hip_d" | "foot_k" | "foot_d" => {
                                for j in &mut scene.joints {
                                    if let Some(m) = &mut j.ball_motor {
                                        if (j.id % 10 == 0) == key.starts_with("hip") {
                                            if key.ends_with("k") {
                                                m.stiffness = x as f32;
                                            } else {
                                                m.damping = x as f32;
                                            }
                                        }
                                    }
                                }
                            }
                            _ => *scene.values.get_mut(key).unwrap() = x,
                        }
                    }
                    // Stop short of the fifth target. The test owns the full trial.
                    assert!(
                        steps as f64
                            <= scene.values["ready"]
                                + scene.values["period"] * scene.values["end4"]
                    );
                    let data = preview(Kernel::new(&scene), &mut rules, steps, trace);
                    println!("{i} {data}");
                    std::io::stdout().flush().unwrap();
                }
            });
        }
    });
}
