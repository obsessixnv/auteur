//! A named, translation-only glTF skeleton in a standing bind pose.
//! The first thirteen pivots drive the mesh. The five endpoints measure it.
mod binding;
mod clips;
mod hierarchy;
#[cfg(test)]
mod tests;

use super::super::{ASSET_BYTES, Model, Recipe, asset, basis, recipe, surface};
use super::{access, document, fields, geometry, number, one, optional, payload};
pub use clips::Clip;
use kernel::{Fnv64, Result};
use rmcp::serde_json;
use std::{
    collections::BTreeMap,
    path::Path,
    sync::{Arc, OnceLock},
};

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Rig {
    pub mesh: Model,
    pub joints: Vec<[u16; 4]>,
    pub weights: Vec<[f32; 4]>,
    /// Local translations in metres in the order of Self::NAMES.
    pub offsets: [[f32; 3]; 18],
    /// Inverse binds for the joint pivots, column-major.
    pub inverse: [[f32; 16]; 13],
    /// The red channel of the finish map controls dyed cloth.
    pub tint: bool,
    /// Named local joint rotations available as motor targets.
    pub clips: BTreeMap<String, Clip>,
}

impl Rig {
    pub const NAMES: [&str; 18] = [
        "Chest",
        "Head",
        "Hips",
        "LeftUpperLeg",
        "LeftLowerLeg",
        "LeftFoot",
        "LeftUpperArm",
        "LeftLowerArm",
        "RightUpperLeg",
        "RightLowerLeg",
        "RightFoot",
        "RightUpperArm",
        "RightLowerArm",
        "Crown",
        "LeftSole",
        "LeftHand",
        "RightSole",
        "RightHand",
    ];

    /// End of each weighted segment. The Hips pivot is already the centre.
    pub const ENDS: [usize; 13] = [1, 13, 2, 4, 5, 14, 7, 15, 9, 10, 16, 12, 17];

    pub const PARENTS: [Option<usize>; 18] = [
        Some(2),
        Some(0),
        None,
        Some(2),
        Some(3),
        Some(4),
        Some(0),
        Some(6),
        Some(2),
        Some(8),
        Some(9),
        Some(0),
        Some(11),
        Some(1),
        Some(5),
        Some(7),
        Some(10),
        Some(12),
    ];

    /// World-space pivots in the unposed model, including its endpoints.
    pub fn pivots(&self) -> [[f32; 3]; 18] {
        let mut points = self.offsets;
        for i in [0, 1].into_iter().chain(3..18) {
            let parent = Self::PARENTS[i].unwrap();
            points[i] = std::array::from_fn(|j| points[parent][j] + self.offsets[i][j]);
        }
        points
    }
}

pub fn load_rig(dir: &Path, file: &str) -> Result<Rig> {
    let path = Path::new(file);
    if path.extension().and_then(|s| s.to_str()) != Some("gltf") {
        return Err("a rig needs a local .gltf file".into());
    }
    let spec = asset::bytes(dir, &path.with_extension("recipe"), recipe::MAX_BYTES)?;
    let gltf = asset::bytes(dir, path, ASSET_BYTES)?;
    decode(file, &spec, &gltf, surface::Files::Disk(dir, path))
}

fn decode(file: &str, recipe: &[u8], json: &[u8], files: surface::Files<'_>) -> Result<Rig> {
    if recipe.len() as u64 > recipe::MAX_BYTES || json.len() as u64 > ASSET_BYTES {
        return Err("rig exceeds recipe or glTF byte limit".into());
    }
    let spec = Recipe::parse(std::str::from_utf8(recipe)?)?;
    if spec.lod.is_some() {
        return Err("rig recipe cannot use lod on weighted geometry".into());
    }
    if spec.longest.is_some() || spec.simplify {
        return Err(
            "rig recipe requires uniform scale and pre-weighted geometry without simplification"
                .into(),
        );
    }
    let data: serde_json::Value =
        serde_json::from_slice(json).map_err(|e| format!("invalid rig glTF JSON: {e}"))?;
    document(&data, true)?;
    let bin = payload(&data, None)?;
    let mut revision = Fnv64::new();
    for bytes in [recipe, json, &bin] {
        revision.write_u64(bytes.len() as u64);
        revision.write(bytes);
    }
    let mut rig = Rig::skeleton(&data, &bin, spec.scale)?;
    rig.clips = clips::read(&data, &bin)?;
    rig.mesh = geometry(&data, &bin, &spec, spec.triangles, true)?;
    rig.bind(&data, &bin)?;
    let primitive = &data["meshes"][0]["primitives"][0];
    let mut sources = surface::Sources {
        root: &data,
        bin: &bin,
        files,
        revision: &mut revision,
    };
    let material = sources
        .material(primitive)?
        .ok_or("rig needs a textured material")?;
    if let Some(mask) = data["asset"]["extras"].get("auteurTint") {
        if mask != "roughness.r" {
            return Err("rig auteurTint expects roughness.r".into());
        }
        let (a, b) = (&material.colour, &material.roughness);
        if (a.width, a.height) != (b.width, b.height) {
            return Err("rig tint needs matching colour and roughness dimensions".into());
        }
        rig.tint = true;
    }
    rig.mesh.material = Some(material);
    basis::check(&rig.mesh)?;
    basis::build(&mut rig.mesh)?;
    rig.copy_splits();
    rig.mesh.validate(spec.triangles)?;
    rig.mesh.file = file.into();
    rig.mesh.revision = revision.finish();
    Ok(rig)
}

macro_rules! bundled {
    ($file:literal) => {
        include_bytes!(concat!(
            env!("CARGO_MANIFEST_DIR"),
            "/../../scenes/body/porter/",
            $file
        ))
    };
}

const PORTER_GLTF: &[u8] = bundled!("mara.gltf");
const PORTER_RECIPE: &[u8] = bundled!("mara.recipe");
const TEXTURES: &[(&str, &[u8])] = &[
    ("mara.png", bundled!("mara.png")),
    ("mara-relief.png", bundled!("mara-relief.png")),
    ("mara-finish.png", bundled!("mara-finish.png")),
];

/// Default wardrobe for existing hiker scenes, even in a standalone build.
/// It passes through the same importer as world-relative files.
pub fn porter() -> Result<Arc<Rig>> {
    static MODEL: OnceLock<std::result::Result<Arc<Rig>, String>> = OnceLock::new();
    MODEL
        .get_or_init(|| {
            decode(
                "hiker",
                PORTER_RECIPE,
                PORTER_GLTF,
                surface::Files::Bundle(TEXTURES),
            )
            .map(Arc::new)
            .map_err(|e| format!("bundled porter: {e}"))
        })
        .clone()
        .map_err(Into::into)
}
