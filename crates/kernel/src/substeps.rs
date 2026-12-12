//! The fixed number of physics solves per tick belongs to the scene and
//! travels with snapshots and edits. It never changes the rule or input rate.

use crate::{Result, scene::Tokens};
use avian3d::prelude::SubstepCount;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Substeps(u32);

impl Default for Substeps {
    fn default() -> Self {
        Self(SubstepCount::default().0)
    }
}

impl Substeps {
    pub fn count(self) -> u32 {
        self.0
    }

    pub(crate) fn parse(t: &mut Tokens) -> Result<Self> {
        match t.u64()? {
            n @ 1..=48 => Ok(Self(n as u32)),
            _ => Err(t.err("substeps must be in 1..=48")),
        }
    }
}
