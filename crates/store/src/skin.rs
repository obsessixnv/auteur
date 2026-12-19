//! Existing hiker bindings are visual only. An explicit file supplies
//! skeleton measurements to the world reader before validation.
mod deform;
pub(crate) mod fit;
mod surface;
pub(crate) use deform::attach;
pub use deform::{Deform, Deforms};
pub(crate) use surface::check_stains;
pub use surface::{Binding, fit_hips};
pub type Rigs = BTreeMap<u64, std::sync::Arc<crate::model::Rig>>;
use crate::model::Models;
use kernel::{BodyKind, Result, Scene, SceneJointKind};
use std::collections::BTreeMap;

pub type Skins = BTreeMap<u64, Hiker>;

/// Chest, head, pelvis, then thigh, shin, foot, arm and forearm
/// on the negative X and positive X sides of the rest figure.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Hiker {
    pub parts: [u64; 13],
    /// Local rest centres, derived from joint anchors even when the
    /// first frame being rendered comes halfway through a recording.
    pub rest: [[f32; 3]; 13],
    pub(crate) placed: bool,
}

impl Hiker {
    pub(crate) fn text(&self, file: &str) -> String {
        let ids = self.parts[1..]
            .iter()
            .map(u64::to_string)
            .collect::<Vec<_>>()
            .join(" ");
        format!("{file} {ids}")
    }
}

fn parts<'a>(chest: u64, value: &'a str, field: &str) -> Result<(&'a str, [u64; 13])> {
    let mut words = value.split_whitespace();
    let source = words.next().unwrap_or_default();
    if (source != "hiker" && !source.ends_with(".gltf")) || words.clone().count() != 12 {
        return Err(format!("{field} expects hiker or a .gltf file and 12 body IDs").into());
    }
    let mut ids = [chest; 13];
    for (i, s) in words.enumerate() {
        ids[i + 1] = s
            .parse()
            .map_err(|_| format!("{field} needs a body ID, got {s}"))?;
    }
    Ok((source, ids))
}

pub(crate) fn bindings(
    scene: &Scene,
    models: &Models,
    lines: Vec<(u64, &str, usize)>,
    fitted: &fit::Fitted,
) -> Result<(Skins, Rigs)> {
    let mut skins = fitted.skins.clone();
    let mut rigs = fitted.rigs.clone();
    for (chest, value, n) in lines {
        let field = format!("line {n}: {chest}.skin");
        let (source, parts) = parts(chest, value, &field)?;
        let mut facing = None;
        for id in parts {
            if models.contains_key(&id) {
                return Err(format!("{field} conflicts with {id}.model").into());
            }
            let Some(b) = scene
                .bodies
                .iter()
                .find(|b| b.id == id && b.kind == BodyKind::Dynamic)
            else {
                return Err(format!("{field} needs dynamic body {id}").into());
            };
            if source != "hiker" && *facing.get_or_insert(b.rotation) != b.rotation {
                return Err(
                    format!("{field} needs the same starting rotation on the whole rig").into(),
                );
            }
        }
        if source != "hiker" {
            continue;
        }
        let mut rest = [[0.; 3]; 13];
        rest[2] = [0., 0.985, 0.];
        // The bundled hiker fits this skeleton. In particular, do
        // not silently bind a hand as a foot or stretch across a rope.
        for (parent, child, offset) in [
            (2, 0, [0., 0.295, 0.]),
            (0, 1, [0., 0.37, 0.]),
            (2, 3, [0., -0.29, 0.]),
            (3, 4, [0., -0.405, 0.]),
            (4, 5, [0., -0.245, 0.]),
            (0, 6, [-0.327, -0.016, 0.]),
            (6, 7, [0., -0.33, 0.]),
            (2, 8, [0., -0.29, 0.]),
            (8, 9, [0., -0.405, 0.]),
            (9, 10, [0., -0.245, 0.]),
            (0, 11, [0.327, -0.016, 0.]),
            (11, 12, [0., -0.33, 0.]),
        ] {
            let (a, b) = (parts[parent], parts[child]);
            let j = scene
                .joints
                .iter()
                .find(|j| {
                    j.body1 == a
                        && j.body2 == b
                        && !matches!(j.kind, SceneJointKind::Distance { .. })
                })
                .ok_or_else(|| format!("{field} needs the joint from body {a} to {b}"))?;
            let delta: [f32; 3] = std::array::from_fn(|i| j.anchor1[i] - j.anchor2[i]);
            let hip = match child {
                3 => Some(-0.20..=-0.08),
                8 => Some(0.08..=0.20),
                _ => None,
            };
            let first = usize::from(hip.is_some());
            if hip.is_some_and(|range| !range.contains(&delta[0]))
                || (first..3).any(|i| (delta[i] - offset[i]).abs() > 0.001)
            {
                return Err(
                    format!("{field} joint {} has the wrong spacing for the hiker", j.id).into(),
                );
            }
            rest[child] = std::array::from_fn(|i| rest[parent][i] + delta[i]);
        }
        skins.insert(
            chest,
            Hiker {
                parts,
                rest,
                placed: false,
            },
        );
        rigs.insert(chest, crate::model::porter()?);
    }
    Ok((skins, rigs))
}
