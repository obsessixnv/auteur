//! Pack one bounded irradiance volume per level. Both the single-sampler
//! and binding-array backends can sample the same six directional lobes.
use bevy::{
    asset::RenderAssetUsages,
    image::ImageSampler,
    light::IrradianceVolume,
    prelude::*,
    render::render_resource::{Extent3d, TextureDimension, TextureFormat},
};
use store::irradiance::{Field, Irradiance};

fn texture(field: &Field) -> Image {
    let [nx, ny, nz] = field.plan.size;
    let mut image = Image::new_fill(
        Extent3d {
            width: nx,
            height: ny * 2,
            depth_or_array_layers: nz * 3,
        },
        TextureDimension::D3,
        &[0; 8],
        TextureFormat::Rgba16Float,
        RenderAssetUsages::RENDER_WORLD,
    );
    image.sampler = ImageSampler::linear();
    // In Bevy 0.20.1 irradiance_volume.wesl selects offset 0.5 for
    // negative normals. Follow the shader, including its Y convention.
    for (i, cube) in field.cubes.iter().enumerate() {
        let i = i as u32;
        let (x, y, z) = (i % nx, i / nx % ny, i / (nx * ny));
        for (face, rgb) in cube.iter().copied().enumerate() {
            let face = face as u32;
            image
                .set_color_at_3d(
                    x,
                    y + ny * (face % 2),
                    z + nz * (face / 2),
                    Color::linear_rgb(rgb[0], rgb[1], rgb[2]),
                )
                .unwrap();
        }
    }
    image
}

pub(super) struct Active {
    entity: Entity,
    revision: u64,
    gain: f32,
}

pub(super) fn set(world: &mut World, current: &mut Option<Active>, field: Option<&Irradiance>) {
    if let (Some(a), Some(f)) = (current.as_mut(), field)
        && a.revision == f.revision
    {
        if a.gain != f.gain {
            world
                .get_mut::<IrradianceVolume>(a.entity)
                .unwrap()
                .intensity = f.gain;
            a.gain = f.gain;
        }
        return;
    }
    if let Some(old) = current.take() {
        world.despawn(old.entity);
    }
    let Some(f) = field else {
        return;
    };
    let p = &f.field.plan;
    let a = Vec3::from_array(p.min);
    let b = Vec3::from_array(p.max);
    let voxels = world.resource_mut::<Assets<Image>>().add(texture(&f.field));
    let entity = world
        .spawn((
            Transform::from_translation((a + b) * 0.5).with_scale(b - a),
            IrradianceVolume {
                voxels,
                intensity: f.gain,
                ..default()
            },
        ))
        .id();
    *current = Some(Active {
        entity,
        revision: f.revision,
        gain: f.gain,
    });
}

#[cfg(test)]
mod tests {
    use super::*;
    use store::irradiance::Plan;

    #[test]
    fn asymmetric_atlas_puts_all_six_faces_on_the_shader_axes() {
        let plan = Plan {
            size: [2, 3, 4],
            min: [0.; 3],
            max: [1.; 3],
            samples: 64,
            include: vec![[1, 1]],
        };
        let cubes = (0..24)
            .map(|i| std::array::from_fn(|j| [i as f32, j as f32, 731.5]))
            .collect();
        let image = texture(&Field {
            plan,
            cubes,
            source: 0,
        });
        assert_eq!(image.texture_descriptor.dimension, TextureDimension::D3);
        assert_eq!(image.sampler, ImageSampler::linear());
        assert_eq!(
            image.texture_descriptor.size,
            Extent3d {
                width: 2,
                height: 6,
                depth_or_array_layers: 12
            }
        );
        for z in 0..12 {
            for y in 0..6 {
                for x in 0..2 {
                    let p = image.get_color_at_3d(x, y, z).unwrap().to_linear();
                    assert_eq!(p.red, (x + 2 * (y % 3) + 6 * (z % 4)) as f32);
                    assert_eq!(p.green, (z / 4 * 2 + y / 3) as f32);
                    assert_eq!(p.blue, 731.5);
                }
            }
        }
    }
}
