//! A point on a folded surface cannot be recovered by finding the closest
//! triangle to the *current* joint. The event names the material point in
//! bind metres. Keep that triangle and follow the same three corners.
mod paint;
#[cfg(test)]
mod tests;
pub(super) use paint::Paint;

use super::receivers::{Bounds, Face, Index};
use crate::Looks;
use bevy::prelude::{Mat3, Mat4, Quat, Vec3};
use kernel::BodyState;
use std::collections::{BTreeMap, BTreeSet, btree_map::Entry};
use store::skin::Binding;

const EDGE: u32 = u32::MAX;
// This query only absorbs rounding on the way back from a posed triangle.
// The much larger tolerance for a rigid proxy would reach through fabric.
const TOLERANCE: f32 = 0.00015;
const MAX_CANDIDATES: usize = 1024;

struct Vertex {
    p: Vec3,
    n: Vec3,
    joints: [u16; 4],
    weights: [f32; 4],
}

impl Vertex {
    // UV and tangent splits can cross a stain. A coincident corner with
    // different skinning can separate in another pose and must stay apart.
    fn weld(&self) -> ([u32; 3], [(u16, u32); 4]) {
        let point = self
            .p
            .to_array()
            .map(|x| if x == 0. { 0 } else { x.to_bits() });
        let mut bones = std::array::from_fn(|i| {
            if self.weights[i] == 0. {
                (0, 0)
            } else {
                (self.joints[i], self.weights[i].to_bits())
            }
        });
        bones.sort_unstable();
        (point, bones)
    }

    fn pose(&self, palette: &[Mat4]) -> (Vec3, Vec3) {
        // Bevy 0.20.1 render/skinning.wesl blends four joint matrices,
        // then uses the inverse transpose for each vertex normal.
        let mut m = Mat4::ZERO;
        for (&slot, &weight) in self.joints.iter().zip(&self.weights) {
            if weight > 0. {
                m += palette[slot as usize] * weight;
            }
        }
        let p = (m * self.p.extend(1.)).truncate();
        let n = Mat3::from_mat4(m).inverse_or_zero().transpose() * self.n;
        (p, n.normalize_or_zero())
    }
}

struct Triangle {
    vertices: [u32; 3],
    adjacent: [u32; 3],
}

#[derive(Clone, Copy)]
struct Tagged(Face, u32);
impl From<Tagged> for Face {
    fn from(value: Tagged) -> Self {
        value.0
    }
}

/// One active palette per instance. The geometry is rebuilt only on a
/// change to the authored mesh, fit, or assignment of bodies to joints.
pub(super) struct Surface {
    revision: u64,
    parts: Vec<u64>,
    centres: Vec<[f32; 3]>,
    vertices: Vec<Vertex>,
    triangles: Vec<Triangle>,
    index: Index<Tagged>,
    palette: Vec<Mat4>,
}

fn connect(vertices: &[Vertex], triangles: &mut [Triangle]) {
    let mut keys = BTreeMap::new();
    let welded: Vec<_> = vertices
        .iter()
        .map(|vertex| {
            let next = keys.len() as u32;
            *keys.entry(vertex.weld()).or_insert(next)
        })
        .collect();
    let mut edges = Vec::with_capacity(triangles.len() * 3);
    for (i, face) in triangles.iter().enumerate() {
        let [a, b, c] = face.vertices.map(|id| welded[id as usize]);
        for (k, (x, y)) in [(a, b), (b, c), (c, a)].into_iter().enumerate() {
            edges.push(((x.min(y), x.max(y)), x < y, i, k));
        }
    }
    edges.sort_unstable_by_key(|e| e.0);
    for group in edges.chunk_by(|x, y| x.0 == y.0) {
        // Stop at open, inconsistent and non-manifold boundaries.
        if let &[(_, u, i, a), (_, v, j, b)] = group
            && u != v
            && i != j
        {
            triangles[i].adjacent[a] = j as u32;
            triangles[j].adjacent[b] = i as u32;
        }
    }
}

impl Surface {
    fn new(binding: Binding<'_>) -> Self {
        let vertices: Vec<_> = binding
            .positions
            .iter()
            .enumerate()
            .map(|(i, &p)| Vertex {
                p: Vec3::from_array(p),
                n: Vec3::from_array(binding.mesh.normals[i]),
                joints: binding.joints[i],
                weights: binding.weights[i],
            })
            .collect();
        let mut triangles: Vec<_> = binding
            .mesh
            .indices
            .as_chunks::<3>()
            .0
            .iter()
            .map(|&vertices| Triangle {
                vertices,
                adjacent: [EDGE; 3],
            })
            .collect();
        connect(&vertices, &mut triangles);
        let index = Index::new(
            triangles
                .iter()
                .enumerate()
                .map(|(id, t)| Tagged(Face(t.vertices.map(|i| vertices[i as usize].p)), id as u32))
                .collect(),
        );
        Self {
            revision: binding.mesh.revision,
            parts: binding.parts.to_vec(),
            centres: binding.centres.into_owned(),
            vertices,
            triangles,
            index,
            palette: Vec::with_capacity(binding.parts.len()),
        }
    }

