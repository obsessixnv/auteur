//! Spray uses the particle layer's existing mesh and blend pass.
use super::{Batch, Ink, sample};
use bevy::{
    asset::RenderAssetUsages,
    image::ImageSampler,
    prelude::*,
    render::render_resource::{Extent3d, TextureDimension, TextureFormat},
};

// The left tile is a torn film of water, the right a single bead. Mip
// levels conserve coverage as the fine lace recedes from the camera.
pub(super) fn brushes() -> Image {
    const N: u32 = 128;
    let mut pixels = Vec::new();
    for y in 0..N {
        for x in 0..2 * N {
            let at = |i| (i as f32 + 0.5 - N as f32 * 0.5) / 54.;
            let r2 = at(x % N).powi(2) + at(y).powi(2);
            let density = if x < N {
                let grain = |step: u32| {
                    let noise = |a, b| sample(step, a + b * N);
                    let blend = |a: f32, b: f32, f: f32| a + (b - a) * f;
                    let (u, v) = (x / step, y / step);
                    let row = |j| {
                        blend(
                            noise(u, j),
                            noise(u + 1, j),
                            (x % step) as f32 / step as f32,
                        )
                    };
                    blend(row(v), row(v + 1), (y % step) as f32 / step as f32)
                };
                let froth = grain(17) + grain(7) + grain(3) + 1.4 * grain(1);
                (1. - r2).max(0.) * (0.035 + (froth - 2.14).clamp(0., 0.965))
            } else {
                (1. - 1.2 * r2).clamp(0., 1.)
            };
            pixels.extend([255, 255, 255, (255. * density) as u8]);
        }
    }
    // Constant UV (0,0) keeps vertex-coloured dust and sparks unchanged.
    pixels[3] = 255;
    let mut image = Image::new(
        Extent3d {
            width: 2 * N,
            height: N,
            depth_or_array_layers: 1,
        },
        TextureDimension::D2,
        pixels,
        TextureFormat::Rgba8UnormSrgb,
        RenderAssetUsages::RENDER_WORLD,
    );
    let data = image.data.as_mut().unwrap();
    let mut n = N as usize;
    while n > 8 {
        let start = data.len() - 8 * n * n;
        for y in 0..n / 2 {
            for x in 0..n {
                let i = start + (y * 2 * n + x) * 8 + 3;
                let sum: u16 = [i, i + 4, i + 8 * n, i + 8 * n + 4]
                    .into_iter()
                    .map(|j| data[j] as u16)
                    .sum();
                data.extend([255, 255, 255, ((sum + 2) / 4) as u8]);
            }
        }
        image.texture_descriptor.mip_level_count += 1;
        n /= 2;
    }
    image.sampler = ImageSampler::linear();
    image
}

impl Batch {
    fn stamp(&mut self, p: Vec3, u: Vec3, v: Vec3, colour: Ink, tile: f32) {
        let (a, b, c, d) = (p - u - v, p + u - v, p + u + v, p - u + v);
        self.xyz.extend([a, b, c, a, c, d].map(|v| v.to_array()));
        self.colours.extend([colour; 6]);
        let (l, r) = (tile + 0.025, tile + 0.475);
        self.uv.extend([
            [l, 0.05],
            [r, 0.05],
            [r, 0.95],
            [l, 0.05],
            [r, 0.95],
            [l, 0.95],
        ]);
    }

    // One tongue of a splash. The airborne sheet breaks into droplets
    // with related launch velocities. Fine mist loses speed much sooner.
    pub(super) fn spray(
        &mut self,
        centre: Vec3,
        jet: Vec3,
        size: f32,
        t: f32,
        fade: f32,
        seed: u32,
    ) {
        let fall = Vec3::Y * (4.905 * t * t);
        let width = size.sqrt();
        let r = |i| sample(seed, i);
        if let Some(eye) = self.eye {
            let wet = fade * size.min(1.);
            let projected = jet.cross(eye * Vec3::Z).normalize_or(eye * Vec3::X);
            let rise = (eye * Vec3::Z).cross(projected);
            // Slower, spreading veil. A pair of broken crests runs ahead.
            for j in 0..3 {
                let (travel, radius, opacity) = match j {
                    0 => (0.63 / (1. + 2.8 * t), 0.11 + 1.37 * t, 0.11 * wet),
                    1 => (0.56 / (1. + 1.6 * t), 0.096 + 0.84 * t, 0.36 * wet * fade),
                    _ => (0.79 / (1. + 0.85 * t), 0.058 + 0.51 * t, 0.81 * wet * fade),
                };
                let p = centre + jet * (t * travel) - fall * (0.18 + j as f32 * 0.39);
                let radius = radius * width * (0.61 + 0.81 * r(2 * j));
                let span = radius * (1.16 + 1.02 * r(2 * j + 1));
                let (mut u, mut v) = (projected * radius, rise * span);
                // At the launch height, keep the mist low to avoid a
                // straight cut where a large brush intersects the water.
                let altitude = (p.y - centre.y).abs() + 0.025;
                let scale = (altitude / (u.y.abs() + v.y.abs()).max(0.001)).min(1.);
                u.y *= scale;
                v.y *= scale;
                let tint = 0.65 + 0.20 * j as f32;
                self.stamp(
                    p,
                    u,
                    v,
                    [0.73 * tint, 0.91 * tint, 1.05 * tint, opacity],
                    0.,
                );
            }
        }

        // Weak launches shed fewer beads. Keep the opaque fallback
        // below the existing budget for a single dust burst.
        let drops = if self.eye.is_some() {
            6 + (5. * size) as u32
        } else {
            10
        };
        for i in 0..drops {
            let d = |j: u32| r(6 + 7 * i + j);
            let scatter = Vec3::new(d(0) - 0.5, d(1) - 0.5, d(2) - 0.5) * size;
            let velocity = jet * (0.48 + 0.77 * d(3)) + scatter * 2.1;
            // Rational drag along the launch direction and world gravity.
            // Stretch each bead along the derivative of its flight path.
            let drag = 1. / (1. + (0.36 + d(4)) * t);
            let p = centre + velocity * (t * drag) - fall;
            let speed = velocity * (drag * drag) - Vec3::Y * (9.81 * t);
            let along = speed.normalize_or(Vec3::Y);
            let radius = (0.003 + 0.0105 * d(5)) * width.max(1.) * (0.58 + 0.42 * fade);
            let tail = speed * (0.0034 * fade);
            let light = 0.54 + 0.48 * d(6) + if d(6) > 0.83 { 1.2 } else { 0. };
            let glint = |a| [0.88 * light, light, 1.04 * light, a];
            if let Some(eye) = self.eye {
                let side = along.cross(eye * Vec3::Z).normalize_or(eye * Vec3::X) * radius;
                let tip = (eye * Vec3::Z).cross(side);
                let shine = glint(fade * (1.65 - 0.65 * fade));
                self.stamp(p, side, tip + tail, shine, 0.5);
            } else {
                // Solid droplets lose area as they fade. Give their
                // facets enough width to keep the highlights visible.
                let radius = radius * 2.15 * fade;
                let blue = [0.26, 0.51, 0.7, 1.];
                let u = along.any_orthonormal_vector() * radius;
                let v = along.cross(u);
                let ring = [p + u, p - u * 0.5 + v * 0.87, p - u * 0.5 - v * 0.87];
                for j in 0..3 {
                    let (a, b) = (ring[j], ring[(j + 1) % 3]);
                    self.face([p + along * radius, a, b], [glint(1.), blue, blue]);
                    self.face([p - along * radius - tail, b, a], [blue; 3]);
                }
            }
        }
    }
}
