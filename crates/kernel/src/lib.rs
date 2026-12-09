//! Deterministic, windowless simulation kernel.
//!
//! A [`Kernel`] owns one world. Time advances only through [`Kernel::step`].

mod edit;
mod hash;
mod input;
mod scene;
mod sim;
mod snapshot;

pub use edit::{BodyPatch, Edit};
pub use hash::Fnv64;
pub use input::{Input, InputLog};
pub use scene::{BodyKind, Scene, SceneBody, SceneJoint, SceneJointKind, Shape};
pub use sim::{BodyState, Kernel, StableId, TICKS_PER_SECOND};
pub use snapshot::Snapshot;

/// Error type for everything that parses text or touches files.
pub type Error = Box<dyn std::error::Error + Send + Sync>;
pub type Result<T> = std::result::Result<T, Error>;
