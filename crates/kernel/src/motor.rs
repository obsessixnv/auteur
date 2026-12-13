//! A force-limited servo on the free axis of a revolute joint.
//! The authored gains are SI quantities, independent of the substep count.

use crate::{Result, SceneJointKind};
use avian3d::prelude::{AngularMotor, MotorModel};

#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Motor {
    pub max_torque: f32,
    pub stiffness: f32,
    pub damping: f32,
    pub angle: f32,
    pub speed: f32,
}

impl From<[f32; 5]> for Motor {
    fn from([max_torque, stiffness, damping, angle, speed]: [f32; 5]) -> Self {
        Self {
            max_torque,
            stiffness,
            damping,
            angle,
            speed,
        }
    }
}

impl Motor {
    pub fn fields(self) -> [f32; 5] {
        [
            self.max_torque,
            self.stiffness,
            self.damping,
            self.angle,
            self.speed,
        ]
    }

    pub(crate) fn check(self, id: u64, kind: SceneJointKind) -> Result<()> {
        let SceneJointKind::Revolute {
            limits: [lo, hi], ..
        } = kind
        else {
            return Err(format!("joint {id}: a motor needs a revolute joint").into());
        };
        // Avian treats a zero cap as unlimited. It must never reach the solver.
        if !self.fields().into_iter().all(f32::is_finite)
            || !(0.001..=1.0e6).contains(&self.max_torque)
            || !(0.0..=1.0e7).contains(&self.stiffness)
            || !(0.0..=1.0e6).contains(&self.damping)
            || !(lo..=hi).contains(&self.angle)
        {
            return Err(format!("joint {id}: motor needs a positive torque cap, nonnegative gains and an angle in {lo}..={hi}").into());
        }
        Ok(())
    }

    pub(crate) fn servo(self, dt: f32) -> AngularMotor {
        // Avian 0.8 XPBD's ForceBased takes a desired change of velocity
        // before clamping to max_torque * dt². Convert gains to impulses.
        AngularMotor {
            enabled: true,
            target_position: self.angle,
            target_velocity: self.speed,
            max_torque: self.max_torque * 0.99,
            motor_model: MotorModel::ForceBased {
                stiffness: self.stiffness * dt,
                damping: self.damping * dt,
            },
        }
    }
}

use avian3d::dynamics::solver::{
    SolverConfig,
    constraint_graph::ConstraintGraph,
    schedule::SubstepSolverSystems,
    solver_body::{SolverBodies, SolverBody, SolverBodyInertia},
    xpbd::XpbdSolverSystems,
};
use avian3d::prelude::SubstepSchedule;
use bevy::prelude::*;

#[derive(Resource, PartialEq, Clone)]
struct Articulated(bool);

/// For jointed structures with assigned masses, scale the contact
/// frequency with the substeps up to 180 Hz (360 Hz on static geometry).
/// A previous world without masses keeps its original solver settings.
pub(crate) fn configure(world: &mut World, scene: &crate::Scene) {
    let active = !scene.joints.is_empty() && scene.bodies.iter().any(|b| b.mass.is_some());
    let mut config = SolverConfig::default();
    if active {
        config.contact_frequency_factor = (scene.substeps.count() as f32 * 0.125).clamp(1.5, 6.);
    }
    world.insert_resource(Articulated(active));
    world.insert_resource(config);
}

/// Resolve the contact reaction to the last joint solve. A light sole
/// carries a load many times its own mass. One default relaxation pass
/// before projection lets the impulse from the leg creep through the floor.
pub(crate) fn add_contacts(app: &mut App) {
    app.add_systems(
        SubstepSchedule,
        relax
            .after(XpbdSolverSystems::VelocityProjection)
            .before(SubstepSolverSystems::Damping)
            .run_if(resource_equals(Articulated(true))),
    );
}

fn relax(
    mut bodies: ResMut<SolverBodies>,
    mut graph: ResMut<ConstraintGraph>,
    config: Res<SolverConfig>,
    time: Res<Time>,
) {
    for color in &mut graph.colors {
        for c in &mut color.contact_constraints {
            let (a, b) = (c.body_index1, c.body_index2);
            let mut first = bodies.get(a).cloned().unwrap_or(SolverBody::DUMMY);
            let mut second = bodies.get(b).cloned().unwrap_or(SolverBody::DUMMY);
            let inertia1 = bodies
                .get_inertia(a)
                .filter(|_| c.relative_dominance <= 0)
                .unwrap_or(&SolverBodyInertia::DUMMY);
            let inertia2 = bodies
                .get_inertia(b)
                .filter(|_| c.relative_dominance >= 0)
                .unwrap_or(&SolverBodyInertia::DUMMY);
            for _ in 0..6 {
                c.solve::<false>(
                    &mut first,
                    &mut second,
                    inertia1,
                    inertia2,
                    time.delta_secs(),
                    config.max_overlap_solve_speed,
                );
            }
            if let Some(body) = bodies.get_mut(a) {
                *body = first;
            }
            if let Some(body) = bodies.get_mut(b) {
                *body = second;
            }
        }
    }
}
