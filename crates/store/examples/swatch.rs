//! Explicit, offline material bake. See authoring/swatch/README.md.
use kernel::Result;
use std::{env, path::PathBuf};

fn main() -> Result<()> {
    let args: Vec<PathBuf> = env::args_os().skip(1).map(PathBuf::from).collect();
    if !(2..=3).contains(&args.len()) {
        return Err("usage: swatch RECIPE.json NEW_DIRECTORY [SOURCE_DIRECTORY]".into());
    }
    let built = store::swatch::bake(&args[0], &args[1], args.get(2).map(PathBuf::as_path))?;
    println!(
        "{} × {} texels, .relief {}, {} PNG bytes",
        built.pixels, built.pixels, built.relief, built.png_bytes
    );
    Ok(())
}
