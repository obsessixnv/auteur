//! Avian 0.8 preprocesses gravity on every dynamic body. Its cleanup
//! visits only bodies that had a solver index. Without the matching
//! cleanup below, a sleeping body's last velocity increment feeds back
//! as extra acceleration when it wakes, even with no load stream.
//!
//! Opt in per body with the measured mass or external force fields.
//! Density-only bodies retain the integrator of existing replays.
use crate::sim::LoadStream;
use avian3d::dynamics::{
    integrator::{IntegrationSystems, VelocityIntegrationData},
    solver::solver_body::SolverBodyIndex,
};
use avian3d::prelude::{Mass, PhysicsSchedule};
use bevy::prelude::*;

pub(crate) fn install(app: &mut App) {
    app.add_systems(
        PhysicsSchedule,
        clear_idle.in_set(IntegrationSystems::ClearVelocityIncrements),
    );
}

type Idle = (Without<SolverBodyIndex>, Or<(With<Mass>, With<LoadStream>)>);

fn clear_idle(mut idle: Query<&mut VelocityIntegrationData, Idle>) {
    for mut increments in &mut idle {
        clear(&mut increments);
    }
}

// A patch can opt in while asleep. Do not carry the old increment
// through the first measured step, before clear_idle can run.
pub(crate) fn start_measuring(e: &mut EntityWorldMut) {
    if !e.contains::<Mass>()
        && !e.contains::<LoadStream>()
        && let Some(mut increments) = e.get_mut::<VelocityIntegrationData>()
    {
        clear(&mut increments);
    }
}

fn clear(increments: &mut VelocityIntegrationData) {
    increments.linear_increment = Vec3::ZERO;
    increments.angular_increment = Vec3::ZERO;
}
