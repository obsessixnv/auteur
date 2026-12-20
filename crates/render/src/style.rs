//! Shared, deterministic lighting and materials for all views.
pub mod bounce;
pub(super) mod focus;
mod fullscreen;
mod ibl;
mod lens;
mod mirror;
pub(super) mod mist;
pub(super) mod order;
pub(super) mod rays;
pub(super) mod ripples;
mod sky;
mod spot;
mod volume;
pub(super) mod weather;
use bevy::{
    camera::Hdr,
    light::{
        CascadeShadowConfigBuilder,
        cluster::{ClusterConfig, ClusterFarZMode},
    },
    pbr::{DistanceFog, FogFalloff, ScreenSpaceAmbientOcclusion},
    prelude::*,
    render::settings::{WgpuFeatures, WgpuSettings},
    render::view::{ColorGrading, Tonemapping},
};

/// A presentation choice local to each view. It never enters a world or input log.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Resource)]
pub enum RenderMode {
    /// Original fixed lighting for comparisons with earlier pictures.
    #[default]
    Judge,
    /// Linear HDR shading with sky reflections, contact shadows and lens effects.
    Pbr(PbrSettings),
    /// PBR with smaller shadow maps and fewer samples per screen-space effect.
    Balanced,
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
        weather::install(app);
        if self == Self::Balanced {
            app.insert_resource(bevy::light::DirectionalLightShadowMap { size: 1024 });
        }
        if self != Self::Judge {
            let size = if self == Self::Balanced { 256 } else { 512 };
            app.insert_resource(bevy::light::PointLightShadowMap { size });
            app.add_plugins(lens::LensPlugin);
            focus::install(app);
            mist::install(app);
            order::install(app);
            ripples::install(app);
            mirror::install(app);
        }
        if self == Self::Rays {
            rays::install(app);
        }
    }
}

