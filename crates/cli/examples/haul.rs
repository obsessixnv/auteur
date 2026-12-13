//! Balance and load transfer on a short approach to the table.
//! Input rows: parcel|tandem ticks [name=value ...]. TRACE=N for live samples.
//! SHOES=1 adds shoe clearance and collision impulses. An optional first
//! argument selects a separate calibration directory with the same layout.
#[path = "../tests/support/sole.rs"]
mod sole;
use kernel::{BodyState, Input, Kernel};
use std::io::Write;
use std::path::Path;
use std::sync::{Arc, Mutex};

fn pitch(b: &BodyState) -> f32 {
    let [x, y, z, w] = b.rotation;
    (2. * (w * x + y * z)).atan2(1. - 2. * (x * x + z * z))
}
fn roll(b: &BodyState) -> f32 {
    let [x, y, z, w] = b.rotation;
    (2. * (w * z - x * y)).atan2(1. - 2. * (x * x + z * z))
}
fn yaw(b: &BodyState) -> f32 {
    let [x, y, z, w] = b.rotation;
    (2. * (w * y + x * z)).atan2(1. - 2. * (x * x + y * y))
}

// Distance of the lowest corner of this shoe above the plane at Y=0.
// Use the actual orientation instead of inferring support from the centre.
fn sole_height(foot: &BodyState) -> f32 {
    let [x, y, z, w] = foot.rotation;
    foot.position[1]
        - 0.145 * (x * y + z * w).abs()
        - 0.045 * (1. - 2. * (x * x + z * z)).abs()
        - 0.286 * (y * z - x * w).abs()
}

