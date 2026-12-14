//! Shared, deterministic lighting and materials for all views.
mod ibl;
mod lens;
pub(super) mod rays;
mod sky;
use bevy::{
    camera::Hdr,
    light::{CascadeShadowConfigBuilder, Skybox},
    pbr::{DistanceFog, FogFalloff, ScreenSpaceAmbientOcclusion},
    prelude::*,
    render::settings::{WgpuFeatures, WgpuSettings},
    render::view::Tonemapping,
};

/// A presentation choice local to each view. It never enters a world or input log.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Resource)]
pub enum RenderMode {
    /// Original fixed lighting for comparisons with earlier pictures.
    #[default]
    Judge,
    /// Linear HDR shading with sky reflections, contact shadows and lens effects.
    Pbr(PbrSettings),
    /// Hardware ray queries for sky visibility and indirect diffuse light.
    Rays,
}

/// Lighting effects can be isolated for a comparison on the same view.
/// Turning one off leaves the HDR format and all the other settings alone.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct PbrSettings {
    pub sky_light: bool,
    pub occlusion: bool,
    pub fog: bool,
    pub tone_mapping: bool,
    pub bloom: bool,
    pub antialias: bool,
}

impl Default for PbrSettings {
    fn default() -> Self {
        Self {
            sky_light: true,
            occlusion: true,
            fog: true,
            tone_mapping: true,
            bloom: true,
            antialias: true,
        }
    }
}

impl RenderMode {
    pub(crate) fn install(self, app: &mut App) {
        app.insert_resource(self);
        if self != Self::Judge {
            app.add_plugins(lens::LensPlugin);
        }
        if self == Self::Rays {
            rays::install(app);
        }
    }
}

pub(super) fn pbr(world: &World) -> Option<PbrSettings> {
    match world.get_resource::<RenderMode>()? {
        RenderMode::Pbr(settings) => Some(*settings),
        RenderMode::Judge => None,
        RenderMode::Rays => Some(PbrSettings {
            occlusion: false,
            ..default()
        }),
    }
}

// Bevy omits the SSAO plugin below this limit. A missing effect
// cannot silently produce a successful film or a playable PBR view.
fn support(settings: Option<PbrSettings>, storage_textures: u32) -> crate::Result<()> {
    if settings.is_some_and(|s| s.occlusion) && storage_textures < 5 {
        return Err(format!("ambient occlusion needs five storage textures per shader stage, this adapter offers {storage_textures}. Use --render judge").into());
    }
    Ok(())
}

pub(super) fn check(world: &World) -> crate::Result<()> {
    if world.get_resource::<RenderMode>() == Some(&RenderMode::Rays) {
        rays::check(world)?;
    }
    if let Some(settings) = pbr(world) {
        let limits = world
            .resource::<bevy::render::renderer::RenderDevice>()
            .limits();
        support(Some(settings), limits.max_storage_textures_per_shader_stage)?;
    }
    Ok(())
}

pub(super) fn camera(world: &mut World, camera: Entity) {
    let Some(settings) = pbr(world) else { return };
    // With no TemporalJitter on this view, SSAO uses a fixed spatial
    // sequence. No previous frame or simulation clock supplies samples.
    let environment = settings.sky_light.then(|| ibl::environment(world));
    let traced = world.get_resource::<RenderMode>() == Some(&RenderMode::Rays);
    let mut view = world.entity_mut(camera);
    if traced {
        use bevy::core_pipeline::prepass::{DepthPrepass, NormalPrepass};
        view.insert((DepthPrepass, NormalPrepass));
    }
    view.insert((
        Hdr,
        lens::Lens {
            bloom: settings.bloom,
            antialias: settings.antialias,
        },
    ));
    if settings.tone_mapping {
        view.insert(Tonemapping::AcesFitted);
    }
    if let Some(environment) = environment {
        view.insert(environment);
    }
    if settings.occlusion {
        view.insert(ScreenSpaceAmbientOcclusion::default());
    }
    if settings.fog {
        view.insert(DistanceFog {
            color: Color::srgba_u8(196, 215, 226, 230),
            directional_light_color: Color::NONE,
            falloff: FogFalloff::ExponentialSquared { density: 0.008 },
            ..default()
        });
    }
}

// Powder-blue ambient fill and a warmer key, with the sun painted in
// exactly the direction that lights the geometry.
const LUX: f32 = 3750.0;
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
    let physical = pbr(world).is_some();
    let [r, g, b] = HAZE;
    world.insert_resource(ClearColor(Color::srgb_u8(r, g, b)));
    world.insert_resource(GlobalAmbientLight {
        color: Color::srgb_u8(235, 245, 255),
        brightness: if physical { 75.0 } else { 990.0 },
        ..default()
    });
    world.spawn((
        DirectionalLight {
            color: Color::srgb_u8(255, 244, 227),
            illuminance: if physical { LUX } else { 2720.0 },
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn unavailable_occlusion_cannot_pass_as_a_complete_picture() {
        for seed in 0..32_u32 {
            let storage = seed * 17 % 32;
            assert_eq!(
                support(Some(PbrSettings::default()), storage).is_ok(),
                storage >= 5
            );
            let comparison = PbrSettings {
                occlusion: false,
                ..default()
            };
            assert!(support(Some(comparison), storage).is_ok());
            assert!(support(None, storage).is_ok());
        }
    }
}
