//! Fit an upright rig before any bodies enter the simulation. The renderer
//! receives the same rest centres. It never writes to the physics scene.
use super::{Hiker, Rigs, Skins, parts};
use crate::{
    World,
    format::{Fields, nums, vec3},
    model::{self, Rig},
};
use kernel::Result;
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
    sync::Arc,
};

type Point = [f32; 3];

// The measured pivots are in metres. Work at micrometre resolution so,
// for instance, two 205 mm half links give the authored 410 mm thigh.
fn round(x: f32) -> f32 {
    let v = ((x as f64 * 1e6).round() / 1e6) as f32;
    if v == 0. { 0. } else { v }
}

fn delta(a: Point, b: Point) -> Point {
    std::array::from_fn(|i| round(a[i] - b[i]))
}

// Rotate the fitted centres about the pelvis. Body orientations carry this
// same yaw, so both local anchors and the skin's bind data stay in rig space.
fn facing(value: &str, line: usize) -> Result<[f32; 4]> {
    let bad = || format!("line {line}: a fitted pelvis needs an upright yaw quaternion 0 y 0 w");
    let mut parts = value.split_whitespace();
    let mut q = [0f32; 4];
    for v in &mut q {
        *v = parts.next().ok_or_else(bad)?.parse().map_err(|_| bad())?;
    }
    if parts.next().is_some() || !q.iter().all(|v| v.is_finite()) || q[0] != 0. || q[2] != 0. {
        return Err(bad().into());
    }
    // The usual kernel rotation reader also checks unit length.
    Ok(q)
}

fn turn([x, y, z]: Point, [_, q, _, w]: [f32; 4]) -> Point {
    let cos = 1. - 2. * q * q;
    let sin = 2. * w * q;
    [cos * x + sin * z, y, cos * z - sin * x]
}

struct Body {
    centre: Point,
    shape: String,
}

fn measure(rig: &Rig) -> Result<[Body; 13]> {
    let p = rig.pivots().map(|pt| pt.map(round));
    // The leg and arm chains terminate at the sole and fingertip.
    let end = Rig::ENDS;
    let span = |i: usize| (p[end[i]][1] - p[i][1]).abs();
    let pelvis = (p[0][1] - (p[3][1] + p[8][1]) * 0.5).abs();
    let shoulders = p[11][0] - p[6][0];
    let stance = p[8][0] - p[3][0];
    if [shoulders, stance, pelvis]
        .into_iter()
        .chain((0..13).filter(|i| *i != 2).map(span))
        .any(|x| !(0.001..=100.).contains(&x))
    {
        return Err("unusable rig dimensions for the physical body".into());
    }
    // Dimensionless proportions of the walker, including joint clearances.
    // Width follows the skeleton's lateral span on torso and hips. A
    // capsule's cylinder excludes the two end caps.
    let ratio = |length: f32, a: f32, b: f32| round(length * a / b);
    let block = |array: Point| format!("box {}", nums(&array));
    Ok(std::array::from_fn(|i| {
        let centre = std::array::from_fn(|j| round((p[i][j] + p[end[i]][j]) * 0.5));
        let size = |a: f32, b: f32| ratio(span(i), a, b);
        let shape = match i {
            0 => block([
                ratio(shoulders, 505., 654.),
                size(420., 430.),
                size(237., 430.),
            ]),
            1 => format!("ball {}", size(153., 310.)),
            2 => block([
                ratio(stance, 405., 216.),
                ratio(pelvis, 155., 165.),
                ratio(pelvis, 217., 165.),
            ]),
            3 | 8 => block([127., 404., 146.].map(|d| size(d, 410.))),
            4 | 9 => block([106., 392., 117.].map(|d| size(d, 400.))),
            5 | 10 => block([145., 90., 286.].map(|d| size(d, 90.))),
            6 | 11 => format!("capsule {} {}", size(62., 320.), size(190., 320.)),
            7 | 12 => format!("capsule {} {}", size(55., 340.), size(225., 340.)),
            _ => unreachable!(),
        };
        Body { centre, shape }
    }))
}

