//! A panorama painted by direction. Only the viewpoint's rotation
//! matters. The six faces use one function, including at the edges.
mod detail;
mod panorama;
use super::{HAZE, SUN};
use bevy::{
    asset::RenderAssetUsages,
    camera::Exposure,
    light::Skybox,
    prelude::*,
    render::render_resource::{
        Extent3d, TextureDimension, TextureFormat, TextureViewDescriptor, TextureViewDimension,
    },
};
pub(super) use panorama::Panorama;
use std::{
    sync::{Mutex, OnceLock},
    thread,
};

// Small, flat banks of cumulus. Use angle measured east from north (-Z).
const BANKS: [(f32, f32, f32); 8] = [
    (0., 0.22, 0.42),
    (0.6, 0.09, 0.24),
    (1.45, 0.14, 0.34),
    (2.14, 0.24, 0.40),
    (2.82, 0.10, 0.30),
    (-2.47, 0.19, 0.38),
    (-1.68, 0.14, 0.31),
    (-0.63, 0.12, 0.29),
];
const CREAM: [u8; 3] = [255, 250, 230];

fn blend(a: [u8; 3], b: [u8; 3], t: f32) -> [u8; 3] {
    let t = t.clamp(0., 1.);
    std::array::from_fn(|i| (a[i] as f32 + (b[i] as f32 - a[i] as f32) * t).round() as u8)
}

fn scallop(x: f32) -> f32 {
    let cap = |c: f32, w: f32, h: f32| h * (1. - ((x - c) / w).powi(2)).max(0.).sqrt();
    cap(-0.74, 0.26, 0.28)
        .max(cap(-0.44, 0.31, 0.64))
        .max(cap(-0.06, 0.43, 1.))
        .max(cap(0.39, 0.30, 0.52))
        .max(cap(0.7, 0.30, 0.25))
}

pub(super) fn paint(ray: Vec3) -> [u8; 3] {
    let y = ray.y;
    if y <= 0. {
        // Floating stages look down through a bank of haze. The ridges
        // below it turn with the sky and never become collision geometry.
        if y >= -0.16 {
            return HAZE;
        }
        let heading = ray.x.atan2(-ray.z);
        let back = -0.21 + 0.028 * (heading * 10.).sin() + 0.02 * (heading * 17.).cos();
        let front = -0.30 + 0.05 * (heading * 6.).cos() + 0.026 * (heading * 14.).sin();
        if y < front {
            return blend([123, 174, 197], [64, 104, 144], (-y - 0.34) * 1.5);
        }
        return if y < back { [177, 202, 214] } else { HAZE };
    }
    let near_sun = ray.dot(SUN.normalize());
    if near_sun > 0.996 {
        return [255, 246, 177];
    }
    let mut colour = blend([155, 220, 234], [55, 135, 202], (y - 0.04) * 1.30);
    if near_sun > 0.991 {
        colour = blend(colour, [255, 223, 129], 0.48);
    } else if near_sun > 0.984 {
        colour = blend(colour, [255, 223, 129], 0.20);
    }
    if y > 0.61 {
        return colour;
    }
    let azimuth = ray.x.atan2(-ray.z);
    // Flat cloud bases and little streaks of reflected light.
    for &(centre, height, width) in &BANKS {
        let mut angle = azimuth - centre;
        if angle > std::f32::consts::PI {
            angle -= std::f32::consts::TAU;
        }
        if angle < -std::f32::consts::PI {
            angle += std::f32::consts::TAU;
        }
        let x = angle / width;
        if x.abs() < 1. {
            let crest = height * scallop(x);
            if y < crest {
                return if y > crest * 0.86 && y > 0.025 {
                    CREAM
                } else {
                    HAZE
                };
            }
        }
        let high = (angle + 0.20) / width;
        let base = height * 1.72 + 0.09;
        if high.abs() < 0.56 && y > base && y < base + height * 0.39 * scallop(high / 0.56) {
            return if y - base < 0.009 {
                [201, 227, 235]
            } else {
                CREAM
            };
        }
        if (high - 0.49).abs() < 0.31 && (y - base + 0.024).abs() < 0.004 {
            return CREAM;
        }
    }
    blend(HAZE, colour, y * 19.)
}

