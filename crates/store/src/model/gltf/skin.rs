//! Shared checks for indexed, preweighted geometry. Each caller owns its
//! skeleton, the allowed topology and the coverage expected of each joint.
use super::super::{ASSET_BYTES, Model, Recipe, Surface, asset, basis, recipe, surface};
use super::{access, document, geometry, payload};
use kernel::{Fnv64, Result};
use rmcp::serde_json::{self, Value};
use std::path::Path;

pub(super) struct Input<'a> {
    pub data: Value,
    pub bin: Vec<u8>,
    pub spec: Recipe,
    file: &'a str,
    files: surface::Files<'a>,
    revision: Fnv64,
}

type Influence = ([u16; 4], [f32; 4]);

impl<'a> Input<'a> {
    pub fn open(dir: &'a Path, file: &'a str) -> Result<Self> {
        let path = Path::new(file);
        if path.extension().and_then(|s| s.to_str()) != Some("gltf") {
            return Err("a rig needs a local .gltf file".into());
        }
        let spec = asset::bytes(dir, &path.with_extension("recipe"), recipe::MAX_BYTES)?;
        let gltf = asset::bytes(dir, path, ASSET_BYTES)?;
        Self::parse(file, &spec, &gltf, surface::Files::Disk(dir, path))
    }

    pub fn parse(
        file: &'a str,
        recipe: &[u8],
        json: &[u8],
        files: surface::Files<'a>,
    ) -> Result<Self> {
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
        let data: Value =
            serde_json::from_slice(json).map_err(|e| format!("invalid rig glTF JSON: {e}"))?;
        document(&data, true)?;
        let bin = payload(&data, None)?;
        let mut revision = Fnv64::new();
        for bytes in [recipe, json, &bin] {
            revision.write_u64(bytes.len() as u64);
            revision.write(bytes);
        }
        Ok(Self {
            data,
            bin,
            spec,
            file,
            files,
            revision,
        })
    }

    pub fn geometry(&self) -> Result<Model> {
        geometry(&self.data, &self.bin, &self.spec, self.spec.triangles, true)
    }

    pub fn inverse(
        &self,
        out: &mut [[f32; 16]],
        pivots: &[[f32; 3]],
        label: impl Fn(usize) -> String,
    ) -> Result<()> {
        let id = &self.data["skins"][0]["inverseBindMatrices"];
        let matrices = access(&self.data, &self.bin, id, "MAT4")
            .map_err(|e| format!("inverse bind matrices: {e}"))?;
        if matrices.count != out.len() {
            return Err(format!(
                "rig needs one inverse bind matrix for each of {} joints",
                out.len()
            )
            .into());
        }
        for (i, (dst, src)) in out
            .iter_mut()
            .zip(matrices.bytes.chunks(matrices.stride))
            .enumerate()
        {
            for (slot, v) in dst.iter_mut().enumerate() {
                let b = 4 * slot;
                *v = f32::from_le_bytes(src[b..b + 4].try_into().unwrap());
                let translated = (12..15).contains(&slot);
                let want = if translated {
                    *v *= self.spec.scale;
                    -pivots[i][slot - 12]
                } else if slot % 5 == 0 {
                    1.
                } else {
                    0.
                };
                // No rotation, scaling or perspective in the inverse.
                // A few ULPs cover rounding the accumulated translations.
                let tolerance = if translated {
                    4. * f32::EPSILON * want.abs().max(1.)
                } else {
                    0.
                };
                if !v.is_finite() || (*v - want).abs() > tolerance {
                    return Err(
                        format!("inverse bind matrix {i} disagrees with {}", label(i)).into(),
                    );
                }
            }
        }
        Ok(())
    }

    /// Validate the complete palette lookup, including zero-weight slots
    /// that a vertex shader may still read.
    pub fn influences(
        &self,
        vertices: usize,
        palette: usize,
    ) -> Result<impl Iterator<Item = Result<Influence>>> {
        let attr = &self.data["meshes"][0]["primitives"][0]["attributes"];
        let joints = access(&self.data, &self.bin, &attr["JOINTS_0"], "VEC4")
            .map_err(|e| format!("rig JOINTS_0: {e}"))?;
        let weights = access(&self.data, &self.bin, &attr["WEIGHTS_0"], "VEC4")
            .map_err(|e| format!("rig WEIGHTS_0: {e}"))?;
        if joints.component != 5123 || weights.component != 5126 {
            return Err("rig needs unsigned short JOINTS_0 and float WEIGHTS_0".into());
        }
        if joints.count != vertices || weights.count != vertices {
            return Err("rig needs JOINTS_0 and WEIGHTS_0 for every vertex".into());
        }
        Ok((0..vertices).map(move |i| {
            let ids: [u16; 4] = std::array::from_fn(|j| {
                let offset = i * joints.stride + 2 * j;
                u16::from_le_bytes(joints.bytes[offset..offset + 2].try_into().unwrap())
            });
            let amounts: [f32; 4] = std::array::from_fn(|j| {
                let offset = i * weights.stride + 4 * j;
                f32::from_le_bytes(weights.bytes[offset..offset + 4].try_into().unwrap())
            });
            if amounts.iter().any(|w| !(0.0..=1.0).contains(w))
                || (amounts.iter().sum::<f32>() - 1.).abs() > 1e-5
            {
                return Err(format!(
                    "rig weights at vertex {i} must be finite, in 0..1 and sum to one"
                )
                .into());
            }
            for (slot, id) in ids.into_iter().enumerate() {
                if usize::from(id) >= palette {
                    return Err(format!("rig joint {id} out of range at vertex {i}").into());
                }
                if amounts[slot] > 0. && (0..slot).any(|j| ids[j] == id && amounts[j] > 0.) {
                    return Err(format!("rig joint {id} counted twice at vertex {i}").into());
                }
            }
            Ok((ids, amounts))
        }))
    }

    pub fn finish<'m>(
        &self,
        mesh: &'m mut Model,
        joints: &mut Vec<[u16; 4]>,
        weights: &mut Vec<[f32; 4]>,
    ) -> Result<&'m Surface> {
        let primitive = &self.data["meshes"][0]["primitives"][0];
        let mut revision = self.revision;
        let mut sources = surface::Sources {
            root: &self.data,
            bin: &self.bin,
            files: self.files,
            revision: &mut revision,
        };
        let material = sources
            .material(primitive)?
            .ok_or("rig needs a textured material")?;
        basis::check(mesh)?;
        basis::build(mesh, |source| {
            joints.push(joints[source]);
            weights.push(weights[source]);
        })?;
        mesh.validate_parts(self.spec.triangles, self.spec.parts)?;
        mesh.file = self.file.into();
        mesh.revision = revision.finish();
        Ok(mesh.material.insert(material))
    }
}
