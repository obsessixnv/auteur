//! Material responses derived from launch data and the current static mesh.
//! Caches contain no integration state. A seek rebuilds the same flights.
mod atlas;
mod deposits;
mod flight;
mod fragments;
mod mesh;
mod receivers;
#[cfg(test)]
mod tests;

use super::sample;
use bevy::prelude::{Vec3, World};
use flight::Flight;
use kernel::{BodyState, EffectKind, Scene};
use std::collections::BTreeSet;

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
        let mut events: Vec<_> = scene
            .visible_effects(tick)
            .filter(|e| {
                if e.kind != EffectKind::Pigment {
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
            if self.flights.is_empty() {
                return None;
            }
            self.flights.clear();
            self.sizes = mesh::Sizes::default();
            return Some(mesh::Picture::default());
        }
        // Under sustained overload, keep the newest short bursts. Staining
        // launches have their own bounded, tick-aligned history in the scene.
        let mut transient = 0;
        events.reverse();
        events.retain(|e| {
            if e.kind == EffectKind::Pigment {
                return true;
            }
            transient += 1;
            transient <= 64
        });

        let gravity = Vec3::from_array(scene.gravity).clamp_length_max(40.);
        if self.field.update(scene, states, looks, covered)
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
        for flight in self.flights.iter().rev() {
            flight.draw(&mut picture, tick);
        }
        self.sizes.remember(&picture);
        Some(picture)
    }
}
