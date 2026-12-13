//! Shared, deterministic lighting and materials for all views.
mod sky;
use bevy::{
    light::{CascadeShadowConfigBuilder, Skybox},
    prelude::*,
    render::settings::{WgpuFeatures, WgpuSettings},
};

// Powder-blue ambient fill and a warmer key, with the sun painted in
// exactly the direction that lights the geometry.
const SUN: Vec3 = Vec3::new(0.5, 1.0, 0.35);
const HAZE: [u8; 3] = [219, 224, 230];

pub(super) const DEFAULT_ROUGHNESS: f32 = 0.8;

/// Keep Bevy's preassigned indirect draw slots. With compacted indirect
/// lists each GPU workgroup reserves its slot with an atomic increment.
/// Two coplanar faces can then trade places between identical frames.
pub(super) fn device_settings() -> WgpuSettings {
    WgpuSettings {
        disabled_features: Some(WgpuFeatures::MULTI_DRAW_INDIRECT_COUNT),
        ..default()
    }
}

pub(super) fn light(world: &mut World) -> Skybox {
    let [r, g, b] = HAZE;
    world.insert_resource(ClearColor(Color::srgb_u8(r, g, b)));
    world.insert_resource(GlobalAmbientLight {
        color: Color::srgb_u8(235, 245, 255),
        brightness: 990.0,
        ..default()
    });
    world.spawn((
        DirectionalLight {
            color: Color::srgb_u8(255, 244, 227),
            illuminance: 2720.0,
            shadow_maps_enabled: true,
            ..default()
        },
        CascadeShadowConfigBuilder {
            num_cascades: 3,
            first_cascade_far_bound: 9.,
            maximum_distance: 100.,
            ..default()
        }
        .build(),
        Transform::default().looking_to(-SUN, Vec3::Y),
    ));
    sky::skybox(world)
}

pub(super) fn material([r, g, b]: [f32; 3], roughness: f32) -> StandardMaterial {
    StandardMaterial {
        base_color: Color::srgb(r, g, b),
        perceptual_roughness: roughness,
        reflectance: 0.18,
        ..default()
    }
}
