//! Independent reference for the statistics printed by the live host.
//! No observer on a network connection contributes to these measurements.
use kernel::{BodyKind, Kernel};
use std::collections::BTreeSet;

pub(super) struct Activity {
    driven: [u64; 5],
    moving: BTreeSet<u64>,
    touching: BTreeSet<(u64, u64)>,
    events: usize,
    previous: [[f64; 2]; 5],
    metres: [f64; 5],
}

impl Activity {
    pub fn new(k: &mut Kernel) -> Self {
        let moving = k
            .structure()
            .bodies
            .iter()
            .filter(|b| b.kind == BodyKind::Dynamic)
            .map(|b| b.id)
            .collect();
        let driven = std::array::from_fn(|i| {
            k.structure()
                .bodies
                .iter()
                .find(|b| b.driven.is_some() && b.player as usize == i + 1)
                .unwrap()
                .id
        });
        Self {
            driven,
            moving,
            touching: k.touching().into_iter().collect(),
            events: 0,
            previous: [[0.; 2]; 5],
            metres: [0.; 5],
        }
    }

    pub fn observe(&mut self, k: &mut Kernel) {
        let touching: BTreeSet<_> = k.touching().into_iter().collect();
        for (a, b) in touching.difference(&self.touching) {
            if self.moving.contains(a) && self.moving.contains(b) {
                self.events += 1;
            }
        }
        self.touching = touching;
        let t = k.tick();
        if t < super::WARM {
            return;
        }
        let poses = k.bodies();
        for (i, id) in self.driven.iter().enumerate() {
            let [x, _, z] = poses
                .iter()
                .find(|p| p.id == *id)
                .unwrap()
                .position
                .map(f64::from);
            if t > super::WARM {
                // Use double precision before subtraction. The live host
                // promotes only the length of each individual step.
                let [a, b] = self.previous[i];
                self.metres[i] += (x - a).hypot(z - b);
            }
            self.previous[i] = [x, z];
        }
        if (t - super::WARM).is_multiple_of(super::MINUTE) {
            println!(
                "tick={t} travel_m={:.1?} contacts={}",
                self.metres, self.events
            );
            self.metres.fill(0.);
        }
    }
}