    fn same(&self, id: u64, looks: &Looks<'_>) -> bool {
        if let Some(d) = looks.deforms.and_then(|m| m.get(&id)) {
            return self.revision == d.asset.mesh.revision && self.parts == d.parts;
        }
        looks.skins.and_then(|m| m.get(&id)).is_some_and(|h| {
            self.parts == h.parts
                && self.centres == h.rest
                && looks
                    .rigs
                    .and_then(|m| m.get(&id))
                    .is_some_and(|rig| self.revision == rig.mesh.revision)
        })
    }

    fn pose(&mut self, states: &[BodyState], covered: &BTreeSet<u64>) {
        for (&id, &centre) in self.parts.iter().zip(&self.centres) {
            if !covered.contains(&id) {
                return;
            }
            let Ok(i) = states.binary_search_by_key(&id, |b| b.id) else {
                return;
            };
            let b = &states[i];
            let world = Mat4::from_rotation_translation(
                Quat::from_array(b.rotation),
                Vec3::from_array(b.position),
            );
            self.palette
                .push(world * Mat4::from_translation(-Vec3::from_array(centre)));
        }
    }

    fn face(&self, id: u32) -> Face {
        Face(
            self.triangles[id as usize]
                .vertices
                .map(|i| self.vertices[i as usize].p),
        )
    }

    fn anchor(&self, point: Vec3, velocity: Vec3) -> Option<(u32, Vec3)> {
        let pad = Vec3::splat(TOLERANCE);
        let mut answer = None;
        let mut best = (TOLERANCE * TOLERANCE, f32::MAX, u32::MAX);
        let mut touching = BTreeSet::new();
        let mut tested = 0;
        self.index
            .visit(Bounds(point - pad, point + pad), |Tagged(f, id)| {
                tested += 1;
                if tested > MAX_CANDIDATES {
                    answer = None;
                    return false;
                }
                let normal = f.normal();
                if normal != Vec3::ZERO {
                    let p = f.closest(point, normal);
                    let score = (p.distance_squared(point), normal.dot(velocity), id);
                    if score.0 <= TOLERANCE * TOLERANCE {
                        touching.insert(id);
                    }
                    if score < best {
                        best = score;
                        answer = Some((id, p));
                    }
                }
                true
            });
        let (first, p) = answer.filter(|_| best.1 <= 0.)?;
        // The same material point can belong to unrelated sheets that
        // separate later. Withhold that ambiguous mark. A split along a
        // welded seam is fine if all touching faces connect at the point.
        if touching.len() > 1 {
            let mut queue = vec![first];
            touching.remove(&first);
            while let Some(id) = queue.pop() {
                for &next in &self.triangles[id as usize].adjacent {
                    if touching.remove(&next) {
                        queue.push(next);
                    }
                }
            }
            if !touching.is_empty() {
                return None;
            }
        }
        Some((first, p))
    }
}

#[derive(Default)]
pub(super) struct Surfaces {
    roots: BTreeMap<u64, Surface>,
    slots: BTreeMap<u64, (u64, usize)>,
    mounted: BTreeSet<u64>,
}

impl Surfaces {
    /// Return whether material coordinates have changed. Prepare even when
    /// no launch has occurred so contact never has to build adjacency.
    pub fn sync(&mut self, looks: &Looks<'_>, enabled: bool) -> bool {
        let Some(light) = looks.lighting.filter(|l| enabled && !l.stains.is_empty()) else {
            let changed = !self.roots.is_empty();
            if changed {
                *self = Self::default();
            }
            return changed;
        };
        let ids = &light.stains;
        let previous = self.roots.len();
        self.roots
            .retain(|id, surface| ids.contains(id) && surface.same(*id, looks));
        let mut changed = self.roots.len() != previous;
        for &id in ids {
            let Entry::Vacant(slot) = self.roots.entry(id) else {
                continue;
            };
            let binding = if let Some(d) = looks.deforms.and_then(|m| m.get(&id)) {
                Binding::deform(d)
            } else if let (Some(h), Some(rig)) = (
                looks.skins.and_then(|m| m.get(&id)),
                looks.rigs.and_then(|m| m.get(&id)),
            ) {
                Binding::skin(h, rig)
            } else {
                continue;
            };
            slot.insert(Surface::new(binding));
            changed = true;
        }
        // A selected rigid attachment owns contacts to its joint. Keep
        // that joint in the cloth palette so its neighbours still bend.
        if changed || !self.mounted.iter().eq(light.stain_mounts.keys()) {
            self.mounted = light.stain_mounts.keys().copied().collect();
            self.slots.clear();
            for (&root, surface) in &self.roots {
                for (i, &id) in surface.parts.iter().enumerate() {
                    if !self.mounted.contains(&id) {
                        self.slots.insert(id, (root, i));
                    }
                }
            }
            return true;
        }
        false
    }

    pub fn pose(
        &mut self,
        states: &[BodyState],
        covered: &BTreeSet<u64>,
        active: impl Iterator<Item = u64>,
    ) {
        for surface in self.roots.values_mut() {
            surface.palette.clear();
        }
        for id in active {
            if let Some((root, _)) = self.slots.get(&id)
                && let Some(surface) = self.roots.get_mut(root)
                && surface.palette.is_empty()
            {
                surface.pose(states, covered);
            }
        }
    }

    pub fn get(&self, id: u64) -> Option<(&Surface, Vec3)> {
        let &(root, slot) = self.slots.get(&id)?;
        let surface = &self.roots[&root];
        Some((surface, Vec3::from_array(surface.centres[slot])))
    }
}
