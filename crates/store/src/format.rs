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
//!
//! world.joint_tolerance 0.02
//!
//! 9.intent hold 2 3
//! 9.anchor1 0 0.5 0
//! 9.anchor2 0 -0.5 0
//! 9.tolerance 0.02
//!
//! 10.fixed 3.position 4 9.anchor2
//! ```
//!
//! The owner is `world` or a stable ID. A `fixed` line marks values that a
//! running session will not let anyone change: `3.position` is one value, `4`
//! is every value of 4. Every line stands alone, so a change
//! to one value is a change to one line, and a line of a diff says what it
//! belongs to. `#` starts a comment. Lines may come in any order.
//!
//! This format is provisional: the choice is open in docs/decisions/0004.
//! Nothing outside this file knows the format.

use crate::{DEFAULT_JOINT_TOLERANCE, Fixed, Intent, IntentKind, World};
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
/// Every field a `fixed` line may name, by what the owner is.
const BODY_VALUES: [&str; 7] = [
    "body",
    "shape",
    "position",
    "rotation",
    "velocity",
    "angular_velocity",
    "driven",
];
const JOINT_VALUES: [&str; 7] = [
    "joint", "anchor1", "anchor2", "axis", "limits", "swing", "twist",
];
const INTENT_VALUES: [&str; 3] = ["intent", "anchor1", "anchor2"];

fn nums(vs: &[f32]) -> String {
    let words: Vec<String> = vs.iter().map(|v| v.to_string()).collect();
    words.join(" ")
}

/// The scene as `(key, value)` lines in the order they are written. A value
/// that is the default is left out.
pub(crate) fn records(world: &World) -> Vec<(String, String)> {
    let scene = &world.scene;
    let mut out = vec![("world.gravity".to_string(), nums(&scene.gravity))];
    if world.joint_tolerance != DEFAULT_JOINT_TOLERANCE {
        let value = world.joint_tolerance.to_string();
        out.push(("world.joint_tolerance".to_string(), value));
    }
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
    for i in &world.intents {
        put(
            i.id,
            "intent",
            format!("{} {} {}", i.kind.name(), i.body1, i.body2),
        );
        if i.anchor1 != [0.0; 3] {
            put(i.id, "anchor1", nums(&i.anchor1));
        }
        if i.anchor2 != [0.0; 3] {
            put(i.id, "anchor2", nums(&i.anchor2));
        }
        put(i.id, "tolerance", i.tolerance.to_string());
    }
    for f in &world.fixed {
        put(f.id, "fixed", f.keys.join(" "));
    }
    out
}

fn owner(key: &str) -> &str {
    key.split('.').next().unwrap()
}

