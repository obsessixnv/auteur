//! Resolve a visual part against the parent pose being drawn. Predicting that
//! pose in a pre-physics rule would leave a wheel behind after an impact.
use crate::{BodyState, Drawn, Looks, Scene, Shape, Stage, detail, surfaces};
use bevy::prelude::*;
use std::collections::BTreeMap;
use store::mount::Mount;

/// Return a visible mount's world-space origin and XYZW orientation from
/// one picture. Unknown controls, a hidden part or a missing parent omit it.
pub fn mount_pose(
    mount: &Mount,
    parent: &BodyState,
    values: &BTreeMap<String, f64>,
) -> Option<([f32; 3], [f32; 4])> {
    if mount.parent != parent.id {
        return None;
    }
    if let Some(key) = &mount.show
        && *values.get(key)? == 0.
    {
        return None;
    }
    let mut offset = Vec3::from_array(mount.position);
    for drive in &mount.slide {
        offset += Vec3::from_array(drive.axis) * (*values.get(&drive.value)? as f32);
    }
    let mut rotation = Quat::from_array(parent.rotation);
    let origin = Vec3::from_array(parent.position) + rotation * offset;
    for drive in &mount.rotate {
        let angle = *values.get(&drive.value)? % std::f64::consts::TAU;
        rotation *= Quat::from_axis_angle(Vec3::from_array(drive.axis), angle as f32);
    }
    if !origin.is_finite() || !rotation.is_finite() {
        return None;
    }
    Some((origin.to_array(), rotation.to_array()))
}

#[derive(Default)]
pub(super) struct Layer {
    drawn: BTreeMap<u64, (Entity, Drawn)>,
    pub(super) detail: detail::Layer,
}

impl Stage {
    pub(super) fn place_mounts(
        &mut self,
        world: &mut World,
        scene: &Scene,
        bodies: &[BodyState],
        looks: &Looks,
        batch: &mut surfaces::Batch,
    ) {
        let layer = &mut self.mounts;
        let mounts = looks.lighting.map(|l| &l.mounts);
        layer.drawn.retain(|id, (entity, _)| {
            if mounts.is_some_and(|m| m.contains_key(id)) {
                return true;
            }
            layer.detail.remove(*id);
            world.despawn(*entity);
            false
        });
        let Some(mounts) = mounts.filter(|m| !m.is_empty()) else {
            return;
        };
        for (&id, part) in mounts {
            let pose = bodies
                .binary_search_by_key(&part.parent, |b| b.id)
                .ok()
                .and_then(|i| mount_pose(part, &bodies[i], &scene.values));
            let visibility = if pose.is_some() {
                Visibility::Inherited
            } else {
                Visibility::Hidden
            };
            let transform = pose
                .map(|(position, rotation)| Transform {
                    translation: Vec3::from_array(position),
                    rotation: Quat::from_array(rotation),
                    scale: Vec3::ONE,
                })
                .unwrap_or_default();
            let desired = Drawn {
                // A mesh is mandatory. The primitive fallback is never drawn.
                shape: Shape::Box([1.; 3]),
                colour: [1.; 3],
                roughness: 1.,
                model: Some(part.model.revision),
                appearance: part.appearance,
                deferred: self.lights.reflections,
            };
            if let Some(&(entity, old)) = layer.drawn.get(&id) {
                if old == desired {
                    world
                        .get_mut::<Transform>(entity)
                        .unwrap()
                        .set_if_neq(transform);
                    world
                        .get_mut::<Visibility>(entity)
                        .unwrap()
                        .set_if_neq(visibility);
                    continue;
                }
                layer.detail.remove(id);
                world.despawn(entity);
            }
            let entity = batch.spawn(world, desired, Some(&part.model), transform);
            world.entity_mut(entity).insert(visibility);
            layer.drawn.insert(id, (entity, desired));
            layer.detail.install(world, id, entity, &part.model);
        }
        layer.detail.height = self.detail.height;
        layer.detail.apply(world, self.camera);
        surfaces::animate(world, &layer.drawn, looks.tick.unwrap_or_default());
    }
}
