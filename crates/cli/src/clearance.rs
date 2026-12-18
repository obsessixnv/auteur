//! Offline surface mask for scripted sight probes independent of physics.
use crate::Args;
use kernel::Result;
use std::{
    fs,
    io::{Read, Write},
    path::Path,
};

pub(super) fn run(args: &Args) -> Result<()> {
    args.unique()?;
    args.allow(&["min", "max", "include", "cell", "out", "check"])?;
    let path = args.file()?;
    let include = crate::survey::subjects(args.req("include")?)
        .map_err(|_| "use --include with inclusive ID ranges, e.g. 1:6,10,20:24")?;
    let [ids] = include.as_slice() else {
        return Err("use one list of ranges for --include".into());
    };
    let min = crate::raycast::point(args.req("min")?)?;
    let max = crate::raycast::point(args.req("max")?)?;
    let cell = args.req("cell")?.parse()?;
    let (dest, check) = match (args.opt("out"), args.opt("check")) {
        (Some(p), None) => (Path::new(p), false),
        (None, Some(p)) => (Path::new(p), true),
        _ => return Err("give exactly one of --out or --check".into()),
    };
    if dest.extension().is_none_or(|s| s != "ts") || (!check && dest.try_exists()?) {
        return Err("use a .ts file and a new path for --out".into());
    }
    let bake = || render::clearance::bake(&store::load(&path)?, ids, min, max, cell);
    let result = bake()?;
    let bytes = result.script.as_bytes();
    if check {
        let mut existing = Vec::new();
        fs::File::open(dest)?
            .take(bytes.len() as u64 + 1)
            .read_to_end(&mut existing)?;
        if existing != bytes {
            return Err("clearance changed, rebuild with --out".into());
        }
    } else {
        if result.script != bake()?.script {
            return Err("clearance changed during bake".into());
        }
        let mut file = fs::File::create_new(dest)?;
        file.write_all(bytes)?;
        file.sync_all()?;
    }
    println!(
        "clearance {} triangles {} cells {} occupied {} bytes {}",
        if check { "current" } else { "wrote" },
        result.triangles,
        result.cells,
        result.occupied,
        bytes.len()
    );
    Ok(())
}
