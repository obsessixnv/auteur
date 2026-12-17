//! Window preparation for the first visible additive surface. Bevy normally
//! specializes a material only after its owner enters the camera frustum.
use super::Opening;
use bevy::{
    app::SubApp,
    ecs::schedule::common_conditions::{resource_exists, run_once},
    material::key::{ErasedMaterialPipelineKey, ErasedMeshPipelineKey},
    pbr::{MeshPipelineKey, PreparedMaterial, ViewKeyCache, alpha_mode_pipeline_key},
    prelude::*,
    render::{
        Extract, ExtractSchedule, Render, RenderSystems, erased_render_asset::ErasedRenderAssets,
        mesh::RenderMesh, render_asset::RenderAssets, view::RetainedViewEntity,
    },
};
use std::{any::TypeId, sync::atomic::Ordering};

pub(super) fn install(app: &mut SubApp, camera: Entity) {
    app.insert_resource(Samples {
        view: RetainedViewEntity::new(camera.into(), None, 0),
        surfaces: Vec::new(),
    })
    .add_systems(ExtractSchedule, collect.run_if(run_once))
    .add_systems(
        Render,
        request
            .after(RenderSystems::Specialize)
            .before(RenderSystems::Render)
            .run_if(resource_exists::<Samples>),
    );
}

#[derive(Resource)]
struct Samples {
    view: RetainedViewEntity,
    surfaces: Vec<(AssetId<Mesh>, AssetId<StandardMaterial>)>,
}

fn collect(
    mut samples: ResMut<Samples>,
    materials: Extract<Res<Assets<StandardMaterial>>>,
    meshes: Extract<Query<(&Mesh3d, &MeshMaterial3d<StandardMaterial>)>>,
) {
    for (mesh, paint) in meshes.iter() {
        if materials
            .get(paint.id())
            .is_some_and(|p| p.alpha_mode == AlphaMode::Add)
        {
            samples.surfaces.push((mesh.id(), paint.id()));
        }
    }
}

// Use the same view, mesh layout and StandardMaterial keys as Bevy 0.20.1
// for a rigid surface. Do not mark anything visible, submit extra geometry,
// or interfere with the normal per-entity specialization and draw queues.
fn request(
    world: &mut World,
    mut drawn: Local<bool>,
    mut previous: Local<Option<MeshPipelineKey>>,
) {
    if world.resource::<Opening>().0.load(Ordering::Acquire)
        || world.resource::<Samples>().surfaces.is_empty()
    {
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
    let Some(&view) = world.resource::<ViewKeyCache>().get(&samples.view) else {
        return;
    };
    if *previous == Some(view) {
        return;
    }
    let meshes = world.resource::<RenderAssets<RenderMesh>>();
    let paints = world.resource::<ErasedRenderAssets<PreparedMaterial>>();
    let mut ready = true;
    let mut jobs = Vec::new();
    for &(mesh, paint) in &samples.surfaces {
        let (Some(mesh), Some(paint)) = (meshes.get(mesh), paints.get(paint)) else {
            ready = false;
            continue;
        };
        let properties = &paint.properties;
        let mut key: MeshPipelineKey = properties.mesh_pipeline_key_bits.downcast();
        key |= alpha_mode_pipeline_key(
            properties.alpha_mode,
            &Msaa::from_samples(view.msaa_samples()),
        );
        key |= view | MeshPipelineKey::from_bits_retain(mesh.key_bits.bits());
        jobs.push((
            ErasedMaterialPipelineKey {
                type_id: TypeId::of::<StandardMaterial>(),
                mesh_key: ErasedMeshPipelineKey::new(key),
                material_key: properties.material_key.clone(),
            },
            mesh.layout.clone(),
            properties.clone(),
        ));
    }
    if ready {
        *previous = Some(view);
    }
    for (key, layout, properties) in jobs {
        if let Some(specialize) = properties.base_specialize {
            let _ = specialize(world, key, &layout, &properties);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use bevy::render::MainWorld;

    #[test]
    fn sample_hidden_additive_owners_only_once_without_drawing_them() {
        for has_additive in [false, true] {
            let mut main = MainWorld::default();
            let camera = main.spawn_empty().id();
            let mut paints = Assets::<StandardMaterial>::default();
            let mut meshes = Assets::<Mesh>::default();
            let mut chosen = Vec::new();
            for mode in [AlphaMode::Blend, AlphaMode::Opaque, AlphaMode::Add] {
                if mode == AlphaMode::Add && !has_additive {
                    continue;
                }
                let mesh = meshes.add(Cuboid::default());
                let paint = paints.add(StandardMaterial {
                    alpha_mode: mode,
                    emissive: LinearRgba::WHITE,
                    ..default()
                });
                if mode == AlphaMode::Add {
                    chosen.push((mesh.id(), paint.id()));
                }
                main.spawn((Mesh3d(mesh), MeshMaterial3d(paint), Visibility::Hidden));
            }
            main.insert_resource(meshes);
            main.insert_resource(paints);
            let mut app = SubApp::new();
            let opening = Opening::default();
            app.insert_resource(main).insert_resource(opening.clone());
            install(&mut app, camera);
            let world = app.world_mut();
            for _ in 0..2 {
                world.run_schedule(ExtractSchedule);
                let samples = world.resource::<Samples>();
                assert_eq!(
                    samples.view,
                    RetainedViewEntity::new(camera.into(), None, 0)
                );
                assert_eq!(samples.surfaces, chosen);
            }
            world.run_schedule(Render);
            assert_eq!(world.contains_resource::<Samples>(), has_additive);
            opening.0.store(true, Ordering::Release);
            world.run_schedule(Render);
            assert!(!world.contains_resource::<Samples>());
            world.run_schedule(ExtractSchedule);
            assert!(!world.contains_resource::<Samples>());
            let mut main = world.resource_mut::<MainWorld>();
            let mut view = main.query_filtered::<&Visibility, With<Mesh3d>>();
            assert_eq!(view.iter(&main).count(), if has_additive { 3 } else { 2 });
            assert!(view.iter(&main).all(|v| *v == Visibility::Hidden));
        }
    }
}