fn preview(
    mut k: Kernel,
    rules: &mut script::Rules,
    steps: usize,
    trace: usize,
    case: usize,
) -> String {
    let v = &k.structure().values;
    let [ready, duration, stride, lane] =
        ["ready", "period", "stride", "lane"].map(|s| v[s] as f32);
    let bases: &[u64] = if lane == 0. { &[0] } else { &[0, 100] };
    let (mut cost, mut max_box, mut worst, mut low) = (0., 0_f32, 0_f32, 2_f32);
    let landings = v["steps"] as f32;
    let mut invalid = None;
    let mut loaded = [vec![], vec![]];
    let mut least = 200_f32;
    let mut other = None;
    let mut clearance = 0_f32;
    let mut last_foot = [None; 4];
    let mut skid = [0_f32; 4];
    let mut pickup = 0_f32;
    let shoes = std::env::var_os("SHOES").is_some();
    let mut lowest_sole = 1_f32;
    let mut bump = [0_f32; 2];
    let mut hits = [0; 2];
    k.watch_contacts();
    if trace != 0 {
        println!(
            "tick id   pelvis x,y,z       pitch roll   arm y,z   slope   crate x,y,z          Xrot  roll   yaw    load N    dz     pose error"
        );
    }
    for t in 1..=steps {
        rules.run(&mut k, &Input::default()).unwrap();
        k.step(Input::default());
        let all = k.bodies();
        let body = |id| all.iter().find(|b| b.id == id).unwrap();
        let load = body(4);
        let [bx, by, bz] = load.position;
        let phase = ((t as f32 - ready) / duration).max(0.);
        let mid = (phase - 0.5).clamp(0., landings) * stride;
        let mut stop = by < 1.07 || pitch(load).abs() > 0.69 || roll(load).abs() > 0.39;
        let contacts = k.touching();
        if invalid.is_none() {
            invalid = contacts.iter().copied().find(|&(a, b)| {
                a < 10 && !matches!((a, b % 100), (1, 22 | 32) | (2 | 3, 4) | (4, 24 | 34))
            });
        }
        let walking = t >= 300 && t as f32 <= ready + duration * (landings + 1.) + 32.;
        if walking {
            clearance = clearance.max((1.30 - by).max(0.));
        }
        for &(a, b) in &contacts {
            if other.is_none()
                && !(matches!((a, b % 100), (1, 22 | 32) | (4, 23 | 24 | 33 | 34))
                    || (a >= 10 && a != 71 && b != 71 && a / 100 == b / 100)
                    || (!walking
                        && ((a == 4 && [5, 8].contains(&b)) || (b == 4 && (a == 2 || a == 3)))))
            {
                let p = k.impulse_on(a, b).unwrap();
                if p.iter().any(|n| n.abs() > 1e-6) || k.gap(a, b).unwrap() < 0.01 {
                    other = Some((t, a, b));
                }
            }
        }
        let mut centre = 0.;
        let mut imbalance = 0.;
        for &base in bases {
            let hip = body(12 + base);
            let forearm = body(24 + base);
            let [x, y, z] = hip.position;
            let [_, ay, az] = forearm.position;
            centre += z;
            let dz = bz - az;
            let xerr = x - if base == 0 { -lane } else { lane };
            if t == 300 {
                pickup = pickup.max(dz.abs());
            }
            for (side, id) in [22, 32].into_iter().enumerate() {
                let current = body(id + base);
                let idx = (base / 100) as usize * 2 + side;
                let planted = contacts.contains(&(1, current.id))
                    && k.gap(1, current.id).unwrap() <= judges::TOUCHING;
                if planted {
                    if let Some(old) = last_foot[idx].replace(*current) {
                        skid[idx] += sole::skid(&old, current, 1);
                    }
                } else {
                    last_foot[idx] = None;
                }
            }
            if shoes {
                let left = body(22 + base);
                let right = body(32 + base);
                lowest_sole = lowest_sole.min(sole_height(left)).min(sole_height(right));
                let j = (base / 100) as usize;
                let [a, b, c] = k.impulse_on(left.id, right.id).unwrap();
                let impulse = a.hypot(b).hypot(c);
                bump[j] = bump[j].max(impulse);
                hits[j] += usize::from(impulse > 0.0001);
                if trace != 0 && (t % trace == 0 || stop || t == steps) {
                    let foot = |f: &BodyState| {
                        let [fx, fy, fz] = f.position;
                        let force = k.impulse_on(f.id, 1).unwrap()[1] * 60.;
                        format!(
                            "{:.3} {:.3} {:.3} {:.3} {:.1}",
                            fx + if base == 0 { lane } else { -lane },
                            fy,
                            fz - z,
                            yaw(f),
                            force
                        )
                    };
                    println!(
                        "feet {t} {base} {:.3} {:.3} {:.3} {:.3} {} {} {:.4} {:.4}",
                        xerr,
                        hip.linear_velocity[0],
                        hip.linear_velocity[2],
                        yaw(hip),
                        foot(left),
                        foot(right),
                        k.gap(left.id, right.id).unwrap(),
                        impulse
                    );
                }
            }
            let pressure = |id| k.impulse_on(4, base + id).unwrap()[1] * 60.;
            let support = pressure(24) + pressure(34);
            if walking {
                let samples = &mut loaded[(base / 100) as usize];
                samples.push(support + pressure(23) + pressure(33));
                if samples.len() >= 30 {
                    least = least.min(samples[samples.len() - 30..].iter().sum::<f32>() / 30.);
                }
            }
            let arm_angle = pitch(forearm) + std::f32::consts::FRAC_PI_2;
            let tilt = pitch(hip).hypot(roll(hip));
            let drift = xerr.hypot(z - mid);
            stop |= tilt > 0.55 || y < 0.60 || drift > 0.58 || yaw(hip).abs() > 0.56;
            worst = worst.max(tilt);
            if t >= 260 {
                let target = if lane > 0. { 98.1 } else { 49.05 };
                let error = dz.abs();
                max_box = max_box.max(error);
                imbalance += (support / target - 1.).abs();
                low = low.min(by);
                cost += 3. * error
                    + tilt
                    + drift
                    + pitch(load).abs()
                    + roll(load).abs()
                    + 0.3 * yaw(load).abs();
            }
            if trace != 0 && (t % trace == 0 || stop || t == steps) {
                println!(
                    "{t:4} {base:3} {x:6.3} {y:5.3} {z:6.3} {p:6.3} {r:6.3} {ay:5.3} {az:6.3} {arm_angle:6.3} {bx:6.3} {by:5.3} {bz:6.3} {pb:6.3} {rb:6.3} {yb:6.3} {support:6.1} {dz:6.3} {drift:6.3}",
                    p = pitch(hip),
                    r = roll(hip),
                    pb = pitch(load),
                    rb = roll(load),
                    yb = yaw(load)
                );
            }
        }
        let n = bases.len() as f32;
        cost += 0.04 * imbalance;
        if stop || t == steps {
            if trace > 0 {
                println!("other {invalid:?} contacts on last tick {contacts:?}");
            }
            if shoes {
                println!(
                    "shoe contact ticks {hits:?} peak impulse {bump:.4?} N s case {case} min height {lowest_sole:.6} m"
                );
            }
            let score = cost / (steps as f32 * n)
                + 0.3 * worst
                + 0.7 * max_box
                + 3. * (steps - t) as f32 / steps as f32;
            return format!(
                "{score:0.6} {t} {bx:0.4} {by:0.4} {bz:0.4} {:0.4} {:0.4} {:0.4} {:0.4} {max_box:0.4} {worst:0.4} {low:0.4} {least:.3} {:.4} {other:?} {invalid:?} pickup={pickup:.4} skid={skid:.4?}",
                pitch(load),
                roll(load),
                yaw(load),
                bz - centre / n,
                1.3 - clearance
            );
        }
    }
    unreachable!()
}

