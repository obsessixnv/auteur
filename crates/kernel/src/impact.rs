//! Protect joints during a fast fall. Sweeping one limb at the end of
//! integration can stop it *after* all the joint constraints ran. Ask
//! for anticipatory contacts on the way down, so impulses are shared
//! through the assembly in the solver. Keep ordinary gait and resting
//! contact manifolds alone. The mode is derived anew on every tick.
use crate::sim::StableId;
use avian3d::prelude::{
    DistanceJoint, Gravity, LinearVelocity, Mass, RevoluteJoint, SpeculativeCcd, SphericalJoint,
};
use bevy::prelude::{Commands, Entity, Has, Query, Res, With};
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
    for (entity, id, _, enabled) in &bodies {
        let fast = falling.contains(&id.0);
        if fast && !enabled {
            commands.entity(entity).insert(SpeculativeCcd::MAX);
        } else if enabled && !fast {
            // Even ZERO still sweeps the rotational part of the AABB.
            commands.entity(entity).remove::<SpeculativeCcd>();
        }
    }
}
