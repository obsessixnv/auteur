//! A UV split or hard edge must not tear when adjacent joints rotate.
mod regions;

use super::{Input, Rig};
use kernel::Result;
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
    pub(super) fn bind(&mut self, input: &Input<'_>) -> Result<()> {
        let vertices = self.mesh.positions.len();
        let influences = input.influences(vertices, self.inverse.len())?;
        let mut shared = BTreeMap::new();
        let mut welded = Vec::with_capacity(vertices);
        let mut low = [[f32::INFINITY; 3]; 13];
        let mut high = [[f32::NEG_INFINITY; 3]; 13];
        for (i, row) in influences.enumerate() {
            let p = &self.mesh.positions[i];
            let (ids, amounts) = row?;
            for (id, amount) in ids.into_iter().zip(amounts) {
                if amount >= 0.5 {
                    let j = usize::from(id);
                    for (k, &coord) in p.iter().enumerate() {
                        low[j][k] = low[j][k].min(coord);
                        high[j][k] = high[j][k].max(coord);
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
}
