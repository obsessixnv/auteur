//! Skin just the triangles reached by this shot. Only the bind-space
//! partition and the joint bounds are shared across poses or placements.
use super::{Bounds, Index, corners};
use crate::framing::Sight;
use bevy::math::{Mat4, Quat, Vec3, Vec4};
use kernel::BodyState;
use std::{
    collections::BTreeMap,
    sync::{Arc, OnceLock},
};
use store::{
    model::DeformMesh,
    skin::{Deform, Deforms},
};

#[cfg(test)]
mod tests;

type Boxes = Box<[(usize, Bounds)]>;

struct Geometry {
    bounds: Boxes,
    tree: OnceLock<Index<Boxes>>,
}

pub struct Skin {
    id: u64,
    binding: Arc<Deform>,
    geometry: Arc<Geometry>,
}

impl Skin {
    pub fn selected(bindings: &Deforms, include: impl Fn(u64) -> bool) -> Vec<Self> {
        let mut loaded = BTreeMap::new();
        let mut skins = Vec::new();
        for (&id, binding) in bindings {
            if !include(id) {
                continue;
            }
            let asset = &binding.asset;
            let geometry = loaded.entry(Arc::as_ptr(asset)).or_insert_with(|| {
                Arc::new(Geometry {
                    bounds: boxes(asset, 0..asset.mesh.positions.len()),
                    tree: OnceLock::new(),
                })
            });
            skins.push(Self {
                id,
                binding: binding.clone(),
                geometry: geometry.clone(),
            });
        }
        skins
    }

    pub fn contains(&self, id: u64) -> bool {
        self.binding.parts.contains(&id)
    }

    pub fn trace(&self, bodies: &[BodyState], sight: &mut Sight, active: u16) {
        let asset = &self.binding.asset;
        let mut palette = Vec::with_capacity(self.binding.parts.len());
        for (id, inverse) in self.binding.parts.iter().zip(&asset.inverse) {
            // Drawing drops the entire skin on a partial frame.
            let Ok(i) = bodies.binary_search_by_key(id, |p| p.id) else {
                return;
            };
            let body = &bodies[i];
            let joint = Mat4::from_rotation_translation(
                Quat::from_array(body.rotation),
                Vec3::from_array(body.position),
            );
            palette.push(joint * Mat4::from_cols_array(inverse));
        }
        let mut pose = Pose {
            id: self.id,
            asset,
            palette,
            vertices: [None; 64],
        };
        let active = pose.candidates(&self.geometry.bounds, sight, active);
        if active == 0 {
            return;
        }
        let tree = self.geometry.tree.get_or_init(|| {
            Index::new(&asset.mesh, |_, triangles| {
                boxes(
                    asset,
                    triangles.iter().flat_map(|&t| corners(&asset.mesh, t)),
                )
            })
        });
        pose.visit(tree, 0, sight, active);
    }
}

// Each joint gets a box around all the bind positions it influences in
// this subtree. Even a small positive weight must participate.
fn boxes(asset: &DeformMesh, vertices: impl Iterator<Item = usize>) -> Boxes {
    let mut bounds = vec![Bounds::EMPTY; asset.inverse.len()];
    for v in vertices {
        let point = Vec3::from_array(asset.mesh.positions[v]);
        for (joint, weight) in asset.joints[v].into_iter().zip(asset.weights[v]) {
            if weight > 0. {
                bounds[usize::from(joint)].include(point);
            }
        }
    }
    bounds
        .into_iter()
        .enumerate()
        .filter(|(_, b)| b.low.x <= b.high.x)
        .collect()
}

struct Pose<'a> {
    id: u64,
    asset: &'a DeformMesh,
    palette: Vec<Mat4>,
    // Adjacent triangles often share an index. Keep a few posed points
    // without clearing a buffer the size of the whole mesh on every shot.
    vertices: [Option<(usize, Vec3)>; 64],
}

impl Pose<'_> {
    fn vertex(&mut self, v: usize) -> Vec3 {
        let slot = v % self.vertices.len();
        if let Some((id, p)) = self.vertices[slot]
            && id == v
        {
            return p;
        }
        let p = Vec3::from_array(self.asset.mesh.positions[v]).extend(1.);
        let mut point = Vec4::ZERO;
        for (joint, weight) in self.asset.joints[v].into_iter().zip(self.asset.weights[v]) {
            if weight > 0. {
                point += self.palette[usize::from(joint)] * p * weight;
            }
        }
        let point = point.truncate();
        self.vertices[slot] = Some((v, point));
        point
    }

    fn candidates(&self, boxes: &[(usize, Bounds)], sight: &Sight, active: u16) -> u16 {
        let (mut low, mut high) = (Vec4::INFINITY, Vec4::NEG_INFINITY);
        for &(joint, b) in boxes {
            let m = self.palette[joint];
            // Take both endpoints of each column's contribution before
            // summing. The extrema can come from different rotated corners.
            let (x, xx) = (m.x_axis * b.low.x, m.x_axis * b.high.x);
            let (y, yy) = (m.y_axis * b.low.y, m.y_axis * b.high.y);
            let (z, zz) = (m.z_axis * b.low.z, m.z_axis * b.high.z);
            low = low.min(x.min(xx) + y.min(yy) + z.min(zz) + m.w_axis);
            high = high.max(x.max(xx) + y.max(yy) + z.max(zz) + m.w_axis);
        }
        // Non-negative weighted points lie in the union's enclosing box.
        // Allow the importer's 1e-5 weight sum tolerance and rounding in
        // the weighted sum and the ray interval, including a distant eye.
        let (low, high) = (low.truncate(), high.truncate());
        let magnitude = low.abs().max(high.abs()).max(Vec3::ONE);
        let pad = magnitude * 1e-5 + (magnitude + sight.rays[0].eye.abs()) * (16. * f32::EPSILON);
        let bounds = Bounds {
            low: low - pad,
            high: high + pad,
        };
        let mut candidates = 0;
        for i in samples(active) {
            if bounds.meets(&sight.rays[i], sight.nearest[i]) {
                candidates |= 1 << i;
            }
        }
        candidates
    }

    fn visit(&mut self, tree: &Index<Boxes>, node: usize, sight: &mut Sight, active: u16) {
        let n = &tree.nodes[node];
        if n.right != 0 {
            for child in [node + 1, n.right] {
                let mask = self.candidates(&tree.nodes[child].bounds, sight, active);
                if mask != 0 {
                    self.visit(tree, child, sight, mask);
                }
            }
            return;
        }
        for &t in &tree.order[n.first..n.first + n.count] {
            let points = corners(&self.asset.mesh, t).map(|v| self.vertex(v));
            for i in samples(active) {
                if let Some(depth) = sight.rays[i].triangle(points, sight.nearest[i]) {
                    sight.record(i, self.id, depth);
                }
            }
        }
    }
}

fn samples(mut mask: u16) -> impl Iterator<Item = usize> {
    std::iter::from_fn(move || {
        if mask == 0 {
            return None;
        }
        let i = mask.trailing_zeros();
        mask &= mask - 1;
        Some(i as usize)
    })
}
