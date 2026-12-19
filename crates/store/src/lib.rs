//! World store: the world as a text file, and the file's changes as
//! transactions on a running world.
//!
//! Beside a world file `x.world` there can be the director's file,
//! `x.director`. It holds what only the director decides: each intent and its
//! tolerance, the joint tolerance, and which values of the world file are
//! fixed. Nothing in the world file can set these.
//!
//! The file is the authored state. [`Store::sync`] reads it again, works out
//! which values changed since the last read, and applies exactly those to the
//! running world, all or none.

mod asset;
pub mod dialogue;
mod diff;
mod drive;
mod format;
pub mod irradiance;
pub mod lighting;
pub mod model;
pub mod mount;
pub mod package;
pub mod panel;
pub mod skin;
pub mod sound;
mod strings;
pub mod swatch;
pub mod timeline;

pub use diff::{Change, changes, edits};
pub use format::{director_text, parse, parse_files, parse_in, to_text};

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

/// A stated constraint. It is measured only unless the director opts into a drive.
#[derive(Clone, Debug, PartialEq)]
pub struct Intent {
    pub id: u64,
    pub kind: IntentKind,
    /// A hold may drive this distance joint between its anchors.
    pub drive: Option<u64>,
    pub body1: u64,
    pub body2: u64,
    /// A point on the first body, in its own frame.
    pub anchor1: [f32; 3],
    /// A point on the second body, in its own frame.
    pub anchor2: [f32; 3],
    /// Metres for `hold` and `touch`, metres per second for `plant`.
    pub tolerance: f32,
}

/// A place the world is seen from: a point, the point it looks at and a
/// field of view. It is part of the kernel's scene (decision 0012).
pub use kernel::View;

/// A line of text shown in the world. The simulation does not use it.
#[derive(Clone, Debug, PartialEq)]
pub struct Label {
    pub id: u64,
    /// `{name}` in it stands for the named value of that name.
    pub text: String,
    /// The middle of the text, in the world.
    pub position: [f32; 3],
    /// The height of a letter, in metres.
    pub size: f32,
}

/// Height of a label's letters when the file gives none, in metres.
pub const DEFAULT_LABEL_SIZE: f32 = 0.3;

impl Label {
    /// The text with every `{name}` replaced by the value of that name. A
    /// whole number is shown without a point; a name the world does not have
    /// is left as it is written.
    pub fn shown(&self, values: &std::collections::BTreeMap<String, f64>) -> String {
        let mut out = String::new();
        let mut rest = self.text.as_str();
        while let Some(open) = rest.find('{') {
            out.push_str(&rest[..open]);
            let after = &rest[open + 1..];
            match after.find('}').map(|close| (&after[..close], close)) {
                Some((name, close)) if values.contains_key(name) => {
                    let v = values[name];
                    // Two decimals at most, and none for a whole number.
                    let text = format!("{:.2}", v);
                    let text = text.trim_end_matches('0').trim_end_matches('.');
                    out.push_str(if text == "-0" { "0" } else { text });
                    rest = &after[close + 1..];
                }
                _ => {
                    out.push('{');
                    rest = after;
                }
            }
        }
        out.push_str(rest);
        out
    }
}

/// Values of the world file that the director has marked as fixed: a running
/// session does not take a file in which one of them is changed.
#[derive(Clone, Debug, PartialEq)]
pub struct Fixed {
    pub id: u64,
    /// Each is `owner.field` for one value, or `owner` for every value of a
    /// body, joint or intent.
    pub keys: Vec<String>,
}

/// The colours the world file gives to bodies and mounts, by stable ID: red,
/// green and blue, each from 0 to 1.
pub type Colours = std::collections::BTreeMap<u64, [f32; 3]>;
/// Perceptual roughness from glossy (0) to matte (1), by stable ID.
pub type Roughness = std::collections::BTreeMap<u64, f32>;

#[derive(Clone, Debug, PartialEq)]
pub struct World {
    /// What the kernel simulates.
    pub scene: Scene,
    /// Sorted by stable ID.
    pub intents: Vec<Intent>,
    pub joint_tolerance: f32,
    /// Sorted by stable ID.
    pub fixed: Vec<Fixed>,
    /// Sorted by stable ID.
    pub labels: Vec<Label>,
    /// The colour of a body that the file gives one (`N.colour r g b`, each
    /// part from 0 to 1). Other bodies get a colour from their ID.
    pub lighting: lighting::Lighting,
    pub colours: Colours,
    pub roughness: Roughness,
    /// Optional visual meshes, separate from collision shapes.
    pub models: model::Models,
    pub skins: skin::Skins,
    pub rigs: skin::Rigs,
    /// Direct palette-to-body bindings, independent of the fitted hiker.
    pub deforms: skin::Deforms,
    pub sounds: sound::Sounds,
}

impl World {
    /// A world with this scene and nothing else.
    pub fn of(scene: Scene) -> Self {
        World {
            scene,
            intents: Vec::new(),
            joint_tolerance: DEFAULT_JOINT_TOLERANCE,
            fixed: Vec::new(),
            labels: Vec::new(),
            lighting: lighting::Lighting::default(),
            colours: Colours::new(),
            roughness: Roughness::new(),
            models: model::Models::new(),
            skins: skin::Skins::new(),
            rigs: skin::Rigs::new(),
            deforms: skin::Deforms::new(),
            sounds: sound::Sounds::new(),
        }
    }
}

