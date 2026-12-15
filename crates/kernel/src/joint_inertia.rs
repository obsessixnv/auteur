//! Keep the axes used by the XPBD joint solve aligned with its anchor offsets.
//! The contact solver has its own prepared masses. Restore its original data
//! after the joint pass, before damping and the next contact iteration.
use crate::{Result, Scene, SceneJointKind, Shape, StableId, scene::Tokens};
use avian3d::dynamics::solver::{
    solver_body::{SolverBodies, SolverBodyIndex, SolverBodyInertia},
    xpbd::XpbdVelocityProjection,
};
use avian3d::math::SymmetricTensor;
use avian3d::prelude::ComputedAngularInertia;
use bevy::prelude::*;
use std::collections::BTreeSet;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum JointInertia {
    #[default]
    Standard,
    Axial,
}

impl JointInertia {
    pub fn word(self) -> &'static str {
        match self {
            Self::Standard => "standard",
            Self::Axial => "axial",
        }
    }

    pub(crate) fn parse(t: &mut Tokens) -> Result<Self> {
        match t.word()? {
            "standard" => Ok(Self::Standard),
            "axial" => Ok(Self::Axial),
            _ => Err(t.err("joint_inertia must be standard or axial")),
        }
    }
}

#[derive(Resource, Default)]
pub(crate) struct Prepared(Vec<(SolverBodyIndex, SolverBodyInertia)>);

// A capsule is symmetric about local Y. For a distance joint on that
// axis, the angular impulse r × p is perpendicular to Y, even after a
// previous constraint has rotated the body in this same solver pass.
// Both transverse moments are identical. Using just that scalar avoids
// projecting the impulse onto a stale, very low inertia twist axis.
// Any other joint on the body invalidates this simplification.
#[derive(Resource, Default)]
pub(crate) struct AxialLinks(BTreeSet<u64>);

pub(crate) fn configure(world: &mut World, scene: &Scene) {
    let mut links = AxialLinks::default();
    if scene.joint_inertia == JointInertia::Axial {
        for body in &scene.bodies {
            if matches!(body.shape, Shape::Capsule { .. }) {
                links.0.insert(body.id);
            }
        }
        for joint in &scene.joints {
            for (id, [x, _, z]) in [(joint.body1, joint.anchor1), (joint.body2, joint.anchor2)] {
                if !matches!(joint.kind, SceneJointKind::Distance { .. }) || x != 0. || z != 0. {
                    links.0.remove(&id);
                }
            }
        }
    }
    world.insert_resource(links);
}

pub(crate) fn active(links: Res<AxialLinks>) -> bool {
    !links.0.is_empty()
}

pub(crate) fn align(
    mut bodies: ResMut<SolverBodies>,
    query: Query<
        (&StableId, &SolverBodyIndex, &ComputedAngularInertia),
        With<XpbdVelocityProjection>,
    >,
    links: Res<AxialLinks>,
    mut saved: ResMut<Prepared>,
) {
    for (id, &index, local) in &query {
        if !links.0.contains(&id.0) {
            continue;
        }
        let tensor = bodies.get_inertia_mut(index).unwrap();
        saved.0.push((index, tensor.clone()));
        let inverse = Vec3::splat(local.inverse_tensor().m00);
        let transverse =
            ComputedAngularInertia::from_inverse_tensor(SymmetricTensor::from_diagonal(inverse));
        tensor.update_effective_inv_angular_inertia(&transverse, Quat::IDENTITY);
    }
}

pub(crate) fn restore(mut bodies: ResMut<SolverBodies>, mut saved: ResMut<Prepared>) {
    for (index, tensor) in saved.0.drain(..) {
        *bodies.get_inertia_mut(index).unwrap() = tensor;
    }
}
