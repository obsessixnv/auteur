//! A force-limited servo on the free axis of a revolute joint.
//! The authored gains are SI quantities, independent of the substep count.

use crate::{Result, SceneJointKind};
use avian3d::prelude::{AngularMotor, MotorModel, RevoluteJoint, Rotation};

#[derive(Component, Clone, Copy, PartialEq, Debug)]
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
        // The spring is evaluated in drive(), where angular math is
        // independent of the platform C library. ForceBased interprets
        // velocity error * damping as an impulse. The two sides get
        // equal and opposite angular impulses, bounded again by Avian.
        AngularMotor {
            enabled: true,
            target_position: 0.,
            target_velocity: 0.,
            max_torque: self.max_torque * 0.99,
            motor_model: MotorModel::ForceBased {
                stiffness: 0.,
                damping: dt,
            },
        }
    }
}

use avian3d::dynamics::solver::{
    SolverConfig,
    constraint_graph::ConstraintGraph,
    schedule::SubstepSolverSystems,
    solver_body::{SolverBodies, SolverBody, SolverBodyIndex, SolverBodyInertia},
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
pub(crate) fn add_systems(app: &mut App) {
    app.add_systems(
        SubstepSchedule,
        clear_drive.before(SubstepSolverSystems::WarmStart),
    );
    use crate::joint_inertia::{Prepared, active, align, restore};
    app.init_resource::<Prepared>();
    app.add_systems(
        SubstepSchedule,
        (drive, align.run_if(active))
            .chain()
            .after(SubstepSolverSystems::Relax)
            .before(XpbdSolverSystems::SolveConstraints),
    );
    app.add_systems(
        SubstepSchedule,
        (
            restore.run_if(active),
            relax.run_if(resource_equals(Articulated(true))),
        )
            .chain()
            .after(XpbdSolverSystems::VelocityProjection)
            .before(SubstepSolverSystems::Damping),
    );
}

/// The native motor warm start adds the previous tick's multiplier
/// directly to velocity *outside* its torque clamp. Charge only the
/// current, capped impulse. Contact warm starting remains enabled.
fn clear_drive(mut hinges: Query<&mut RevoluteJoint, With<Motor>>) {
    for mut j in &mut hinges {
        j.motor.enabled = false;
    }
}

/// Update the servo from this substep's integrated hinge frames. Avian
/// 0.8 uses the platform f32::atan2 for its native position spring, even
/// with enhanced determinism. Use Bevy's portable libm path instead.
fn drive(
    bodies: Res<SolverBodies>,
    poses: Query<(&Rotation, Option<&SolverBodyIndex>)>,
    mut joints: Query<(&Motor, &mut RevoluteJoint)>,
) {
    use core::f32::consts::{PI, TAU};
    let frame = |entity, basis: Quat| {
        let (r, index) = poses.get(entity).expect("a joint has two bodies");
        let body = index
            .and_then(|i| bodies.get(*i))
            .unwrap_or(&SolverBody::DUMMY);
        (body.delta_rotation * (r.0 * basis), body.angular_velocity)
    };
    for (m, mut j) in &mut joints {
        let (Some(a), Some(b)) = (j.local_basis1(), j.local_basis2()) else {
            continue;
        };
        let (qa, wa) = frame(j.body1, a);
        let (qb, wb) = frame(j.body2, b);
        let axis = qa * j.hinge_axis;
        let normal = j.hinge_axis.any_orthonormal_vector();
        let (u, v) = (qa * normal, qb * normal);
        let angle = bevy::math::ops::atan2(u.cross(v).dot(axis), u.dot(v));
        let error = (m.angle - angle + PI).rem_euclid(TAU) - PI;
        let rate = (wb - wa).dot(axis);
        let torque = m.stiffness * error + m.damping * (m.speed - rate);
        j.motor.enabled = true;
        j.motor.target_velocity = rate + torque.clamp(-m.max_torque, m.max_torque);
    }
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
