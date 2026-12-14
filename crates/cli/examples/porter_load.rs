//! Last Post, independent local-level witness. Arguments are WORLD RULES.
//! Each stdin line is INPUT_FILE MAX_TICKS. One TSV row per cold launch.
//! Compare `states` to the campaign's local `state` column. The last hash
//! is after delivery, before the campaign enters the next world at tick 0.
//!
//! `status` judges delivery, motor limits and actual load transfer.
//! `strict` adds a four-forearm-only impulse balance. `plant` reports
//! the separate 50 mm continuous-plant check. PORTER_DETAIL=1 prints
//! all loaded contact intervals and arm torque measurements to stderr.
//! Any failed check gives the process a failure code, after all rows.
#[path = "../tests/support/anchors.rs"]
mod anchors;
#[path = "porter_load/evidence.rs"]
mod evidence;
#[path = "../tests/support/sole.rs"]
mod sole;
use evidence::Evidence;
use kernel::{BodyKind, Edit, InputLog, Kernel, Result, Shape};
use std::collections::BTreeMap;
use std::io::{BufRead, Write};
use std::path::{Path, PathBuf};
use std::process::ExitCode;

const ARMS: [u64; 4] = [24, 34, 124, 134];
const RACK: [u64; 2] = [2, 3];
const DOCK: [u64; 2] = [5, 8];
const FEET: [u64; 4] = [22, 32, 122, 132];
const LOAD: u64 = 4;
const MASS: f32 = 20.;
const REST: f32 = 1.19;
const G: f32 = 9.81;
const HZ: f32 = kernel::TICKS_PER_SECOND as f32;

// The unchanged tandem trial supplies the dimensions, mass and human
// torque limits. Skins may derive their pivots from the model skeleton.
fn fixture(world: &store::World) -> Result<BTreeMap<u64, f32>> {
    let source = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../scenes/body/tandem.world");
    let reference = store::load(&source)?.scene;
    let s = &world.scene;
    let body = |id| {
        s.bodies
            .iter()
            .find(|b| b.id == id)
            .ok_or_else(|| format!("missing body {id}"))
    };
    if s.gravity != [0., -G, 0.]
        || s.substeps != reference.substeps
        || s.contacts != kernel::ContactMode::Fresh
    {
        return Err("unrecognised gravity, substeps or contact policy".into());
    }
    let cargo = body(LOAD)?;
    if cargo.kind != BodyKind::Dynamic
        || cargo.mass != Some(MASS)
        || cargo.shape != Shape::Box([2.23, 0.23, 0.256])
        || cargo.position[1] != REST
    {
        return Err("expected the free 20 kg case on the rack".into());
    }
    for id in [1, 2, 3, 5, 8] {
        let b = body(id)?;
        let Shape::Box([_, height, _]) = b.shape else {
            return Err(format!("expected a box at {id}").into());
        };
        let top = if id == 1 { 0. } else { 1.075 };
        if b.kind != BodyKind::Static
            || b.rotation != [0., 0., 0., 1.]
            || (b.position[1] + height / 2. - top).abs() > 1e-5
        {
            return Err(format!("unexpected support {id}").into());
        }
    }
    if s.bodies
        .iter()
        .any(|b| b.load.is_some() || b.driven.is_some())
    {
        return Err("external load or driven body".into());
    }
    let relevant = |id| {
        reference
            .bodies
            .iter()
            .any(|b| b.id == id && b.kind == BodyKind::Dynamic)
    };
    for b in reference
        .bodies
        .iter()
        .filter(|b| b.kind == BodyKind::Dynamic)
    {
        let now = body(b.id)?;
        if now.kind != b.kind
            || now.mass != b.mass
            || now.linear_velocity != [0.; 3]
            || now.angular_velocity != [0.; 3]
        {
            return Err(format!("altered carrier or load body {}", b.id).into());
        }
        if FEET.contains(&b.id) && now.shape != b.shape {
            return Err(format!("shoe {} has different contact geometry", b.id).into());
        }
    }
    let mut limits = BTreeMap::new();
    for joint in s
        .joints
        .iter()
        .filter(|j| relevant(j.body1) || relevant(j.body2))
    {
        let expected = reference
            .joints
            .iter()
            .find(|j| j.id == joint.id)
            .ok_or_else(|| format!("extra joint {}", joint.id))?;
        if expected.body1 != joint.body1
            || expected.body2 != joint.body2
            || expected.kind != joint.kind
            || expected.motor != joint.motor
            || expected.ball_motor != joint.ball_motor
        {
            return Err(format!("altered joint or drive {}", joint.id).into());
        }
        let limit = expected
            .motor
            .map(|m| m.max_torque)
            .or_else(|| expected.ball_motor.map(|m| m.max_torque))
            .ok_or("missing drive")?;
        limits.insert(joint.id, limit);
    }
    if limits.len() != 24 {
        return Err("missing carrier joint".into());
    }
    Ok(limits)
}

