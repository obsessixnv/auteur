//! Choose when the narrow phase may reuse last tick's contact geometry.
//! The default deliberately preserves existing worlds and replay logs.
use crate::{Result, scene::Tokens};
use avian3d::prelude::NarrowPhaseConfig;
use bevy::prelude::World;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum ContactMode {
    #[default]
    Cached,
    Fresh,
}

impl ContactMode {
    pub fn word(self) -> &'static str {
        match self {
            Self::Cached => "cached",
            Self::Fresh => "fresh",
        }
    }

    pub(crate) fn parse(t: &mut Tokens) -> Result<Self> {
        match t.word()? {
            "cached" => Ok(Self::Cached),
            "fresh" => Ok(Self::Fresh),
            _ => Err(t.err("contacts must be cached or fresh")),
        }
    }

    pub(crate) fn configure(self, world: &mut World) {
        // Keep point matching and the previous impulses as solver guesses.
        // Only the decision to recompute contact geometry changes.
        world.resource_mut::<NarrowPhaseConfig>().recycle_distance = match self {
            Self::Cached => NarrowPhaseConfig::default().recycle_distance,
            Self::Fresh => 0.,
        };
    }
}
