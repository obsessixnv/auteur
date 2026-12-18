//! Checked triangle meshes and rigs. The kernel only receives physical geometry.
//! This is an offline subset of glTF 2.0. See decision 0023.
mod basis;
mod enamel;
mod fit;
mod gltf;
mod orientation;
mod provider;
mod recipe;
mod reduce;
mod surface;
pub use gltf::deform::{DeformMesh, load_deform};
pub use gltf::rig::{Clip, Rig, load_rig, porter};
pub use provider::{Built, rebuild};
pub use surface::sharing_textures;
pub(crate) use surface::{Decodes, ImageUse, image, sprite_sheet};

use crate::asset;
use kernel::{Fnv64, Result};
pub use recipe::Recipe;
use std::{collections::BTreeMap, path::Path, sync::Arc};

pub const MAX_TRIANGLES: usize = 20_000;
pub(super) const MAX_SOURCE_TRIANGLES: usize = 80_000;
pub(super) const ASSET_BYTES: u64 = 16 * 1024 * 1024;
const MIN_SCALE: f32 = 0.01;
const MAX_SCALE: f32 = 100.0;
pub type Models = BTreeMap<u64, Arc<Model>>;

/// Pixels are unpremultiplied RGBA8. Colour is sRGB. Data maps are linear.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Texture {
    pub width: u32,
    pub height: u32,
    pub rgba: Arc<[u8]>,
    /// An explicit glTF LINEAR minFilter requests the original level only.
    pub base_level_only: bool,
}

/// The red channel is linear visibility to indirect light. A packed map
/// owns the finish red channel, which rules out other uses of that mask.
#[derive(Clone, Debug, PartialEq)]
pub enum Occlusion {
    Packed,
    Separate(Texture),
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Surface {
    pub colour: Texture,
    pub normal: Texture,
    /// Green carries roughness, blue carries metalness, as in glTF.
    pub roughness: Texture,
    pub occlusion: Option<Occlusion>,
    pub tint: [f32; 3],
    pub roughness_factor: f32,
    pub metallic_factor: f32,
}

/// A second static mesh for small projections. It draws with its parent's
/// material and has its own tangent basis, bounds and geometry revision.
#[derive(Clone, Debug, PartialEq)]
pub struct Detail {
    pub pixels: u32,
    pub reduced: Model,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Model {
    pub file: String,
    /// Fingerprint of the inputs, so replacing a mesh at the same path
    /// invalidates the displayed copy and respects director fixed values.
    pub revision: u64,
    pub positions: Vec<[f32; 3]>,
    pub normals: Vec<[f32; 3]>,
    pub indices: Vec<u32>,
    pub uvs: Vec<[f32; 2]>,
    /// MikkTSpace, with the sign convention of Bevy's generated tangents.
    pub tangents: Vec<[f32; 4]>,
    pub material: Option<Surface>,
    pub detail: Option<Box<Detail>>,
    pub source_triangles: usize,
    /// Full box dimensions when the world asks for automatic fitting.
    pub fitted: Option<[f32; 3]>,
}

pub fn load(dir: &Path, file: &str) -> Result<Model> {
    let path = Path::new(file);
    if path.extension().and_then(|s| s.to_str()) != Some("gltf") {
        return Err("a body model needs a local .gltf file".into());
    }
    let recipe = asset::bytes(dir, &path.with_extension("recipe"), recipe::MAX_BYTES)?;
    let spec = Recipe::parse(std::str::from_utf8(&recipe)?)?;
    let json = asset::bytes(dir, path, ASSET_BYTES)?;
    let mut revision = Fnv64::new();
    revision.write(&recipe);
    revision.write(&json);
    let mut model = checked(dir, path, &spec, &json, &mut revision)?;
    model.file = file.into();
    model.revision = revision.finish();
    if let Some(detail) = &mut model.detail {
        revision.write(b"lod");
        detail.reduced.file = file.into();
        detail.reduced.revision = revision.finish();
    }
    Ok(model)
}

/// Shared by import and preflight of an explicitly rebuilt file. A bad
/// source has to fail before the reducer can make a defect disappear.
fn checked(
    dir: &Path,
    path: &Path,
    recipe: &Recipe,
    json: &[u8],
    revision: &mut Fnv64,
) -> Result<Model> {
    if json.len() as u64 > ASSET_BYTES {
        return Err(format!("glTF JSON exceeds {ASSET_BYTES} bytes").into());
    }
    let data: rmcp::serde_json::Value =
        rmcp::serde_json::from_slice(json).map_err(|e| format!("invalid glTF JSON: {e}"))?;
    let bin = gltf::buffer(&data, dir, path)?;
    revision.write(&bin);
    let limit = if recipe.simplify {
        MAX_SOURCE_TRIANGLES
    } else {
        recipe.triangles
    };
    let mut model = gltf::mesh(&data, &bin, recipe, limit)?;
    let primitive = &data["meshes"][0]["primitives"][0];
    let mut sources = surface::Sources {
        root: &data,
        bin: &bin,
        files: surface::Files::Disk(dir, path),
        revision,
    };
    model.material = sources.material(primitive)?;
    let textured = model.material.is_some();
    model.finish_mesh(recipe.triangles, textured, recipe.parts)?;
    if let Some((target, pixels)) = recipe.lod {
        let accepted = model.indices.len() / 3;
        if target >= accepted {
            return Err(
                format!("recipe lod must be below the accepted {accepted} triangles").into(),
            );
        }
        // Start from the accepted mesh, including any seam splits. Copy
        // only the reducer's inputs, never the bitmaps or old tangents.
        let mut reduced = Model {
            positions: model.positions.clone(),
            normals: model.normals.clone(),
            indices: model.indices.clone(),
            uvs: model.uvs.clone(),
            source_triangles: accepted,
            ..Model::default()
        };
        reduced
            .finish_mesh(target, textured, recipe.parts)
            .map_err(|e| format!("recipe lod: {e}"))?;
        model.detail = Some(Box::new(Detail { pixels, reduced }));
    }
    Ok(model)
}

fn check_scale(scale: f32) -> Result<f32> {
    if !(MIN_SCALE..=MAX_SCALE).contains(&scale) {
        return Err(format!("model scale {scale} outside bounds {MIN_SCALE}..{MAX_SCALE}").into());
    }
    Ok(scale)
}

fn check_normal(normal: &[f32; 3]) -> Result<()> {
    let len2 = normal.iter().map(|x| x * x).sum::<f32>();
    if !len2.is_finite() || (len2 - 1.).abs() > 0.01 {
        return Err("model normals must be finite unit vectors".into());
    }
    Ok(())
}

impl Model {
    fn finish_mesh(&mut self, budget: usize, textured: bool, parts: usize) -> Result<()> {
        if self.indices.len() / 3 > budget {
            let before = self.bounds();
            reduce::reduce(self, budget)?;
            if self.bounds() != before {
                return Err("mesh simplification changed its physical size".into());
            }
            self.validate_parts(budget, parts)?;
        }
        if textured || !self.uvs.is_empty() {
            basis::check(self)?;
        }
        if textured {
            // The input topology was checked on import or immediately
            // after reduction. Tangent generation changes an index only
            // when it appends a vertex for a seam.
            let previous = self.positions.len();
            basis::build(self, |_| {})?;
            if self.positions.len() != previous {
                self.validate_parts(budget, parts)?;
            }
        }
        Ok(())
    }

