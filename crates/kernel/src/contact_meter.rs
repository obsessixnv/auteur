//! Opt-in observation of contact impulses. Counting the final accumulator
//! once per substep avoids charging the same load for every solver sweep.
use super::{Kernel, StableId};
use avian3d::dynamics::solver::{
    SolverConfig,
    constraint_graph::ConstraintGraph,
    schedule::{SolverSystems, SubstepSolverSystems},
};
use avian3d::prelude::{ContactGraph, PhysicsSchedule, SubstepCount, SubstepSchedule};
use bevy::prelude::*;
use std::collections::BTreeMap;

#[derive(Resource, Default)]
struct Meter {
    substep: u32,
    // Impulse on the higher ID, in world coordinates.
    pairs: BTreeMap<(u64, u64), Vec3>,
}

impl Kernel {
    /// Start measuring the impulses due to contact. This diagnostic is
    /// local to this kernel. It is never a rule input or snapshot field.
    pub fn watch_contacts(&mut self) {
        if !self.app.world().contains_resource::<Meter>() {
            install(&mut self.app, Meter::default());
        }
    }

    /// Net contact impulse on `body` from `other` during the last tick,
    /// in world axes (N s). Includes friction and bounce. Sleeping contacts
    /// without solver work contribute zero. None until watch_contacts().
    pub fn impulse_on(&self, body: u64, other: u64) -> Option<[f32; 3]> {
        let meter = self.app.world().get_resource::<Meter>()?;
        let key = (body.min(other), body.max(other));
        let p = meter.pairs.get(&key).copied().unwrap_or_default();
        Some(if body < other { -p } else { p }.to_array())
    }
}

pub(super) fn transfer(prev: &mut App, next: &mut App) {
    if let Some(meter) = prev.world_mut().remove_resource::<Meter>() {
        install(next, meter);
    }
}

fn install(app: &mut App, meter: Meter) {
    app.insert_resource(meter);
    app.add_systems(SubstepSchedule, sample.after(SubstepSolverSystems::Damping));
    app.add_systems(
        PhysicsSchedule,
        sample
            .after(SolverSystems::Restitution)
            .before(SolverSystems::ContinuousCollision),
    );
}

fn sample(
    graph: Res<ConstraintGraph>,
    contacts: Res<ContactGraph>,
    ids: Query<&StableId>,
    count: Res<SubstepCount>,
    config: Res<SolverConfig>,
    mut meter: ResMut<Meter>,
) {
    if meter.substep == 0 {
        meter.pairs.clear();
    }
    meter.substep += 1;
    // The final sample runs after restitution updates the last substep.
    if meter.substep == count.0 {
        return;
    }
    if meter.substep > count.0 {
        meter.substep = 0;
    }
    // With full warm start, previous impulse + the solver increments
    // equals the final impulse. A different coefficient needs a correction.
    assert_eq!(config.warm_start_coefficient, 1.);
    for color in &graph.colors {
        for c in &color.contact_constraints {
            let (_, pair) = contacts.get_by_id(c.contact_id).expect("live contact");
            let a = ids.get(pair.body1.unwrap()).unwrap().0;
            let b = ids.get(pair.body2.unwrap()).unwrap().0;
            let [u, v] = c.tangent_directions();
            let entry = meter.pairs.entry((a.min(b), a.max(b))).or_default();
            for point in &c.points {
                let mut p = c.normal * point.normal_part.impulse;
                if let Some(f) = &point.tangent_part {
                    p += u * f.impulse.x + v * f.impulse.y;
                }
                *entry += if a < b { p } else { -p };
            }
        }
    }
}
