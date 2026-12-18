//! A textured mesh driven by an ordered palette of poses. The bind hierarchy
//! is checked at import. It imposes no particular anatomy or physical layout.
use super::super::{MAX_SCALE, Model};
use super::{fields, number, one, optional, skin::Input};
use kernel::Result;
use rmcp::serde_json::Value;
use std::{collections::BTreeSet, path::Path};

#[cfg(test)]
mod tests;

const MAX_JOINTS: usize = 64;

#[derive(Clone, Debug, PartialEq)]
pub struct DeformMesh {
    pub mesh: Model,
    /// Four indices into the glTF skin.joints palette for each drawn vertex.
    pub joints: Vec<[u16; 4]>,
    pub weights: Vec<[f32; 4]>,
    /// Column-major inverse bind transforms in metres, in palette order.
    pub inverse: Vec<[f32; 16]>,
}

/// Import an indexed skin whose poses will be supplied by the world.
pub fn load_deform(dir: &Path, file: &str) -> Result<DeformMesh> {
    decode(Input::open(dir, file)?)
}

fn decode(input: Input<'_>) -> Result<DeformMesh> {
    if input.data.get("animations").is_some() {
        return Err("a deform mesh cannot contain glTF animations".into());
    }
    if input.data["asset"]["extras"].get("auteurTint").is_some() {
        return Err("a deform mesh cannot use the standing rig's auteurTint".into());
    }
    let pivots = skeleton(&input.data, input.spec.scale)?;
    let mut inverse = vec![[0.; 16]; pivots.len()];
    input.inverse(&mut inverse, &pivots, |i| {
        format!("joint pivot {:?}", pivots[i])
    })?;

    let mut mesh = input.geometry()?;
    let vertices = mesh.positions.len();
    let mut joints = Vec::with_capacity(vertices);
    let mut weights = Vec::with_capacity(vertices);
    let mut used = vec![false; pivots.len()];
    for row in input.influences(vertices, pivots.len())? {
        let (ids, amounts) = row?;
        for (id, amount) in ids.into_iter().zip(amounts) {
            used[usize::from(id)] |= amount > 0.;
        }
        joints.push(ids);
        weights.push(amounts);
    }
    if let Some(i) = used.iter().position(|active| !active) {
        return Err(format!("deform joint {i} has no positive vertex influence").into());
    }
    input.finish(&mut mesh, &mut joints, &mut weights)?;
    all_resources_used(&input.data)?;
    Ok(DeformMesh {
        mesh,
        joints,
        weights,
        inverse,
    })
}

// The shared readers check each reference. This skin has no extra clips,
// meshes or materials to consume the rest of the document. Refuse orphan
// resources without forbidding shared images, samplers or interleaved views.
fn all_resources_used(data: &Value) -> Result<()> {
    let primitive = &data["meshes"][0]["primitives"][0];
    let attrs = primitive["attributes"]
        .as_object()
        .ok_or("missing vertex attributes")?;
    let ids = [
        &primitive["indices"],
        &data["skins"][0]["inverseBindMatrices"],
    ];
    let accessors = referenced(data, "accessors", attrs.values().chain(ids))?;

    let material = one(&data["materials"], "deform material")?;
    let pbr = &material["pbrMetallicRoughness"];
    let textures = referenced(
        data,
        "textures",
        [
            &pbr["baseColorTexture"]["index"],
            &pbr["metallicRoughnessTexture"]["index"],
            &material["normalTexture"]["index"],
        ]
        .into_iter()
        .chain(material.get("occlusionTexture").map(|info| &info["index"])),
    )?;
    let images = referenced(data, "images", textures.iter().map(|t| &t["source"]))?;
    referenced(
        data,
        "samplers",
        textures.iter().filter_map(|t| t.get("sampler")),
    )?;
    referenced(
        data,
        "bufferViews",
        accessors
            .iter()
            .chain(images)
            .filter_map(|a| a.get("bufferView")),
    )?;
    Ok(())
}

fn referenced<'a, 'b>(
    data: &'a Value,
    table: &str,
    ids: impl IntoIterator<Item = &'b Value>,
) -> Result<&'a [Value]> {
    let used = ids
        .into_iter()
        .map(|id| number(id, table))
        .collect::<Result<BTreeSet<_>>>()?;
    let entries = match data.get(table) {
        None => &[][..],
        Some(v) => v
            .as_array()
            .filter(|v| !v.is_empty())
            .ok_or_else(|| format!("invalid glTF {table}"))?
            .as_slice(),
    };
    if used.into_iter().ne(0..entries.len()) {
        return Err(format!("unused glTF {table} in deform mesh").into());
    }
    Ok(entries)
}

