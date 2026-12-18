//! Volumetric strands, beads, tumbling shards and incandescent trails.
use super::{
    flight::{Flight, Fragment, Path},
    mesh::{Batch, Kind, Picture},
    sample,
};
use bevy::{math::ops::sin_cos, prelude::Vec3};
use kernel::{EffectKind, TICKS_PER_SECOND};
use std::sync::LazyLock;

impl Flight {
    pub fn draw(&self, picture: &mut Picture, tick: u64) {
        let age = self.time(tick);
        let duration = if self.reduced {
            2.
        } else {
            self.launch.kind.ticks() as f32 / TICKS_PER_SECOND as f32
        };
        let left = duration - age;
        for fragment in &self.fragments {
            let time = age - fragment.delay;
            if time <= 0. {
                continue;
            }
            match self.launch.kind {
                EffectKind::Pigment | EffectKind::Water => {
                    let water = self.launch.kind == EffectKind::Water;
                    if time >= fragment.path.end
                        && let Some(deposit) = &fragment.deposit
                    {
                        let surface = if water { Kind::Puddle } else { Kind::Stain };
                        deposit.draw(picture.batch(surface), time - fragment.path.end, left);
                    }
                    let layer = if water { Kind::Water } else { Kind::Solid };
                    drop(picture.batch(layer), fragment, time, water);
                }
                EffectKind::Chips | EffectKind::HotMetal if time < fragment.life => {
                    let (path, local) = if time > fragment.path.end
                        && let Some(bounce) = fragment.bounce
                    {
                        (bounce, time - fragment.path.end)
                    } else {
                        (fragment.path, time)
                    };
                    if self.launch.kind == EffectKind::Chips {
                        chip(picture.batch(Kind::Solid), fragment, time, path, local);
                    } else {
                        spark(picture.batch(Kind::Metal), fragment, time, path, local);
                    }
                }
                _ => {}
            }
        }
    }
}

// Longitudinal position, relative radius, normal's longitudinal component.
const BEAD: [[f32; 3]; 4] = [
    [0., 0.04, -1.],
    [0.44, 0.73, -0.36],
    [0.78, 1., 0.18],
    [1., 0.035, 1.],
];
const STRAND: [[f32; 3]; 13] = [
    [0., 0.025, -1.],
    [0.067, 0.22, -0.43],
    [0.103, 0.094, 0.19],
    [0.19, 0.39, -0.29],
    [0.24, 0.032, 0.18],
    [0.41, 0.31, -0.41],
    [0.57, 0.72, -0.13],
    [0.63, 0.36, 0.32],
    [0.77, 0.071, 0.13],
    [0.84, 0.53, -0.18],
    [0.94, 1., -0.18],
    [0.982, 0.76, 0.29],
    [1., 0.04, 1.],
];

fn circle<const N: usize>() -> [(f32, f32); N] {
    std::array::from_fn(|j| sin_cos(std::f32::consts::TAU * j as f32 / N as f32))
}

static FOUR: LazyLock<[(f32, f32); 4]> = LazyLock::new(circle);
static SEVEN: LazyLock<[(f32, f32); 7]> = LazyLock::new(circle);

fn drop(batch: &mut Batch, f: &Fragment, time: f32, water: bool) {
    if batch.xyz.len() >= 98_200 {
        return;
    }
    let pull = (1. - time / 0.37).clamp(0., 1.);
    let jet = f.jet && pull > 0.;
    let trail = 0.0026
        + 0.18 * f.radius
        + if jet {
            (0.117 + 0.133 * sample(f.seed, 11)) * pull
        } else {
            0.
        };
    let tail = (time - trail).max(0.);
    let head = time.min(f.path.end);
    if tail >= head {
        return;
    }
    let fade = ((f.path.end + trail - time) / trail).clamp(0., 1.);
    let size = f.radius * fade * if f.jet { 0.62 } else { 0.84 };
    let shade = 0.7 + 0.51 * sample(f.seed, 13);
    let roughness = 0.148 + 0.118 * sample(f.seed, 15);
    let base = f.path.speed(0.).normalize().any_orthonormal_vector();
    let (a, b) = sin_cos(sample(f.seed, 16) * std::f32::consts::TAU);
    let rim = if jet {
        SEVEN.as_slice()
    } else {
        FOUR.as_slice()
    };
    let sides = rim.len() as u32;
    let rings = if jet {
        STRAND.as_slice()
    } else {
        BEAD.as_slice()
    };
    let start = batch.first();
    for (i, &[q, r, slope]) in rings.iter().enumerate() {
        let t = tail + q * (head - tail);
        let (mut p, velocity) = f.path.ring(t);
        let axis = velocity.normalize_or(Vec3::Y);
        let u = base
            .reject_from_normalized(axis)
            .normalize_or(axis.any_orthonormal_vector());
        let v = axis.cross(u);
        let across = u * a + v * b;
        let up = axis.cross(across);
        if q < 0.5 || time < f.path.end {
            p += axis * (q - 0.5) * size * 1.78;
        }
        let stretch = if jet { 1. + 0.83 * pull } else { 1. };
        let kink = if jet {
            (sample(f.seed, 40 + i as u32) - 0.5) * size * pull * 1.35
        } else {
            0.
        };
        let colour = if water {
            [0.37 * shade, 0.62 * shade, 0.76 * shade, 0.69 * fade]
        } else {
            let mid = 1. - 0.39 * r;
            [0.29 * shade * mid, 0.0031 * shade, 0.0041 * shade, 1.]
        };
        let r = if jet {
            r * (0.62 + 0.64 * sample(f.seed, 70 + i as u32))
        } else {
            r
        };
        let row = batch.first();
        for (j, &(s, c)) in rim.iter().enumerate() {
            let pos = p + across * (c * r * size * stretch + kink) + up * (s * r * size / stretch);
            let n = (across * (c / stretch) + up * (s * stretch) + axis * slope).normalize();
            batch.vertex(pos, n, colour, roughness);
            if row > start {
                let j = j as u32;
                let x = row + j;
                let y = row + (j + 1) % sides;
                batch
                    .indices
                    .extend([x - sides, y - sides, x, x, y - sides, y]);
            }
        }
    }
}

