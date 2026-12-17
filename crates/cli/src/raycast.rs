//! Resolve a measurement against the simulation at a particular picture.
use crate::{Args, levels::Journey};
use kernel::{BodyKind, Kernel, Result, Shape, Surfaces, View};

pub(super) fn point(value: &str) -> Result<[f32; 3]> {
    let mut parts = value.split(',');
    let mut p = [0.; 3];
    for v in &mut p {
        *v = parts
            .next()
            .and_then(|s| s.parse::<f32>().ok())
            .filter(|f| f.is_finite())
            .ok_or("expected three finite coordinates x,y,z")?;
    }
    if parts.next().is_some() {
        return Err("expected exactly three coordinates x,y,z".into());
    }
    Ok(p)
}

fn id(s: &str) -> Result<u64> {
    s.parse()
        .map_err(|_| format!("expected a body ID, got `{s}`").into())
}

fn endpoint(expr: &str, frame: &Surfaces, camera: Option<&View>) -> Result<[f32; 3]> {
    if matches!(expr, "camera" | "look") {
        let lens = camera.ok_or("no camera in this scene")?;
        return Ok(if expr == "camera" {
            lens.position
        } else {
            lens.target
        });
    }
    if let Some(body) = expr.strip_prefix("body:") {
        let (key, local) = body.split_once('@').unwrap_or((body, "0,0,0"));
        let key = id(key)?;
        let b = frame
            .bodies()
            .iter()
            .find(|b| b.id == key)
            .ok_or_else(|| format!("body {key} missing at the selected picture"))?;
        return Ok(b.world_point(point(local)?));
    }
    point(expr)
}

fn measure(
    args: &Args,
    tick: u64,
    hash: u64,
    kernel: &mut Kernel,
    camera: Option<View>,
) -> Result<()> {
    let frame = kernel.surfaces();
    let start = endpoint(args.req("origin")?, &frame, camera.as_ref())?;
    let end = endpoint(args.req("target")?, &frame, camera.as_ref())?;
    let ignore = args
        .opt("ignore")
        .map(|list| list.split(',').map(id).collect::<Result<Vec<_>>>())
        .transpose()?
        .unwrap_or_default();
    let xyz = |[x, y, z]: [f32; 3]| format!("{x} {y} {z}");
    let line = format!("raycast {tick} {hash:016x} {} {}", xyz(start), xyz(end));
    if let Some(hit) = frame.raycast(start, end, &ignore)? {
        let b = kernel
            .structure()
            .bodies
            .iter()
            .find(|b| b.id == hit.id)
            .ok_or("hit body missing from world")?;
        let kind = match b.kind {
            BodyKind::Static => "static",
            BodyKind::Dynamic => "dynamic",
        };
        let shape = match b.shape {
            Shape::Ball(r) => format!("ball {r}"),
            Shape::Box(d) => format!("box {}", xyz(d)),
            Shape::Capsule { radius, length } => format!("capsule {radius} {length}"),
        };
        println!(
            "{line} hit {} {} {} {} {kind} {shape}",
            hit.id,
            hit.distance,
            xyz(hit.point),
            xyz(hit.normal)
        );
    } else {
        println!("{line} miss");
    }
    Ok(())
}

pub fn run(args: &Args) -> Result<()> {
    args.unique()?;
    args.allow(&[
        "from", "levels", "inputs", "rules", "origin", "target", "ignore",
    ])?;
    args.req("origin")?;
    args.req("target")?;
    if args.opt("levels").is_some() {
        let (mut game, _) = Journey::open(args)?;
        let camera = game.view()?;
        measure(
            args,
            game.now,
            game.hash,
            &mut game.session.kernel,
            Some(camera),
        )
    } else {
        let mut session = args.session()?;
        let tick = args.opt("from").map_or(Ok(0), |_| args.num("from"))?;
        session.steps(tick)?;
        let camera = session.kernel.structure().views.first().cloned();
        let hash = session.kernel.state_hash();
        measure(args, tick, hash, &mut session.kernel, camera)
    }
}
