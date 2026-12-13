//! Protect joints during a fast fall. Sweeping one limb at the end of
//! integration can stop it *after* all the joint constraints ran. Ask
//! for anticipatory contacts on the way down, so impulses are shared
//! through the assembly in the solver. Keep ordinary gait and resting
//! contact manifolds alone. Exact restores replay the onset of a fall.
use crate::sim::StableId;
use avian3d::prelude::{
    BodySizeMetrics, Collider, ContactGraph, DistanceJoint, Gravity, LinearVelocity, Mass,
    Position, RevoluteJoint, RigidBody, Rotation, SpeculativeCcd, SphericalJoint,
};
use bevy::prelude::{Commands, Entity, Has, Query, Res, ResMut, With};
use std::collections::BTreeSet;

pub(crate) fn predict(
    gravity: Res<Gravity>,
    bodies: Query<(Entity, &StableId, &LinearVelocity, Has<SpeculativeCcd>), With<Mass>>,
    hinges: Query<&RevoluteJoint>,
    balls: Query<&SphericalJoint>,
    ropes: Query<&DistanceJoint>,
    mut commands: Commands,
) {
    // At 60 Hz this is 5 cm in free fall in one tick. Require both
    // ends to descend together. A single swinging foot isn't a fall.
    let threshold = 0.05 * crate::sim::TICKS_PER_SECOND as f32;
    let down = gravity.0.normalize_or_zero();
    let mut falling = BTreeSet::new();
    let joints = hinges
        .iter()
        .map(|j| (j.body1, j.body2))
        .chain(balls.iter().map(|j| (j.body1, j.body2)))
        .chain(ropes.iter().map(|j| (j.body1, j.body2)));
    for (a, b) in joints {
        if let (Ok((_, i, u, _)), Ok((_, j, v, _))) = (bodies.get(a), bodies.get(b))
            && u.0.dot(down) >= threshold
            && v.0.dot(down) >= threshold
        {
            falling.extend([i.0, j.0]);
        }
    }
    for (entity, id, velocity, enabled) in &bodies {
        // The first impact can slow one part of a pair a tick before
        // its neighbour lands. Keep protecting a descending part until
        // it reverses or slows to less than 5 mm of travel per tick.
        let descending = velocity.0.dot(down) >= threshold * 0.1;
        let fast = falling.contains(&id.0) || (enabled && descending);
        if fast && !enabled {
            commands.entity(entity).insert(SpeculativeCcd::MAX);
        } else if enabled && !fast {
            // Even ZERO still sweeps the rotational part of the AABB.
            commands.entity(entity).remove::<SpeculativeCcd>();
        }
    }
}

/// Keep the travel used to refresh a rolling contact local to the moving
/// shape. In the first collider's rotating frame, the centre of a long
/// stationary board can appear to travel metres. That makes a pressure
/// point under a capsule expire at different times across the same face.
pub(crate) fn rolling(
    mut contacts: ResMut<ContactGraph>,
    poses: Query<(&Position, &Rotation, &RigidBody)>,
    shapes: Query<(&Collider, &BodySizeMetrics), With<Mass>>,
) {
    for pair in contacts.iter_active_mut() {
        let (Some(a), Some(b), Some(cache)) = (pair.body1, pair.body2, &mut pair.recycling_cache)
        else {
            continue;
        };
        let Some(point) = pair.manifolds.first().and_then(|m| m.points.first()) else {
            continue;
        };
        let (Ok((p, r, u)), Ok((q, s, v))) = (poses.get(a), poses.get(b)) else {
            continue;
        };
        let moving = match (u, v) {
            (RigidBody::Dynamic, RigidBody::Static) => a,
            (RigidBody::Static, RigidBody::Dynamic) => b,
            _ => continue,
        };
        let Ok((collider, size)) = shapes.get(moving) else {
            continue;
        };
        if collider.shape_scaled().as_capsule().is_none() {
            continue;
        }
        // Both anchors were measured at the same point, from the two
        // centres, on the last fresh query. All supported shapes are centred.
        let original = point.anchor1 - point.anchor2;
        let relative = r.0.inverse() * s.0;
        let rotation = Rotation(cache.relative_rotation.inverse() * relative);
        let travel =
            ((q.0 - p.0) - original).length() + size.sweep_radius * rotation.chord_length();
        if travel >= 0.01 {
            pair.recycling_cache = None;
        } else {
            // Compare old and new displacement in the same frame.
            // Keep the true rotations for Avian's penetration update.
            cache.relative_translation = r.0.inverse() * original;
        }
    }
}
