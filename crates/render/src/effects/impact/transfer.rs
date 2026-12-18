//! A contact transfers pigment to one rigid part. Keep the patch entirely
//! in that part's frame until drawing, including across seeks and cuts.
use super::{
    Blood,
    deposits::Deposit,
    mesh::Batch,
    receivers::{Field, Source},
};
use crate::Looks;
use bevy::prelude::{Quat, Vec3};
use kernel::{BodyState, Effect, Scene, TICKS_PER_SECOND};
use std::collections::BTreeSet;

struct Mark {
    id: u64,
    event: Effect,
    source: Option<Source>,
    patch: Option<Deposit>,
}

impl Mark {
    fn new(id: u64, event: Effect, field: &Field, blood: Blood) -> Self {
        let p = Vec3::from_array(event.origin);
        let velocity = Vec3::from_array(event.normal).clamp_length_max(18.);
        let patch = field.nearest(id, p, velocity).map(|hit| {
            let seed = super::seed(event) ^ id as u32 ^ (id >> 32) as u32;
            let radius = if blood == Blood::Reduced {
                0.002
            } else {
                0.009 + 0.005 * (velocity.length() / 12.).min(1.)
            };
            // A thin contact film follows the receiver. A gravity-driven
            // run would point upward when the blade swings upside down.
            Deposit::new(field, hit, velocity, Vec3::ZERO, radius, seed, event.kind)
        });
        Self {
            id,
            event,
            source: field.source(id),
            patch,
        }
    }
}

#[derive(Default)]
pub(super) struct Layer {
    field: Field,
    marks: Vec<Mark>,
    blood: Blood,
}

impl Layer {
    pub fn is_empty(&self) -> bool {
        self.marks.is_empty()
    }

    pub fn update(
        &mut self,
        scene: &Scene,
        states: &[BodyState],
        looks: &Looks<'_>,
        covered: &BTreeSet<u64>,
        newest_first: Vec<(u64, Effect)>,
        blood: Blood,
    ) {
        if newest_first.is_empty() {
            *self = Self::default();
            return;
        }
        let ids = newest_first.iter().map(|&(id, _)| id).collect();
        self.field.select(scene, states, looks, covered, &ids);
        if self.blood != blood {
            self.marks.clear();
            self.blood = blood;
        }
        let mut previous = std::mem::take(&mut self.marks).into_iter().peekable();
        self.marks.reserve(newest_first.len());
        for (id, event) in newest_first.into_iter().rev() {
            while previous.peek().is_some_and(|m| m.event.tick < event.tick) {
                previous.next();
            }
            let cached = previous.next_if(|m| m.event == event);
            let current = cached
                .filter(|m| m.source == self.field.source(id))
                .unwrap_or_else(|| Mark::new(id, event, &self.field, blood));
            self.marks.push(current);
        }
    }

    pub fn draw(&self, batch: &mut Batch, states: &[BodyState], tick: u64) {
        for mark in self.marks.iter().rev() {
            let Some(patch) = &mark.patch else { continue };
            let Ok(i) = states.binary_search_by_key(&mark.id, |s| s.id) else {
                continue;
            };
            let age = (tick - mark.event.tick) as f32 / TICKS_PER_SECOND as f32;
            let duration = if self.blood == Blood::Reduced {
                2.
            } else {
                mark.event.kind.ticks() as f32 / TICKS_PER_SECOND as f32
            };
            let first = batch.xyz.len();
            patch.draw(batch, age, duration - age);
            let state = states[i];
            batch.place_since(
                first,
                Vec3::from_array(state.position),
                Quat::from_array(state.rotation).normalize(),
            );
        }
    }
}