fn chip(batch: &mut Batch, f: &Fragment, time: f32, path: Path, local: f32) {
    let at = local.min(path.end);
    let mut p = path.at(at);
    let size = f.radius * ((f.life - time) / 0.28).clamp(0., 1.);
    if local >= path.end
        && let Some(hit) = path.hit
    {
        p = hit.point + hit.normal * (0.5 * size);
    }
    let spin = time - local + at;
    let r = |i| sample(f.seed, i);
    let (s, c) = sin_cos(r(8) * 5. + spin * (11. + r(9) * 23.));
    let (a, b) = sin_cos(r(10) * 5. + spin * (13. + r(11) * 17.));
    let u = Vec3::new(c, 0., s);
    let v = Vec3::new(-s * a, b, c * a);
    let w = u.cross(v);
    let rim = [u, v * 0.55, -u * 0.72, -v * 0.9];
    let shade = 0.085 + 0.28 * r(13);
    let colour = [shade * 1.1, shade, shade * 0.85, 1.];
    for i in 0..4 {
        for tip in [w * 0.36 + v * 0.11, -w * 0.48 - u * 0.17] {
            let a = rim[i];
            let b = rim[(i + 1) % 4];
            let normal = (b - a).cross(tip - a).normalize();
            let start = batch.first();
            let face = if normal.dot(tip) > 0. {
                [a, b, tip]
            } else {
                [b, a, tip]
            };
            let n = if normal.dot(tip) > 0. {
                normal
            } else {
                -normal
            };
            for x in face {
                batch.vertex(p + x * size, n, colour, 0.83);
            }
            batch.indices.extend([start, start + 1, start + 2]);
        }
    }
}

fn spark(batch: &mut Batch, f: &Fragment, time: f32, path: Path, local: f32) {
    let hot = (1. - time / f.life).clamp(0., 1.);
    let head = path.at(local.min(path.end));
    let trail = (0.013 + 0.019 * sample(f.seed, 61)) * hot;
    let since = (local - trail).max(0.);
    if since >= path.end {
        return;
    }
    let tail = path.at(since);
    let axis = (head - tail).normalize_or(Vec3::Y);
    let u = axis.any_orthonormal_vector();
    let v = axis.cross(u);
    for side in [u, v] {
        let w = f.radius * (0.5 + 0.5 * hot);
        let width = side * w;
        let core = [
            2. + 7. * hot,
            0.036 + 3.45 * hot * hot,
            0.004 + 0.52 * hot.powi(3),
            hot,
        ];
        let edge = [1.32, 0.18, 0.018, 0.061 * hot];
        let faint = [0.65, 0.033, 0.002, 0.];
        let start = batch.first();
        batch.vertex(tail, side, faint, 0.2);
        batch.vertex(head + axis * w, side, core, 0.2);
        batch.vertex(head, side, core, 0.2);
        for sign in [1., -1.] {
            let at = batch.first();
            batch.vertex(head + sign * width, side, edge, 0.2);
            batch.vertex(head + sign * width * 3.4, side, faint, 0.2);
            batch.indices.extend([
                start,
                start + 2,
                at,
                start + 1,
                start + 2,
                at,
                start,
                at,
                at + 1,
                start + 1,
                at,
                at + 1,
            ]);
        }
    }
}
