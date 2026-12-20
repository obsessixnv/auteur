//! Window preparation for rigid surfaces. Bevy normally specializes a
//! material only after its owner enters the camera frustum.
use super::Opening;
use bevy::{
    app::SubApp,
    camera::visibility::VisibilityRange,
    ecs::schedule::common_conditions::{not, resource_exists},
    material::{
        MaterialProperties, OpaqueRendererMethod,
        key::{ErasedMaterialPipelineKey, ErasedMeshPipelineKey},
    },
    pbr::{
        LightKeyCache, MeshPipelineKey, PreparedMaterial, PrepassFragmentShader,
        PrepassVertexShader, ViewKeyCache, ViewKeyPrepassCache, alpha_mode_pipeline_key,
    },
    prelude::*,
    render::{
        Extract, ExtractSchedule, Render, RenderSystems, erased_render_asset::ErasedRenderAssets,
        mesh::RenderMesh, render_asset::RenderAssets, view::RetainedViewEntity,
    },
};
use std::{any::TypeId, collections::HashSet, sync::atomic::Ordering};

pub(super) fn install(app: &mut SubApp, camera: Entity) {
    app.insert_resource(Samples {
        view: RetainedViewEntity::new(camera.into(), None, 0),
        surfaces: Vec::new(),
    })
    .add_systems(
        ExtractSchedule,
        collect.run_if(not(resource_exists::<Opening>)),
    )
    .add_systems(
        Render,
        request
            .after(RenderSystems::Specialize)
            .before(RenderSystems::Render)
            .run_if(resource_exists::<Opening>)
            .run_if(resource_exists::<Samples>),
    );
}

#[derive(Resource)]
struct Samples {
    view: RetainedViewEntity,
    surfaces: Vec<(AssetId<Mesh>, AssetId<StandardMaterial>, Owner)>,
}

#[derive(Clone, Copy, PartialEq, Eq, Default)]
struct Owner {
    caster: bool,
    dithered: bool,
}

type VisibleMesh<'a> = (
    &'a Mesh3d,
    &'a MeshMaterial3d<StandardMaterial>,
    Has<bevy::light::NotShadowCaster>,
    Option<&'a VisibilityRange>,
);

