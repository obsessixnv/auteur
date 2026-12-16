//! Angular strips in the same frame as the default painted sky. The
//! equirectangular image need not extend all the way to the poles.
use super::{Skybox, Vec3, World, blend, cube, direction};
use std::f32::consts::{FRAC_PI_2, PI, TAU};
use store::{lighting::Horizon, model::Texture};

pub(in crate::style) struct Panorama<'a> {
    image: &'a Texture,
    full: bool,
    yaw: f32,
    row: f32,
    pixels_per_radian: f32,
    top: [u8; 3],
    bottom: [u8; 3],
}

impl<'a> Panorama<'a> {
    pub(in crate::style) fn new(source: &'a Horizon) -> Self {
        let image = &source.texture;
        let mean = |y: u32| {
            let row = &image.rgba[(y * image.width * 4) as usize..];
            std::array::from_fn(|i| {
                let sum: u32 = row
                    .chunks_exact(4)
                    .take(image.width as usize)
                    .map(|px| u32::from(px[i]))
                    .sum();
                (sum / image.width) as u8
            })
        };
        Self {
            image,
            full: source.full,
            yaw: source.yaw.to_radians(),
            row: source.row * image.height as f32,
            pixels_per_radian: image.width as f32 / if source.full { TAU } else { PI },
            top: mean(0),
            bottom: mean(image.height - 1),
        }
    }

    pub(in crate::style) fn sample(&self, ray: Vec3) -> [u8; 3] {
        let lon = ray.x.atan2(-ray.z) - self.yaw;
        let pitch = ray.y.clamp(-1., 1.).asin();
        let u = if self.full {
            (lon / TAU + 0.5).rem_euclid(1.)
        } else {
            1. - ((lon / PI + 0.5).rem_euclid(2.) - 1.).abs()
        };
        let v = self.row - pitch * self.pixels_per_radian;
        let w = self.image.width as i32;
        let h = self.image.height as f32;
        let x = u * w as f32 - 0.5;
        let y = (v - 0.5).clamp(0., h - 1.);
        let column = |i: i32| {
            if self.full {
                i.rem_euclid(w)
            } else {
                i.clamp(0, w - 1)
            }
        };
        let pixel = |i: i32, j: i32| {
            let off = ((j * w + i) * 4) as usize;
            std::array::from_fn(|c| self.image.rgba[off + c] as f32)
        };
        let a = column(x.floor() as i32);
        let b = column(x.floor() as i32 + 1);
        let t = x - x.floor();
        let row = |j| {
            let (left, right): ([f32; 3], [f32; 3]) = (pixel(a, j), pixel(b, j));
            std::array::from_fn::<_, 3, _>(|i| left[i] + (right[i] - left[i]) * t)
        };
        let (p, q) = (row(y as i32), row(y.ceil() as i32));
        let rgb = std::array::from_fn(|i| (p[i] + (q[i] - p[i]) * y.fract()).round() as u8);
        // Continue a cropped strip into uniform caps over a quarter radian.
        // Converge even on a full sphere, where a pole has no longitude.
        let outside = (-v).max(v - h) / self.pixels_per_radian;
        let cap = outside.max(pitch.abs() - FRAC_PI_2 + 0.25);
        if cap <= 0. {
            return rgb;
        }
        blend(
            rgb,
            if pitch > 0. { self.top } else { self.bottom },
            cap * 4.,
        )
    }

    pub(in crate::style) fn skybox(&self, world: &mut World) -> Skybox {
        // Bound both GPU memory and import time, also for very wide strips.
        let side = (self.pixels_per_radian * FRAC_PI_2)
            .ceil()
            .clamp(64., 1024.) as u32;
        let mut data = Vec::with_capacity((side * side * 6 * 4) as usize);
        let coord = |p| (2 * p + 1) as f32 / side as f32 - 1.;
        for face in 0..6 {
            for y in 0..side {
                for x in 0..side {
                    let [r, g, b] = self.sample(direction(face, coord(x), coord(y)));
                    data.extend_from_slice(&[r, g, b, 255]);
                }
            }
        }
        cube(world, side, data)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn strip(full: bool, yaw: f32, row: f32) -> Horizon {
        let rgba = (0..4)
            .flat_map(|y| (0..8).flat_map(move |x| [x * 30, y * 60, 90, 255]))
            .collect::<Vec<_>>()
            .into();
        Horizon {
            texture: Texture {
                width: 8,
                height: 4,
                rgba,
                base_level_only: false,
            },
            file: "strip.png".into(),
            revision: 1,
            full,
            yaw,
            row,
        }
    }

    #[test]
    fn wrap_mirror_and_heading_use_the_same_cube_frame() {
        let a = strip(true, 0., 0.5);
        let full = Panorama::new(&a);
        assert_eq!(full.sample(Vec3::NEG_Z), [105, 90, 90]);
        assert_eq!(full.sample(Vec3::X), [165, 90, 90]);
        assert_eq!(full.sample(Vec3::NEG_X), [45, 90, 90]);
        // Interpolate across the back seam, including on the faces' boundary.
        assert_eq!(full.sample(Vec3::Z), [105, 90, 90]);
        assert_eq!(
            full.sample(direction(0, -1., 0.)),
            full.sample(direction(4, 1., 0.))
        );
        let b = strip(false, 90., 0.75);
        let half = Panorama::new(&b);
        assert_eq!(half.sample(Vec3::X), [105, 150, 90]);
        assert_eq!(half.sample(Vec3::NEG_Z), [0, 150, 90]);
        assert_eq!(half.sample(Vec3::Z), [210, 150, 90]);
        assert_eq!(half.sample(Vec3::NEG_X), [105, 150, 90]);
        assert_eq!(half.sample(Vec3::Y), [105, 0, 90]);
        assert_eq!(half.sample(Vec3::NEG_Y), [105, 180, 90]);
    }
}
