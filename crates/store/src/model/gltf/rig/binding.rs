//! A UV split or hard edge must not tear when adjacent joints rotate.
mod regions;

use super::{Rig, access};
use kernel::Result;
use rmcp::serde_json::Value;
use std::collections::BTreeMap;

fn key(p: [f32; 3]) -> [u32; 3] {
    p.map(|x| if x == 0. { 0 } else { x.to_bits() })
}

/// Weld exact positions. The next neighbour around a vertex is given by the
/// triangle's third corner. One closed loop must use every incident face.
fn closed(indices: &[u32], welded: &[usize]) -> Result<()> {
    let mut next = BTreeMap::new();
    let mut fans = BTreeMap::new();
    for &[a, b, c] in indices.as_chunks::<3>().0 {
        for (u, v, w) in [(a, b, c), (b, c, a), (c, a, b)] {
            let [u, v, w] = [u, v, w].map(|i| welded[i as usize]);
            if next.insert((u, v), w).is_some() {
                return Err("rig surface repeats a directed edge".into());
            }
            fans.entry(u).or_insert((v, 0usize)).1 += 1;
        }
    }
    for (u, (first, count)) in fans {
        if count < 3 {
            return Err("rig surface needs at least three triangles at each vertex".into());
        }
        let mut v = first;
        for i in 1..=count {
            v = *next
                .get(&(u, v))
                .ok_or_else(|| format!("open edge in rig surface at vertex {u}"))?;
            if (v == first) != (i == count) {
                return Err(format!("rig surface has a split fan at vertex {u}").into());
            }
        }
    }
    Ok(())
}

impl Rig {
    pub(super) fn bind(&mut self, root: &Value, bin: &[u8]) -> Result<()> {
        let attr = &root["meshes"][0]["primitives"][0]["attributes"];
        let joints = access(root, bin, &attr["JOINTS_0"], "VEC4")
            .map_err(|e| format!("rig JOINTS_0: {e}"))?;
        let weights = access(root, bin, &attr["WEIGHTS_0"], "VEC4")
            .map_err(|e| format!("rig WEIGHTS_0: {e}"))?;
        if joints.component != 5123 || weights.component != 5126 {
            return Err("rig needs unsigned short JOINTS_0 and float WEIGHTS_0".into());
        }
        if joints.count != self.mesh.positions.len() || weights.count != joints.count {
            return Err("rig needs JOINTS_0 and WEIGHTS_0 for every vertex".into());
        }

        let mut shared = BTreeMap::new();
        let mut welded = Vec::with_capacity(joints.count);
        let mut low = [[f32::INFINITY; 3]; 13];
        let mut high = [[f32::NEG_INFINITY; 3]; 13];
        for (i, p) in self.mesh.positions.iter().enumerate() {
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
            let mut active = [false; 13];
            for (id, amount) in ids.into_iter().zip(amounts) {
                // Even an influence multiplied by zero can index the GPU palette.
                let j = usize::from(id);
                if j >= active.len() {
                    return Err(format!("rig joint {id} out of range at vertex {i}").into());
                }
                if amount > 0. {
                    if active[j] {
                        return Err(format!("rig joint {id} counted twice at vertex {i}").into());
                    }
                    active[j] = true;
                    if amount >= 0.5 {
                        for (k, &coord) in p.iter().enumerate() {
                            low[j][k] = low[j][k].min(coord);
                            high[j][k] = high[j][k].max(coord);
                        }
                    }
                }
            }
            let source = *shared.entry(key(*p)).or_insert(i);
            if source != i && (self.joints[source] != ids || self.weights[source] != amounts) {
                return Err(format!(
                    "rig seam at vertex {i} differs from vertex {source} in joints or weights"
                )
                .into());
            }
            self.joints.push(ids);
            self.weights.push(amounts);
            welded.push(source);
        }
        // Merely mentioning each joint is insufficient. A swapped boot can
        // still pass normalization, seam and inverse bind checks. In the
        // standing pose, each body's centre must fit inside the bounds of
        // the vertices actually controlled by that joint.
        let pivots = self.pivots();
        for (i, end) in Self::ENDS.into_iter().enumerate() {
            if low[i][0] > high[i][0] {
                return Err(format!(
                    "rig joint {} has no dominant vertex influence",
                    Self::NAMES[i]
                )
                .into());
            }
            for k in 0..3 {
                let centre = (pivots[i][k] + pivots[end][k]) * 0.5;
                if !(low[i][k]..=high[i][k]).contains(&centre) {
                    return Err(format!(
                        "rig weights do not cover the midpoint of {}",
                        Self::NAMES[i]
                    )
                    .into());
                }
            }
            let x = pivots[i][0];
            if (x < 0. && high[i][0] > 0.) || (x > 0. && low[i][0] < 0.) {
                return Err(format!(
                    "rig weights cross the standing midline for {}",
                    Self::NAMES[i]
                )
                .into());
            }
        }
        closed(&self.mesh.indices, &welded)?;
        regions::check(self, &welded)
    }

    /// The tangent builder duplicates the vertex on one side of a mirrored
    /// seam. Give the duplicate exactly the same skinning as the original.
    pub(super) fn copy_splits(&mut self) {
        let n = self.joints.len();
        if self.mesh.positions.len() == n {
            return;
        }
        let sources: BTreeMap<_, _> = self.mesh.positions[..n]
            .iter()
            .enumerate()
            .map(|(i, &p)| (key(p), i))
            .collect();
        for p in &self.mesh.positions[n..] {
            let source = sources[&key(*p)];
            self.joints.push(self.joints[source]);
            self.weights.push(self.weights[source]);
        }
    }
}
