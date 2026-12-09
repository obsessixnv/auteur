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

pub fn load(path: &Path) -> Result<Scene> {
    let text = std::fs::read_to_string(path)
        .map_err(|e| format!("cannot read world file {}: {e}", path.display()))?;
    parse(&text).map_err(|e| format!("{}: {e}", path.display()).into())
}

/// A world file and the values of it that the running world has been given.
pub struct Store {
    path: PathBuf,
    /// The file as it was when last applied. Only used to find what changed.
    applied: Scene,
}

impl Store {
    pub fn open(path: &Path) -> Result<Self> {
        Ok(Self {
            path: path.to_path_buf(),
            applied: load(path)?,
        })
    }

    /// The file as it was when last applied.
    pub fn scene(&self) -> &Scene {
        &self.applied
    }

    /// Reads the file and applies what changed in it to the running world, as
    /// one transaction. Returns the changes. If the file cannot be read or a
    /// change is not valid, the world is left as it was.
    pub fn sync(&mut self, kernel: &mut Kernel) -> Result<Vec<Change>> {
        let new = load(&self.path)?;
        let changes = changes(&self.applied, &new);
        if !changes.is_empty() {
            kernel.apply(&edits(&self.applied, &new))?;
            self.applied = new;
        }
        Ok(changes)
    }
}
