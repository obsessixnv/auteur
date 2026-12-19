//! Material responses derived from launch data and rigid receiver meshes.
//! Caches contain no integration state. A seek rebuilds the same flights.
mod atlas;
mod bound;
mod deposits;
mod flight;
mod fragments;
mod mesh;
mod receivers;
#[cfg(test)]
mod tests;
mod transfer;

use super::sample;
use bevy::prelude::{Vec3, World};
use flight::Flight;
use kernel::{BodyState, Effect, EffectKind, Scene};
use std::collections::BTreeSet;

fn seed(launch: Effect) -> u32 {
    launch
        .origin
        .into_iter()
        .chain(launch.normal)
        .fold(launch.tick as u32 ^ (launch.tick >> 32) as u32, |s, q| {
            s.rotate_left(11) ^ q.to_bits()
        })
}

/// Local presentation of pigment launches. The scene, sound cues and
/// launch history stay intact for replays and other players.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum Blood {
    #[default]
    Full,
    /// A few small beads and brief spots, without jets or wall runs.
    Reduced,
    Off,
}

#[derive(Default)]
pub(crate) struct Layer {
    pub blood: Blood,
    cached: Blood,
    field: receivers::Field,
    flights: Vec<Flight>,
    transfer: transfer::Layer,
    gravity: Vec3,
    draw: mesh::Draw,
    sizes: mesh::Sizes,
    preparing: bool,
}

impl Layer {
    pub fn draw(
        &mut self,
        world: &mut World,
        scene: &Scene,
        states: &[BodyState],
        looks: &crate::Looks<'_>,
        covered: &BTreeSet<u64>,
        deferred: bool,
    ) {
        let opted = looks.lighting.is_some_and(|l| l.environment.impact_warmup);
        let preparing = opted
            && world
                .get_non_send::<crate::WindowInput>()
                .map_or(looks.tick == Some(0), crate::WindowInput::preparing);
        let mut picture = self.picture(scene, states, looks, covered);
        if preparing && (!self.preparing || picture.is_some()) {
            self.field.update(scene, states, looks, covered);
            self.field.warm();
            picture.get_or_insert_default().warm();
        } else if self.preparing && !preparing {
            picture.get_or_insert_default();
        }
        self.preparing = preparing;
        if let Some(picture) = picture {
            self.draw.update(world, picture, deferred);
        }
        if !opted && self.flights.is_empty() {
            self.field = receivers::Field::default();
        }
    }

    fn picture(
        &mut self,
        scene: &Scene,
        states: &[BodyState],
        looks: &crate::Looks<'_>,
        covered: &BTreeSet<u64>,
    ) -> Option<mesh::Picture> {
        let tick = looks.tick.unwrap_or_default();
        self.transfer.prepare(looks, self.blood);
        let mut events: Vec<_> = scene
            .visible_effects(tick)
            .filter(|e| {
                if !e.kind.stains() {
                    return e.kind.uses_velocity();
                }
                match self.blood {
                    Blood::Full => true,
                    Blood::Reduced => tick - e.tick < 2 * u64::from(kernel::TICKS_PER_SECOND),
                    Blood::Off => false,
                }
            })
            .copied()
            .collect();
        if events.is_empty() {
            if self.flights.is_empty() && self.transfer.is_empty() {
                return None;
            }
            self.flights.clear();
            self.transfer.clear();
            self.sizes = mesh::Sizes::default();
            return Some(mesh::Picture::default());
        }
        // Under sustained overload, keep the newest short bursts. Staining
        // launches have their own bounded, tick-aligned history in the scene.
        let mut transient = 0;
        let mut contacts = Vec::new();
        events.reverse();
        events.retain(|e| {
            if let EffectKind::Stain(id) = e.kind {
                contacts.push((id, *e));
                return false;
            }
            if e.kind == EffectKind::Pigment {
                return true;
            }
            transient += 1;
            transient <= 64
        });

        let gravity = Vec3::from_array(scene.gravity).clamp_length_max(40.);
        if (!events.is_empty() && self.field.update(scene, states, looks, covered))
            || self.gravity != gravity
            || self.cached != self.blood
        {
            self.flights.clear();
            self.gravity = gravity;
            self.cached = self.blood;
        }
        let mut previous = std::mem::take(&mut self.flights).into_iter().peekable();
        self.flights.reserve(events.len());
        for launch in events.into_iter().rev() {
            while previous.peek().is_some_and(|f| f.launch.tick < launch.tick) {
                previous.next();
            }
            let flight = if previous.peek().is_some_and(|f| f.launch == launch) {
                previous.next().unwrap()
            } else {
                Flight::new(launch, &self.field, gravity, self.blood)
            };
            self.flights.push(flight);
        }
        let mut picture = self.sizes.first();
        if !contacts.is_empty() || !self.transfer.is_empty() {
            self.transfer
                .update(scene, states, looks, covered, contacts, self.blood);
            self.transfer
                .draw(picture.batch(mesh::Kind::Stain), states, tick);
        }
        for flight in self.flights.iter().rev() {
            flight.draw(&mut picture, tick);
        }
        self.sizes.remember(&picture);
        Some(picture)
    }
}
