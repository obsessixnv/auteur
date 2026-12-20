//! Sixteen procedural brush impressions in linear light. Shape, colour and
//! normal all come from the same signed thickness field.
use super::sample;
use bevy::{
    asset::RenderAssetUsages,
    image::ImageSampler,
    math::ops::{atan2, hypot, sin, sin_cos},
    prelude::{Image, Vec3},
    render::render_resource::{Extent3d, TextureDimension, TextureFormat},
};

// Offset the footprint along the incoming travel, measured in half lengths.
pub(super) const ADVANCE: f32 = 0.17;
const TILE: usize = 128;
const SIDE: usize = TILE * 4;

fn image(width: usize, height: usize, data: Vec<u8>) -> Image {
    let mut image = Image::new(
        Extent3d {
            width: width as u32,
            height: height as u32,
            depth_or_array_layers: 1,
        },
        TextureDimension::D2,
        data,
        TextureFormat::Rgba8Unorm,
        RenderAssetUsages::RENDER_WORLD,
    );
    image.sampler = ImageSampler::linear();
    image
}

// Linear interpolation between two texel centres gives each vertex a
// continuously changing roughness without allocating a material per mark.
pub(super) fn finish() -> Image {
    image(2, 1, vec![0, 0, 0, 255, 0, 255, 0, 255])
}

pub(super) fn roughness(level: f32) -> [f32; 2] {
    [0.25 + 0.5 * level, 0.5]
}

pub(super) fn uv(tile: usize, x: f32, y: f32) -> [f32; 2] {
    [
        (tile % 4) as f32 + 0.5 + 0.5 * x,
        (tile / 4) as f32 + 0.5 + 0.5 * y,
    ]
    .map(|a| a * 0.25)
}

fn unit(i: usize) -> f32 {
    (2 * i + 1) as f32 / TILE as f32 - 1.
}

struct Brush(Vec<f32>);

impl Brush {
    fn ellipse(&mut self, centre: [f32; 2], radii: [f32; 2], angle: f32) {
        let [rx, ry] = radii;
        let (s, c) = sin_cos(angle);
        let edge =
            |coord: f32| ((coord + 1.) * (TILE as f32 * 0.5)).clamp(0., TILE as f32) as usize;
        let range = |a, r| edge(a - r - 0.04)..edge(a + r + 0.04);
        let dx = c.abs() * rx + s.abs() * ry;
        let dy = c.abs() * ry + s.abs() * rx;
        for j in range(centre[1], dy) {
            for i in range(centre[0], dx) {
                let x = unit(i) - centre[0];
                let y = unit(j) - centre[1];
                let a = (x * c + y * s) / rx;
                let b = (y * c - x * s) / ry;
                let layer = (1. - (a * a + b * b).sqrt()) * rx.min(ry);
                let old = &mut self.0[j * TILE + i];
                // Round the joins of merging drops.
                let blend = (0.023 - (*old - layer).abs()).max(0.);
                *old = old.max(layer) + 10. * blend * blend;
            }
        }
    }

