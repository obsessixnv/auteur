//! Offline material authoring in metres. Only ordinary checked PNGs pass
//! into glTF. Import, play, rebuilding a mesh and rendering never call this.
mod field;
mod maps;
mod recipe;
mod scan;
mod surface;
#[cfg(test)]
mod tests;

use crate::asset;
use kernel::Result;
use recipe::Recipe;
use std::{fs, path::Path};

/// The corresponding glTF fragment and per-footprint measurements live
/// beside the images in `material.json`.
#[derive(Debug)]
pub struct Built {
    pub pixels: usize,
    /// Depth as a fraction of one UV repeat for the optional .relief field.
    pub relief: f32,
    pub png_bytes: usize,
}

/// Bake a local JSON recipe into a new directory. Scan and contact mask
/// paths are relative to `sources`, defaulting to the recipe's directory.
/// The input, any former bake and the source images are never overwritten.
pub fn bake(recipe: &Path, output: &Path, sources: Option<&Path>) -> Result<Built> {
    let dir = recipe.parent().ok_or("missing recipe directory")?;
    let name = Path::new(recipe.file_name().ok_or("missing recipe filename")?);
    let bytes = asset::bytes(dir, name, 32 * 1024)?;
    let spec = Recipe::parse(&bytes)?;
    if output.try_exists()? {
        return Err(format!("expected a new output directory, got {}", output.display()).into());
    }
    let maps = maps::bake(&spec, sources.unwrap_or(dir))?;
    fs::create_dir(output)?;
    let png_bytes = maps.write(&spec, output)?;
    Ok(Built {
        pixels: spec.pixels,
        relief: spec.relief(),
        png_bytes,
    })
}
