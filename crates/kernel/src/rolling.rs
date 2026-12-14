//! Damping for passive objects rocking on level, static support.
//!
//! This is contact history, just like warm starting. A replay reconstructs
//! it from the epoch's inputs and edits. A cold world begins without it.
use super::{Edit, InputDriven, LoadStream, StableId};
use avian3d::dynamics::{
    integrator::IntegrationSystems,
    solver::{
        constraint_graph::{ConstraintGraph, ContactConstraintHandle},
        islands::{BodyIslandNode, PhysicsIslands},
        solver_body::{SolverBodies, SolverBodyIndex},
    },
};
use avian3d::prelude::{
    AngularVelocity, ContactGraph, ContactPoint, Gravity, Mass, PhysicsSchedule, RigidBody,
    SleepThreshold, SleepTimer, SolverSystems, SubstepSchedule, TimeToSleep,
};
use bevy::prelude::*;
use std::collections::{BTreeMap, BTreeSet};

// Dimensionless multiples of the natural rocking frequency sqrt(g / radius).
// A corner still has to tip. A patch can dissipate the remaining oscillation.
const CORNER_RESISTANCE: f32 = 2.;
const PATCH_RESISTANCE: f32 = 16.;

#[derive(Copy, Clone, Default)]
struct Support {
    // Seconds of rolling on this support, including rocking on an edge.
    rolling: f32,
    rocking: f32,
    // Consecutive seconds pivoting about a loaded point.
    pivot: f32,
    crossing: bool,
    unbalanced: bool,
}

#[derive(Default, Resource)]
struct Rocking {
    // Seconds of supported rolling and edge rocking, by stable (body, support).
    elapsed: BTreeMap<(u64, u64), Support>,
    // Rebuilt after contact preparation, valid only during this tick's solver.
    active: Vec<(SolverBodyIndex, ContactConstraintHandle, f32)>,
}

pub(super) fn install(app: &mut App) {
    app.init_resource::<Rocking>();
    app.add_systems(PhysicsSchedule, prepare.in_set(SolverSystems::PreSubstep));
    app.add_systems(SubstepSchedule, resist.before(IntegrationSystems::Velocity));
}

// A stable ID can survive a teleport, a change in shape, or even a
// remove and re-add in one transaction. None continues the old roll.
pub(super) fn invalidate(world: &mut World, edits: &[Edit]) {
    let mut history = world.resource_mut::<Rocking>();
    if history.elapsed.is_empty() {
        return;
    }
    let mut changed = BTreeSet::new();
    for edit in edits {
        match edit {
            Edit::Set(id, _) | Edit::Remove(id) => {
                changed.insert(*id);
            }
            Edit::Gravity(_) | Edit::Contacts(_) | Edit::Substeps(_) | Edit::Impacts(_) => {
                history.elapsed.clear();
                return;
            }
            // New bodies have no history. Joining bodies disqualifies
            // them in prepare, before any resistance can be applied.
            _ => {}
        }
    }
    if !changed.is_empty() {
        history
            .elapsed
            .retain(|(body, support), _| !changed.contains(body) && !changed.contains(support));
    }
}

