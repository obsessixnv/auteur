//! Profile a short movement before a full seeded trial. Each input line
//! gives a staged directory, number of ticks, then optional name=value pairs.
//! The directory contains game.world, game.director and play.log.
#[path = "../tests/support/anchors.rs"]
mod anchors;
#[path = "../tests/support/shoe.rs"]
mod shoe;
#[path = "../tests/support/sole.rs"]
mod sole;
use kernel::{BodyState, InputLog, Kernel};
use std::io::BufRead;
use std::path::Path;

fn run(id: usize, code: &[(String, String)], args: &str) -> String {
    let mut args = args.split_whitespace();
    let dir = Path::new(args.next().unwrap());
    let ticks = args.next().unwrap().parse::<u64>().unwrap();
    assert!((1..=3600).contains(&ticks));
    let mut world = store::load(&dir.join("game.world")).unwrap();
    for change in args {
        let (key, value) = change.split_once('=').unwrap();
        *world.scene.values.get_mut(key).unwrap() = value.parse().unwrap();
    }
    let log = InputLog::load(&dir.join("play.log")).unwrap();
    let mut rules = script::Rules::load(code).unwrap();
    let mut k = Kernel::new(&world.scene);
    let mut watch = judges::Watch::new();
    let mut last = [None::<BodyState>; 2];
    let (mut air, mut hold, mut unsupported) = (0, 0, 0);
    let (mut up, mut low) = (1_f32, 2_f32);
    let (mut skid, mut depth, mut anchor) = (0_f32, 0_f32, 0_f32);
    let (mut peak, mut quiet, mut idle) = (0_f32, 0_f32, 0);
    let start = world
        .scene
        .bodies
        .iter()
        .find(|b| b.id == 12)
        .unwrap()
        .position;
    let (mut distance, mut lag, mut trace) = (0_f32, 0, 0_u64);
    let mut prev = start;
    let mut got_speed = 0.;
    let mut arm = 0_f32;
    let mut bad = 0;
    for t in 0..ticks {
        let input = log.at(t);
        if ["forward", "back", "left", "right", "steer", "throttle"]
            .iter()
            .any(|key| input.held(1, key))
        {
            idle = 0;
        } else {
            idle += 1;
        }
        rules.run(&mut k, &input).unwrap();
        k.step(input);
        watch.observe(&mut k, &world);
        trace = k.tick();
        let all = k.bodies();
        let get = |id| all.iter().find(|b| b.id == id).unwrap();
        let pelvis = get(12);
        let [x, _, z] = pelvis.position;
        let torso = get(10);
        let [a, _, c, _] = torso.rotation;
        up = up.min(1. - 2. * (a * a + c * c));
        low = low.min(torso.position[1]);
        distance += (x - prev[0]).hypot(z - prev[2]);
        prev = pelvis.position;
        if t == 299 {
            got_speed = z - start[2];
        }
        for joint in &world.scene.joints {
            anchor = anchor.max(anchors::separation(
                joint,
                get(joint.body1),
                get(joint.body2),
            ));
        }
        let contacts = k.touching();
        let mut support = 0;
        for (i, foot) in [get(22), get(32)].into_iter().enumerate() {
            let down =
                contacts.contains(&(1, foot.id)) && k.gap(1, foot.id).unwrap() <= judges::TOUCHING;
            depth = depth.max(-shoe::sole_height(foot));
            if down {
                if let Some(old) = last[i] {
                    skid += sole::skid(&old, foot, 1);
                }
                last[i] = Some(*foot);
                support += 1;
            } else {
                last[i] = None;
            }
        }
        if support == 0 {
            air += 1;
        }
        if idle >= 120 && support < 2 {
            unsupported += 1;
        }
        if support == 2 {
            hold += 1
        }
        for b in [pelvis, torso] {
            let [vx, _, vz] = b.linear_velocity;
            let v = vx.hypot(vz);
            peak = peak.max(v);
            if idle >= 120 {
                quiet = quiet.max(v);
            }
            if idle > 0 && v >= 0.15_f32 {
                lag = lag.max(idle);
            }
        }
        arm = arm.max((get(34).position[2] - torso.position[2]).abs());
        if low <= 1. || up <= 0.8 || contacts.iter().any(|&(a, b)| a == 1 && b != 22 && b != 32) {
            bad = 1;
            break;
        }
    }
    let failed = watch.verdicts().iter().filter(|v| !v.pass).count();
    format!(
        "{id} {trace} {bad} {failed} {low:.4} {up:.4} {air} {hold} {unsupported} {depth:.6} {anchor:.6} {distance:.4} {skid:.5} {peak:.4} {lag} {quiet:.4} {got_speed:.5} {arm:.4}"
    )
}

fn main() {
    let root = Path::new("scenes/body/helm");
    let script = script::compile(&root.join("rules"), Path::new("target/steer-probe")).unwrap();
    let rows: Vec<_> = std::io::stdin()
        .lock()
        .lines()
        .map(Result::unwrap)
        .collect();
    let jobs = std::env::var("JOBS").map_or(6, |s| s.parse::<usize>().unwrap());
    assert!((1..=16).contains(&jobs));
    for (n, window) in rows.chunks(jobs).enumerate() {
        std::thread::scope(|s| {
            let fns: Vec<_> = window
                .iter()
                .enumerate()
                .map(|(i, args)| {
                    let script = &script;
                    s.spawn(move || run(n * jobs + i, script, args))
                })
                .collect();
            for f in fns {
                println!("{}", f.join().unwrap());
            }
        })
    }
}
