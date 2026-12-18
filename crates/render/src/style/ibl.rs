//! Filter the same sky the camera sees for the two terms in Bevy's
//! environment map shader. The directional light already supplies the sun.
use super::sky;
use bevy::{
    asset::RenderAssetUsages,
    image::ImageSampler,
    light::EnvironmentMapLight,
    prelude::*,
    render::render_resource::{
        Extent3d, TextureDataOrder, TextureDimension, TextureFormat, TextureViewDescriptor,
        TextureViewDimension,
    },
};
use std::{f32::consts::TAU, sync::OnceLock};

const DIFFUSE: u32 = 16;
const SPECULAR: u32 = 128;

pub(super) fn environment(world: &mut World, baked: bool) -> EnvironmentMapLight {
    // Cache only pixels and descriptors. Handles belong to an individual app.
    static MAPS: OnceLock<(Image, Image)> = OnceLock::new();
    let (diffuse, specular) = MAPS.get_or_init(|| filter_sky(&sky::paint));
    maps(world, diffuse.clone(), specular.clone(), baked)
}

pub(super) fn panorama(
    world: &mut World,
    sky: &sky::Panorama<'_>,
    baked: bool,
) -> EnvironmentMapLight {
    let (diffuse, specular) = filter_sky(&|ray| sky.sample(ray));
    maps(world, diffuse, specular, baked)
}

fn maps(
    world: &mut World,
    mut diffuse: Image,
    specular: Image,
    baked: bool,
) -> EnvironmentMapLight {
    // The pinned PBR pipeline replaces diffuse sky for the entire view
    // when an irradiance volume is visible. Keep that replacement stable
    // outside the grid too, even when the volume leaves the frustum.
    // The independent ambient and specular terms remain active.
    if baked {
        diffuse.data.as_mut().unwrap().fill(0);
    }
    let mut images = world.resource_mut::<Assets<Image>>();
    EnvironmentMapLight {
        diffuse_map: images.add(diffuse),
        specular_map: images.add(specular),
        intensity: sky::brightness(),
        ..default()
    }
}

fn filter_sky(paint: &(impl Fn(Vec3) -> [u8; 3] + Sync)) -> (Image, Image) {
    // Decode before averaging. A lookup table covers all possible paint values.
    let linear = std::array::from_fn(|i| Srgba::gamma_function(i as f32 / 255.));
    let diffuse = level(DIFFUSE, &hemisphere(512, None), &linear, paint);
    let mut specular = level(SPECULAR, &[], &linear, paint);
    let last = SPECULAR.ilog2();
    for mip in 1..=last {
        // Bevy samples the level at perceptual roughness times the last index.
        // Wider lobes need more directions as their images get smaller.
        let roughness = mip as f32 / last as f32;
        let rays = hemisphere((32 << mip).min(1024), Some(roughness));
        let next = level(SPECULAR >> mip, &rays, &linear, paint);
        specular.data.as_mut().unwrap().extend(next.data.unwrap());
    }
    specular.texture_descriptor.mip_level_count = last + 1;
    (diffuse, specular)
}

/// Quadrature in a local frame with Z along the surface normal. Reusing the
/// same Hammersley points for every texel keeps frame and face order irrelevant.
fn hemisphere(count: u32, perceptual: Option<f32>) -> Vec<(Vec3, f32)> {
    let mut rays = Vec::new();
    let mut total = 0.;
    for i in 0..count {
        let u = (i as f32 + 0.5) / count as f32;
        let angle = TAU * (i.reverse_bits() as f32 / 4_294_967_296.);
        let (z, weight) = match perceptual {
            // Cosine-weighted sampling includes the Lambertian 1/pi.
            None => ((1. - u).sqrt(), 1.),
            Some(r) => {
                // In the split-sum approximation the view and normal coincide.
                // Draw a GGX half-vector, then reflect the view about it.
                let alpha = r * r;
                let half_cos2 = (1. - u) / (1. + (alpha * alpha - 1.) * u);
                let z = 2. * half_cos2 - 1.;
                if z <= 0. {
                    continue;
                }
                // Bevy's environment filter weights N.L by Smith visibility.
                let k = alpha * 0.5;
                let visibility = z / (z * (1. - k) + k);
                (z, z * visibility)
            }
        };
        let radius = (1. - z * z).max(0.).sqrt();
        let (sin, cos) = angle.sin_cos();
        rays.push((Vec3::new(radius * cos, radius * sin, z), weight));
        total += weight;
    }
    for (_, weight) in &mut rays {
        *weight /= total;
    }
    rays
}

/// All six faces of one mip. Empty directions request the original mirror.
fn level(
    side: u32,
    rays: &[(Vec3, f32)],
    linear: &[f32; 256],
    paint: &(impl Fn(Vec3) -> [u8; 3] + Sync),
) -> Image {
    let mut image = Image::new_fill(
        Extent3d {
            width: side,
            height: side,
            depth_or_array_layers: 6,
        },
        TextureDimension::D2,
        &[0; 8],
        TextureFormat::Rgba16Float,
        RenderAssetUsages::RENDER_WORLD,
    );
    image.data_order = TextureDataOrder::MipMajor;
    image.sampler = ImageSampler::linear();
    image.texture_view_descriptor = Some(TextureViewDescriptor {
        dimension: Some(TextureViewDimension::Cube),
        ..default()
    });
    let light = |ray| Vec3::from_array(paint(ray).map(|c| linear[c as usize]));
    let uv = |p: u32| (2 * p + 1) as f32 / side as f32 - 1.;
    let pixels = sky::pixels(side, rays.len().max(1), |face, x, y| {
        // Both Bevy's skybox and its reflection shader flip Z.
        let n = sky::direction(face, uv(x), uv(y));
        if rays.is_empty() {
            return light(n);
        }
        let (t, b) = n.any_orthonormal_pair();
        let mut sum = Vec3::ZERO;
        for &(p, weight) in rays {
            sum += light(t * p.x + b * p.y + n * p.z) * weight;
        }
        sum
    });
    for (index, rgb) in pixels.into_iter().enumerate() {
        let x = index as u32 % side;
        let y = index as u32 / side % side;
        let face = index as u32 / (side * side);
        image
            .set_color_at_3d(x, y, face, Color::linear_rgb(rgb.x, rgb.y, rgb.z))
            .unwrap();
    }
    image
}

#[cfg(test)]
mod tests;