type Free = (Without<Mass>, Without<InputDriven>, Without<LoadStream>);
fn prepare(
    contacts: Res<ContactGraph>,
    constraints: Res<ConstraintGraph>,
    solver: Res<SolverBodies>,
    gravity: Res<Gravity>,
    islands: Res<PhysicsIslands>,
    kinds: Query<(&RigidBody, &StableId)>,
    clocks: (Res<Time>, Res<TimeToSleep>),
    mut history: ResMut<Rocking>,
    mut free: Query<
        (
            &BodyIslandNode,
            &SolverBodyIndex,
            &AngularVelocity,
            &SleepThreshold,
            &mut SleepTimer,
        ),
        Free,
    >,
) {
    let (ticks, sleep) = clocks;
    let previous = std::mem::take(&mut history.elapsed);
    history.active.clear();
    let g = gravity.0.length();
    if g == 0. {
        return;
    }
    for contact in contacts.iter_active_touching() {
        let (Some(a), Some(b)) = (contact.body1, contact.body2) else {
            continue;
        };
        let [m] = contact.manifolds.as_slice() else {
            continue;
        };
        let (moving, n, key) = match (kinds.get(a), kinds.get(b)) {
            (Ok((RigidBody::Static, i)), Ok((RigidBody::Dynamic, j))) => (b, m.normal, (j.0, i.0)),
            (Ok((RigidBody::Dynamic, i)), Ok((RigidBody::Static, j))) => (a, -m.normal, (i.0, j.0)),
            _ => continue,
        };
        if -n.dot(gravity.0) < g * (1. - 16. * f32::EPSILON) || m.friction <= 0. {
            continue;
        }
        let Ok((node, index, spin, threshold, mut timer)) = free.get_mut(moving) else {
            continue;
        };
        let Some(island) = islands.get(node.island_id()) else {
            continue;
        };
        if island.body_count() != 1 || island.contact_count() != 1 || island.joint_count() != 0 {
            continue;
        }
        let mut elapsed = previous.get(&key).copied().unwrap_or_default();
        let anchor = |p: &ContactPoint| if moving == a { p.anchor1 } else { p.anchor2 };
        // A speculative contact has no load. Use only points bearing an
        // actual normal impulse at the end of the last solve.
        let mut bearing = m
            .points
            .iter()
            .filter(|p| p.warm_start_normal_impulse > 0.)
            .map(anchor);
        let mut pivot = 0.;
        let mut crossing = false;
        if let Some(p) = bearing.next() {
            let q = bearing.next();
            let edge = q.is_some() && bearing.next().is_none();
            let dt = ticks.delta_secs();
            if spin.0.cross(n).length_squared() > threshold.angular * threshold.angular {
                elapsed.rolling += dt;
                if q.is_none() && p.cross(n).length() > p.length() * 16. * f32::EPSILON {
                    pivot = elapsed.pivot + dt;
                }
                // Two loaded points below a wider patch distinguish rocking
                // about an edge from a glancing tumble or a flat landing.
                if edge && m.points.len() >= 3 {
                    elapsed.rocking += dt;
                }
            }
            let mut radius = -p.dot(n);
            if let Some(q) = q {
                let across = (q - p).cross(n).normalize_or_zero();
                // Gravity still exerts a couple about an off-centre edge.
                if m.points.len() == 2
                    && timer.0 + dt >= sleep.0
                    && p.dot(across).abs() > p.length() * 16. * f32::EPSILON
                {
                    // Do not count this tick toward sleep on an unsupported edge.
                    timer.0 = (timer.0 - dt).max(0.);
                    elapsed.unbalanced = true;
                }
                let span = m
                    .points
                    .iter()
                    .map(|r| (anchor(r) - p).dot(across).abs())
                    .fold(0., f32::max);
                if span > 0. {
                    radius = radius.min(0.5 * span);
                }
            }
            // Rolling resistance opposes sustained pivoting. Stronger damping
            // acts only once the manifold widens into a potential resting patch.
            let settled_patch = m.points.len() >= 3
                && (elapsed.unbalanced
                    || elapsed.rolling >= 2. * sleep.0
                    || elapsed.rocking >= sleep.0);
            // Do not brake a slow fall away from a corner. Engage on a
            // single-point pivot that can carry the centre of mass over it.
            // Keep the resistance until the pivot breaks, even as work is lost.
            crossing = m.points.len() == 1
                && pivot >= 0.5 * sleep.0
                && (elapsed.crossing || can_roll_over(&solver, *index, spin.0, p, n, g));
            let factor = if settled_patch {
                PATCH_RESISTANCE
            } else if crossing {
                CORNER_RESISTANCE
            } else {
                0.
            };
            if factor > 0.
                && radius > 0.
                && let [handle] = constraints.contact_handles(contact.contact_id)
            {
                history
                    .active
                    .push((*index, *handle, factor * m.friction * (g / radius).sqrt()));
            }
        }
        elapsed.pivot = pivot;
        elapsed.crossing = crossing;
        if elapsed.rolling > 0. || elapsed.unbalanced {
            history.elapsed.insert(key, elapsed);
        }
    }
}