pub(super) fn pbr(world: &World) -> Option<PbrSettings> {
    match world.get_resource::<RenderMode>()? {
        RenderMode::Pbr(settings) => Some(*settings),
        RenderMode::Balanced => Some(PbrSettings::default()),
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

// A new scene camera can have a fresh attachment even if another scene
// already used a depth-aware lens or fog layer in the same renderer.
fn sample_depth(world: &mut World, camera: Entity) {
    use bevy::render::render_resource::TextureUsages;
    let mut view = world.get_mut::<Camera3d>(camera).unwrap();
    let usage = TextureUsages::from(view.depth_texture_usages);
    if !usage.contains(TextureUsages::TEXTURE_BINDING) {
        view.depth_texture_usages = (usage | TextureUsages::TEXTURE_BINDING).into();
    }
}

pub(super) fn camera(world: &mut World, camera: Entity) {
    let Some(settings) = pbr(world) else {
        // The comparison renderer always uses its original fixed sky.
        let sky = sky::skybox(world);
        world.entity_mut(camera).insert(sky);
        return;
    };
    // With no TemporalJitter on this view, SSAO uses a fixed spatial
    // sequence. No previous frame or simulation clock supplies samples.
    let balanced = world.get_resource::<RenderMode>() == Some(&RenderMode::Balanced);
    let traced = world.get_resource::<RenderMode>() == Some(&RenderMode::Rays);
    let mut view = world.entity_mut(camera);
    if traced {
        use bevy::core_pipeline::prepass::{DepthPrepass, NormalPrepass};
        view.insert((DepthPrepass, NormalPrepass));
    }
    // Bevy normally sizes the light grid from the previous frame. A cold
    // shot can settle before the GPU reports distant lamps. Cover the
    // camera's full depth on every draw, including the first after a cut.
    let mut clusters = ClusterConfig::default();
    if let ClusterConfig::FixedZ { z_config, .. } = &mut clusters {
        z_config.far_z_mode = ClusterFarZMode::Constant(PerspectiveProjection::default().far);
    }
    view.insert((
        clusters,
        Hdr,
        lens::Lens {
            bloom: settings.bloom,
            antialias: settings.antialias,
            clarity: [0.; 2],
        },
    ));
    if settings.tone_mapping {
        view.insert((Tonemapping::AcesFitted, ColorGrading::default()));
    }
    if settings.occlusion {
        let mut occlusion = ScreenSpaceAmbientOcclusion::default();
        if balanced {
            occlusion.quality_level = bevy::pbr::ScreenSpaceAmbientOcclusionQualityLevel::Low;
        }
        view.insert(occlusion);
    }
    if settings.fog {
        view.insert(haze(None));
    }
}

/// Read absolute controls every frame, including the first after a cut.
/// The grade shares the final tone mapper. It needs no previous image.
pub(super) fn grade(
    world: &mut World,
    camera: Entity,
    bindings: Option<&[String; 2]>,
    values: &std::collections::BTreeMap<String, f64>,
) {
    if !pbr(world).is_some_and(|p| p.tone_mapping) {
        return;
    }
    let (exposure, saturation) = bindings
        .and_then(|[e, s]| {
            Some((
                values.get(e)?.clamp(-4., 4.) as f32,
                values.get(s)?.clamp(0., 2.) as f32,
            ))
        })
        .unwrap_or((0., 1.));
    let mut grade = world.get_mut::<ColorGrading>(camera).unwrap();
    if grade.global.exposure != exposure || grade.global.post_saturation != saturation {
        grade.global.exposure = exposure;
        grade.global.post_saturation = saturation;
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

pub(super) fn light(world: &mut World) -> Rig {
    let physical = pbr(world).is_some();
    let [r, g, b] = HAZE;
    world.insert_resource(ClearColor(Color::srgb_u8(r, g, b)));
    world.insert_resource(fill(physical, None));
    let (key, transform) = sun(physical, None);
    let lamp = world
        .spawn((
            key,
            CascadeShadowConfigBuilder {
                num_cascades: 3,
                first_cascade_far_bound: 9.,
                maximum_distance: 100.,
                ..default()
            }
            .build(),
            transform,
        ))
        .id();
    Rig {
        lamp,
        spots: default(),
        sky: None,
        volume: None,
        environment: default(),
        reflections: false,
    }
}

pub(super) fn material([r, g, b]: [f32; 3], roughness: f32) -> StandardMaterial {
    StandardMaterial {
        base_color: Color::srgb(r, g, b),
        perceptual_roughness: roughness,
        reflectance: 0.18,
        ..default()
    }
}

fn fill(physical: bool, setting: Option<[f32; 4]>) -> GlobalAmbientLight {
    let (color, brightness) = match setting {
        Some([r, g, b, v]) => (Color::srgb(r, g, b), v),
        None => (
            Color::srgb_u8(235, 245, 255),
            if physical { 75. } else { 990. },
        ),
    };
    GlobalAmbientLight {
        color,
        brightness,
        ..default()
    }
}

fn sun(physical: bool, setting: Option<[f32; 7]>) -> (DirectionalLight, Transform) {
    let (from, color, illuminance) = match setting {
        Some([x, y, z, r, g, b, v]) => (Vec3::new(x, y, z), Color::srgb(r, g, b), v),
        None => (
            SUN,
            Color::srgb_u8(255, 244, 227),
            if physical { LUX } else { 2720. },
        ),
    };
    (
        DirectionalLight {
            color,
            illuminance,
            shadow_maps_enabled: true,
            ..default()
        },
        Transform::default().looking_to(-from, Vec3::Y),
    )
}

fn haze(setting: Option<[f32; 4]>) -> DistanceFog {
    let (color, density) = match setting {
        Some([r, g, b, v]) => (Color::srgb(r, g, b), v),
        None => (Color::srgba_u8(196, 215, 226, 230), 0.008),
    };
    DistanceFog {
        color,
        directional_light_color: Color::NONE,
        falloff: FogFalloff::ExponentialSquared { density },
        ..default()
    }
}

#[derive(PartialEq)]
enum Sky {
    Painted,
    Panorama {
        revision: u64,
        full: bool,
        row: f32,
        yaw: f32,
        blend: f32,
        detail: Option<[f32; 3]>,
    },
}

pub(super) struct Rig {
    lamp: Entity,
    spots: spot::Spots,
    sky: Option<(Sky, bool)>,
    volume: Option<volume::Active>,
    environment: store::lighting::Environment,
    pub(super) reflections: bool,
}

impl Rig {
    pub fn apply(
        &mut self,
        world: &mut World,
        camera: Entity,
        look: Option<&store::lighting::Lighting>,
    ) {
        // Wait for the first look before filtering any sky. A horizon
        // change invalidates both the visible cube and all its light maps.
        let Some(settings) = pbr(world) else { return };
        self.spots.set(world, look);
        let source = look.and_then(|l| l.horizon.as_ref());
        let key = source.map_or(Sky::Painted, |h| Sky::Panorama {
            revision: h.revision,
            full: h.full,
            row: h.row,
            yaw: h.yaw,
            blend: h.blend,
            detail: h.detail.as_ref().map(|d| d.angles),
        });
        let env = look.map(|l| l.environment).unwrap_or_default();
        let grid = look.and_then(|l| l.irradiance.as_ref()).filter(|_| {
            settings.sky_light && world.get_resource::<RenderMode>() != Some(&RenderMode::Rays)
        });
        volume::set(world, &mut self.volume, grid);
        let baked = grid.is_some();
        let key = (key, baked);
        if self.sky.as_ref() != Some(&key) {
            let panorama = source.map(sky::Panorama::new);
            let backdrop = match &panorama {
                Some(p) => p.skybox(world),
                None => sky::skybox(world),
            };
            world.entity_mut(camera).insert(backdrop);
            if settings.sky_light {
                let mut map = match &panorama {
                    Some(p) => ibl::panorama(world, p, baked),
                    None => ibl::environment(world, baked),
                };
                map.intensity *= env.skylight.unwrap_or(1.);
                world.entity_mut(camera).insert(map);
            }
            self.sky = Some(key);
        }
        let previous_filter = self.environment.stable_reflections;
        if self.environment != env {
            if settings.tone_mapping {
                world.get_mut::<lens::Lens>(camera).unwrap().clarity =
                    env.clarity.unwrap_or_default();
            }
            world.insert_resource(fill(true, env.ambient));
            world.entity_mut(self.lamp).insert(sun(true, env.sun));
            if settings.fog {
                world.entity_mut(camera).insert(haze(env.fog));
            }
            if let Some(mut map) = world.get_mut::<bevy::light::EnvironmentMapLight>(camera) {
                map.intensity = sky::brightness() * env.skylight.unwrap_or(1.);
            }
            self.environment = env;
        }
        let reflective = env.reflections;
        // WARP has repeatedly lost the first deferred draw on the stock
        // reflection path. Keep the depth and material prepasses and use
        // the smaller coherent shader on this software adapter.
        let stable =
            reflective && (env.stable_reflections || world.get_resource().is_some_and(super::warp));
        let balanced = world.get_resource::<RenderMode>() == Some(&RenderMode::Balanced);
        if stable {
            mirror::Mirror::set(world, camera, balanced);
        }
        if self.reflections != reflective || previous_filter != env.stable_reflections {
            use bevy::core_pipeline::prepass::{DeferredPrepass, DepthPrepass, NormalPrepass};
            use bevy::pbr::ScreenSpaceReflections;
            if !stable {
                world.entity_mut(camera).remove::<mirror::Mirror>();
            }
            if stable {
                world
                    .entity_mut(camera)
                    .remove::<ScreenSpaceReflections>()
                    .insert((DepthPrepass, DeferredPrepass));
            } else if reflective {
                let mut reflections = ScreenSpaceReflections {
                    edge_fadeout: 0.01..0.09,
                    min_perceptual_roughness: 0.0..0.06,
                    max_perceptual_roughness: 0.26..0.36,
                    ..default()
                };
                if balanced {
                    reflections.linear_steps = 4;
                    reflections.bisection_steps = 2;
                }
                world.entity_mut(camera).insert(reflections);
            } else {
                let mut view = world.entity_mut(camera);
                view.remove::<(ScreenSpaceReflections, DeferredPrepass)>();
                // A custom PBR camera without SSAO has no depth pass of
                // its own. Leaving the one required by reflections behind
                // would write solid depth through the dithered holes.
                if !view.contains::<NormalPrepass>() {
                    view.remove::<DepthPrepass>();
                }
            }
            self.reflections = reflective;
        }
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
