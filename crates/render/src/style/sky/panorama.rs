//! Angular strips in the same frame as the default painted sky. The
//! equirectangular image need not extend all the way to the poles.
use super::{Skybox, Vec3, World, blend, cube, detail::Detail, direction};
use std::f32::consts::{FRAC_PI_2, PI, TAU};
use store::{lighting::Horizon, model::Texture};

pub(in crate::style) struct Panorama<'a> {
    image: &'a Texture,
    detail: Option<Detail<'a>>,
    full: bool,
    overlap: f32,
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
                    .as_chunks::<4>()
                    .0
                    .iter()
                    .take(image.width as usize)
                    .map(|px| u32::from(px[i]))
                    .sum();
                (sum / image.width) as u8
            })
        };
        Self {
            image,
            detail: source.detail.as_ref().map(|d| Detail::new(d, source.yaw)),
            full: source.full,
            overlap: if source.full { source.blend / 360. } else { 0. },
            yaw: source.yaw.to_radians(),
            row: source.row * image.height as f32,
            pixels_per_radian: image.width as f32 / if source.full { TAU } else { PI },
            top: mean(0),
            bottom: mean(image.height - 1),
        }
    }

    pub(in crate::style) fn sample(&self, ray: Vec3) -> [u8; 3] {
        let strip = self.strip(ray);
        self.detail
            .as_ref()
            .map_or(strip, |detail| detail.over(ray, strip))
    }

    fn strip(&self, ray: Vec3) -> [u8; 3] {
        let lon = ray.x.atan2(-ray.z) - self.yaw;
        let pitch = ray.y.clamp(-1., 1.).asin();
        let u = if self.full {
            (lon / TAU + 0.5).rem_euclid(1.)
        } else {
            1. - ((lon / PI + 0.5).rem_euclid(2.) - 1.).abs()
        };
        let v = self.row - pitch * self.pixels_per_radian;
        let h = self.image.height as f32;
        let d = if u < 0.5 { u } else { u - 1. };
        let rgb = if d.abs() < self.overlap {
            // Pull two strips around the back of the sphere. Both advance
            // in the original direction. Quadratic coordinates meet the
            // unmodified picture at speed one and slow to zero at the cut.
            let t = (1. + d / self.overlap) * 0.5;
            let a = 1. - self.overlap * (1. - t) * (1. - t);
            let b = self.overlap * t * t;
            blend(
                self.colour(a, v, false),
                self.colour(b, v, false),
                t * t * (3. - 2. * t),
            )
        } else {
            self.colour(u, v, self.full)
        };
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

    fn colour(&self, u: f32, v: f32, wrap: bool) -> [u8; 3] {
        let w = self.image.width as i32;
        let h = self.image.height as f32;
        let x = u * w as f32 - 0.5;
        let y = (v - 0.5).clamp(0., h - 1.);
        let column = |i: i32| {
            if wrap {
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
        std::array::from_fn(|i| (p[i] + (q[i] - p[i]) * y.fract()).round() as u8)
    }

    pub(in crate::style) fn skybox(&self, world: &mut World) -> Skybox {
        // Bound both GPU memory and import time, also for very wide strips.
        let side = (self.pixels_per_radian * FRAC_PI_2)
            .ceil()
            .clamp(64., 1024.) as u32;
        let side = side.max(self.detail.as_ref().map_or(0, Detail::cube_side));
        let coord = |p| (2 * p + 1) as f32 / side as f32 - 1.;
        let data = super::pixels(side, 1, |face, x, y| {
            let [r, g, b] = self.sample(direction(face, coord(x), coord(y)));
            [r, g, b, 255]
        });
        cube(world, side, data.into_flattened())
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
            blend: 0.,
            detail: None,
        }
    }

    #[test]
    fn optional_overlap_keeps_the_rest_of_the_sphere_unchanged() {
        let mut sky = strip(true, 0., 0.5);
        // A red ramp with the worst possible mismatch at the back.
        sky.texture.width = 2048;
        sky.texture.rgba = (0..4)
            .flat_map(|_| (0..2048).flat_map(|x| [(x / 8) as u8, 17, 91, 255]))
            .collect::<Vec<_>>()
            .into();
        let mut joined = sky.clone();
        joined.blend = 8.;
        let plain = Panorama::new(&sky);
        let soft = Panorama::new(&joined);
        let along = |angle: f32| direction(5, angle.to_radians().tan(), 0.);
        let jump = |p: &Panorama<'_>| p.sample(along(-0.1))[0].abs_diff(p.sample(along(0.1))[0]);
        assert_eq!(jump(&plain), 255);
        assert!(jump(&soft) <= 5);
        let mut last = soft.sample(along(-9.));
        for i in -89_i32..=90 {
            let ray = along(i as f32 * 0.1);
            let rgb = soft.sample(ray);
            assert!(last[0].abs_diff(rgb[0]) <= 4, "step {i}");
            assert_eq!(rgb[1..], [17, 91]);
            if i.abs() > 80 {
                assert_eq!(rgb, plain.sample(ray));
            }
            last = rgb;
        }
        for ray in [Vec3::NEG_Z, Vec3::X, Vec3::NEG_X, Vec3::Y, Vec3::NEG_Y] {
            assert_eq!(soft.sample(ray), plain.sample(ray));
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
