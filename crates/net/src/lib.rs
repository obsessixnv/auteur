//! One world on several machines: the host sends state
//! (docs/decisions/0014).
//!
//! The host runs the rules and the kernel and sends binary changes since each peer’s last
//! confirmed state. A client sends what its player holds. It shows the other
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
mod state;

pub use client::{Client, Shown};
pub use host::{Host, Tick, check};
pub use line::{Conditions, Line};

use kernel::{BodyKind, Kernel};
use std::collections::BTreeSet;

/// How many of its last inputs a client sends with every packet. A packet
/// that is lost costs nothing unless this many in a row are lost.
pub const INPUTS_PER_PACKET: usize = 6;

/// A tick is spent immediately on startup. Keep three more queued to
/// absorb a change of up to 50 ms in packet delay at 60 Hz.
pub const INPUT_QUEUE: usize = 1 + 3;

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
