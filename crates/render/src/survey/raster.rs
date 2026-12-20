//! Sample one opaque fragment per cell in the delivery image. Triangle
//! coverage, projected groups, depth and UV derivatives use the same point.
use super::{Grid, Sample};
use bevy::math::{Vec2, Vec3};

#[derive(Clone, Copy, Default)]
pub(super) struct Vertex {
    // Camera space, with positive depth in front.
    pub point: Vec3,
    pub uv: Vec2,
}

impl Vertex {
    fn intersection(self, other: Self, near: f32) -> Self {
        let t = (near - self.point.z) / (other.point.z - self.point.z);
        let mut point = self.point + t * (other.point - self.point);
        point.z = near;
        Self {
            point,
            uv: self.uv + t * (other.uv - self.uv),
        }
    }
}

pub(super) struct Target {
    pub grid: Grid,
    pub samples: Vec<Sample>,
    pub near: f32,
    pub focal: f32,
    pub centre: Vec2,
    // Limit both submitted triangles and candidate sample visits. Tiny
    // triangles entirely missing the lattice still cost clipping and setup.
    pub triangles: usize,
    pub visits: usize,
}

#[derive(Clone, Copy)]
pub(super) struct Layer {
    pub slot: u32,
    pub id: u64,
    pub group: u32,
    pub coverage: u8,
}

impl Layer {
    // The pinned physical renderer uses this ordered 4 × 4 threshold
    // when an opacity binding opens the view over sixteen discrete steps.
    fn covered(self, x: u32, y: u32) -> bool {
        const THRESHOLDS: [u32; 4] = [0x0a020800, 0x060e040c, 0x09010b03, 0x050d070f];
        let value = (THRESHOLDS[(y & 3) as usize] >> ((x & 3) * 8)) & 255;
        value + u32::from(self.coverage) >= 16
    }
}

impl Target {
    pub fn draw(
        &mut self,
        vertices: &[Vertex],
        indices: &[u32],
        layer: Layer,
    ) -> crate::Result<()> {
        if layer.coverage == 0 {
            return Ok(());
        }
        self.triangles = self
            .triangles
            .checked_sub(indices.len() / 3)
            .ok_or("surface survey exceeded its triangle budget")?;
        for (ordinal, tri) in indices.as_chunks::<3>().0.iter().enumerate() {
            let face = tri.map(|i| vertices[i as usize]);
            if face.iter().all(|v| v.point.z >= self.near) {
                self.triangle(face, layer, ordinal as u32)?;
            } else if face.iter().any(|v| v.point.z >= self.near) {
                // Clip in camera space. Clamping a vertex to the near plane
                // instead moves edges and gives divergent texture gradients.
                let mut out = [Vertex::default(); 4];
                let mut count = 0;
                let mut a = face[2];
                for b in face {
                    if (a.point.z < self.near) != (b.point.z < self.near) {
                        out[count] = a.intersection(b, self.near);
                        count += 1;
                    }
                    if b.point.z >= self.near {
                        out[count] = b;
                        count += 1;
                    }
                    a = b;
                }
                for j in 2..count {
                    self.triangle([out[0], out[j - 1], out[j]], layer, ordinal as u32)?;
                }
            }
        }
        Ok(())
    }

    fn triangle(&mut self, face: [Vertex; 3], layer: Layer, ordinal: u32) -> crate::Result<()> {
        let [a, b, c] =
            face.map(|v| self.centre + Vec2::new(v.point.x, -v.point.y) * (self.focal / v.point.z));
        let (u, v) = (b - a, c - a);
        let area = u.perp_dot(v);
        // CCW in a right-handed world. Pixel rows count down.
        if area >= 0. || !area.is_finite() {
            return Ok(());
        }
        let g = self.grid;
        let low = a.min(b).min(c);
        let high = a.max(b).max(c);
        let step = g.step as f32;
        // The last partial cell may use a pixel left of its nominal centre.
        let left = (low.x / step) as u32;
        let top = (low.y / step) as u32;
        if high.x < 0.5 || high.y < 0.5 || left >= g.columns || top >= g.rows {
            return Ok(());
        }
        let right = ((high.x / step) as u32).min(g.columns - 1);
        let bottom = ((high.y / step) as u32).min(g.rows - 1);
        self.visits = self
            .visits
            .checked_sub(((right - left + 1) * (bottom - top + 1)) as usize)
            .ok_or("surface survey exceeded its sample budget, increase the grid step")?;

        // Barycentric derivatives per *delivery pixel*, independent of step.
        let ds = Vec2::new(v.y, -v.x) / area;
        let dt = Vec2::new(-u.y, u.x) / area;
        let [origin, q, r] = face.map(|v| v.uv.extend(1.) / v.point.z);
        let (q, r) = (q - origin, r - origin);
        let dx = q * ds.x + r * dt.x;
        let dy = q * ds.y + r * dt.y;
        for row in top..=bottom {
            let y = g.y(row);
            for col in left..=right {
                let x = g.x(col);
                let d = Vec2::new(x as f32 + 0.5, y as f32 + 0.5) - a;
                let s = d.dot(ds);
                let t = d.dot(dt);
                if s < 0. || t < 0. || s + t > 1. || !layer.covered(x, y) {
                    continue;
                }
                let p = origin + q * s + r * t;
                if !p.is_finite() || p.z <= 0. {
                    continue;
                }
                let index = (row * g.columns + col) as usize;
                let sample = &mut self.samples[index];
                sample.projected |= layer.group;
                let depth = p.z.recip();
                if sample.slot != 0
                    && (depth > sample.depth_m
                        || (depth == sample.depth_m && layer.id >= sample.id))
                {
                    continue;
                }
                let coord = p.truncate() * depth;
                let gradient = |d: Vec3| (d.truncate() - coord * d.z) * depth;
                let (gx, gy) = (gradient(dx), gradient(dy));
                if !gx.is_finite() || !gy.is_finite() || !depth.is_finite() {
                    return Err("unrepresentable surface depth or texture scale".into());
                }
                sample.slot = layer.slot;
                sample.id = layer.id;
                sample.triangle = ordinal;
                sample.depth_m = depth;
                sample.duv = [gx.x, gx.y, gy.x, gy.y];
            }
        }
        Ok(())
    }
}