fn trial(
    world: &store::World,
    limits: &BTreeMap<u64, f32>,
    code: &[(String, String)],
    file: &str,
    ticks: u64,
) -> Result<Evidence> {
    let log = InputLog::load(Path::new(file))?;
    let mut rules = script::Rules::load(code)?;
    let mut k = Kernel::new(&world.scene);
    if k.structure().values.get("order") == Some(&0.) {
        k.apply(&[Edit::Value("order".into(), 1.)])?;
    }
    k.watch_contacts();
    k.keep_edits();
    let mut evidence = Evidence::new(k.state_hash());
    for i in 0..ticks {
        let input = log.at(i);
        rules.run_with_sounds(&mut k, &input, |name| world.sounds.contains_key(name))?;
        for edit in k.take_edits() {
            match edit {
                Edit::Motor(id, ..) | Edit::BallMotor(id, ..) if limits.contains_key(&id) => {}
                Edit::Value(..)
                | Edit::Effect(..)
                | Edit::View(..)
                | Edit::Control(..)
                | Edit::Outcome(..) => {}
                _ => evidence.fail(i, format!("forbidden rule edit {}", edit.to_text())),
            }
        }
        k.step(input);
        evidence.step(&mut k, limits);
        if k.structure()
            .values
            .get("delivered")
            .is_some_and(|v| *v > 0.)
        {
            evidence.delivered = true;
            break;
        }
        if k.structure()
            .outcome
            .as_ref()
            .is_some_and(|o| o.result == "lost")
        {
            evidence.fail(k.tick(), "reported loss before delivery");
            break;
        }
    }
    evidence.finish();
    Ok(evidence)
}

fn main() -> Result<ExitCode> {
    let args: Vec<PathBuf> = std::env::args_os().skip(1).map(Into::into).collect();
    let [world, dir] = args.as_slice() else {
        return Err("usage: porter_load WORLD RULE_DIR".into());
    };
    let world = store::load(world)?;
    let limits = fixture(&world)?;
    let parent = PathBuf::from(std::env::var_os("PORTER_TMP").unwrap_or_else(|| "target".into()));
    std::fs::create_dir_all(&parent)?;
    let temp = parent.join(format!("porter-load-{}", std::process::id()));
    std::fs::create_dir(&temp)?;
    let result = script::compile(dir, &temp.join("compiler"));
    std::fs::remove_dir_all(&temp)?;
    let code = result?;
    let mut count = 0;
    let mut passed = true;
    for line in std::io::stdin().lock().lines() {
        let line = line?;
        let (file, bound) = line
            .trim()
            .rsplit_once(char::is_whitespace)
            .ok_or("expected INPUT_FILE MAX_TICKS")?;
        let file = file.trim_end();
        let data = trial(&world, &limits, &code, file, bound.parse()?)?;
        data.print(file, count == 0);
        std::io::stdout().flush()?;
        passed &= data.error.is_none() && data.extra_pass();
        count += 1;
    }
    if count == 0 {
        return Err("expected at least one INPUT_FILE MAX_TICKS line".into());
    }
    Ok(if passed {
        ExitCode::SUCCESS
    } else {
        ExitCode::FAILURE
    })
}