fn main() {
    let dir = std::env::args_os().nth(1).map_or_else(
        || std::path::PathBuf::from("scenes/body"),
        std::path::PathBuf::from,
    );
    let worlds =
        ["parcel", "tandem"].map(|name| store::load(&dir.join(format!("{name}.world"))).unwrap());
    let code = script::compile(&dir.join("haul"), Path::new("target/night4/haul")).unwrap();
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
            let worlds = &worlds;
            let code = &code;
            s.spawn(move || {
                let mut rules = script::Rules::load(code).unwrap();
                loop {
                    let Some((i, line)) = input.lock().unwrap().next() else {
                        break;
                    };
                    let mut words = line.split_whitespace();
                    let index = match words.next().unwrap() {
                        "parcel" => 0,
                        "tandem" => 1,
                        _ => panic!("expected parcel or tandem"),
                    };
                    let steps: usize = words.next().unwrap().parse().unwrap();
                    let mut scene = worlds[index].scene.clone();
                    for entry in words {
                        let (key, value) = entry.split_once('=').unwrap();
                        let x: f64 = value.parse().unwrap();
                        match key {
                            "floor" => scene.bodies[0].position[2] += x as f32,
                            "origin" => {
                                for b in
                                    scene.bodies.iter_mut().filter(|b| b.id >= 10 && b.id != 71)
                                {
                                    b.position[0] += x as f32;
                                }
                            }
                            // Parse as one decimal coordinate, as in a file.
                            "box_mm" => {
                                scene
                                    .bodies
                                    .iter_mut()
                                    .find(|b| b.id == 4)
                                    .unwrap()
                                    .position[2] = ((322.0 + x) / 1000.) as f32
                            }
                            "box" => {
                                scene
                                    .bodies
                                    .iter_mut()
                                    .find(|b| b.id == 4)
                                    .unwrap()
                                    .position[2] += x as f32
                            }
                            _ => *scene.values.get_mut(key).unwrap() = x,
                        }
                    }
                    // Measure pickup, travel and release using a short lane.
                    let end = scene.values["steps"] * scene.values["stride"];
                    if end < 8. {
                        for b in scene
                            .bodies
                            .iter_mut()
                            .filter(|b| (5..=9).contains(&b.id) || b.id == 71)
                        {
                            b.position[2] += (end
                                - worlds[index].scene.values["steps"]
                                    * worlds[index].scene.values["stride"])
                                as f32;
                        }
                    } else {
                        assert!(
                            steps as f64
                                <= scene.values["ready"]
                                    + scene.values["period"] * 7.5 / scene.values["stride"]
                        );
                    }
                    let data = preview(Kernel::new(&scene), &mut rules, steps, trace, i);
                    println!("{i} {data}");
                    std::io::stdout().flush().unwrap();
                }
            });
        }
    });
}
