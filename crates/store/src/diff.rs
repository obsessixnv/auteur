//! What changed between two versions of a world file.

use crate::World;
use crate::format::{intent_records, records};
use kernel::{BodyPatch, Edit, Scene};
use std::collections::BTreeMap;
use std::fmt;

/// One value that differs between two world files.
#[derive(Clone, Debug, PartialEq)]
pub struct Change {
    /// `owner.field`, as in the file.
    pub key: String,
    /// `None` if the old file did not have the line.
    pub old: Option<String>,
    /// `None` if the new file does not have the line.
    pub new: Option<String>,
}

impl fmt::Display for Change {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        let key = &self.key;
        match (&self.old, &self.new) {
            (Some(old), Some(new)) => write!(f, "~ {key} {old} -> {new}"),
            (None, Some(new)) => write!(f, "+ {key} {new}"),
            (Some(old), None) => write!(f, "- {key} {old}"),
            (None, None) => Ok(()),
        }
    }
}

/// The lines that differ, in file order.
pub fn changes(old: &World, new: &World) -> Vec<Change> {
    let mut old_records = records(old);
    let mut new_records = records(new);
    old_records.extend(intent_records(old));
    new_records.extend(intent_records(new));
    let mut old_values: BTreeMap<&str, &str> = old_records
        .iter()
        .map(|(k, v)| (k.as_str(), v.as_str()))
        .collect();
    let mut out = Vec::new();
    // Lines of removed things first, then the rest in the order of the new file.
    let new_keys: BTreeMap<&str, ()> = new_records.iter().map(|(k, _)| (k.as_str(), ())).collect();
    for (key, value) in &old_records {
        if !new_keys.contains_key(key.as_str()) {
            out.push(Change {
                key: key.clone(),
                old: Some(value.clone()),
                new: None,
            });
        }
    }
    for (key, value) in &new_records {
        let old = old_values.remove(key.as_str());
        if old != Some(value.as_str()) {
            out.push(Change {
                key: key.clone(),
                old: old.map(str::to_string),
                new: Some(value.clone()),
            });
        }
    }
    // A changed file at the same path still changes this specific look.
    if let (Some(was), Some(now)) = (&old.lighting.irradiance, &new.lighting.irradiance)
        && was.revision != now.revision
        && was.record() == now.record()
    {
        out.push(Change {
            key: "world.irradiance".into(),
            old: Some(format!("{} @{:016x}", was.file, was.revision)),
            new: Some(format!("{} @{:016x}", now.file, now.revision)),
        });
    }
    if let (Some(was), Some(now)) = (&old.lighting.horizon, &new.lighting.horizon)
        && was.revision != now.revision
        && was.record() == now.record()
    {
        out.push(Change {
            key: "world.horizon".into(),
            old: Some(format!("{} @{:016x}", was.file, was.revision)),
            new: Some(format!("{} @{:016x}", now.file, now.revision)),
        });
    }
    for (field, was, now) in [
        ("world.atlas", &old.lighting.atlas, &new.lighting.atlas),
        (
            "world.decals",
            &old.lighting.decal_sheet,
            &new.lighting.decal_sheet,
        ),
        (
            "world.projections",
            &old.lighting.projections,
            &new.lighting.projections,
        ),
    ] {
        if let (Some(was), Some(now)) = (was, now)
            && was.revision != now.revision
            && was.file == now.file
        {
            out.push(Change {
                key: field.into(),
                old: Some(format!("{} @{:016x}", was.file, was.revision)),
                new: Some(format!("{} @{:016x}", now.file, now.revision)),
            });
        }
    }
    for (name, now) in &new.sounds {
        if let Some(was) = old.sounds.get(name)
            && was.file == now.file
            && was.revision != now.revision
        {
            out.push(Change {
                key: format!("sound.{name}"),
                old: Some(format!("{} @{:016x}", was.file, was.revision)),
                new: Some(format!("{} @{:016x}", now.file, now.revision)),
            });
        }
    }
    // Numeric records above include every resolved body and joint. Also
    // catch a re-export of the cloth or texture at an unchanged file name.
    for (&id, rig) in &new.rigs {
        // Pinning the pelvis at its current height changes how a later
        // resize will place it. Preserve that instruction on live save.
        if let (Some(a), Some(b)) = (old.skins.get(&id), new.skins.get(&id))
            && a.parts[2] == b.parts[2]
            && a.placed != b.placed
        {
            let key = format!("{}.position", b.parts[2]);
            if !out.iter().any(|c| c.key == key) {
                let explicit = new_records
                    .iter()
                    .find(|(k, _)| *k == key)
                    .map(|(_, v)| v.clone());
                out.push(Change {
                    key,
                    old: if a.placed { explicit.clone() } else { None },
                    new: if b.placed { explicit } else { None },
                });
            }
        }
        let now = &rig.mesh;
        if let Some(was) = old.rigs.get(&id).map(|r| &r.mesh)
            && was.file == now.file
            && was.revision != now.revision
        {
            out.push(Change {
                key: format!("{id}.skin"),
                old: Some(format!("{} @{:016x}", was.file, was.revision)),
                new: Some(format!("{} @{:016x}", now.file, now.revision)),
            });
        }
    }
    for (&id, binding) in &new.deforms {
        if let Some(previous) = old.deforms.get(&id)
            && previous.parts == binding.parts
        {
            let (was, now) = (&previous.asset.mesh, &binding.asset.mesh);
            if was.file == now.file && was.revision != now.revision {
                out.push(Change {
                    key: format!("{id}.deform"),
                    old: Some(format!("{} @{:016x}", binding.text(), was.revision)),
                    new: Some(format!("{} @{:016x}", binding.text(), now.revision)),
                });
            }
        }
    }
    for (&id, mount) in &new.lighting.mounts {
        if let Some(old_mount) = old.lighting.mounts.get(&id) {
            let (was, now) = (&old_mount.model, &mount.model);
            if was.file == now.file && was.revision != now.revision {
                out.push(Change {
                    key: format!("{id}.model"),
                    old: Some(format!("{} @{:016x}", was.file, was.revision)),
                    new: Some(format!("{} @{:016x}", now.file, now.revision)),
                });
            }
        }
    }
    for (&id, now) in &new.models {
        // Both records can still say "shape fit" while the box in the
        // kernel changes. Fixed shapes must veto this before sync.
        if let (Some(a), Some(b)) = (old.models.get(&id).and_then(|m| m.fitted), now.fitted)
            && a != b
        {
            let dimension = |[x, y, z]: [f32; 3]| format!("fit (box {x} {y} {z})");
            out.push(Change {
                key: format!("{id}.shape"),
                old: Some(dimension(a)),
                new: Some(dimension(b)),
            });
        }
        if let Some(was) = old.models.get(&id)
            && was.file == now.file
            && was.revision != now.revision
        {
            out.push(Change {
                key: format!("{id}.model"),
                old: Some(format!("{} @{:016x}", was.file, was.revision)),
                new: Some(format!("{} @{:016x}", now.file, now.revision)),
            });
        }
    }
    out
}

