//! Checked, static triangle meshes. The kernel only receives the collider.
//! This is an offline subset of glTF 2.0. See decision 0023.
mod gltf;
mod provider;
mod recipe;
pub use provider::{Built, rebuild};

use crate::asset;
use kernel::{Fnv64, Result};
pub use recipe::Recipe;
use std::{collections::BTreeMap, path::Path, sync::Arc};

pub const MAX_TRIANGLES: usize = 20_000;
pub(super) const ASSET_BYTES: u64 = 16 * 1024 * 1024;
const MIN_SCALE: f32 = 0.01;
const MAX_SCALE: f32 = 100.0;
pub type Models = BTreeMap<u64, Arc<Model>>;

#[derive(Clone, Debug, PartialEq)]
pub struct Model {
    pub file: String,
    /// Fingerprint of the inputs, so replacing a mesh at the same path
    /// invalidates the displayed copy and respects director fixed values.
    pub revision: u64,
    pub positions: Vec<[f32; 3]>,
    pub normals: Vec<[f32; 3]>,
    pub indices: Vec<u32>,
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
    let data: rmcp::serde_json::Value =
        rmcp::serde_json::from_slice(&json).map_err(|e| format!("invalid glTF JSON: {e}"))?;
    let bin = gltf::buffer(&data, dir, path)?;
    revision.write(&bin);
    let mut model = gltf::mesh(&data, &bin, spec.scale, spec.triangles)?;
    model.file = file.into();
    model.revision = revision.finish();
    Ok(model)
}

fn check_scale(scale: f32) -> Result<f32> {
    if !(MIN_SCALE..=MAX_SCALE).contains(&scale) {
        return Err(format!("model scale {scale} outside bounds {MIN_SCALE}..{MAX_SCALE}").into());
    }
    Ok(scale)
}

impl Model {
    /// Require one connected surface. Weld duplicate vertex positions, so
    /// splitting a vertex at a normal seam does not create an island.
    fn validate(&self, budget: usize) -> Result<()> {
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
        for triangle in self.indices.as_chunks::<3>().0 {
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
            // Each triangle is a cycle. Reachability along these directed
            // edges is equivalent to reachability in the undirected mesh.
            adjacent[a as usize].push(b);
            adjacent[b as usize].push(c);
            adjacent[c as usize].push(a);
        }
        let mut stack = vec![self.indices[0]];
        let mut reached = 0;
        while let Some(i) = stack.pop() {
            let next = &mut adjacent[i as usize];
            if !next.is_empty() {
                reached += 1;
                stack.append(next);
            }
        }
        if reached != points.len() || !used.iter().all(|u| *u) {
            return Err(format!("expected one connected mesh, reached {reached} of {} welded vertices, {} unused vertices",points.len(),used.iter().filter(|x|!**x).count()).into());
        }
        Ok(())
    }
}