    #[cfg(test)]
    fn validate(&self, budget: usize) -> Result<()> {
        self.validate_parts(budget, 1)
    }

    /// Count connected components after welding identical positions. A
    /// normal or texture seam must never be counted as a separate part.
    fn validate_parts(&self, budget: usize, parts: usize) -> Result<()> {
        let n = self.indices.len() / 3;
        if n == 0 || !self.indices.len().is_multiple_of(3) {
            return Err("model needs a nonempty triangle list".into());
        }
        if n > budget {
            return Err(format!("triangle budget exceeded: {n} triangles, limit {budget}").into());
        }
        if self.normals.len() != self.positions.len() {
            return Err("model needs one normal per vertex".into());
        }
        for normal in &self.normals {
            check_normal(normal)?;
        }
        let mut min = [f32::INFINITY; 3];
        let mut max = [f32::NEG_INFINITY; 3];
        for p in &self.positions {
            for i in 0..3 {
                if !p[i].is_finite() || p[i].abs() > MAX_SCALE {
                    return Err(format!(
                        "model scale outside bounds: vertex {p:?} beyond {MAX_SCALE} m"
                    )
                    .into());
                }
                min[i] = min[i].min(p[i]);
                max[i] = max[i].max(p[i]);
            }
        }
        let span = (0..3).map(|i| max[i] - min[i]).fold(0.0, f32::max);
        check_scale(span).map_err(|e| format!("{e} m for longest side"))?;

        let mut points = BTreeMap::new();
        let mut used = vec![false; self.positions.len()];
        let mut adjacent = vec![Vec::<u32>::new(); self.positions.len()];
        let mut orientation = orientation::Check::default();
        for (face, triangle) in self.indices.as_chunks::<3>().0.iter().enumerate() {
            let mut ids = [0; 3];
            for (dest, &idx) in ids.iter_mut().zip(triangle) {
                let v = idx as usize;
                let p = self
                    .positions
                    .get(v)
                    .ok_or_else(|| format!("glTF index {idx} outside vertex range"))?;
                used[v] = true;
                let key = p.map(|x| if x == 0.0 { 0 } else { x.to_bits() });
                *dest = *points.entry(key).or_insert(idx);
            }
            let [a, b, c] = ids;
            if a == b || b == c || c == a {
                return Err("degenerate triangle with repeated vertices".into());
            }
            let [p, q, r] = triangle.map(|i| self.positions[i as usize].map(f64::from));
            let u: [f64; 3] = std::array::from_fn(|i| q[i] - p[i]);
            let v: [f64; 3] = std::array::from_fn(|i| r[i] - p[i]);
            let normal = std::array::from_fn(|i| {
                let (j, k) = ((i + 1) % 3, (i + 2) % 3);
                u[j] * v[k] - u[k] * v[j]
            });
            if normal == [0.; 3] {
                return Err("degenerate triangle with collinear vertices".into());
            }
            orientation.triangle(face, *triangle, ids, &self.normals, normal)?;
            // Each triangle is a cycle. Reachability along these directed
            // edges is equivalent to reachability in the undirected mesh.
            adjacent[a as usize].push(b);
            adjacent[b as usize].push(c);
            adjacent[c as usize].push(a);
        }
        let mut stack = Vec::new();
        let mut count = 0;
        for &root in points.values() {
            if adjacent[root as usize].is_empty() {
                continue;
            }
            count += 1;
            stack.push(root);
            while let Some(i) = stack.pop() {
                stack.append(&mut adjacent[i as usize]);
            }
        }
        let unused = used.iter().filter(|x| !**x).count();
        if count != parts || unused != 0 {
            let expected = if parts == 1 {
                "one connected mesh".to_string()
            } else {
                format!("{parts} rigid parts")
            };
            return Err(format!(
                "expected {expected}, found {count} connected parts, {unused} unused vertices"
            )
            .into());
        }
        orientation.finish()
    }
}
