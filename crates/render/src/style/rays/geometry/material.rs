//! A secondary hit gets one diffuse reflectance per instance. Cache map
//! averages before Bevy moves RENDER_WORLD image bytes to the renderer.
use bevy::{math::DVec3, prelude::*, render::render_resource::TextureFormat};
use std::{collections::BTreeMap, sync::LazyLock};

#[derive(Default)]
pub(super) struct Maps(BTreeMap<AssetId<Image>, Vec3>);

impl Maps {
    pub(super) fn invalidate<'a>(&mut self, events: impl Iterator<Item = &'a AssetEvent<Image>>) {
        for event in events {
            match event {
                AssetEvent::Modified { id }
                | AssetEvent::Unused { id }
                | AssetEvent::Removed { id } => {
                    self.0.remove(id);
                }
                _ => {}
            }
        }
    }

    fn sample(&mut self, texture: &Option<Handle<Image>>, images: &Assets<Image>) -> Vec3 {
        let Some(texture) = texture else {
            return Vec3::ONE;
        };
        if let Some(&mean) = self.0.get(&texture.id()) {
            return mean;
        }
        let Some(value) = images.get(texture).and_then(mean) else {
            return Vec3::ONE;
        };
        self.0.insert(texture.id(), value);
        value
    }

    pub(super) fn surface(&mut self, material: &StandardMaterial, images: &Assets<Image>) -> Vec3 {
        let base = material.base_color.to_linear();
        let tint = self.sample(&material.base_color_texture, images);
        let finish = self.sample(&material.metallic_roughness_texture, images);
        let metal = material.metallic * finish.z;
        Vec3::new(base.red, base.green, base.blue) * tint * (1. - metal)
    }
}

fn mean(image: &Image) -> Option<Vec3> {
    let count = image.width() as usize * image.height() as usize;
    if count == 0 {
        return None;
    }
    // Only the base level contributes. Decode before averaging even for
    // maps that explicitly disable mipmaps.
    let pixels = image.data.as_ref()?.as_chunks::<4>().0.get(..count)?;
    let table = match image.texture_descriptor.format {
        TextureFormat::Rgba8UnormSrgb => {
            static LINEAR: LazyLock<[f64; 256]> = LazyLock::new(|| {
                std::array::from_fn(|i| f64::from(Srgba::gamma_function(i as f32 / 255.)))
            });
            &*LINEAR
        }
        TextureFormat::Rgba8Unorm => {
            static UNORM: LazyLock<[f64; 256]> =
                LazyLock::new(|| std::array::from_fn(|i| i as f64 / 255.));
            &*UNORM
        }
        _ => return None,
    };
    let mut sum = DVec3::ZERO;
    for &[r, g, b, _] in pixels {
        sum += DVec3::new(table[r as usize], table[g as usize], table[b as usize]);
    }
    Some((sum / count as f64).as_vec3())
}