/// Where the director's file of a world file is: the same name, ending in
/// `.director`.
pub fn director_path(world: &Path) -> PathBuf {
    world.with_extension("director")
}

/// The text of the director's file of a world file. A world with no such
/// file has no tolerances of its own and nothing fixed.
fn read_director(world: &Path) -> Result<String> {
    let path = director_path(world);
    match std::fs::read_to_string(&path) {
        Ok(text) => Ok(text),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(String::new()),
        Err(e) => Err(format!("cannot read the director's file {}: {e}", path.display()).into()),
    }
}

fn read_world(path: &Path) -> Result<String> {
    std::fs::read_to_string(path)
        .map_err(|e| format!("cannot read world file {}: {e}", path.display()).into())
}

/// Reads a world file and the director's file beside it.
pub fn load(path: &Path) -> Result<World> {
    load_in(path, None)
}

fn load_in(path: &Path, campaign: Option<&mut package::Campaign>) -> Result<World> {
    format::parse_import(
        path.parent().unwrap_or(Path::new(".")),
        &read_world(path)?,
        &read_director(path)?,
        campaign,
    )
    .map_err(|e| format!("{}: {e}", path.display()).into())
}

/// A world file, the values of it that the running world has been given, and
/// the director's values as they were approved: the ones the session started
/// with.
#[derive(Clone)]
pub struct Store {
    path: PathBuf,
    /// The file as it was when last applied. Only used to find what changed.
    applied: World,
    /// The director's file as it was when the session started. The session
    /// never takes another.
    approved: String,
}

impl Store {
    pub fn open(path: &Path) -> Result<Self> {
        let approved = read_director(path)?;
        let applied = parse_in(
            path.parent().unwrap_or(Path::new(".")),
            &read_world(path)?,
            &approved,
        )
        .map_err(|e| format!("{}: {e}", path.display()))?;
        Ok(Self {
            path: path.to_path_buf(),
            applied,
            approved,
        })
    }

    /// The file as it was when last applied.
    pub fn world(&self) -> &World {
        &self.applied
    }

    /// Reads the world file and applies what changed in it to the running
    /// world, as one transaction. Returns the changes. If the file cannot be
    /// read, a change is not valid, or a change is to a value the director
    /// has marked as fixed, the world is left as it was. The director's file
    /// is not read: the approved values stay.
    pub fn sync(&mut self, kernel: &mut Kernel) -> Result<Vec<Change>> {
        self.sync_checked(kernel, |_| Ok(()))
    }

    /// Validate dependencies of the running game against the very same
    /// candidate we will apply. A rejected edit changes neither copy.
    pub fn sync_checked(
        &mut self,
        kernel: &mut Kernel,
        check: impl FnOnce(&Scene) -> Result<()>,
    ) -> Result<Vec<Change>> {
        let (new, changes) = self.candidate()?;
        if !changes.is_empty() {
            check(&new.scene)?;
            kernel.apply(&edits(&self.applied.scene, &new.scene))?;
            self.applied = new;
        }
        Ok(changes)
    }

    /// The same checks as a sync, without changing the running world.
    pub fn candidate(&self) -> Result<(World, Vec<Change>)> {
        self.proposal(&read_world(&self.path)?)
    }

    /// Check an in-memory alternative against the session's approved director
    /// and fixed values. Neither the files nor the applied world are modified.
    pub fn proposal(&self, text: &str) -> Result<(World, Vec<Change>)> {
        let new = parse_in(
            self.path.parent().unwrap_or(Path::new(".")),
            text,
            &self.approved,
        )
        .map_err(|e| format!("{}: {e}", self.path.display()))?;
        let changes = changes(&self.applied, &new);
        let refused: Vec<String> = changes
            .iter()
            .filter_map(|c| Some(format!("`{c}` ({})", self.applied.fixed_by(&c.key)?)))
            .collect();
        if !refused.is_empty() {
            return Err(format!(
                "refused: {} in {}. The director has marked these values as fixed. Put the \
                 old values back. Nothing was changed",
                refused.join(", "),
                self.path.display()
            )
            .into());
        }
        Ok((new, changes))
    }

    /// How the director's file on disk differs from the approved values, one
    /// line per value. Empty if it is as it was approved. The values on disk
    /// are never used; this is for showing that someone changed them.
    pub fn drift(&self) -> Vec<String> {
        let approved = format::director_values(&self.approved).expect("checked when opened");
        let on_disk = read_director(&self.path).and_then(|t| format::director_values(&t));
        let on_disk = match on_disk {
            Ok(values) => values,
            Err(e) => return vec![format!("the file cannot be read: {e}")],
        };
        let mut out = Vec::new();
        for (key, (value, _)) in &approved {
            match on_disk.get(key) {
                Some((now, _)) if now == value => {}
                Some((now, _)) => {
                    out.push(format!("{key}: the file says {now}, approved is {value}"))
                }
                None => out.push(format!(
                    "{key}: the file has no such line, approved is {value}"
                )),
            }
        }
        for (key, (now, _)) in &on_disk {
            if !approved.contains_key(key) {
                out.push(format!("{key}: the file says {now}, nothing is approved"));
            }
        }
        out
    }
}

impl World {
    /// If the director has marked this value of the world file as fixed,
    /// says by which line.
    pub fn fixed_by(&self, key: &str) -> Option<String> {
        let (owner, _) = key.split_once('.')?;
        let by = (self.fixed.iter()).find(|f| f.keys.iter().any(|k| k == key || k == owner))?;
        Some(format!("fixed by {}", by.id))
    }
}
