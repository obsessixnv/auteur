//! A bounded couple across an existing spherical joint. Read the integrated
//! orientations once per substep and apply equal and opposite angular impulses.
use crate::{Result, SceneJointKind};
use avian3d::dynamics::{
    integrator::IntegrationSystems,
    solver::{
        schedule::SubstepSolverSystems,
        solver_body::{SolverBodies, SolverBody, SolverBodyIndex},
    },
};
use avian3d::prelude::{Rotation, SphericalJoint, SubstepSchedule};
use bevy::prelude::*;

#[derive(Component, Clone, Copy, PartialEq, Debug)]
pub struct BallMotor {
    pub max_torque: f32,
    pub stiffness: f32,
    pub damping: f32,
    /// Relative rotation of the second body in the frame of the first.
    pub target: [f32; 4],
    /// In the same frame, in radians per second.
    pub rate: [f32; 3],
}

impl From<[f32; 10]> for BallMotor {
    fn from([max_torque, stiffness, damping, x, y, z, w, vx, vy, vz]: [f32; 10]) -> Self {
        Self {
            max_torque,
            stiffness,
            damping,
            target: [x, y, z, w],
            rate: [vx, vy, vz],
        }
    }
}

impl BallMotor {
    pub fn fields(self) -> [f32; 10] {
        let [x, y, z, w] = self.target;
        let [u, v, t] = self.rate;
        [
            self.max_torque,
            self.stiffness,
            self.damping,
            x,
            y,
            z,
            w,
            u,
            v,
            t,
        ]
    }

    pub(crate) fn check(self, id: u64, kind: SceneJointKind) -> Result<()> {
        if !matches!(kind, SceneJointKind::Spherical { .. }) {
            return Err(format!("joint {id}: a ball motor needs a spherical joint").into());
        }
        let norm = self.target.iter().map(|x| x * x).sum::<f32>();
        if !self.fields().into_iter().all(f32::is_finite)
            || !(0.001..=1.0e6).contains(&self.max_torque)
            || !(0.0..=1.0e7).contains(&self.stiffness)
            || !(0.0..=1.0e6).contains(&self.damping)
            || self.rate.iter().any(|r| r.abs() > 1.0e6)
            || (norm - 1.).abs() > 1.0e-4
        {
            return Err(format!("joint {id}: ball motor needs a positive torque cap, nonnegative gains, a unit quaternion and finite rate").into());
        }
        Ok(())
    }

    fn couple(&self, a: Quat, b: Quat, relative_rate: Vec3) -> Vec3 {
        // Shortest rotation to the target in world axes. The quaternion's
        // vector part is axis * sin(angle/2), also well defined around zero.
        let mut d = a * Quat::from_array(self.target) * b.conjugate();
        // q and -q encode the same rotation. Exactly at a half turn,
        // choose the first nonzero world axis, ignoring signed zeros.
        if [d.w, d.x, d.y, d.z]
            .into_iter()
            .find(|&v| v != 0.)
            .is_some_and(|v| v < 0.)
        {
            d = -d;
        }
        let axis = d.xyz();
        let length = axis.length();
        let error = if length < 1.0e-6 {
            2. * axis
        } else {
            axis * (2. * bevy::math::ops::atan2(length, d.w) / length)
        };
        let speed = a * Vec3::from_array(self.rate) - relative_rate;
        let demand = self.stiffness * error + self.damping * speed;
        // A single cap on the resultant, including at a diagonal.
        demand.clamp_length_max(self.max_torque * 0.99)
    }
}

#[derive(Component, Default)]
pub(crate) struct Peak(pub f32);

pub(crate) fn reset(mut peaks: Query<&mut Peak>) {
    for mut p in &mut peaks {
        p.0 = 0.;
    }
}

pub(crate) fn install(app: &mut App) {
    app.add_systems(
        SubstepSchedule,
        actuate
            .after(IntegrationSystems::Velocity)
            .before(SubstepSolverSystems::WarmStart)
            .run_if(any_with_component::<BallMotor>),
    );
}

fn actuate(
    mut bodies: ResMut<SolverBodies>,
    poses: Query<(&Rotation, Option<&SolverBodyIndex>)>,
    mut joints: Query<(&SphericalJoint, &BallMotor, &mut Peak)>,
    time: Res<Time>,
) {
    for (joint, motor, mut peak) in &mut joints {
        let frame = |entity| {
            let (r, index) = poses.get(entity).expect("a joint has two bodies");
            let body = index
                .and_then(|i| bodies.get(*i))
                .unwrap_or(&SolverBody::DUMMY);
            (
                body.delta_rotation * r.0,
                body.angular_velocity,
                index.copied(),
            )
        };
        let (a, wa, i) = frame(joint.body1);
        let (b, wb, j) = frame(joint.body2);
        if i.is_none() && j.is_none() {
            continue;
        }
        let torque = motor.couple(a, b, wb - wa);
        peak.0 = peak.0.max(torque.length());
        let impulse = torque * time.delta_secs();
        for (index, direction) in [(i, -impulse), (j, impulse)] {
            if let Some(idx) = index
                && let Some(inertia) = bodies.get_inertia(idx)
            {
                let change = inertia.effective_inv_angular_inertia() * direction;
                if let Some(body) = bodies.get_mut(idx) {
                    body.angular_velocity += change;
                }
            }
        }
    }
}