/// Writes the scene as a world file. [`parse`] reads it back to an equal value.
pub fn to_text(world: &World) -> String {
    let mut o = String::new();
    let mut last = "";
    let records = records(world);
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

pub fn parse(text: &str) -> Result<World> {
    let mut gravity = None;
    let mut joint_tolerance = None;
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
            let slot = match field {
                "gravity" => &mut gravity,
                "joint_tolerance" => &mut joint_tolerance,
                _ => return Err(format!("line {n}: unknown world value `{field}`").into()),
            };
            if slot.replace((value, n)).is_some() {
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
    let mut intents = Vec::new();
    let mut fixed = Vec::new();
    let mut fixed_lines = Vec::new();
    for (id, mut fields) in owners {
        if fields.contains_key("intent") {
            intents.push(parse_intent(id, fields)?);
            continue;
        }
        if let Some((value, n)) = fields.remove("fixed") {
            if let Some((field, (_, n))) = fields.first_key_value() {
                return Err(format!("line {n}: `{id}.{field}` cannot be with `{id}.fixed`").into());
            }
            let keys: Vec<String> = value.split_whitespace().map(str::to_string).collect();
            if keys.is_empty() {
                return Err(format!("line {n}: `{id}.fixed` names no value").into());
            }
            fixed.push(Fixed { id, keys });
            fixed_lines.push(n);
            continue;
        }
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
                "line {first_line}: {id} has no `{id}.body`, `{id}.joint`, `{id}.intent` or `{id}.fixed`"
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

    for i in &intents {
        if scene.bodies.iter().any(|b| b.id == i.id) || scene.joints.iter().any(|j| j.id == i.id) {
            return Err(format!("stable ID {} is used twice", i.id).into());
        }
        for b in [i.body1, i.body2] {
            if !scene.bodies.iter().any(|x| x.id == b) {
                return Err(format!("intent {} names missing body {b}", i.id).into());
            }
        }
    }
    // What a `fixed` line names must be there, so that a slip of the pen does
    // not leave a value unguarded.
    let used = |id: u64| {
        scene.bodies.iter().any(|b| b.id == id)
            || scene.joints.iter().any(|j| j.id == id)
            || intents.iter().any(|i| i.id == id)
    };
    for (f, n) in fixed.iter().zip(fixed_lines) {
        if used(f.id) || fixed.iter().filter(|g| g.id == f.id).count() > 1 {
            return Err(format!("stable ID {} is used twice", f.id).into());
        }
        for key in &f.keys {
            let (owner, field) = key.split_once('.').unwrap_or((key.as_str(), ""));
            let known = if owner == "world" {
                field == "gravity"
            } else {
                let fields: &[&str] = match owner.parse::<u64>() {
                    Ok(id) if scene.bodies.iter().any(|b| b.id == id) => &BODY_VALUES,
                    Ok(id) if scene.joints.iter().any(|j| j.id == id) => &JOINT_VALUES,
                    Ok(id) if intents.iter().any(|i| i.id == id) => &INTENT_VALUES,
                    _ => &[],
                };
                (field.is_empty() && !fields.is_empty() && !key.ends_with('.'))
                    || fields.contains(&field)
            };
            if !known {
                return Err(format!(
                    "line {n}: `{}.fixed` names `{key}`, which is not a value of this world",
                    f.id
                )
                .into());
            }
        }
    }
    let joint_tolerance = match joint_tolerance {
        Some((value, n)) => positive(value, n, "world.joint_tolerance")?,
        None => DEFAULT_JOINT_TOLERANCE,
    };
    Ok(World {
        scene,
        intents,
        joint_tolerance,
        fixed,
    })
}

fn number(word: &str, n: usize) -> Result<f32> {
    match word.parse::<f32>() {
        Ok(v) if v.is_finite() => Ok(v),
        _ => Err(format!("line {n}: bad number `{word}`").into()),
    }
}

fn positive(value: &str, n: usize, what: &str) -> Result<f32> {
    let v = number(value, n)?;
    if v <= 0.0 {
        return Err(format!("line {n}: `{what}` must be greater than 0").into());
    }
    Ok(v)
}

fn vec3(value: &str, n: usize) -> Result<[f32; 3]> {
    let words: Vec<&str> = value.split_whitespace().collect();
    let [x, y, z] = words.as_slice() else {
        return Err(format!("line {n}: expected three numbers, found `{value}`").into());
    };
    Ok([number(x, n)?, number(y, n)?, number(z, n)?])
}

fn parse_intent(id: u64, mut fields: Fields) -> Result<Intent> {
    let (head, n) = fields.remove("intent").unwrap();
    let words: Vec<&str> = head.split_whitespace().collect();
    let [kind, body1, body2] = words.as_slice() else {
        return Err(format!("line {n}: expected `{id}.intent kind body body`").into());
    };
    let kind = IntentKind::ALL
        .into_iter()
        .find(|k| k.name() == *kind)
        .ok_or_else(|| format!("line {n}: unknown intent `{kind}`: use hold, plant or touch"))?;
    let body = |w: &str| {
        w.parse::<u64>()
            .map_err(|_| format!("line {n}: bad ID `{w}`"))
    };
    let mut anchor = |name: &str| match fields.remove(name) {
        Some((value, n)) => vec3(value, n),
        None => Ok([0.0; 3]),
    };
    let (anchor1, anchor2) = (anchor("anchor1")?, anchor("anchor2")?);
    // Invariant 7: a check without a threshold is not finished.
    let (tolerance, tn) = fields
        .remove("tolerance")
        .ok_or_else(|| format!("line {n}: intent {id} has no `{id}.tolerance`"))?;
    if let Some((field, (_, n))) = fields.first_key_value() {
        return Err(format!("line {n}: `{id}.{field}` is not a value of an intent").into());
    }
    Ok(Intent {
        id,
        kind,
        body1: body(body1)?,
        body2: body(body2)?,
        anchor1,
        anchor2,
        tolerance: positive(tolerance, tn, "tolerance")?,
    })
}