/// Expanded fields are fed through the normal scene reader and validation.
/// A separately authored anchor or size would create two sources of truth.
#[derive(Default)]
pub(crate) struct Fitted {
    pub rigs: Rigs,
    pub skins: Skins,
    fields: BTreeMap<u64, BTreeMap<&'static str, (String, usize)>>,
}

impl Fitted {
    pub fn read(dir: &Path, owners: &BTreeMap<u64, Fields<'_>>) -> Result<Self> {
        let mut out = Self::default();
        let mut files = BTreeMap::<&str, Arc<Rig>>::new();
        let mut used = BTreeSet::new();
        for (&chest, owner) in owners {
            let Some(&(line, n)) = owner.get("skin") else {
                continue;
            };
            let field = format!("line {n}: {chest}.skin");
            let (source, ids) = parts(chest, line, &field)?;
            for id in ids {
                if let Some((_, line)) = owners.get(&id).and_then(|part| part.get("opacity")) {
                    return Err(format!(
                        "line {line}: {id}.opacity is unavailable on a part of {chest}.skin"
                    )
                    .into());
                }
                if !used.insert(id) {
                    return Err(
                        format!("{field} uses body {id} twice in a skin or across skins").into(),
                    );
                }
            }
            if source == "hiker" {
                continue;
            }
            if let std::collections::btree_map::Entry::Vacant(slot) = files.entry(source) {
                let rig =
                    model::load_rig(dir, source).map_err(|e| format!("{field} {source}: {e}"))?;
                slot.insert(Arc::new(rig));
            }
            let rig = files[source].clone();
            let bodies = measure(&rig).map_err(|e| format!("{field}: {e}"))?;
            let rest = std::array::from_fn(|i| bodies[i].centre);
            let pivot = rig.pivots();
            let base = owners
                .get(&ids[2])
                .and_then(|f| f.get("position"))
                .copied()
                .map(|(s, line)| vec3(s, line))
                .transpose()?;
            let yaw = owners
                .get(&ids[2])
                .and_then(|f| f.get("rotation"))
                .copied()
                .map(|(s, line)| facing(s, line))
                .transpose()?
                .filter(|q| *q != [0., 0., 0., 1.]);
            for (i, &id) in ids.iter().enumerate() {
                let b = owners
                    .get(&id)
                    .ok_or_else(|| format!("{field} needs dynamic body {id}"))?;
                if b.get("body").map(|x| x.0) != Some("dynamic")
                    || b.get("shape").map(|x| x.0) != Some("bone")
                {
                    return Err(
                        format!("{field} needs dynamic body {id} with `{id}.shape bone`").into(),
                    );
                }
                let row = out.fields.entry(id).or_default();
                row.insert("shape", (bodies[i].shape.clone(), n));
                if i != 2 && b.contains_key("position") {
                    return Err(format!(
                        "{field} supplies {id}.position, place the figure with {}.position",
                        ids[2]
                    )
                    .into());
                }
                if i != 2 && b.contains_key("rotation") {
                    let (value, line) = b["rotation"];
                    // A redundant identity used to be legal in upright rigs.
                    if yaw.is_some() || facing(value, line)? != [0., 0., 0., 1.] {
                        return Err(format!(
                            "{field} supplies {id}.rotation, turn the figure with {}.rotation",
                            ids[2]
                        )
                        .into());
                    }
                }
                if let Some(q) = yaw
                    && i != 2
                {
                    row.insert("rotation", (nums(&q), n));
                }
                if i != 2 || base.is_none() {
                    let pos = if let Some(q) = yaw {
                        let root = base.unwrap_or(rest[2]);
                        let offset = turn(std::array::from_fn(|j| rest[i][j] - rest[2][j]), q);
                        std::array::from_fn(|j| round(root[j] + offset[j]))
                    } else if let Some(root) = base {
                        std::array::from_fn(|j| round(root[j] + (rest[i][j] - rest[2][j])))
                    } else {
                        rest[i]
                    };
                    row.insert("position", (nums(&pos), n));
                }
                let Some(parent) = Rig::PARENTS[i] else {
                    continue;
                };
                let a = ids[parent];
                let mut candidates = owners.iter().filter(|(_, f)| {
                    let Some(&(link, _)) = f.get("joint") else {
                        return false;
                    };
                    let mut words = link.split_whitespace();
                    matches!(words.next(), Some("revolute" | "spherical"))
                        && words.next().and_then(|x| x.parse::<u64>().ok()) == Some(a)
                        && words.next().and_then(|x| x.parse::<u64>().ok()) == Some(id)
                        && words.next().is_none()
                });
                let Some((&j, f)) = candidates.next() else {
                    return Err(format!("{field} needs the joint from body {a} to {id}").into());
                };
                if candidates.next().is_some()
                    || f.contains_key("anchor1")
                    || f.contains_key("anchor2")
                {
                    return Err(format!(
                        "{field} supplies both anchors for one joint from {a} to {id}"
                    )
                    .into());
                }
                let row = out.fields.entry(j).or_default();
                for (key, k) in [("anchor1", parent), ("anchor2", i)] {
                    row.insert(key, (nums(&delta(pivot[i].map(round), rest[k])), n));
                }
            }
            out.skins.insert(
                chest,
                Hiker {
                    parts: ids,
                    rest,
                    placed: base.is_some(),
                },
            );
            out.rigs.insert(chest, rig);
        }
        Ok(out)
    }

