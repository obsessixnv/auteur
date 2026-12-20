//! A contact transfers pigment to one receiver. Keep its material coordinates
//! until drawing, including across seeks and cuts.
use super::{
    Blood,
    bound::{Paint, Surfaces},
    deposits::Deposit,
    mesh::Batch,
    receivers::{ContactSource, Field},
};
use crate::Looks;
use bevy::prelude::{Quat, Vec3};
use kernel::{BodyState, Effect, Scene, TICKS_PER_SECOND};
use std::collections::BTreeSet;

struct Mark {
    id: u64,
    event: Effect,
    source: Option<ContactSource>,
    patch: Option<Patch>,
}

enum Patch {
    Rigid(Deposit),
    Weighted(Paint),
}

impl Mark {
    fn new(id: u64, event: Effect, field: &Field, surfaces: &Surfaces, blood: Blood) -> Self {
        let p = Vec3::from_array(event.origin);
        let velocity = Vec3::from_array(event.normal).clamp_length_max(18.);
        let seed = super::seed(event) ^ id as u32 ^ (id >> 32) as u32;
        let radius = if blood == Blood::Reduced {
            0.002
        } else {
            0.009 + 0.005 * (velocity.length() / 12.).min(1.)
        };
        let patch = if let Some((surface, centre)) = surfaces.get(id) {
            surface
                .paint(centre + p, velocity, radius, seed)
                .map(Patch::Weighted)
        } else {
            // A thin contact film follows the receiver. A gravity-driven
            // run would point upward when the blade swings upside down.
            field.nearest(id, p, velocity).map(|hit| {
                Patch::Rigid(Deposit::new(
                    field,
                    hit,
                    velocity,
                    Vec3::ZERO,
                    radius,
                    seed,
                    event.kind,
                ))
            })
        };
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
    surfaces: Surfaces,
    rebound: bool,
    marks: Vec<Mark>,
    blood: Blood,
}

impl Layer {
    pub fn prepare(&mut self, looks: &Looks<'_>, blood: Blood) {
        self.rebound |= self.surfaces.sync(looks, blood != Blood::Off);
    }

    pub fn clear(&mut self) {
        self.field = Field::default();
        self.marks.clear();
    }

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
            self.clear();
            return;
        }
        let ids = newest_first
            .iter()
            .map(|&(id, _)| id)
            .filter(|&id| self.surfaces.get(id).is_none())
            .collect();
        self.field.select(scene, states, looks, covered, &ids);
        self.surfaces
            .pose(states, covered, newest_first.iter().map(|&(id, _)| id));
        if self.rebound || self.blood != blood {
            self.marks.clear();
            self.blood = blood;
            self.rebound = false;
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
                .unwrap_or_else(|| Mark::new(id, event, &self.field, &self.surfaces, blood));
            self.marks.push(current);
        }
    }

    pub fn draw(&mut self, batch: &mut Batch, states: &[BodyState], tick: u64) {
        for mark in self.marks.iter_mut().rev() {
            let Some(patch) = &mut mark.patch else {
                continue;
            };
            let Ok(i) = states.binary_search_by_key(&mark.id, |s| s.id) else {
                continue;
            };
            let age = (tick - mark.event.tick) as f32 / TICKS_PER_SECOND as f32;
            let duration = if self.blood == Blood::Reduced {
                2.
            } else {
                mark.event.kind.ticks() as f32 / TICKS_PER_SECOND as f32
            };
            match patch {
                Patch::Rigid(patch) => {
                    let first = batch.xyz.len();
                    patch.draw(batch, age, duration - age);
                    let state = states[i];
                    batch.place_since(
                        first,
                        Vec3::from_array(state.position),
                        Quat::from_array(state.rotation).normalize(),
                    );
                }
                Patch::Weighted(paint) => {
                    if let Some((surface, _)) = self.surfaces.get(mark.id) {
                        surface.draw(paint, batch, age, duration - age);
                    }
                }
            }
        }
    }
}
