//! Deterministic, windowless simulation kernel.
//!
//! A [`Kernel`] owns one world. Time advances only through [`Kernel::step`].

mod ball_motor;
mod contact_mode;
mod edit;
mod effect;
mod hash;
mod impact;
mod input;
pub mod interface;
mod joint_inertia;
mod motor;
mod scene;
mod sim;
mod sleep;
mod snapshot;
mod substeps;

pub use ball_motor::BallMotor;
pub use contact_mode::ContactMode;
pub use edit::{BodyPatch, Edit};
pub use effect::{Effect, EffectKind};
pub use hash::Fnv64;
pub use impact::ImpactMode;
pub use input::{Input, InputLog};
pub use interface::Control;
pub use joint_inertia::JointInertia;
pub use motor::Motor;
pub use scene::{
    BodyKind, Outcome, Scene, SceneBody, SceneJoint, SceneJointKind, Shape, View, is_name,
};
pub use sim::surfaces::{Proximity, RayHit, Surfaces};
pub use sim::{BodyState, Checkpoint, Kernel, StableId, TICKS_PER_SECOND};
pub use snapshot::Snapshot;
pub use substeps::Substeps;

/// Error type for everything that parses text or touches files.
pub type Error = Box<dyn std::error::Error + Send + Sync>;
pub type Result<T> = std::result::Result<T, Error>;
