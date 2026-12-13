//! Avian 0.8 preprocesses gravity on every dynamic body. Its cleanup
//! visits only bodies that had a solver index. Without the matching
//! cleanup below, a sleeping body's last velocity increment feeds back
//! as extra acceleration when it wakes, even with no load stream.
use avian3d::dynamics::{
    integrator::{IntegrationSystems, VelocityIntegrationData},
    solver::solver_body::SolverBodyIndex,
};
use avian3d::prelude::PhysicsSchedule;
use bevy::prelude::*;

pub(crate) fn install(app: &mut App) {
    app.add_systems(
        PhysicsSchedule,
        clear_idle.in_set(IntegrationSystems::ClearVelocityIncrements),
    );
}

fn clear_idle(mut idle: Query<&mut VelocityIntegrationData, Without<SolverBodyIndex>>) {
    for mut increments in &mut idle {
        increments.linear_increment = Vec3::ZERO;
        increments.angular_increment = Vec3::ZERO;
    }
}
