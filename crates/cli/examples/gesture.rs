//! Windowless motion measurements. From the repository root, run
//! `gesture path/to/rules` with stdin lines `case_dir ticks [key=value ...]`.
//! Each directory supplies game.world, game.director, play.log and show.timeline.
//! One space-delimited table, cases in input order starting at zero. Picture t
//! follows input t-1. Picture zero has the authored goals and no contacts.
//!
//! The maximum torque fraction uses the kernel's hinge means and ball peaks.
//! Joint excess and tolerance are radians, anchor separation and gaps metres,
//! and speeds m/s. An absent bench (2) or barrier (3) has gaps -1
//! and zero contacts. Motor columns give the retained goals, as hinge angles
//! in radians or relative XYZW quaternions. JOBS=1..16 controls batch size.
//! A solver contact may retain a gap. Impulses (N s) show the actual upward
//! support from ground or seat and the magnitude of the barrier reaction.
#[path = "../tests/support/anchors.rs"]
mod anchors;

use kernel::{BodyKind, Edit, InputLog, Kernel, Result, Scene, SceneBody, SceneJoint};
use std::fmt::Write as _;
use std::io::{BufRead, Write as _};
use std::path::Path;
use store::{World, timeline::Timeline};

fn parts(scene: &Scene) -> impl Iterator<Item = &SceneBody> {
    scene.bodies.iter().filter(|b| b.kind == BodyKind::Dynamic)
}

fn drive(j: &SceneJoint) -> (f32, f32, f32) {
    match (j.motor, j.ball_motor) {
        (Some(m), None) => (m.max_torque, m.stiffness, m.damping),
        (None, Some(m)) => (m.max_torque, m.stiffness, m.damping),
        _ => panic!("missing or ambiguous drive on joint {}", j.id),
    }
}

// Read the reference separately. A modified cap must not be able to certify
// itself. A different skeleton can still supply its measured shapes and pivots.
fn check_rig(world: &World, free: &World) {
    let (scene, reference) = (&world.scene, &free.scene);
    assert_eq!(scene.gravity, reference.gravity);
    assert_eq!(scene.substeps, reference.substeps);
    assert_eq!(scene.contacts, reference.contacts);
    assert!(world.joint_tolerance <= free.joint_tolerance);
    assert_eq!(parts(scene).count(), parts(reference).count());
    for (body, original) in parts(scene).zip(parts(reference)) {
        assert_eq!((body.id, body.mass), (original.id, original.mass));
        assert!(
            body.driven.is_none() && body.load.is_none(),
            "external drive on {}",
            body.id
        );
    }
    assert_eq!(scene.joints.len(), reference.joints.len());
    for (j, original) in scene.joints.iter().zip(&reference.joints) {
        assert_eq!(
            (j.id, j.body1, j.body2),
            (original.id, original.body1, original.body2)
        );
        assert_eq!(j.kind, original.kind, "joint {} limits or axes", j.id);
        assert_eq!(
            drive(j),
            drive(original),
            "joint {} changes the free body torque limit or gains",
            j.id
        );
    }
}

fn header(scene: &Scene) -> String {
    let mut line = String::from(
        "id t hash torque anchor joint tolerance goals foot22 foot32 seat12 seat20 seat30 gap12 gap20 gap30 speed12 speed10 fgap22 fgap32",
    );
    for b in parts(scene) {
        for field in ["x", "y", "z", "qx", "qy", "qz", "qw"] {
            write!(line, " b{}{field}", b.id).unwrap();
        }
    }
    for j in &scene.joints {
        let id = j.id;
        if j.motor.is_some() {
            write!(line, " m{id}").unwrap();
        } else {
            write!(line, " m{id}x m{id}y m{id}z m{id}w").unwrap();
        }
    }
    line.push_str(" hit24 hit34 wallgap24 wallgap34");
    line.push_str(" impulse22 impulse32 impulse12 impulse20 impulse30 impulse24 impulse34");
    line
}

