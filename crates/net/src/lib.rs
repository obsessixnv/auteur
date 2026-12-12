//! One world on several machines: the host sends state
//! (docs/decisions/0014).
//!
//! The host runs the rules and the kernel and sends the state of every moving
//! body each tick. A client sends what its player holds. It shows the other
//! bodies as the host had them a little in the past, smoothed, and its own
//! body where it will be: it runs its own inputs again on top of every state
//! the host sends, in a small world of its own in which every other body is
//! fixed. Nothing a client works out goes to the host.
//!
//! Events and the outcome come from the host. A peer may join at any tick and
//! leave at any tick.

pub mod link;
pub mod local;
pub mod platform;
pub mod room;

mod client;
mod host;
mod line;

pub use client::{Client, Shown};
pub use host::{Host, Tick, check};
pub use line::{Conditions, Line};

use kernel::{BodyKind, BodyState, Kernel, Result};
use std::collections::BTreeSet;

/// How many of its last inputs a client sends with every packet. A packet
/// that is lost costs nothing unless this many in a row are lost.
pub const INPUTS_PER_PACKET: usize = 6;

/// How many inputs of a player the host has before it uses the first, so
/// that jitter does not leave it without one.
pub const INPUT_QUEUE: usize = 3;

/// A peer that has sent nothing for this many ticks is taken as gone.
pub const QUIET_TICKS: u64 = 180;

/// How far in the past a client shows the bodies it does not drive, in ticks
/// behind the newest state it has heard.
pub const SHOWN_BEHIND: u64 = 5;

/// Something that happened in the host's world at a tick: two moving bodies
/// began to touch.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Event {
    /// The tick at which the two bodies touch for the first time.
    pub tick: u64,
    pub body1: u64,
    pub body2: u64,
}

/// Finds events in a world, one tick after the other.
#[derive(Default)]
struct Contacts {
    touching: BTreeSet<(u64, u64)>,
}

impl Contacts {
    /// The pairs of moving bodies that touch now.
    fn now(kernel: &mut Kernel) -> BTreeSet<(u64, u64)> {
        let moving: BTreeSet<u64> = (kernel.structure().bodies.iter())
            .filter(|b| b.kind == BodyKind::Dynamic)
            .map(|b| b.id)
            .collect();
        (kernel.touching().into_iter())
            .filter(|(a, b)| moving.contains(a) && moving.contains(b))
            .collect()
    }

    /// Starts from the world as it is, with no event for what touches now.
    fn of(kernel: &mut Kernel) -> Self {
        Self {
            touching: Self::now(kernel),
        }
    }

    /// Call after every tick: the events of that tick.
    fn after_tick(&mut self, kernel: &mut Kernel) -> Vec<Event> {
        let now = Self::now(kernel);
        let tick = kernel.tick();
        let events = (now.difference(&self.touching))
            .map(|(a, b)| Event {
                tick,
                body1: *a,
                body2: *b,
            })
            .collect();
        self.touching = now;
        events
    }
}

/// The states of bodies as words: for each, the ID and thirteen numbers.
fn states_text(out: &mut String, bodies: &[BodyState]) {
    use std::fmt::Write;
    for b in bodies {
        write!(out, " {}", b.id).unwrap();
        let numbers = (b.position.iter())
            .chain(&b.rotation)
            .chain(&b.linear_velocity)
            .chain(&b.angular_velocity);
        for n in numbers {
            write!(out, " {n}").unwrap();
        }
    }
}

/// Reads what [`states_text`] writes.
fn states_of(words: &[&str]) -> Result<Vec<BodyState>> {
    if !words.len().is_multiple_of(14) {
        return Err("a state has 14 words per body".into());
    }
    let mut out = Vec::with_capacity(words.len() / 14);
    for w in words.chunks(14) {
        let id: u64 = w[0].parse().map_err(|_| "bad body ID in a state")?;
        let mut n = [0f32; 13];
        for (n, word) in n.iter_mut().zip(&w[1..]) {
            *n = word.parse().map_err(|_| "bad number in a state")?;
            if !n.is_finite() {
                return Err("a number in a state is not finite".into());
            }
        }
        out.push(BodyState {
            id,
            position: [n[0], n[1], n[2]],
            rotation: [n[3], n[4], n[5], n[6]],
            linear_velocity: [n[7], n[8], n[9]],
            angular_velocity: [n[10], n[11], n[12]],
        });
    }
    Ok(out)
}