fn collect(
    mut commands: Commands,
    opening: Extract<Option<Res<Opening>>>,
    mut samples: ResMut<Samples>,
    materials: Extract<Res<Assets<StandardMaterial>>>,
    meshes: Extract<Query<VisibleMesh<'_>>>,
) {
    // The app may have submitted just a cover for several seconds.
    // Arm the render worker only as it extracts the first playable view.
    let Some(opening) = opening.as_deref() else {
        return;
    };
    commands.insert_resource(opening.clone());
    for (mesh, paint, shadowless, range) in meshes.iter() {
        if materials.get(paint.id()).is_some_and(|p| {
            matches!(p.alpha_mode, AlphaMode::Opaque | AlphaMode::Add)
                || (opening.mixed_reflections && p.alpha_mode == AlphaMode::Blend)
        }) {
            let owner = Owner {
                caster: !shadowless,
                dithered: range.is_some_and(|r| !r.is_abrupt()),
            };
            samples.surfaces.push((mesh.id(), paint.id(), owner));
        }
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
enum Pass {
    Surface,
    Depth,
}

#[derive(PartialEq)]
struct Passes {
    view: MeshPipelineKey,
    prepass: Option<MeshPipelineKey>,
    lights: Vec<MeshPipelineKey>,
}

impl Passes {
    fn for_camera(world: &World, camera: RetainedViewEntity) -> Option<Self> {
        let view = *world.resource::<ViewKeyCache>().get(&camera)?;
        let prepass = world
            .get_resource::<ViewKeyPrepassCache>()
            .and_then(|keys| keys.get(&camera).copied())
            .filter(|key| {
                key.intersects(
                    MeshPipelineKey::DEPTH_PREPASS
                        | MeshPipelineKey::NORMAL_PREPASS
                        | MeshPipelineKey::MOTION_VECTOR_PREPASS,
                ) || view.contains(MeshPipelineKey::DEFERRED_PREPASS)
            });
        let mut lights = world
            .get_resource::<LightKeyCache>()
            .map(|cache| cache.values().copied().collect::<Vec<_>>())
            .unwrap_or_default();
        lights.sort_unstable_by_key(|key| key.bits());
        lights.dedup();
        Some(Self {
            view,
            prepass,
            lights,
        })
    }

    // Reflections attach or remove the camera's deferred prepass. A
    // standard opaque surface switches between deferred and forward at
    // the same time. Shadow pipelines are independent of this choice.
    fn alternate(&self) -> Self {
        let flags = MeshPipelineKey::DEFERRED_PREPASS | MeshPipelineKey::SCREEN_SPACE_REFLECTIONS;
        let mut view = self.view;
        let reflective = !view.contains(MeshPipelineKey::DEFERRED_PREPASS);
        view.set(flags, reflective);
        let mut prepass = self.prepass;
        if reflective {
            // ScreenSpaceReflections requires depth even if SSAO is off.
            view |= MeshPipelineKey::DEPTH_PREPASS;
            *prepass
                .get_or_insert_with(|| MeshPipelineKey::from_msaa_samples(view.msaa_samples())) |=
                MeshPipelineKey::DEPTH_PREPASS;
        } else if !view.contains(MeshPipelineKey::NORMAL_PREPASS) {
            // Mirror the original, unoccluded camera after reflections.
            view.set(MeshPipelineKey::DEPTH_PREPASS, false);
            prepass = None;
        }
        Self {
            view,
            prepass,
            lights: Vec::new(),
        }
    }

    // Mirror Bevy's keys for an unskinned, rigid StandardMaterial.
    // The camera prepass and light depth passes share a specializer,
    // but neither inherits the environment or fog bits of the main view.
    fn each(
        &self,
        properties: &MaterialProperties,
        owner: Owner,
        alternate: bool,
        mut submit: impl FnMut(Pass, MeshPipelineKey),
    ) {
        let Self {
            view,
            prepass,
            ref lights,
        } = *self;
        let material: MeshPipelineKey = properties.mesh_pipeline_key_bits.downcast();
        let mut camera = alpha_mode_pipeline_key(
            properties.alpha_mode,
            &Msaa::from_samples(view.msaa_samples()),
        );
        // Visibility range dithering affects camera passes only.
        camera.set(MeshPipelineKey::VISIBILITY_RANGE_DITHER, owner.dithered);
        submit(Pass::Surface, view | camera | material);
        if properties.alpha_mode != AlphaMode::Opaque {
            return;
        }
        let mut depth = MeshPipelineKey::NONE;
        depth.set(
            MeshPipelineKey::PREPASS_READS_MATERIAL,
            properties.get_shader(PrepassVertexShader).is_some()
                || properties.get_shader(PrepassFragmentShader).is_some(),
        );
        if let Some(mut key) = prepass
            && properties.prepass_enabled
            && !properties.reads_view_transmission_texture
        {
            if view.contains(MeshPipelineKey::DEFERRED_PREPASS)
                && (alternate || properties.render_method == OpaqueRendererMethod::Deferred)
            {
                key |= MeshPipelineKey::DEFERRED_PREPASS;
            }
            submit(Pass::Depth, key | camera | depth);
        }
        if owner.caster && properties.shadows_enabled {
            for light in lights {
                submit(Pass::Depth, *light | depth);
            }
        }
    }
}

// Use the same view, mesh layout and StandardMaterial keys as Bevy 0.20.1
// for a rigid surface. Do not mark anything visible, submit extra geometry,
// or interfere with the normal per-entity specialization and draw queues.
fn request(world: &mut World, mut drawn: Local<bool>, mut previous: Local<Option<Passes>>) {
    let opening = world.resource::<Opening>();
    if opening.ready.load(Ordering::Acquire) || world.resource::<Samples>().surfaces.is_empty() {
        world.remove_resource::<Samples>();
        return;
    }
    // The first extraction may still be missing the environment map.
    // Wait for the second opening draw to avoid a transient variant.
    if !*drawn {
        *drawn = true;
        return;
    }
    let samples = world.resource::<Samples>();
    let meshes = world.resource::<RenderAssets<RenderMesh>>();
    let paints = world.resource::<ErasedRenderAssets<PreparedMaterial>>();
    let Some(passes) = Passes::for_camera(world, samples.view) else {
        return;
    };
    if previous.as_ref() == Some(&passes) {
        return;
    }
    let mut ready = true;
    let other = opening.mixed_reflections.then(|| passes.alternate());
    let mut requested = HashSet::new();
    let mut jobs = Vec::new();
    for &(mesh, paint, owner) in &samples.surfaces {
        let (Some(mesh), Some(paint)) = (meshes.get(mesh), paints.get(paint)) else {
            ready = false;
            continue;
        };
        let properties = &paint.properties;
        let layout_key = MeshPipelineKey::from_bits_retain(mesh.key_bits.bits());
        let mut enqueue = |pass, key: MeshPipelineKey| {
            let key = ErasedMaterialPipelineKey {
                type_id: TypeId::of::<StandardMaterial>(),
                mesh_key: ErasedMeshPipelineKey::new(key | layout_key),
                material_key: properties.material_key.clone(),
            };
            if requested.insert((pass, key.clone(), mesh.layout.clone())) {
                jobs.push((pass, key, mesh.layout.clone(), properties.clone()));
            }
        };
        passes.each(properties, owner, false, &mut enqueue);
        if let Some(other) = &other {
            other.each(properties, owner, true, enqueue);
        }
    }
    if ready {
        *previous = Some(passes);
    }
    for (pass, key, layout, properties) in jobs {
        if pass == Pass::Depth {
            if let Some(specialize) = properties.prepass_specialize {
                let _ = specialize(world, &key, &layout, &properties);
            }
        } else if let Some(specialize) = properties.base_specialize {
            let _ = specialize(world, key, &layout, &properties);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use bevy::render::MainWorld;

    #[test]
    fn only_a_change_of_reflections_needs_a_second_camera() {
        use crate::RenderMode::{Balanced, Judge};
        let plain = store::World::of(kernel::Scene::default());
        let mut water = store::World::of(kernel::Scene::default());
        water.lighting.environment.reflections = true;
        for worlds in [
            vec![],
            vec![&water],
            vec![&plain, &plain],
            vec![&water, &water],
        ] {
            assert!(
                !Balanced
                    .prepare_materials(worlds.into_iter())
                    .mixed_reflections
            );
        }
        for worlds in [[&plain, &water, &plain], [&water, &water, &plain]] {
            assert!(
                Balanced
                    .prepare_materials(worlds.into_iter())
                    .mixed_reflections
            );
            assert!(
                !Judge
                    .prepare_materials(worlds.into_iter())
                    .mixed_reflections
            );
        }
    }

    #[test]
    fn changing_reflections_updates_mesh_and_prepass_once_without_new_shadows() {
        use MeshPipelineKey as K;
        let dry = Passes {
            view: K::ENVIRONMENT_MAP | K::VIEW_PROJECTION_PERSPECTIVE,
            prepass: None,
            lights: vec![K::DEPTH_PREPASS],
        };
        let flags = K::SCREEN_SPACE_REFLECTIONS | K::DEFERRED_PREPASS;
        let wet = dry.alternate();
        let depth = K::DEPTH_PREPASS;
        assert_eq!(wet.view, dry.view | flags | depth);
        assert_eq!(wet.prepass, Some(depth));
        assert!(wet.lights.is_empty());
        let mut paint = MaterialProperties {
            render_method: OpaqueRendererMethod::Forward,
            prepass_enabled: true,
            shadows_enabled: true,
            alpha_mode: AlphaMode::Opaque,
            mesh_pipeline_key_bits: ErasedMeshPipelineKey::new(K::NONE),
            ..default()
        };
        let collect = |passes: &Passes, paint: &MaterialProperties| {
            let mut keys = Vec::new();
            passes.each(paint, Owner::default(), true, |pass, key| {
                keys.push((pass, key))
            });
            keys
        };
        assert_eq!(
            collect(&wet, &paint),
            [
                (Pass::Surface, wet.view),
                (Pass::Depth, depth | K::DEFERRED_PREPASS),
            ]
        );
        let dry_again = wet.alternate();
        paint.render_method = OpaqueRendererMethod::Deferred;
        assert_eq!(collect(&dry_again, &paint), [(Pass::Surface, dry.view)]);
        for alpha in [AlphaMode::Blend, AlphaMode::Add] {
            paint.alpha_mode = alpha;
            let keys = collect(&dry_again, &paint);
            assert_eq!(keys.len(), 1);
            assert_eq!(keys[0].0, Pass::Surface);
            assert!(!keys[0].1.intersects(flags));
        }
    }

    #[test]
    fn sample_hidden_owners_only_once_without_drawing_them() {
        for count in 0..=3 {
            let mut main = MainWorld::default();
            let camera = main.spawn_empty().id();
            let mut paints = Assets::<StandardMaterial>::default();
            let mut meshes = Assets::<Mesh>::default();
            let mut chosen = Vec::new();
            for (mode, dithered) in [
                (AlphaMode::Blend, false),
                (AlphaMode::Opaque, false),
                (AlphaMode::Add, false),
                (AlphaMode::Opaque, true),
            ]
            .into_iter()
            .take(count + 1)
            {
                let mesh = meshes.add(Cuboid::default());
                let paint = paints.add(StandardMaterial {
                    alpha_mode: mode,
                    emissive: LinearRgba::WHITE,
                    ..default()
                });
                if mode != AlphaMode::Blend {
                    chosen.push((
                        mesh.id(),
                        paint.id(),
                        Owner {
                            caster: mode == AlphaMode::Opaque,
                            dithered,
                        },
                    ));
                }
                let mut owner =
                    main.spawn((Mesh3d(mesh), MeshMaterial3d(paint), Visibility::Hidden));
                if mode == AlphaMode::Add {
                    owner.insert(bevy::light::NotShadowCaster);
                } else if dithered {
                    owner.insert(VisibilityRange {
                        start_margin: 0.0..1.0,
                        end_margin: 10.0..11.0,
                        use_aabb: false,
                    });
                }
            }
            main.insert_resource(meshes);
            main.insert_resource(paints);
            let mut app = SubApp::new();
            let opening = Opening::default();
            app.insert_resource(main);
            install(&mut app, camera);
            let world = app.world_mut();
            // A loading card can stay in the window for arbitrarily many
            // draws. Those draws do not spend the opening budget or sample
            // any of the meshes installed in the world so far.
            for _ in 0..20 {
                world.run_schedule(ExtractSchedule);
                assert!(world.resource::<Samples>().surfaces.is_empty());
                world.run_schedule(Render);
                assert!(!world.contains_resource::<Opening>());
            }
            world
                .resource_mut::<MainWorld>()
                .insert_resource(opening.clone());
            for _ in 0..2 {
                world.run_schedule(ExtractSchedule);
                let samples = world.resource::<Samples>();
                assert_eq!(
                    samples.view,
                    RetainedViewEntity::new(camera.into(), None, 0)
                );
                assert_eq!(samples.surfaces.len(), chosen.len());
                for pair in &chosen {
                    assert!(samples.surfaces.contains(pair));
                }
            }
            world.run_schedule(Render);
            assert_eq!(world.contains_resource::<Samples>(), count > 0);
            opening.ready.store(true, Ordering::Release);
            world.run_schedule(Render);
            assert!(!world.contains_resource::<Samples>());
            world.run_schedule(ExtractSchedule);
            assert!(!world.contains_resource::<Samples>());
            let mut main = world.resource_mut::<MainWorld>();
            let mut view = main.query_filtered::<&Visibility, With<Mesh3d>>();
            assert_eq!(view.iter(&main).count(), count + 1);
            assert!(view.iter(&main).all(|v| *v == Visibility::Hidden));
        }
    }

    #[test]
    fn shadow_and_prepass_keys_respect_camera_material_and_owner() {
        use MeshPipelineKey as K;
        let light = K::DEPTH_PREPASS | K::VIEW_PROJECTION_ORTHOGRAPHIC | K::UNCLIPPED_DEPTH_ORTHO;
        let depth = K::DEPTH_PREPASS | K::NORMAL_PREPASS;
        let mut passes = Passes {
            view: depth | K::DEFERRED_PREPASS | K::ENVIRONMENT_MAP,
            prepass: Some(depth),
            lights: vec![light],
        };
        let mut paint = MaterialProperties {
            render_method: OpaqueRendererMethod::Deferred,
            prepass_enabled: true,
            shadows_enabled: true,
            alpha_mode: AlphaMode::Opaque,
            mesh_pipeline_key_bits: ErasedMeshPipelineKey::new(K::NONE),
            ..default()
        };
        let collect = |passes: &Passes, paint: &MaterialProperties, caster| {
            let mut keys = Vec::new();
            passes.each(
                paint,
                Owner {
                    caster,
                    ..default()
                },
                false,
                |pass, key| keys.push((pass, key)),
            );
            keys
        };
        assert_eq!(
            collect(&passes, &paint, true),
            [
                (Pass::Surface, passes.view),
                (Pass::Depth, depth | K::DEFERRED_PREPASS),
                (Pass::Depth, light)
            ]
        );
        let mut shaded = Vec::new();
        passes.each(
            &paint,
            Owner {
                caster: true,
                dithered: true,
            },
            false,
            |pass, key| shaded.push((pass, key)),
        );
        let dither = K::VISIBILITY_RANGE_DITHER;
        assert_eq!(
            shaded,
            [
                (Pass::Surface, passes.view | dither),
                (Pass::Depth, depth | K::DEFERRED_PREPASS | dither),
                (Pass::Depth, light),
            ]
        );
        let dry = passes.alternate();
        assert_eq!(dry.prepass, Some(depth));
        paint.render_method = OpaqueRendererMethod::Forward;
        assert_eq!(
            collect(&passes, &paint, false),
            [(Pass::Surface, passes.view), (Pass::Depth, depth)]
        );
        paint.alpha_mode = AlphaMode::Add;
        let additive = collect(&passes, &paint, true);
        assert_eq!(additive.len(), 1);
        assert_eq!(additive[0].0, Pass::Surface);
        assert_ne!(additive[0].1, passes.view);
        paint.alpha_mode = AlphaMode::Opaque;
        passes.view = K::NONE;
        passes.prepass = None;
        passes.lights.clear();
        assert_eq!(collect(&passes, &paint, true), [(Pass::Surface, K::NONE)]);
    }
}