fn observe(out: &mut String, id: usize, k: &mut Kernel, world: &World, goals: usize) -> Result<()> {
    let t = k.tick();
    let bodies = k.bodies();
    for b in &bodies {
        assert!(
            b.position
                .iter()
                .chain(&b.rotation)
                .chain(&b.linear_velocity)
                .chain(&b.angular_velocity)
                .all(|n| n.is_finite()),
            "case {id} tick {t} nonfinite {b:?}"
        );
    }
    let body = |n| bodies.iter().find(|b| b.id == n).unwrap();
    let speed = |n| {
        let [x, y, z] = body(n).linear_velocity;
        x.hypot(y).hypot(z)
    };

    let joints = &world.scene.joints;
    let readings = k.motor_torques();
    assert_eq!(readings.len(), joints.len());
    let (mut torque, mut anchor) = (0_f32, 0_f32);
    for (j, (joint, m)) in joints.iter().zip(readings) {
        assert_eq!(j.id, joint);
        let (limit, _, _) = drive(j);
        assert!(
            m.is_finite() && m.abs() <= limit,
            "case {id} tick {t} joint {joint}: {m} N m, limit {limit}"
        );
        torque = torque.max(m.abs() / limit);
        let error = anchors::separation(j, body(j.body1), body(j.body2));
        assert!(error.is_finite());
        anchor = anchor.max(error);
    }
    let measures = judges::measure(k, world);
    let mut limits = measures.iter().filter(|m| m.judge == "joint_limits");
    let mut excess = 0_f32;
    for j in joints {
        let m = limits.next().expect("missing joint measurement");
        assert_eq!(m.subject, j.id);
        let value = m.value.expect("unmeasured joint");
        assert!(value.is_finite());
        excess = excess.max(value);
    }
    assert!(limits.next().is_none());

    // A close approach alone is not contact. Also reject an old solver pair
    // whose shapes have already separated by more than the judge allows.
    let contacts = k.touching();
    let mut contact = |base, limb| {
        let gap = k
            .gap(base, limb)
            .expect("missing body or unsupported collider");
        assert!(gap.is_finite());
        let hit = contacts.contains(&(base, limb)) && gap <= judges::TOUCHING;
        (u8::from(hit), gap)
    };
    let [(lf, lg), (rf, rg)] = [22, 32].map(|n| contact(1, n));
    let [(pelvis, pg), (left, gl), (right, gr)] = if bodies.iter().any(|b| b.id == 2) {
        [12, 20, 30].map(|n| contact(2, n))
    } else {
        [(0, -1.); 3]
    };
    let [(hit24, gap24), (hit34, gap34)] = if bodies.iter().any(|b| b.id == 3) {
        [24, 34].map(|n| contact(3, n))
    } else {
        [(0, -1.); 2]
    };
    let scene = k.structure();
    let hash = scene.frame_hash_at(&bodies, t);
    let tolerance = world.joint_tolerance;
    write!(
        out,
        "{id} {t} {hash:016x} {torque} {anchor} {excess} {tolerance} {goals} {lf} {rf} {pelvis} {left} {right} {pg} {gl} {gr} {} {} {lg} {rg}",
        speed(12),
        speed(10)
    )?;
    for part in parts(scene) {
        let b = body(part.id);
        for n in b.position.iter().chain(&b.rotation) {
            write!(out, " {n}")?;
        }
    }
    // Read the active target even if a rule left it alone this tick.
    for j in &scene.joints {
        if let Some(m) = j.motor {
            write!(out, " {}", m.angle)?;
        } else {
            for n in j.ball_motor.unwrap().target {
                write!(out, " {n}")?;
            }
        }
    }
    write!(out, " {hit24} {hit34} {gap24} {gap34}")?;
    for (base, limb) in [
        (1, 22),
        (1, 32),
        (2, 12),
        (2, 20),
        (2, 30),
        (3, 24),
        (3, 34),
    ] {
        let [x, y, z] = k.impulse_on(limb, base).expect("contact meter disabled");
        let value = if base == 3 { x.hypot(y).hypot(z) } else { y };
        assert!(value.is_finite());
        write!(out, " {value}")?;
    }
    out.push('\n');
    Ok(())
}