    fn new(tile: usize) -> Self {
        let mut brush = Self(vec![-1.; TILE * TILE]);
        let r = |i| sample(0x10ac + tile as u32, i);
        if tile >= 12 {
            // A narrow rivulet with a gathering bead at its lower end.
            let phase = r(12) * 6.;
            let wander = |x| {
                0.21 * sin(2.4 * x + phase)
                    + 0.095 * sin(11. * x + phase)
                    + 0.036 * sin(31. * x - phase)
            };
            for j in 0..TILE {
                for i in 0..TILE {
                    let x = unit(i);
                    let width = 0.103
                        + 0.045 * sin(x * 11. + phase)
                        + 0.061 * r(6)
                        + 0.028 * sin(37. * x - phase);
                    let inside = width - (unit(j) - wander(x)).abs();
                    brush.0[j * TILE + i] = inside.min(x + 0.96).min(0.82 - x);
                }
            }
            brush.ellipse([0.805, wander(0.805)], [0.116, 0.31 + 0.23 * r(9)], 0.);
            brush.ellipse([-0.78, wander(-0.78)], [0.13, 0.39], 0.);
            if tile % 2 == 1 {
                brush.ellipse([-0.44, wander(-0.44) + 0.29], [0.19, 0.085], 1.28);
            }
            return brush;
        }

        // Tiny satellite drops have surface tension enough to stay rounded.
        if tile >= 10 {
            brush.ellipse([-0.08, 0.], [0.59, 0.58], 0.);
            brush.ellipse([0.31, 0.], [0.34, 0.25], 0.);
            brush.ellipse([0.78, 0.14], [0.071, 0.046], 0.18);
            return brush;
        }

        // The narrow axis in the atlas expands across a splash, while +X
        // is already stretched along the incoming travel on the receiver.
        // Keep a compact core at first contact. The rim breaks up into
        // fingers that throw separate beads rather than parallel streaks.
        let glancing = tile >= 6;
        let width = if glancing { 0.317 } else { 0.405 };
        let bias = if glancing { 0.71 } else { 0.19 };
        let curl = r(0) * 0.48 - 0.24;
        let centre = [-ADVANCE, 0.];
        brush.ellipse(centre, [0.213 + 0.11 * r(1), width], curl);
        for i in 0..15 {
            let k = 12 * i + 10;
            let phase = (i as f32 + 0.8 * r(k)) * (std::f32::consts::TAU / 15.);
            let (s, c) = sin_cos(phase);
            let reach = 0.6 + 0.37 * r(k + 1);
            let dx = reach * (0.66 * c + 0.38 * bias);
            let dy = reach * (0.755 * s + curl * c);
            let angle = atan2(dy, dx);
            let length = hypot(dx, dy);
            let path = |f: f32| [centre[0] + dx * f, centre[1] + dy * f];
            let spread = 0.064 + 0.098 * r(k + 2);
            brush.ellipse(path(0.39), [length * 0.266, spread], angle);
            let streak = 0.115 + 0.147 * r(k + 3);
            brush.ellipse(path(0.55), [length * streak, spread * 0.49], angle);
            let bead = 0.041 + 0.051 * r(k + 4);
            brush.ellipse(path(0.84 + 0.18 * r(k + 5)), [bead * 0.75, bead], 0.);
        }
        // Detached runs break away downstream. A thin tail bleeds into
        // progressively smaller beads rather than fading to a hard line.
        for i in 0..6 {
            let k = 8 * i + 209;
            let side = (r(k) - 0.5) * 1.047;
            let length = 0.11 + 0.25 * r(k + 1);
            let start = 0.15 + 0.33 * r(k + 2);
            let thick = 0.02 + 0.062 * r(k + 3);
            let tilt = curl + 0.69 * side;
            brush.ellipse([start, side], [length, thick], tilt);
            let bead = 0.037 + 0.038 * r(k + 4);
            brush.ellipse(
                [start + length + 0.063, side + tilt * length],
                [bead * 0.77, bead],
                0.,
            );
        }
        for i in 0..85 {
            let k = 5 * i + 277;
            let x = 1.74 * r(k) - 0.82;
            let y = (r(k + 1) - 0.5) * 1.746;
            let bead = 0.013 + 0.053 * r(k + 2).powi(3);
            brush.ellipse([x, y], [bead * 0.74, bead], 0.24 * y);
        }
        brush
    }
}

fn mipmaps(mut image: Image) -> Image {
    let data = image.data.as_mut().unwrap();
    let mut size = SIDE;
    // Stop before adjacent cells could blend into one another.
    while size > 32 {
        let base = data.len() - 4 * size * size;
        for y in 0..size / 2 {
            for x in 0..size / 2 {
                let top = base + (x + y * size) * 8;
                let bottom = top + size * 4;
                for c in 0..4 {
                    let sum: u16 = [top, top + 4, bottom, bottom + 4]
                        .into_iter()
                        .map(|i| data[i + c] as u16)
                        .sum();
                    data.push(((sum + 2) / 4) as u8);
                }
            }
        }
        image.texture_descriptor.mip_level_count += 1;
        size /= 2;
    }
    image
}

