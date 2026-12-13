//! Short, independent gait calibration runs. Input is a stream of lines
//! of the form "ticks name=value ...". Set TRACE to print every third tick.
//! Set STOP_STATS to append peak terminal speed, distance to the mark,
//! first crossing, final double support, lane error and minimum uprightness.
//! WALK_SCENE and WALK_RULES can point at an alternate calibration course.
//! Shift the floor centre with ground_z, change its length with ground_depth,
//! or shift the entire actor by origin metres across the lane, before tick zero.
use kernel::{BodyKind, BodyState, Input, Kernel, Shape};
use std::io::Write;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

fn preview(mut k: Kernel, rules: &mut script::Rules, steps: usize, trace: bool) -> String {
    let v = &k.structure().values;
    let [start, period, goal, n, ramp] =
        ["prepare", "ticks", "goal", "steps", "ramp"].map(|s| v[s]);
    let pitch = |b: &BodyState| {
        let [x, y, z, w] = b.rotation;
        (2. * (w * x + y * z)).atan2(1. - 2. * (x * x + z * z)) as f64
    };
    let (mut cost, mut slip, mut flight, mut ground) = (0., 0., 0, 0);
    let mut last = [None; 2];
    let mut end = String::new();
    let stop = std::env::var_os("STOP_STATS").is_some();
    let mut worst_speed = 0.0_f64;
    let mut worst_distance = 0.0_f64;
    let mut crossing = 0;
    let mut planted = 0;
    let mut lane = 0.0_f64;
    let mut up = 1.0_f32;
    let mut deepest = 0.0_f32;
    let mut peak_roll = 0.0_f64;
    let mut peak_yaw = 0.0_f64;
    if trace {
        println!(
            "tick      x     y     z   goal    vz   pitch  rate  roll    yaw    left       right    feet   slide   vx     roll_rate    waist   lx     rx   sink_mm"
        );
    }
    for t in 1..=steps {
        rules.run(&mut k, &Input::default()).unwrap();
        k.step(Input::default());
        let bodies = k.bodies();
        let body = |id| bodies.iter().find(|b| b.id == id).unwrap();
        let pelvis = body(12);
        let [x, y, z] = pelvis.position.map(f64::from);
        let turn = pelvis.rotation[1] as f64 * 2.;
        let roll = 2. * pelvis.rotation[2] as f64;
        let tilt = pitch(pelvis);
        peak_roll = peak_roll.max(roll.abs());
        peak_yaw = peak_yaw.max(turn.abs());
        let u = ((t as f64 - start) / period).max(0.);
        let r = u.min(n - u).max(0.);
        let first = goal / (n - ramp)
            * if r < ramp {
                0.5 * (r - ramp / std::f64::consts::PI * (std::f64::consts::PI * r / ramp).sin())
            } else {
                r - ramp / 2.
            };
        let aim = if u < n / 2. { first } else { goal - first };
        let contact = k.touching();
        let feet = [body(22), body(32)];
        let touching = feet.map(|f| contact.contains(&(1, f.id)));
        if !touching[0] && !touching[1] {
            flight += 1;
        }
        if touching[0] && touching[1] {
            ground += 1;
        }
        if stop {
            let mark = goal - 0.16;
            if crossing == 0 && z >= mark {
                crossing = t;
            }
            lane = lane.max(x.abs());
            let [rx, _, rz, _] = body(10).rotation;
            up = up.min(1. - 2. * (rx * rx + rz * rz));
            if touching.into_iter().all(|d| d) {
                planted += 1;
            } else {
                planted = 0;
            }
            // Same elapsed time after the last swing as ticks 661+
            // in a full trial at 25 steps. Preserve the 22 tick cadence.
            if t as f64 > 660. - (25. - n) * period {
                for b in [body(10), pelvis] {
                    let [x, _, z] = b.position.map(f64::from);
                    let [vx, _, vz] = b.linear_velocity.map(f64::from);
                    worst_speed = worst_speed.max(vx.hypot(vz));
                    worst_distance = worst_distance.max(x.hypot(z - mark));
                }
            }
        }
        for (i, f) in feet.iter().enumerate() {
            let [x, y, z, w] = f.rotation;
            let radius = 0.145 * (x * y + w * z).abs()
                + 0.045 * (1. - 2. * (x * x + z * z)).abs()
                + 0.286 * (y * z - w * x).abs();
            deepest = deepest.max(radius - f.position[1]);
            if touching[i] {
                let [a, _, b] = f.position;
                if let Some((x, z)) = last[i] {
                    slip += (f32::hypot(a - x, b - z)) as f64;
                }
                last[i] = Some((a, b));
            } else {
                last[i] = None;
            }
        }
        let [l, right] = feet.map(|b| b.position);
        let vx = pelvis.linear_velocity[0] as f64;
        let vz = pelvis.linear_velocity[2] as f64;
        let rate = pelvis.angular_velocity[0] as f64;
        let desired = goal / (n - ramp) * 60. / period
            * if r < ramp {
                0.5 * (1. - (std::f64::consts::PI * r / ramp).cos())
            } else {
                1.
            };
        let err = (z - aim).abs();
        cost += 2. * x.abs()
            + 4. * err
            + 1.5 * tilt.abs()
            + 1.3 * turn.abs()
            + 1.8 * roll.abs()
            + 0.1 * vx.abs()
            + 0.12 * (vz - desired).abs()
            + 0.034 * rate.abs()
            + 2. * (0.82 - y).max(0.);
        if u > n + 1. {
            cost += 2. * vz.abs()
                + 2. * vx.abs()
                + 5. * tilt.abs()
                + 5. * roll.abs()
                + 2. * (0.98 - y).abs();
        }
        let done =
            y < 0.61 || tilt.abs() > 0.68 || turn.abs() > 0.9 || roll.abs() > 0.58 || err > 0.67;
        if trace && (t % 3 == 0 || done || t == steps) {
            println!(
                "{t:3} {x:6.3} {y:5.3} {z:6.3} {aim:5.2} {vz:5.2} {tilt:6.3} {rate:5.2} {roll:6.3} {turn:6.3} {ly:5.3} {lz:5.2} {ry:5.3} {rz:5.2} {cl} {cr} {slip:.3} {vx:.3} {wr:.3} {chest:.3} {lx:.3} {rx:.3} {depth:.3}",
                wr = pelvis.angular_velocity[2],
                chest = 2. * body(10).rotation[2],
                lx = l[0],
                rx = right[0],
                depth = 1000. * deepest,
                ly = l[1],
                lz = l[2],
                ry = right[1],
                rz = right[2],
                cl = touching[0] as i32,
                cr = touching[1] as i32
            );
        }
        if done || t == steps {
            let score = (cost
                + flight as f64 * 1.1
                + ground as f64 * 0.03
                + slip * 100.
                + 4. * (steps - t) as f64)
                / steps as f64;
            end = format!(
                "{score:.6} {t} {x:.4} {y:.4} {z:.4} {aim:.4} {vz:.3} {tilt:.4} {roll:.4} {turn:.4} {slip:.4} {flight} {ground} {peak_roll:.5} {peak_yaw:.5} {deepest:.6}"
            );
            if stop {
                end.push_str(&format!(
                    " {worst_speed:.5} {worst_distance:.5} {crossing} {planted} {lane:.5} {up:.5}"
                ));
            }
            break;
        }
    }
    end
}

