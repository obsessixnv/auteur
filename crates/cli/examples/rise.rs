//! Calibrate a single recovery phase. Each line contains a duration
//! following impact (at most 440 ticks), force in N, and optional gains.
//! Pass z= in metres or turn= in radians to offset the starting rig.
//! FOLLOW=1..9 starts the short measurement after that many falls,
//! leaving the actual position, orientation and momentum intact.
#[path = "../tests/support/anchors.rs"]
mod anchors;
const SERIES: [(usize, i32); 10] = [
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
use kernel::{BodyState, Input, Kernel, Scene};
use std::io::Write;
use std::path::Path;
use std::sync::{Arc, Mutex};

fn angle(b: &BodyState) -> f32 {
    let [x, y, z, w] = b.rotation;
    (2. * (w * x + y * z)).atan2(1. - 2. * (x * x + y * y))
}

fn preview(
    scene: &Scene,
    world: &store::World,
    rules: &mut script::Rules,
    steps: usize,
    trace: usize,
    force: i32,
) -> String {
    let mut k = Kernel::new(scene);
    let follow = std::env::var("FOLLOW")
        .ok()
        .map_or(0, |s| s.parse::<usize>().unwrap());
    assert!(follow < SERIES.len());
    let mut time = 0;
    let mut hits = Vec::new();
    for &(delay, load) in &SERIES[..follow] {
        time += delay;
        hits.push((time, load));
        time += 720;
    }
    let at = if follow == 0 {
        scene.values.get("start").copied().unwrap_or(90.) as usize
    } else {
        time + SERIES[follow].0
    };
    let mut peak_gap = 0_f32;
    let (mut top, mut low, mut max, mut best) = (-2_f32, 2_f32, 0_f32, 0);
    let mut state = String::new();
    let mut prev = 0.;
    let mut first_contact = None;
    let mut peak = 0_f32;
    let mut peak_joint = 0_f32;
    let mut worst = 0;
    let mut free = 0;
    let (mut loss, mut samples) = (0., 0);
    if trace > 0 {
        println!(
            "tick down h(y) trunk(y) hip(y) hip(z) ang rate  COMz COMv    thigh   calf  foot   arm  fore   hip   knee ankle    F(y) F(z)   H(y) H(z) contacts speed qy foot-dz hand-dz"
        );
    }
    for t in 0..=at + steps {
        let mut input = Input::default();
        for &(start, load) in &hits {
            if (start..start + 15).contains(&t) {
                input.hold(2, "force_z", load);
            }
        }
        if (at..at + 15).contains(&t) {
            input.hold(2, "force_z", force);
        }
        rules.run(&mut k, &input).unwrap();
        k.step(input);
        if t < at {
            continue;
        }
        let all = k.bodies();
        let body = |id| all.iter().find(|b| b.id == id).unwrap();
        for j in &scene.joints {
            let a = body(j.body1);
            let b = body(j.body2);
            let gap = anchors::separation(j, a, b);
            if gap > peak_gap {
                peak_gap = gap;
                if trace > 0 && gap > 0.0005 {
                    println!(
                        "GAP at {} abs {t} j {} {gap:.6} id {} {} y {:.5}/{:.5} vy {:.3}/{:.3} wx {:.3}/{:.3} contacts {:?}",
                        t - at,
                        j.id,
                        a.id,
                        b.id,
                        a.position[1],
                        b.position[1],
                        a.linear_velocity[1],
                        b.linear_velocity[1],
                        a.angular_velocity[0],
                        b.angular_velocity[0],
                        k.touching()
                    );
                }
            }
        }
        if trace == 1 && t - at <= 58 {
            print!("POSE {}", t - at);
            for b in all.iter().filter(|b| b.id != 1) {
                print!(
                    " {}:{:.3}/{:.3}/{:.2}",
                    b.id, b.position[1], b.linear_velocity[1], b.angular_velocity[0]
                );
            }
            println!();
        }
        let down = k.structure().values["down"] as i32;
        if down >= 0 && first_contact.is_none() {
            first_contact = Some(down);
        }
        let down = first_contact.unwrap_or(-1);
        let dt = if down < 0 { -1 } else { t as i32 - down };
        let pelvis = body(12);
        let [_, y, z] = pelvis.position;
        let pitch = angle(pelvis);
        let chest = body(10).position[1];
        let head = body(11).position[1];
        let rate = pelvis.angular_velocity[0];
        let [thigh, calf, foot, arm, fore] = [20, 21, 22, 23, 24].map(|id| angle(body(id)));
        let [_, fy, fz] = body(22).position;
        let [_, hy, hz] = body(24).position;
        let (mut com, mut speed) = (0., 0.);
        for b in &scene.bodies {
            if let Some(m) = b.mass {
                com += m * body(b.id).position[2] / 70.;
                speed += m * body(b.id).linear_velocity[2] / 70.;
            }
        }
        let offset = com - fz;
        let contacts = k.touching();
        let standing = contacts.contains(&(1, 22)) && contacts.contains(&(1, 32));
        if dt >= 0 {
            low = low.min(chest);
            if pitch > top {
                top = pitch;
                best = dt;
            }
            max = max.max(chest);
        }
        if dt > 36
            && !contacts
                .iter()
                .any(|&(a, b)| a == 1 && k.gap(a, b).unwrap() <= judges::TOUCHING)
        {
            free += 1;
            if trace > 0 {
                let (id, sep) = all
                    .iter()
                    .filter(|b| b.id != 1)
                    .map(|b| (b.id, k.gap(1, b.id).unwrap()))
                    .min_by(|a, b| a.1.total_cmp(&b.1))
                    .unwrap();
                println!(
                    "NO_SUPPORT {} id {id} clearance {sep:.5} shoes {:.4}/{:.4} hands {:.4}/{:.4} contacts {contacts:?}",
                    dt - scene.values["pause"] as i32,
                    k.gap(1, 22).unwrap(),
                    k.gap(1, 32).unwrap(),
                    k.gap(1, 24).unwrap(),
                    k.gap(1, 34).unwrap()
                );
            }
        }
        let velocity = body(10)
            .linear_velocity
            .into_iter()
            .map(|x| x * x)
            .sum::<f32>()
            .sqrt();
        for j in judges::measure(&mut k, world) {
            if let Some(value) = j.value
                && value > peak_joint
            {
                peak_joint = value;
                worst = j.subject;
            }
        }
        if t >= at + steps.saturating_sub(22) {
            peak = peak.max(velocity);
            let slip = if standing {
                (prev - fz).abs() * 60.
            } else {
                0.
            };
            loss += pitch.abs()
                + 4. * (1.28 - chest).abs()
                + 1.2 * offset.abs()
                + 0.3 * speed.abs()
                + 0.05 * rate.abs()
                + 0.1 * slip
                + if standing { 0. } else { 0.45 };
            samples += 1;
        }
        prev = fz;
        if trace > 0 && t >= at && ((t - at) % trace == 0 || dt == 0 || t == at + steps) {
            let c: Vec<_> = contacts
                .iter()
                .filter(|(a, b)| *a == 1 && *b < 30)
                .map(|(_, b)| *b)
                .collect();
            let wrap = |a: f32| a.sin().atan2(a.cos());
            let yaw = pelvis.rotation[1];
            let across = body(22).position[2] - body(32).position[2];
            let arms = body(24).position[2] - body(34).position[2];
            println!(
                "{:3} {dt:3} {head:4.2} {chest:4.2} {y:4.2} {z:5.2} {pitch:5.2} {rate:5.2} {offset:5.2} {speed:5.2} {thigh:5.2} {calf:5.2} {foot:5.2} {arm:5.2} {fore:5.2} {:5.2} {:5.2} {:5.2} {fy:4.2} {fz:5.2} {hy:4.2} {hz:5.2} {c:?} {velocity:.4} {yaw:.5} {across:.5} {arms:.5}",
                t - at,
                wrap(thigh - pitch),
                wrap(calf - thigh),
                wrap(foot - calf)
            );
        }
        if t == at + steps {
            state = format!(
                "{:.5} {force} {} {low:.3} {top:.3} {best} {max:.3} {chest:.3} {y:.3} {pitch:.3} {rate:.3} {offset:.3} {speed:.3} {fy:.3} {hy:.3} {peak:.4} {peak_joint:.5} {worst} {free} {standing} {peak_gap:.6}",
                loss / samples as f32,
                down - at as i32
            );
        }
    }
    state
}

fn main() {
    let dir = Path::new("scenes/body");
    let world = store::load(&dir.join("rise.world")).unwrap();
    let code = script::compile(&dir.join("recover"), Path::new("target/night4/recover")).unwrap();
    let threads = std::env::var("WORKERS").map_or(1, |s| s.parse::<usize>().unwrap());
    let trace = std::env::var("TRACE").map_or(0, |s| s.parse::<usize>().unwrap());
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
            let world = &world;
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
                    if std::env::var("FOLLOW").is_ok() {
                        scene.bodies.iter_mut().find(|b| b.id == 1).unwrap().shape =
                            kernel::Shape::Box([8., 0.12, 34.]);
                    }
                    let force: i32 = words.next().unwrap().parse().unwrap();
                    let (mut offset, mut yaw) = (0_f32, 0_f32);
                    for entry in words {
                        let (key, value) = entry.split_once('=').unwrap();
                        if key == "start" {
                            scene.values.insert(key.to_string(), value.parse().unwrap());
                            continue;
                        }
                        if key == "runway" {
                            scene.bodies.iter_mut().find(|b| b.id == 1).unwrap().shape =
                                kernel::Shape::Box([8., 0.12, value.parse().unwrap()]);
                            continue;
                        }
                        if key == "floor" {
                            scene
                                .bodies
                                .iter_mut()
                                .find(|b| b.id == 1)
                                .unwrap()
                                .position[2] = value.parse().unwrap();
                            continue;
                        }
                        if key == "turn" {
                            yaw = value.parse().unwrap();
                            continue;
                        }
                        if key == "z" {
                            offset = value.parse().unwrap();
                            continue;
                        }
                        let x = value.parse().unwrap();
                        *scene.values.get_mut(key).unwrap() = x;
                    }
                    if yaw != 0. || offset != 0. {
                        let (s, c) = yaw.sin_cos();
                        let (u, w) = (yaw / 2.).sin_cos();
                        for b in scene.bodies.iter_mut().filter(|b| b.id != 1) {
                            let [x, y, z] = b.position;
                            b.position = [c * x + s * z, y, offset + c * z - s * x];
                            b.rotation = [0., u, 0., w];
                        }
                    }
                    assert!(steps <= 440, "short calibration only");
                    let data = preview(&scene, world, &mut rules, steps, trace, force);
                    println!("{i} {data}");
                    std::io::stdout().flush().unwrap();
                }
            });
        }
    });
}
