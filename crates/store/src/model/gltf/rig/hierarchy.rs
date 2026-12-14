//! Validate an acyclic named hierarchy before turning lengths into colliders.
use super::{Rig, access, fields, number, one, optional};
use kernel::Result;
use rmcp::serde_json::Value;

fn children(node: &Value, key: &str, expected: &[usize]) -> Result<()> {
    let ids = match node.get(key) {
        None if expected.is_empty() => return Ok(()),
        Some(v) if v.as_array().is_some_and(|a| a.len() == expected.len()) => v.as_array().unwrap(),
        _ => return Err(format!("rig needs node indices {expected:?} for {key}").into()),
    };
    let mut actual = ids
        .iter()
        .map(|n| number(n, key))
        .collect::<Result<Vec<_>>>()?;
    actual.sort_unstable();
    if actual != expected {
        return Err(format!("rig {key} must name each of {expected:?} once").into());
    }
    Ok(())
}

fn translation(node: &Value, index: usize, scale: f32) -> Result<[f32; 3]> {
    fields(node, "rig joint", &["translation", "children"])?;
    if node["name"] != Rig::NAMES[index] {
        return Err(format!("rig node {index} must be {}", Rig::NAMES[index]).into());
    }
    let coords = node["translation"]
        .as_array()
        .filter(|v| v.len() == 3)
        .ok_or("rig translation needs three coordinates")?;
    let mut out = [0.; 3];
    for (v, c) in out.iter_mut().zip(coords) {
        *v = c.as_f64().ok_or("invalid rig translation")? as f32 * scale;
        if !v.is_finite() || v.abs() > super::super::super::MAX_SCALE {
            return Err("rig translation must be finite and within 100 m".into());
        }
    }
    // X spreads the shoulders and hips. Vertical offsets remain lengths
    // authored by the rigger, including the sole and fingertip endpoints.
    let [x, y, z] = out;
    let across = match index {
        3 | 6 => x < 0.,
        8 | 11 => x > 0.,
        _ => x == 0.,
    };
    let upward = matches!(index, 0..=2 | 6 | 11 | 13);
    if !across || z != 0. || (if upward { y } else { -y }) <= 0. {
        return Err(format!("invalid standing translation for {}", Rig::NAMES[index]).into());
    }
    Ok(out)
}

impl Rig {
    pub(super) fn skeleton(root: &Value, bin: &[u8], scale: f32) -> Result<Self> {
        let skin = one(&root["skins"], "rig skin")?;
        fields(skin, "skin", &["joints", "skeleton", "inverseBindMatrices"])?;
        if skin["skeleton"] != 2
            || !skin["joints"].as_array().is_some_and(|nodes| {
                nodes.len() == 13
                    && nodes
                        .iter()
                        .enumerate()
                        .all(|(i, idx)| idx.as_u64() == Some(i as u64))
            })
        {
            return Err("rig needs the Hips root and all 13 joints in binding order".into());
        }
        let scene = one(&root["scenes"], "rig scene")?;
        fields(scene, "rig scene", &["nodes"])?;
        if optional(root, "scene", 0)? != 0 {
            return Err("rig needs scene 0".into());
        }
        children(scene, "nodes", &[2, 18])?;
        let nodes = root["nodes"]
            .as_array()
            .filter(|a| a.len() == 19)
            .ok_or("rig needs 13 joints, five endpoints and a mesh node")?;
        fields(&nodes[18], "rig mesh node", &["mesh", "skin"])?;
        if nodes[18]["mesh"] != 0 || nodes[18]["skin"] != 0 {
            return Err("rig mesh node must bind skin 0 to mesh 0".into());
        }
        let mut rig = Self::default();
        for (i, p) in rig.offsets.iter_mut().enumerate() {
            *p = translation(&nodes[i], i, scale)?;
            let expected: Vec<_> = Self::PARENTS
                .iter()
                .enumerate()
                .filter_map(|(j, &parent)| (parent == Some(i)).then_some(j))
                .collect();
            children(&nodes[i], "children", &expected)
                .map_err(|e| format!("{}: {e}", Self::NAMES[i]))?;
        }
        let matrices = access(root, bin, &skin["inverseBindMatrices"], "MAT4")
            .map_err(|e| format!("inverse bind matrices: {e}"))?;
        if matrices.count != 13 {
            return Err("rig needs one inverse bind matrix for each of 13 joints".into());
        }
        let pivots = rig.pivots();
        for (i, (dst, src)) in rig
            .inverse
            .iter_mut()
            .zip(matrices.bytes.chunks(matrices.stride))
            .enumerate()
        {
            for (slot, v) in dst.iter_mut().enumerate() {
                let b = 4 * slot;
                *v = f32::from_le_bytes(src[b..b + 4].try_into().unwrap());
                let translated = (12..15).contains(&slot);
                let want = if translated {
                    *v *= scale;
                    -pivots[i][slot - 12]
                } else if slot % 5 == 0 {
                    1.
                } else {
                    0.
                };
                // No rotation, scaling or perspective in the inverse.
                // A few ULPs cover rounding the accumulated translations.
                let tolerance = if translated {
                    4. * f32::EPSILON * want.abs().max(1.)
                } else {
                    0.
                };
                if !v.is_finite() || (*v - want).abs() > tolerance {
                    return Err(format!(
                        "inverse bind matrix {i} disagrees with {}",
                        Self::NAMES[i]
                    )
                    .into());
                }
            }
        }
        Ok(rig)
    }
}