// Compare twice the kinetic energy per mass of rolling without slip
// against the gravitational work to lift the centre of mass over the pivot.
// Exclude yaw and any independent sliding velocity.
fn can_roll_over(
    solver: &SolverBodies,
    index: SolverBodyIndex,
    spin: Vec3,
    p: Vec3,
    n: Vec3,
    g: f32,
) -> bool {
    let Some(mass) = solver.get_inertia(index) else {
        return false;
    };
    let roll = n.cross(spin.cross(n));
    let inertia = mass.effective_inv_angular_inertia().inverse_or_zero();
    let rotation = roll.dot(inertia * roll) * mass.effective_inv_mass().max_element();
    let translation = roll.cross(p).length_squared();
    rotation + translation >= 2. * g * (p.length() + p.dot(n))
}

fn resist(
    history: Res<Rocking>,
    constraints: Res<ConstraintGraph>,
    mut bodies: ResMut<SolverBodies>,
    time: Res<Time>,
) {
    for &(index, handle, rate) in &history.active {
        let c = &constraints.colors[handle.color_index as usize].contact_constraints
            [handle.local_index];
        if !c.points.iter().any(|p| p.normal_part.impulse > 0.) {
            continue;
        }
        let Some(mass) = bodies.get_inertia(index) else {
            continue;
        };
        let inertia = mass.effective_inv_angular_inertia().inverse_or_zero();
        if let Some(body) = bodies.get_mut(index) {
            let n = c.normal;
            let turn = body.angular_velocity;
            let roll = n.cross(turn.cross(n));
            let amount = rate * time.delta_secs();
            let next = turn - roll * (amount / (1. + amount));
            // On an asymmetric body the yaw and roll axes need not be
            // principal axes. Reject a step that would add kinetic energy.
            if next.dot(inertia * next) < turn.dot(inertia * turn) {
                body.angular_velocity = next;
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{BodyPatch, Input, Kernel, Scene};

    #[test]
    fn only_continuous_support_counts_across_edits() {
        let scene = Scene::parse(include_str!("../tests/data/clock-drops.scene")).unwrap();
        for change in 0..5 {
            let mut k = Kernel::new(&scene);
            let history = |k: &Kernel| {
                k.app
                    .world()
                    .resource::<Rocking>()
                    .elapsed
                    .keys()
                    .copied()
                    .collect::<BTreeSet<_>>()
            };
            for _ in 0..90 {
                k.step(Input::default());
                if history(&k).len() >= 2 {
                    break;
                }
            }
            let mut expected = history(&k);
            assert!(expected.len() >= 2);
            let &(body, support) = expected.first().unwrap();
            let state = k.world().bodies.into_iter().find(|b| b.id == body).unwrap();
            let pose = |id, position| {
                Edit::Set(
                    id,
                    BodyPatch {
                        position: Some(position),
                        ..Default::default()
                    },
                )
            };

            // Failed edits are atomic, including the solver state.
            let bad = [pose(body, [0.; 3]), Edit::Remove(u64::MAX)];
            assert!(k.apply(&bad).is_err());
            assert_eq!(history(&k), expected);

            let edits = match change {
                0 => vec![Edit::Remove(body), Edit::Body(state)],
                1 => vec![pose(body, state.position)],
                2 => vec![Edit::Set(
                    body,
                    BodyPatch {
                        shape: Some(state.shape),
                        ..Default::default()
                    },
                )],
                3 => vec![pose(support, [0., -0.3, 0.])],
                _ => vec![Edit::Gravity([0., -3., 0.])],
            };
            k.apply(&edits).unwrap();
            if change < 3 {
                expected.remove(&(body, support));
            } else {
                expected.clear();
            }
            assert_eq!(history(&k), expected);
        }
    }
}
