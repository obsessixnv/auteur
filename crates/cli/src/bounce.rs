//! Bake a stationary lighting set or check that a linked grid is current.
use crate::Args;
use kernel::Result;
use render::bounce;
use std::{fs::File, io::Write, path::Path};
use store::irradiance::Plan;

fn grid(text: &str) -> Result<[u32; 3]> {
    let mut fields = text.split(',');
    let bad = "--grid needs three positive cell counts x,y,z";
    let mut values = [0; 3];
    for n in &mut values {
        let token = fields.next().ok_or(bad)?;
        if !token.bytes().all(|v| v.is_ascii_digit()) {
            return Err(bad.into());
        }
        *n = token.parse().map_err(|_| bad)?;
    }
    if fields.next().is_some() {
        return Err(bad.into());
    }
    Ok(values)
}

/// Validate the source used by a linked grid before publishing a game.
/// An ordinary run can still preview an edit before a new bake.
pub(super) fn check(world: &store::World) -> Result<()> {
    let Some(asset) = world.lighting.irradiance.as_ref() else {
        return Ok(());
    };
    let actual = bounce::signature(world, &asset.field.plan)?;
    let expected = asset.field.source;
    if actual != expected {
        return Err(format!(
            "stale irradiance {} baked from {expected:016x}, current inputs {actual:016x}. Bake the changed scene again",
            asset.file
        ).into());
    }
    Ok(())
}

pub(super) fn run(args: &Args) -> Result<()> {
    args.unique()?;
    let path = args.file()?;
    if args.options.is_empty() {
        let world = store::load(&path)?;
        let asset = world
            .lighting
            .irradiance
            .as_ref()
            .ok_or("no linked world.irradiance to check")?;
        check(&world)?;
        let actual = asset.field.source;
        println!(
            "current {} revision {:016x} source {actual:016x} cells {} gain {}",
            asset.file,
            asset.revision,
            asset.field.cubes.len(),
            asset.gain
        );
        return Ok(());
    }
    args.allow(&["min", "max", "grid", "include", "samples", "jobs", "out"])?;
    let include = crate::survey::subjects(args.req("include")?)
        .map_err(|_| "use --include with stable IDs or inclusive ranges, e.g. 1:6,10,20:24")?;
    let [ids] = include.as_slice() else {
        return Err("use one list of ranges for --include".into());
    };
    let plan = Plan {
        min: crate::raycast::point(args.req("min")?)?,
        max: crate::raycast::point(args.req("max")?)?,
        size: grid(args.req("grid")?)?,
        samples: args.opt("samples").unwrap_or("256").parse()?,
        include: ids.clone(),
    };
    let cells = plan.cells()?;
    let jobs = args.opt("jobs").unwrap_or("4").parse()?;
    let out = Path::new(args.req("out")?);
    if out.extension().is_none_or(|ext| ext != "irr") || out.try_exists()? {
        return Err("give a new .irr file for --out".into());
    }
    let world = store::load(&path)?;
    let result = bounce::bake(&world, plan, jobs)?;
    let bytes = result.field.encode()?;
    // Refuse to publish a lengthy bake against art that changed while
    // the workers ran. File::create_new also protects a concurrent output.
    let after = store::load(&path)?;
    if bounce::signature(&after, &result.field.plan)? != result.field.source {
        return Err("lighting inputs changed during the bake".into());
    }
    let mut file = File::create_new(out)?;
    file.write_all(&bytes)?;
    file.sync_all()?;
    println!(
        "irradiance source {:016x} surfaces {} triangles {} lamps {} cells {cells} samples {} embedded {} filled {} peak {:.3} clipped_channels {} bytes {}",
        result.field.source,
        result.surfaces,
        result.triangles,
        result.lights,
        result.field.plan.samples,
        result.embedded,
        result.filled,
        result.peak,
        result.clipped,
        bytes.len()
    );
    Ok(())
}