pub(super) fn brushes() -> (Image, Image) {
    let mut colour = vec![0; SIDE * SIDE * 4];
    let mut normal = colour.clone();
    for tile in 0..16 {
        let mut field = Brush::new(tile).0;
        for j in 0..TILE {
            for i in 0..TILE {
                let k = j * TILE + i;
                let noise = |step: usize| {
                    let cell = |x, y| sample(tile as u32 + step as u32, (x + TILE * y) as u32);
                    let blend = |a: f32, b: f32, x| a + (b - a) * x;
                    let row = |y| {
                        blend(
                            cell(i / step, y),
                            cell(i / step + 1, y),
                            (i % step) as f32 / step as f32,
                        )
                    };
                    blend(
                        row(j / step),
                        row(j / step + 1),
                        (j % step) as f32 / step as f32,
                    ) - 0.5
                };
                let grain = noise(1);
                let rough = if tile < 10 { 1. } else { 0.29 };
                let texture =
                    0.105 * noise(13) + 0.061 * noise(5) + 0.047 * noise(2) + 0.039 * grain;
                let edge = 0.958 - unit(i).abs().max(unit(j).abs());
                field[k] = (field[k] + rough * texture).min(edge);
            }
        }
        let height = |k: usize| (field[k].max(0.) * 9.).min(1.).sqrt();
        for j in 0..TILE {
            for i in 0..TILE {
                let k = i + j * TILE;
                let to = 4 * ((j + (tile / 4) * TILE) * SIDE + i + (tile % 4) * TILE);
                let grain = sample(k as u32, tile as u32);
                let depth = height(k);
                let alpha = (255. * (0.5 + 49. * field[k])).clamp(0., 255.) as u8;
                let shade = (236. - 120. * depth - 25. * grain) as u8;
                colour[to..to + 4].copy_from_slice(&[shade, shade, shade, alpha]);
                let dx = height(k - usize::from(i > 0)) - height(k + usize::from(i + 1 < TILE));
                let dy = height(k - TILE * usize::from(j > 0))
                    - height(k + TILE * usize::from(j + 1 < TILE));
                let bump = Vec3::new(dx, dy, 1.26)
                    .normalize()
                    .to_array()
                    .map(|n| (127.5 * n + 127.5).round() as u8);
                normal[to..to + 4].copy_from_slice(&[bump[0], bump[1], bump[2], 255]);
            }
        }
    }
    (
        mipmaps(image(SIDE, SIDE, colour)),
        mipmaps(image(SIDE, SIDE, normal)),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn falling_drops_keep_a_wet_core_and_separate_beads_at_half_resolution() {
        let (colour, _) = brushes();
        let data = &colour.data.unwrap()[SIDE * SIDE * 4..];
        const N: usize = TILE / 2;
        for tile in 0..10 {
            let wet = |x: usize, y: usize| {
                let col = tile % 4 * N + x;
                let row = tile / 4 * N + y;
                data[4 * (row * SIDE / 2 + col) + 3] >= 108
            };
            let strike = (N as f32 * (1. - ADVANCE) * 0.5) as usize;
            assert!(wet(strike, N / 2));
            let mut islands = 0;
            let mut pixels = 0;
            let mut extent = [0; 2];
            let mut seen = [false; N * N];
            for y in 0..N {
                for x in 0..N {
                    if seen[x + y * N] || !wet(x, y) {
                        continue;
                    }
                    let mut edge = vec![(x, y)];
                    let mut count = 0;
                    while let Some((u, v)) = edge.pop() {
                        if std::mem::replace(&mut seen[u + v * N], true) || !wet(u, v) {
                            continue;
                        }
                        assert!(u > 0 && v > 0 && u + 1 < N && v + 1 < N);
                        count += 1;
                        extent[usize::from(v > N / 2)] += usize::from(v.abs_diff(N / 2) > N / 5);
                        edge.extend([(u - 1, v), (u + 1, v), (u, v - 1), (u, v + 1)]);
                    }
                    pixels += count;
                    islands += usize::from(count >= 3);
                }
            }
            eprintln!("{tile} islands {islands} pixels {pixels} extent {extent:?}");
            assert!(islands >= 6 && (350..=1640).contains(&pixels));
            assert!(extent.into_iter().all(|n| n >= 14));
        }
    }
}