// WebGPU face order. Bevy samples the cube in a left-handed basis.
pub(super) fn direction(face: u32, u: f32, v: f32) -> Vec3 {
    match face {
        0 => Vec3::new(1., -v, u),
        1 => Vec3::new(-1., -v, -u),
        2 => Vec3::new(u, 1., -v),
        3 => Vec3::new(u, -1., v),
        4 => Vec3::new(u, -v, -1.),
        _ => Vec3::new(-u, -v, 1.),
    }
    .normalize()
}

pub(super) fn brightness() -> f32 {
    Exposure::default().exposure().recip()
}

// A worker owns an entire scanline. Rows can finish in any order, but
// the face layout and each texel's sample order are fixed. Count rays,
// since the smallest lighting maps integrate hundreds per output texel.
pub(super) fn pixels<T: Default + Clone + Send>(
    side: u32,
    rays: usize,
    sample: impl Fn(u32, u32, u32) -> T + Sync,
) -> Vec<T> {
    let count = (6 * side * side) as usize;
    let mut pixels = vec![T::default(); count];
    let row = |index: usize, output: &mut [T]| {
        let face = index as u32 / side;
        let y = index as u32 % side;
        for (x, pixel) in output.iter_mut().enumerate() {
            *pixel = sample(face, x as u32, y);
        }
    };
    let rows = pixels.chunks_exact_mut(side as usize).enumerate();
    if count * rays < 32_768 {
        for (index, output) in rows {
            row(index, output);
        }
    } else {
        let workers = thread::available_parallelism().map_or(1, |n| n.get().min(4));
        let queue = Mutex::new(rows);
        let work = || loop {
            let Some((index, output)) = queue.lock().unwrap().next() else {
                break;
            };
            row(index, output);
        };
        thread::scope(|scope| {
            for _ in 1..workers {
                if thread::Builder::new().spawn_scoped(scope, work).is_err() {
                    break;
                }
            }
            work();
        });
    }
    pixels
}

const SIDE: u32 = 512;
pub(super) fn skybox(world: &mut World) -> Skybox {
    static SKY: OnceLock<Vec<u8>> = OnceLock::new();
    let data = SKY.get_or_init(|| {
        let coord = |p: u32, j: f32| (2. * p as f32 + j) / SIDE as f32 - 1.;
        pixels(SIDE, 4, |face, x, y| {
            // Resolve sub-texel highlights once on the CPU. Sampling
            // has no per-frame jitter or clock-dependent phase.
            let mut sum = [2_u16; 3];
            for (i, j) in [(0.25, 0.75), (0.75, 1.75), (1.25, 0.25), (1.75, 1.25)] {
                let rgb = paint(direction(face, coord(x, i), coord(y, j)));
                for (v, c) in sum.iter_mut().zip(rgb) {
                    *v += u16::from(c);
                }
            }
            let [r, g, b] = sum.map(|v| (v / 4) as u8);
            [r, g, b, 255]
        })
        .into_flattened()
    });
    cube(world, SIDE, data.clone())
}

fn cube(world: &mut World, side: u32, data: Vec<u8>) -> Skybox {
    let mut image = Image::new(
        Extent3d {
            width: side,
            height: side,
            depth_or_array_layers: 6,
        },
        TextureDimension::D2,
        data,
        TextureFormat::Rgba8UnormSrgb,
        RenderAssetUsages::RENDER_WORLD,
    );
    image.texture_view_descriptor = Some(TextureViewDescriptor {
        dimension: Some(TextureViewDimension::Cube),
        ..default()
    });
    Skybox {
        image: Some(world.resource_mut::<Assets<Image>>().add(image)),
        // Store artist colours in sRGB. Undo the fixed exposure multiplier.
        brightness: brightness(),
        ..default()
    }
}

#[test]
fn ordered_cube_rows_match_serial_sampling_on_both_sides_of_the_worker_cutoff() {
    for side in [1_u32, 63, 101] {
        let expected: Vec<_> = (0..6)
            .flat_map(|face| (0..side).flat_map(move |y| (0..side).map(move |x| [face, x, y])))
            .collect();
        for rays in [1, 512] {
            assert_eq!(pixels(side, rays, |face, x, y| [face, x, y]), expected);
        }
    }
}
