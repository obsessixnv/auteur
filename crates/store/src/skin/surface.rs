//! Material coordinates common to offline contact queries and rendering.
//! Both importers validate translation-only inverse bind matrices.
use super::{Deform, Hiker};
use crate::model::{Model, Rig};
use std::borrow::Cow;

const MAX_RECEIVERS: usize = 128;
const MAX_TRIANGLES: usize = 262_144;

pub(crate) fn check_stains(world: &crate::World) -> kernel::Result<()> {
    let mut total = 0;
    for &id in &world.lighting.stains {
        let (parts, mesh): (&[u64], &Model) = if let Some(d) = world.deforms.get(&id) {
            (&d.parts, &d.asset.mesh)
        } else if let Some(h) = world.skins.get(&id) {
            (&h.parts, &world.rigs[&id].mesh)
        } else {
            return Err(format!("{id}.stains needs a weighted receiver").into());
        };
        if parts.iter().any(|&part| part > 9_007_199_254_740_991) {
            return Err(format!("{id}.stains needs exactly representable body IDs").into());
        }
        total += mesh.indices.len() / 3;
        if world.lighting.stains.len() > MAX_RECEIVERS || total > MAX_TRIANGLES {
            return Err(format!(
                "at most {MAX_RECEIVERS} .stains receivers with {MAX_TRIANGLES} triangles in total"
            )
            .into());
        }
    }
    Ok(())
}

#[test]
fn weighted_surface_budget_counts_every_instance() {
    use std::{path::Path, sync::Arc};

    let mut world = crate::load(Path::new("../../scenes/pennant/ribbon.world")).unwrap();
    world.lighting.stains.insert(10);
    let binding = Arc::make_mut(world.deforms.get_mut(&10).unwrap());
    let asset = Arc::make_mut(&mut binding.asset);
    asset.mesh.indices.resize(MAX_TRIANGLES * 3 / 2, 0);
    let same_mesh = world.deforms[&10].clone();
    world.deforms.insert(12, same_mesh.clone());
    world.lighting.stains.insert(12);
    check_stains(&world).unwrap();
    world.deforms.insert(14, same_mesh);
    world.lighting.stains.insert(14);
    assert!(check_stains(&world).is_err());
}

/// Earlier standing rigs allow different hip spacings. Shift the bind
/// vertices with the same weights that drive the displayed animation.
pub fn fit_hips(rig: &Rig, hips: [f32; 2], points: &mut [[f32; 3]]) {
    let [left, right] = [hips[0] - rig.offsets[3][0], hips[1] - rig.offsets[8][0]];
    if left != 0. || right != 0. {
        for ((p, indices), weights) in points.iter_mut().zip(&rig.joints).zip(&rig.weights) {
            for (&bone, &weight) in indices.iter().zip(weights) {
                p[0] += weight
                    * match bone {
                        3..=5 => left,
                        8..=10 => right,
                        _ => 0.,
                    };
            }
        }
    }
}

/// A checked, ordered palette in the mesh's bind pose. Subtract the
/// corresponding centre before applying any body's displayed transform.
pub struct Binding<'a> {
    pub parts: &'a [u64],
    pub centres: Cow<'a, [[f32; 3]]>,
    pub positions: Cow<'a, [[f32; 3]]>,
    pub joints: &'a [[u16; 4]],
    pub weights: &'a [[f32; 4]],
    pub mesh: &'a Model,
}

impl<'a> Binding<'a> {
    pub fn deform(binding: &'a Deform) -> Self {
        let asset = &binding.asset;
        Self {
            parts: &binding.parts,
            centres: Cow::Owned(
                asset
                    .inverse
                    .iter()
                    .map(|m| [-m[12], -m[13], -m[14]])
                    .collect(),
            ),
            positions: Cow::Borrowed(&asset.mesh.positions),
            joints: &asset.joints,
            weights: &asset.weights,
            mesh: &asset.mesh,
        }
    }

    pub fn skin(hiker: &'a Hiker, rig: &'a Rig) -> Self {
        let hips = [3, 8].map(|i| hiker.rest[i][0] - hiker.rest[2][0]);
        let mut positions = rig.mesh.positions.clone();
        fit_hips(rig, hips, &mut positions);
        Self {
            parts: &hiker.parts,
            centres: Cow::Borrowed(&hiker.rest),
            positions: Cow::Owned(positions),
            joints: &rig.joints,
            weights: &rig.weights,
            mesh: &rig.mesh,
        }
    }
}
