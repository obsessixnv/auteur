//! World file format: one value per line, `owner.field value`.
//!
//! ```text
//! world.gravity 0 -9.81 0
//!
//! 2.body dynamic
//! 2.shape box 1 1 1
//! 2.position 0 0.5 0
//! 2.rotation 0 0 0 1
//! 2.velocity 0 0 0
//! 2.angular_velocity 0 0 0
//! 2.driven 0.05
//!
//! 4.joint revolute 2 3
//! 4.anchor1 0 0.5 0
//! 4.anchor2 0 -0.5 0
//! 4.axis 0 0 1
//! 4.limits -0.5 0.5
//! ```
//!
//! The owner is `world` or a stable ID. Every line stands alone, so a change
//! to one value is a change to one line, and a line of a diff says what it
//! belongs to. `#` starts a comment. Lines may come in any order.
//!
//! This format is provisional: the choice is open in docs/decisions/0004.
//! Nothing outside this file knows the format.

use kernel::{BodyKind, Edit, Result, Scene, SceneJointKind, Shape};
use std::collections::BTreeMap;

/// Body fields and the word each has in a kernel scene line.
const BODY_FIELDS: [(&str, &str); 5] = [
    ("position", "at"),
    ("rotation", "rot"),
    ("velocity", "vel"),
    ("angular_velocity", "angvel"),
    ("driven", "driven"),
];
const JOINT_FIELDS: [&str; 6] = ["anchor1", "anchor2", "axis", "limits", "swing", "twist"];

fn nums(vs: &[f32]) -> String {
    let words: Vec<String> = vs.iter().map(|v| v.to_string()).collect();
    words.join(" ")
}

/// The scene as `(key, value)` lines in the order they are written. A value
/// that is the default is left out.
pub(crate) fn records(scene: &Scene) -> Vec<(String, String)> {
    let mut out = vec![("world.gravity".to_string(), nums(&scene.gravity))];
    let mut put = |id: u64, field: &str, value: String| out.push((format!("{id}.{field}"), value));
    for b in &scene.bodies {
        let kind = match b.kind {
            BodyKind::Static => "static",
            BodyKind::Dynamic => "dynamic",
        };
        put(b.id, "body", kind.to_string());
        let shape = match b.shape {
            Shape::Box(e) => format!("box {}", nums(&e)),
            Shape::Ball(r) => format!("ball {r}"),
        };
        put(b.id, "shape", shape);
        put(b.id, "position", nums(&b.position));
        if b.rotation != [0.0, 0.0, 0.0, 1.0] {
            put(b.id, "rotation", nums(&b.rotation));
        }
        if b.linear_velocity != [0.0; 3] {
            put(b.id, "velocity", nums(&b.linear_velocity));
        }
        if b.angular_velocity != [0.0; 3] {
            put(b.id, "angular_velocity", nums(&b.angular_velocity));
        }
        if let Some(s) = b.driven {
            put(b.id, "driven", s.to_string());
        }
    }
    for j in &scene.joints {
        let kind = match j.kind {
            SceneJointKind::Revolute { .. } => "revolute",
            SceneJointKind::Spherical { .. } => "spherical",
            SceneJointKind::Distance { .. } => "distance",
        };
        put(j.id, "joint", format!("{kind} {} {}", j.body1, j.body2));
        put(j.id, "anchor1", nums(&j.anchor1));
        put(j.id, "anchor2", nums(&j.anchor2));
        match j.kind {
            SceneJointKind::Revolute { axis, limits } => {
                put(j.id, "axis", nums(&axis));
                put(j.id, "limits", nums(&limits));
            }
            SceneJointKind::Spherical { swing, twist } => {
                put(j.id, "swing", nums(&swing));
                put(j.id, "twist", nums(&twist));
            }
            SceneJointKind::Distance { limits } => put(j.id, "limits", nums(&limits)),
        }
    }
    out
}

fn owner(key: &str) -> &str {
    key.split('.').next().unwrap()
}

/// Writes the scene as a world file. [`parse`] reads it back to an equal value.
pub fn to_text(scene: &Scene) -> String {
    let mut o = String::new();
    let mut last = "";
    let records = records(scene);
    for (key, value) in &records {
        if !last.is_empty() && owner(key) != last {
            o.push('\n');
        }
        last = owner(key);
        o.push_str(&format!("{key} {value}\n"));
    }
    o
}

/// One owner's lines: field name to value and line number.
type Fields<'a> = BTreeMap<&'a str, (&'a str, usize)>;

pub fn parse(text: &str) -> Result<Scene> {
    let mut gravity = None;
    let mut owners: BTreeMap<u64, Fields> = BTreeMap::new();
    for (n, line) in text.lines().enumerate() {
        let n = n + 1;
        let line = line.split('#').next().unwrap().trim();
        if line.is_empty() {
            continue;
        }
        let (key, value) = line.split_once(char::is_whitespace).unwrap_or((line, ""));
        let (owner, field) = key
            .split_once('.')
            .ok_or_else(|| format!("line {n}: expected `owner.field value`, found `{key}`"))?;
        let value = value.trim();
        let twice = || format!("line {n}: `{key}` is given twice");
        if owner == "world" {
            if field != "gravity" {
                return Err(format!("line {n}: unknown world value `{field}`").into());
            }
            if gravity.replace((value, n)).is_some() {
                return Err(twice().into());
            }
            continue;
        }
        let id: u64 = owner
            .parse()
            .map_err(|_| format!("line {n}: `{owner}` is not `world` or a stable ID"))?;
        if owners
            .entry(id)
            .or_default()
            .insert(field, (value, n))
            .is_some()
        {
            return Err(twice().into());
        }
    }

    let mut scene = Scene {
        gravity: [0.0, -9.81, 0.0],
        bodies: Vec::new(),
        joints: Vec::new(),
    };
    if let Some((value, n)) = gravity {
        scene.apply(&Edit::parse(&format!("gravity {value}"), n)?)?;
    }
    for (id, mut fields) in owners {
        // The values are put into one kernel scene line, so the kernel's own
        // reader checks them and there is one set of rules.
        let first_line = fields.values().map(|(_, n)| *n).min().unwrap();
        let (line, known) = if let Some((kind, _)) = fields.remove("body") {
            let (shape, _) = fields
                .remove("shape")
                .ok_or_else(|| format!("line {first_line}: body {id} has no `{id}.shape`"))?;
            let mut line = format!("body {id} {kind} {shape}");
            for (field, word) in BODY_FIELDS {
                if let Some((value, _)) = fields.remove(field) {
                    line.push_str(&format!(" {word} {value}"));
                }
            }
            (line, "a body")
        } else if let Some((head, _)) = fields.remove("joint") {
            let mut line = format!("joint {id} {head}");
            for field in JOINT_FIELDS {
                if let Some((value, _)) = fields.remove(field) {
                    line.push_str(&format!(" {field} {value}"));
                }
            }
            (line, "a joint")
        } else {
            return Err(format!(
                "line {first_line}: {id} has neither `{id}.body` nor `{id}.joint`"
            )
            .into());
        };
        if let Some((field, (_, n))) = fields.first_key_value() {
            return Err(format!("line {n}: `{field}` is not a value of {known}").into());
        }
        match Edit::parse(&line, first_line).map_err(|e| format!("{id}: {e}"))? {
            Edit::Body(b) => scene.bodies.push(b),
            Edit::Joint(j) => scene.joints.push(j),
            _ => unreachable!("the line starts with `body` or `joint`"),
        }
    }
    scene.validate()?;
    Ok(scene)
}
