//! Protect joints during a fast fall. Sweeping one limb at the end of
//! integration can stop it *after* all the joint constraints ran. Ask
//! for anticipatory contacts on the way down, so impulses are shared
//! through the assembly in the solver. Keep ordinary gait and resting
//! contact manifolds alone. Exact restores replay the onset of a fall.
use crate::sim::StableId;
use avian3d::prelude::{
    AngularVelocity, BodySizeMetrics, Collider, ContactGraph, DistanceJoint, Gravity,
    LinearVelocity, Mass, NarrowPhaseConfig, Position, RevoluteJoint, RigidBody, Rotation,
    SpeculativeCcd, SphericalJoint, SweptCcd,
};
use bevy::prelude::{Commands, Entity, Has, Query, Res, ResMut, Resource, With};
use std::collections::BTreeSet;

/// Extra prediction of static-surface impacts for twisting assemblies.
/// Linear preserves the original flight and landing of existing worlds.
#[derive(Resource, Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum ImpactMode {
    #[default]
    Linear,
    Rotating,
    /// Predict the next translation of fast bodies with no joint.
    Loose,
}

impl ImpactMode {
    pub fn word(self) -> &'static str {
        match self {
            Self::Linear => "linear",
            Self::Rotating => "rotating",
            Self::Loose => "loose",
        }
    }

    pub(crate) fn parse(t: &mut crate::scene::Tokens) -> crate::Result<Self> {
        match t.word()? {
            "linear" => Ok(Self::Linear),
            "rotating" => Ok(Self::Rotating),
            "loose" => Ok(Self::Loose),
            _ => Err(t.err("impacts must be linear, rotating or loose")),
        }
    }
}

pub(crate) fn predict(
    (mode, gravity, narrow): (Res<ImpactMode>, Res<Gravity>, Res<NarrowPhaseConfig>),
    bodies: Query<(Entity, &StableId, &LinearVelocity, Has<SpeculativeCcd>), With<Mass>>,
    spin: Query<(&AngularVelocity, &BodySizeMetrics)>,
    hinges: Query<&RevoluteJoint>,
    balls: Query<&SphericalJoint>,
    ropes: Query<&DistanceJoint>,
    mut commands: Commands,
) {
    // At 60 Hz this is 5 cm in free fall in one tick. Require both
    // ends to descend together. A single swinging foot isn't a fall.
    let threshold = 0.05 * crate::sim::TICKS_PER_SECOND as f32;
    let down = gravity.0.normalize_or_zero();
    // A rotating assembly can trigger a time-of-impact sweep before
    // either centre reaches 5 cm/tick. Predict the same farthest-point
    // travel as Avian's sweep, including gravity over the next tick.
    // A swing towards a wall also needs its own prediction even when
    // neither joint is descending.
    let hz = crate::sim::TICKS_PER_SECOND as f32;
    let reach = narrow.contact_tolerance * hz;
    let sweep = |e, velocity: &LinearVelocity| {
        spin.get(e).is_ok_and(|(omega, size)| {
            velocity.0.length() + omega.0.length() * size.sweep_radius + gravity.0.length() / hz
                >= SweptCcd::default().threshold * size.ccd_thickness * hz
        })
    };
    let mut protect = BTreeSet::new();
    let mut linked = BTreeSet::new();
    let joints = hinges
        .iter()
        .map(|j| (j.body1, j.body2))
        .chain(balls.iter().map(|j| (j.body1, j.body2)))
        .chain(ropes.iter().map(|j| (j.body1, j.body2)));
    for (a, b) in joints {
        if *mode == ImpactMode::Loose {
            linked.extend([a, b]);
        }
        if let (Ok((_, i, u, _)), Ok((_, j, v, _))) = (bodies.get(a), bodies.get(b)) {
            let speed = u.0.dot(down).min(v.0.dot(down));
            if speed >= threshold {
                protect.extend([i.0, j.0]);
            } else if *mode == ImpactMode::Rotating {
                let (first, second) = (sweep(a, u), sweep(b, v));
                if speed >= reach && (first || second) {
                    protect.extend([i.0, j.0]);
                } else {
                    if first {
                        protect.insert(i.0);
                    }
                    if second {
                        protect.insert(j.0);
                    }
                }
            }
        }
    }
    for (entity, id, velocity, enabled) in &bodies {
        // The first impact can slow one part of a pair a tick before
        // its neighbour lands. Keep protecting a descending part until
        // it reverses or slows to less than 5 mm of travel per tick.
        let descending = velocity.0.dot(down) >= threshold * 0.1;
        // A loose load can clear the entire contact margin between two
        // narrow-phase queries. Expand the swept bounds and let the solver
        // resolve the approach before integration, including against a
        // hinged body. A foot or hand with its own drive stays on the
        // existing assembly policy, even beside fast moving objects.
        let loose = *mode == ImpactMode::Loose
            && !linked.contains(&entity)
            && velocity.0.length_squared() >= reach * reach;
        let fast = loose || protect.contains(&id.0) || (enabled && descending);
        if fast && !enabled {
            commands.entity(entity).insert(SpeculativeCcd::MAX);
        } else if enabled && !fast {
            // Even ZERO still sweeps the rotational part of the AABB.
            commands.entity(entity).remove::<SpeculativeCcd>();
        }
    }
}

/// The broad phase sweeps the rotating box, but the default narrow
/// phase only requests *linear* travel. Include its turn before the
/// joint solve. This widens the search for potential contacts, leaving
/// the separation and impulse computation to the solver.
pub(crate) fn anticipate(
    mode: Res<ImpactMode>,
    mut contacts: ResMut<ContactGraph>,
    protected: Query<(&LinearVelocity, &AngularVelocity, &BodySizeMetrics), With<SpeculativeCcd>>,
    bodies: Query<&RigidBody>,
    gravity: Res<Gravity>,
) {
    if *mode != ImpactMode::Rotating || protected.is_empty() {
        return;
    }
    let dt = 1. / crate::sim::TICKS_PER_SECOND as f32;
    for pair in contacts.iter_active_mut() {
        let (Some(a), Some(b)) = (pair.body1, pair.body2) else {
            continue;
        };
        let mover = match (bodies.get(a), bodies.get(b)) {
            (Ok(RigidBody::Static), Ok(RigidBody::Dynamic)) => b,
            (Ok(RigidBody::Dynamic), Ok(RigidBody::Static)) => a,
            _ => continue,
        };
        if let Ok((v, w, s)) = protected.get(mover) {
            let travel =
                dt * (v.0.length() + w.0.length() * s.sweep_radius + dt * gravity.0.length());
            pair.speculative_distance = pair.speculative_distance.max(travel);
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