fn skeleton(data: &Value, scale: f32) -> Result<Vec<[f32; 3]>> {
    let skin = one(&data["skins"], "deform skin")?;
    fields(skin, "skin", &["joints", "skeleton", "inverseBindMatrices"])?;
    let palette = skin["joints"]
        .as_array()
        .filter(|ids| (2..=MAX_JOINTS).contains(&ids.len()))
        .ok_or_else(|| format!("deform skin needs 2..={MAX_JOINTS} joints"))?;
    let nodes = data["nodes"]
        .as_array()
        .filter(|nodes| nodes.len() == palette.len() + 1)
        .ok_or("deform skin needs one node per joint and a mesh node")?;

    // Node order, hierarchy traversal and palette order are independent.
    // Only the mesh node is outside the palette.
    let mut remaining = vec![None; nodes.len()];
    for (slot, joint) in palette.iter().enumerate() {
        let id = number(joint, "joint node")?;
        let entry = remaining
            .get_mut(id)
            .ok_or("deform joint node out of range")?;
        if entry.replace(slot).is_some() {
            return Err(format!("duplicate deform joint node {id}").into());
        }
    }
    let mesh = remaining.iter().position(Option::is_none).unwrap();
    fields(&nodes[mesh], "deform mesh node", &["mesh", "skin"])?;
    if nodes[mesh]["mesh"] != 0 || nodes[mesh]["skin"] != 0 {
        return Err("deform mesh node must bind skin 0 to mesh 0".into());
    }
    let root = number(&skin["skeleton"], "skeleton root")?;
    if root >= nodes.len() || root == mesh {
        return Err("deform skeleton root must be a joint".into());
    }
    let scene = one(&data["scenes"], "deform scene")?;
    fields(scene, "deform scene", &["nodes"])?;
    if optional(data, "scene", 0)? != 0
        || !scene["nodes"].as_array().is_some_and(|ids| {
            ids.len() == 2 && ids.contains(&Value::from(root)) && ids.contains(&Value::from(mesh))
        })
    {
        return Err("deform scene 0 must show the skeleton root and mesh node once each".into());
    }

    // Consume each palette entry once. A repeated node implies a cycle or
    // two paths to one joint. An entry left over is an unreachable subtree.
    let mut stack = vec![(root, [0.; 3])];
    let mut pivots = vec![[0.; 3]; palette.len()];
    while let Some((id, parent)) = stack.pop() {
        let slot = remaining
            .get_mut(id)
            .and_then(Option::take)
            .ok_or_else(|| format!("invalid or repeated deform joint node {id}"))?;
        let node = &nodes[id];
        if !node.is_object() {
            return Err(format!("invalid deform joint node {id}").into());
        }
        fields(node, "deform joint", &["translation", "children"])?;
        let pivot =
            translate(parent, node, scale).map_err(|e| format!("deform joint node {id}: {e}"))?;
        pivots[slot] = pivot.map(|x| x as f32);
        if let Some(children) = node.get("children") {
            let children = children
                .as_array()
                .filter(|ids| (1..palette.len()).contains(&ids.len()))
                .ok_or_else(|| format!("invalid children of deform joint node {id}"))?;
            for child in children {
                stack.push((number(child, "joint child")?, pivot));
            }
        }
    }
    if let Some(id) = remaining.iter().position(Option::is_some) {
        return Err(format!("deform joint node {id} unreachable from skeleton root {root}").into());
    }
    Ok(pivots)
}

// Accumulate long chains before rounding each absolute pivot to f32.
fn translate(mut parent: [f64; 3], node: &Value, scale: f32) -> Result<[f64; 3]> {
    if let Some(translation) = node.get("translation") {
        let coords = translation
            .as_array()
            .filter(|v| v.len() == 3)
            .ok_or("translation needs three coordinates")?;
        for (position, coord) in parent.iter_mut().zip(coords) {
            let delta = coord.as_f64().ok_or("invalid joint translation")? * f64::from(scale);
            *position += delta;
            if [delta, *position]
                .iter()
                .any(|&v| !v.is_finite() || (v as f32).abs() > MAX_SCALE)
            {
                return Err(
                    "local and absolute joint translations must be finite and within 100 m".into(),
                );
            }
        }
    }
    Ok(parent)
}
