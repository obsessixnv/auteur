//! A rectilinear inset on a distant sphere. Its texture can concentrate
//! samples on a small object like a moon without enlarging the entire strip.
use bevy::{color::Srgba, math::Vec3};
use store::{lighting::SkyDetail, model::Texture};

pub(super) struct Detail<'a> {
    image: &'a Texture,
    forward: Vec3,
    right: Vec3,
    up: Vec3,
    focal: f32,
}

impl<'a> Detail<'a> {
    pub fn new(source: &'a SkyDetail, yaw: f32) -> Self {
        let [heading, elevation, width] = source.angles;
        let (s, c) = (yaw + heading).to_radians().sin_cos();
        let (h, d) = elevation.to_radians().sin_cos();
        let forward = Vec3::new(s * d, h, -c * d);
        let right = Vec3::new(c, 0., s);
        let focal = source.texture.width as f32 / (2. * (width.to_radians() * 0.5).tan());
        Self {
            image: &source.texture,
            forward,
            right,
            up: right.cross(forward),
            focal,
        }
    }

    pub fn cube_side(&self) -> u32 {
        // At most 54 MiB for all six RGBA8 faces. A small or very wide
        // inset need not increase the resolution of the original skybox.
        (self.focal * 2.).ceil().min(1536.) as u32
    }

    pub fn over(&self, ray: Vec3, background: [u8; 3]) -> [u8; 3] {
        let depth = ray.dot(self.forward);
        if depth <= 0. {
            return background;
        }
        let scale = self.focal / depth;
        let w = self.image.width as i32;
        let h = self.image.height as i32;
        let x = ray.dot(self.right) * scale + (w - 1) as f32 * 0.5;
        let y = -ray.dot(self.up) * scale + (h - 1) as f32 * 0.5;
        if !(-1.0..w as f32).contains(&x) || !(-1.0..h as f32).contains(&y) {
            return background;
        }
        // Filter premultiplied colours in linear light. Samples beyond
        // the inset are transparent, as is any unpainted part of its PNG.
        let linear = |v| Srgba::gamma_function(f32::from(v) / 255.);
        let mut light = [0.; 3];
        let mut alpha = 0.;
        let left = x.floor() as i32;
        let top = y.floor() as i32;
        for v in top..=top + 1 {
            for u in left..=left + 1 {
                if !(0..w).contains(&u) || !(0..h).contains(&v) {
                    continue;
                }
                let weight = (1. - (x - u as f32).abs()) * (1. - (y - v as f32).abs());
                let index = ((v * w + u) * 4) as usize;
                let rgba = &self.image.rgba[index..index + 4];
                let a = weight * f32::from(rgba[3]) / 255.;
                alpha += a;
                for (i, c) in light.iter_mut().enumerate() {
                    *c += a * linear(rgba[i]);
                }
            }
        }
        if alpha == 0. {
            return background;
        }
        std::array::from_fn(|i| {
            let colour = light[i] + (1. - alpha) * linear(background[i]);
            (255. * Srgba::gamma_function_inverse(colour)).round() as u8
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn patch(angles: [f32; 3]) -> SkyDetail {
        SkyDetail {
            file: "moon.png".into(),
            angles,
            texture: Texture {
                width: 2,
                height: 2,
                rgba: vec![
                    255, 0, 0, 255, 0, 255, 0, 255, 0, 0, 255, 255, 255, 255, 255, 0,
                ]
                .into(),
                base_level_only: true,
            },
        }
    }

    #[test]
    fn oriented_forward_only_and_filtered_in_linear_light() {
        let art = patch([0., 0., 90.]);
        let detail = Detail::new(&art, 0.);
        let sample = |x, y| detail.over(Vec3::new(x, y, -1.).normalize(), [0; 3]);
        assert_eq!(sample(-0.5, 0.5), [255, 0, 0]);
        assert_eq!(sample(0.5, 0.5), [0, 255, 0]);
        assert_eq!(sample(-0.5, -0.5), [0, 0, 255]);
        assert_eq!(sample(0.5, -0.5), [0; 3]);
        assert_eq!(sample(0., 0.), [137; 3]);
        assert_eq!(detail.over(Vec3::new(0., 0., 1.), [1, 2, 3]), [1, 2, 3]);
        assert_eq!(sample(2., 0.), [0; 3]);
    }

    #[test]
    fn turns_with_the_strip_including_across_the_join() {
        let art = patch([125., 0., 30.]);
        let detail = Detail::new(&art, 55.);
        assert_eq!(detail.over(Vec3::new(0., 0., 1.), [0; 3]), [137; 3]);
        let upper = patch([-12., 90., 30.]);
        let detail = Detail::new(&upper, 0.);
        assert_eq!(detail.over(Vec3::new(0., 1., 0.), [0; 3]), [137; 3]);
    }
}
