//! World store: the world as a text file, and the file's changes as
//! transactions on a running world.
//!
//! The file is the authored state. [`Store::sync`] reads it again, works out
//! which values changed since the last read, and applies exactly those to the
//! running world, all or none.

mod diff;
mod format;

pub use diff::{Change, changes, edits};
pub use format::{parse, to_text};

use kernel::{Kernel, Result, Scene};
use std::path::{Path, PathBuf};

/// Tolerance of the joint limits judge when the file gives none: radians for
/// angles, metres for distances.
pub const DEFAULT_JOINT_TOLERANCE: f32 = 0.01;

/// What an intent asks of two bodies. Judges measure it.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum IntentKind {
    /// A point on the first body stays at a point on the second.
    Hold,
    /// While the two bodies touch, a point on the first does not slide on the
    /// second.
    Plant,
    /// The surfaces of the two bodies meet, with no gap.
    Touch,
}

impl IntentKind {
    pub const ALL: [IntentKind; 3] = [IntentKind::Hold, IntentKind::Plant, IntentKind::Touch];

    pub fn name(self) -> &'static str {
        match self {
            IntentKind::Hold => "hold",
            IntentKind::Plant => "plant",
            IntentKind::Touch => "touch",
        }
    }
}

/// A stated constraint, stored as data. The simulation does not enforce it.
#[derive(Clone, Debug, PartialEq)]
pub struct Intent {
    pub id: u64,
    pub kind: IntentKind,
    pub body1: u64,
    pub body2: u64,
    /// A point on the first body, in its own frame.
    pub anchor1: [f32; 3],
    /// A point on the second body, in its own frame.
    pub anchor2: [f32; 3],
    /// Metres for `hold` and `touch`, metres per second for `plant`.
    pub tolerance: f32,
}

/// Everything a world file holds.
#[derive(Clone, Debug, PartialEq)]
pub struct World {
    /// What the kernel simulates.
    pub scene: Scene,
    /// Sorted by stable ID.
    pub intents: Vec<Intent>,
    pub joint_tolerance: f32,
}

impl World {
    /// A world with this scene and nothing else.
    pub fn of(scene: Scene) -> Self {
        World {
            scene,
            intents: Vec::new(),
            joint_tolerance: DEFAULT_JOINT_TOLERANCE,
        }
    }
}

pub fn load(path: &Path) -> Result<World> {
    let text = std::fs::read_to_string(path)
        .map_err(|e| format!("cannot read world file {}: {e}", path.display()))?;
    parse(&text).map_err(|e| format!("{}: {e}", path.display()).into())
}

/// A world file and the values of it that the running world has been given.
pub struct Store {
    path: PathBuf,
    /// The file as it was when last applied. Only used to find what changed.
    applied: World,
}

impl Store {
    pub fn open(path: &Path) -> Result<Self> {
        Ok(Self {
            path: path.to_path_buf(),
            applied: load(path)?,
        })
    }

    /// The file as it was when last applied.
    pub fn world(&self) -> &World {
        &self.applied
    }

    /// Reads the file and applies what changed in it to the running world, as
    /// one transaction. Returns the changes. If the file cannot be read, a
    /// change is not valid, or a change is to a value that only the director
    /// may change, the world is left as it was.
    pub fn sync(&mut self, kernel: &mut Kernel) -> Result<Vec<Change>> {
        let new = load(&self.path)?;
        let changes = changes(&self.applied, &new);
        let refused: Vec<String> = changes
            .iter()
            .filter(|c| director_owned(&c.key))
            .map(|c| format!("`{c}`"))
            .collect();
        if !refused.is_empty() {
            return Err(format!(
                "refused: {} in {}. A tolerance states what the director accepts, and a running \
                 world does not take a new one. Put the old value back. Nothing was changed",
                refused.join(", "),
                self.path.display()
            )
            .into());
        }
        if !changes.is_empty() {
            kernel.apply(&edits(&self.applied.scene, &new.scene))?;
            self.applied = new;
        }
        Ok(changes)
    }
}

/// Is this value of a world file one that only the director may change?
/// Tolerances are: they say what counts as a pass (invariant 7). A session
/// reads them once, when it starts.
pub fn director_owned(key: &str) -> bool {
    key == "world.joint_tolerance" || key.ends_with(".tolerance")
}
