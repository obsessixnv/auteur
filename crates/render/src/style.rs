//! Shared, deterministic lighting and materials for all views.
use bevy::{light::CascadeShadowConfigBuilder, prelude::*};

pub(super) const DEFAULT_ROUGHNESS: f32 = 0.8;

pub(super) fn light(world: &mut World) {
    world.insert_resource(ClearColor(Color::srgb(0.86, 0.88, 0.90)));
    world.insert_resource(GlobalAmbientLight {
        brightness: 900.0,
        ..default()
    });
    world.spawn((
        DirectionalLight {
            illuminance: 2500.0,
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
        Transform::default().looking_to(Vec3::new(-0.5, -1.0, -0.35), Vec3::Y),
    ));
}

pub(super) fn material([r, g, b]: [f32; 3], roughness: f32) -> StandardMaterial {
    StandardMaterial {
        base_color: Color::srgb(r, g, b),
        perceptual_roughness: roughness,
        reflectance: 0.18,
        ..default()
    }
}