/// The edits that turn a world built from `old` into one built from `new`,
/// changing only the values that differ.
pub fn edits(old: &Scene, new: &Scene) -> Vec<Edit> {
    let old_body = |id: u64| old.bodies.iter().find(|b| b.id == id);
    let new_body = |id: u64| new.bodies.iter().find(|b| b.id == id);
    let old_joint = |id: u64| old.joints.iter().find(|j| j.id == id);
    let new_joint = |id: u64| new.joints.iter().find(|j| j.id == id);

    let mut out = Vec::new();
    // The order keeps every step valid: a joint goes before its bodies do, and
    // comes after they are there.
    for j in &old.joints {
        if new_joint(j.id).is_none() {
            out.push(Edit::Remove(j.id));
        }
    }
    for b in &new.bodies {
        if old_body(b.id).is_none() {
            out.push(Edit::Body(b.clone()));
        }
    }
    for j in &new.joints {
        if old_joint(j.id) != Some(j) {
            out.push(Edit::Joint(j.clone()));
        }
    }
    for b in &old.bodies {
        if new_body(b.id).is_none() {
            out.push(Edit::Remove(b.id));
        }
    }
    for b in &new.bodies {
        if let Some(old) = old_body(b.id) {
            let patch = BodyPatch::between(old, b);
            if !patch.is_empty() {
                out.push(Edit::Set(b.id, patch));
            }
        }
    }
    if old.substeps != new.substeps {
        out.push(Edit::Substeps(new.substeps));
    }
    if old.impacts != new.impacts {
        out.push(Edit::Impacts(new.impacts));
    }
    if old.joint_inertia != new.joint_inertia {
        out.push(Edit::JointInertia(new.joint_inertia));
    }
    if old.contacts != new.contacts {
        out.push(Edit::Contacts(new.contacts));
    }
    if old.gravity != new.gravity {
        out.push(Edit::Gravity(new.gravity));
    }
    for v in &old.views {
        if !new.views.iter().any(|n| n.id == v.id) {
            out.push(Edit::Remove(v.id));
        }
    }
    for v in &new.views {
        if !old.views.contains(v) {
            out.push(Edit::View(v.clone()));
        }
    }
    for name in old.values.keys() {
        if !new.values.contains_key(name) {
            out.push(Edit::Declare(name.clone(), None));
        }
    }
    for (name, value) in &new.values {
        if old.values.get(name) != Some(value) {
            out.push(Edit::Declare(name.clone(), Some(*value)));
        }
    }
    out
}
