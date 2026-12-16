//! Read a single simulated picture, including the initial pose of each level.
//! Stable IDs break ties. Missing evidence stays distinct from a measured zero.
use super::{body, math::*, past_limits, point};
use kernel::{BodyKind, BodyState, Result, Scene, SceneJointKind};

#[derive(Default)]
pub struct Peak {
    pub count: usize,
    pub subject: u64,
    pub value: f32,
}

impl Peak {
    fn include(&mut self, subject: u64, value: f32) -> Result<()> {
        if !value.is_finite() {
            return Err(format!("non-finite physics measurement for {subject}").into());
        }
        if self.count == 0 || value > self.value {
            self.subject = subject;
            self.value = value;
        }
        self.count += 1;
        Ok(())
    }
}

/// Maximum linear speed (m/s), angular speed (rad/s), and positional
/// anchor error (m) in one picture. Use a matching kernel structure and
/// body sample, in stable ID order.
pub fn peaks(scene: &Scene, bodies: &[BodyState]) -> Result<[Peak; 3]> {
    let [mut speed, mut spin, mut anchor]: [Peak; 3] = Default::default();
    for (spec, state) in scene.bodies.iter().zip(bodies) {
        if spec.kind == BodyKind::Dynamic {
            speed.include(state.id, length(state.linear_velocity))?;
            spin.include(state.id, length(state.angular_velocity))?;
        }
    }
    for j in &scene.joints {
        let a = point(body(bodies, j.body1), j.anchor1);
        let b = point(body(bodies, j.body2), j.anchor2);
        let distance = length(sub(b, a));
        if !distance.is_finite() {
            return Err(format!("non-finite separation for joint {}", j.id).into());
        }
        let error = match j.kind {
            SceneJointKind::Distance { limits } => past_limits(distance, limits),
            _ => distance,
        };
        anchor.include(j.id, error)?;
    }
    Ok([speed, spin, anchor])
}
