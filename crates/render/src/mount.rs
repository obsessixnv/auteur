//! Resolve a visual part against the parent pose being drawn. Predicting that
//! pose in a pre-physics rule would leave a wheel behind after an impact.
use crate::{BodyState, Drawn, Looks, Scene, Shape, Stage, detail, surfaces};
use bevy::prelude::*;
use std::collections::BTreeMap;
use store::mount::{Drive, Mount};

fn slide(origin: [f32; 3], drives: &[Drive], values: &BTreeMap<String, f64>) -> Option<Vec3> {
    let mut offset = Vec3::from_array(origin);
    for drive in drives {
        offset += Vec3::from_array(drive.axis) * (*values.get(&drive.value)? as f32);
    }
    Some(offset)
}

/// Return a visible mount's first anchor and XYZW orientation from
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
    let offset = slide(mount.position, &mount.slide, values)?;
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

/// Placement of a visible mesh, including any extension between two bodies.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct PartPose {
    pub position: [f32; 3],
    pub rotation: [f32; 4],
    pub scale_z: f32,
}

/// Use the same sorted body states and named values as the rendered frame.
pub fn part_pose(
    mount: &Mount,
    bodies: &[BodyState],
    values: &BTreeMap<String, f64>,
) -> Option<PartPose> {
    let find = |id| {
        bodies
            .binary_search_by_key(&id, |body| body.id)
            .ok()
            .map(|i| &bodies[i])
    };
    let (position, rotation) = mount_pose(mount, find(mount.parent)?, values)?;
    let Some(span) = &mount.span else {
        return Some(PartPose {
            position,
            rotation,
            scale_z: 1.,
        });
    };
    let other = find(span.target)?;
    let start = Vec3::from_array(position);
    let end = Vec3::from_array(other.position)
        + Quat::from_array(other.rotation) * slide(span.offset, &span.slide, values)?;
    let sag = match &span.sag {
        Some(key) => (*values.get(key)? as f32).max(0.),
        None => 0.,
    };
    if !sag.is_finite() || start.distance_squared(end) < 1e-10 {
        return None;
    }
    let point = |u: f32| start.lerp(end, u) - Vec3::Y * (4. * u * (1. - u) * sag);
    let [a, b] = span.section.map(point);
    let d = b - a;
    let scale_z = d.length();
    if !scale_z.is_finite() || scale_z < 1e-5 {
        return None;
    }
    let horizontal = d.x.hypot(d.z);
    let yaw = if horizontal > 0. {
        (-d.x).atan2(-d.z)
    } else {
        0.
    };
    let rot = Quat::from_rotation_y(yaw) * Quat::from_rotation_x(d.y.atan2(horizontal));
    Some(PartPose {
        position: a.to_array(),
        rotation: rot.to_array(),
        scale_z,
    })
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
            let pose = part_pose(part, bodies, &scene.values);
            let visibility = if pose.is_some() {
                Visibility::Inherited
            } else {
                Visibility::Hidden
            };
            let transform = pose
                .map(|pose| Transform {
                    translation: Vec3::from_array(pose.position),
                    rotation: Quat::from_array(pose.rotation),
                    scale: Vec3::new(1., 1., pose.scale_z),
                })
                .unwrap_or_default();
            let desired = Drawn {
                // A mesh is mandatory. The primitive fallback is never drawn.
                shape: Shape::Box([1.; 3]),
                colour: looks.colours.get(&id).copied().unwrap_or([1.; 3]),
                roughness: 1.,
                model: Some(part.model.revision),
                appearance: part.appearance,
                fade_owner: looks.fade_owner(id),
                dithered: looks.dithered(world, id),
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
            let entity = batch.spawn(world, id, desired, Some(&part.model), transform);
            world.entity_mut(entity).insert(visibility);
            layer.drawn.insert(id, (entity, desired));
            layer.detail.install(world, id, entity, &part.model);
        }
        layer.detail.height = self.detail.height;
        layer.detail.apply(world, self.camera);
        surfaces::animate(world, &layer.drawn, looks.tick.unwrap_or_default());
        surfaces::fade(world, &layer.drawn, scene, looks);
        surfaces::opacity::apply(world, &layer.drawn, scene, looks);
    }
}