fn run(id: usize, args: &str, free: &World, code: &[(String, String)]) -> Result<String> {
    let mut args = args.split_whitespace();
    let dir = Path::new(args.next().ok_or("missing directory")?);
    let ticks = args.next().ok_or("missing tick count")?.parse::<u64>()?;
    let mut world = store::load(&dir.join("game.world"))?;
    check_rig(&world, free);
    for arg in args {
        let (key, value) = arg.split_once('=').ok_or("expected key=value")?;
        let n = value.parse::<f64>()?;
        if !n.is_finite() {
            return Err(format!("nonfinite override {arg}").into());
        }
        *world
            .scene
            .values
            .get_mut(key)
            .ok_or_else(|| format!("unknown value {key}"))? = n;
    }
    let log = InputLog::load(&dir.join("play.log"))?;
    let track = Timeline::for_world(&dir.join("show.timeline"), &world)?;
    let mut rules = script::Rules::load(code)?;
    if track.has_intents() && rules.names().is_empty() {
        return Err("character instructions need at least one game rule".into());
    }
    let mut k = Kernel::new(&world.scene);
    k.keep_edits();
    k.watch_contacts();
    let mut out = String::new();
    observe(&mut out, id, &mut k, &world, 0)?;
    for tick in 0..ticks {
        let mut input = log.at(tick);
        track.apply(tick, &mut input);
        rules
            .run_with_sounds(&mut k, &input, |name| world.sounds.contains_key(name))
            .map_err(|e| format!("case {id} tick {tick}: {e}"))?;
        let mut goals = 0;
        for edit in k.take_edits() {
            match edit {
                Edit::Motor(..) | Edit::BallMotor(..) => goals += 1,
                Edit::Value(..) | Edit::View(..) => {}
                _ => return Err(format!("case {id} tick {tick} disallowed {edit:?}").into()),
            }
        }
        assert_eq!(k.disturbed_at(), None);
        k.step(input);
        observe(&mut out, id, &mut k, &world, goals)?;
    }
    Ok(out)
}

fn main() -> Result<()> {
    let dir = std::env::args_os()
        .nth(1)
        .ok_or("usage: gesture <rules directory>")?;
    let scratch =
        Path::new("target/night5-codex/d3/probe").join(format!("ts-{}", std::process::id()));
    let code = script::compile(Path::new(&dir), &scratch);
    if scratch.exists() {
        std::fs::remove_dir_all(scratch)?;
    }
    let code = &code?;
    let free = &store::load(Path::new("scenes/body/helm/game.world"))?;
    assert_eq!(parts(&free.scene).count(), 13);
    assert_eq!(free.scene.joints.len(), 12);
    let mass: f64 = parts(&free.scene).map(|p| f64::from(p.mass.unwrap())).sum();
    assert!((mass - 70.).abs() < 1e-5);
    let jobs = std::env::var("JOBS").map_or(Ok(1), |s| s.parse::<usize>())?;
    assert!((1..=16).contains(&jobs));
    let mut lines = std::io::stdin()
        .lock()
        .lines()
        .filter(|s| !matches!(s, Ok(line) if line.trim().is_empty()))
        .enumerate();
    let mut out = std::io::BufWriter::new(std::io::stdout().lock());
    writeln!(out, "{}", header(&free.scene))?;
    out.flush()?;
    loop {
        let batch: Vec<_> = lines.by_ref().take(jobs).collect();
        if batch.is_empty() {
            break;
        }
        std::thread::scope(|scope| -> Result<()> {
            let workers: Vec<_> = batch
                .into_iter()
                .map(|(id, line)| scope.spawn(move || run(id, &line?, free, code)))
                .collect();
            for worker in workers {
                out.write_all(worker.join().unwrap()?.as_bytes())?;
            }
            out.flush()?;
            Ok(())
        })?;
    }
    Ok(())
}