fn main() {
    let dir = Path::new("scenes/body");
    let location =
        |name, default| std::env::var_os(name).map_or_else(|| dir.join(default), PathBuf::from);
    let world = store::load(&location("WALK_SCENE", "walk.world")).unwrap();
    let code = script::compile(
        &location("WALK_RULES", "stride"),
        Path::new("target/night4/stride"),
    )
    .unwrap();
    let threads = std::env::var("WORKERS").map_or(1, |s| s.parse::<usize>().unwrap());
    let trace = std::env::var_os("TRACE").is_some();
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
                        let x = value.parse::<f64>().unwrap();
                        match key {
                            "ground_z" => {
                                let floor = scene.bodies.iter_mut().find(|b| b.id == 1).unwrap();
                                floor.position[2] = (5. + x) as f32;
                            }
                            "ground_depth" => {
                                let floor = scene.bodies.iter_mut().find(|b| b.id == 1).unwrap();
                                let Shape::Box(dims) = &mut floor.shape else {
                                    panic!("no floor")
                                };
                                dims[2] = x as f32;
                            }
                            "origin" => {
                                for b in scene
                                    .bodies
                                    .iter_mut()
                                    .filter(|b| b.kind == BodyKind::Dynamic)
                                {
                                    // Use the canonical decimal coordinates of the rig.
                                    let start = b.position[0].to_string().parse::<f64>().unwrap();
                                    b.position[0] = (start + x) as f32;
                                }
                            }
                            _ => *scene.values.get_mut(key).unwrap() = x,
                        }
                    }
                    // Longer settling observations are only for short tracks.
                    assert!(
                        steps <= 420 || (scene.values["goal"].abs() <= 8. && steps <= 600),
                        "calibration stops short of the full 10 m trial"
                    );
                    let data = preview(Kernel::new(&scene), &mut rules, steps, trace);
                    println!("{i} {data}");
                    std::io::stdout().flush().unwrap();
                }
            });
        }
    });
}