    pub fn expand<'a>(&'a self, id: u64, fields: &mut Fields<'a>) -> Result<()> {
        if let Some(row) = self.fields.get(&id) {
            // The scene reader flattens adjacent values onto one kernel
            // line. An extra field inside a number list could otherwise
            // override a measured centre or anchor after expansion.
            for (&key, &(text, n)) in fields.iter() {
                if matches!(key, "body" | "shape" | "joint" | "skin" | "model")
                    || (key == "stains"
                        && (text == "bind" || crate::mount::stain_target(text).is_some()))
                {
                    continue;
                }
                if text.split_whitespace().any(|w| w.parse::<f32>().is_err()) {
                    return Err(format!("line {n}: {id}.{key} on a fitted rig accepts only numbers, one field per line").into());
                }
            }
            for (&key, (text, n)) in row {
                fields.insert(key, (text.as_str(), *n));
            }
        }
        Ok(())
    }
}

/// Keep explicit dimensions in diffs for director locks, symbolic values
/// in saved files so a later scale or proportion change can still fit.
pub(crate) fn authored(world: &World, records: &mut Vec<(String, String)>) {
    let mut parts = BTreeSet::new();
    let mut links = BTreeSet::new();
    let mut origins = BTreeSet::new();
    let mut pelves = BTreeSet::new();
    for (&chest, rig) in &world.rigs {
        if rig.mesh.file == "hiker" {
            continue;
        }
        let Some(skin) = world.skins.get(&chest) else {
            continue;
        };
        parts.extend(skin.parts);
        pelves.insert(skin.parts[2]);
        if skin.placed {
            origins.insert(skin.parts[2]);
        }
        for (i, &id) in skin.parts.iter().enumerate() {
            if let Some(parent) = Rig::PARENTS[i] {
                links.insert((skin.parts[parent], id));
            }
        }
    }
    if parts.is_empty() {
        return;
    }
    let joints = world
        .scene
        .joints
        .iter()
        .filter(|j| {
            links.contains(&(j.body1, j.body2))
                && !matches!(j.kind, kernel::SceneJointKind::Distance { .. })
        })
        .map(|j| j.id)
        .collect::<BTreeSet<_>>();
    records.retain_mut(|(key, value)| {
        let Some((id, part)) = key.split_once('.') else {
            return true;
        };
        let Ok(id) = id.parse::<u64>() else {
            return true;
        };
        if parts.contains(&id) {
            if part == "shape" {
                *value = "bone".to_string()
            }
            if part == "position" && !origins.contains(&id) {
                return false;
            }
            if part == "rotation" && !pelves.contains(&id) {
                return false;
            }
        }
        !(joints.contains(&id) && matches!(part, "anchor1" | "anchor2"))
    });
}
