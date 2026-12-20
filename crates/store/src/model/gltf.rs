//! Bounded offline glTF 2.0 data reader. Ordinary body models reject skinning.
//! Each skin importer checks its own hierarchy and surface requirements.
pub(super) mod deform;
pub(super) mod rig;
mod skin;
use super::{ASSET_BYTES, MAX_SOURCE_TRIANGLES, Model, Recipe, asset, check_scale};
use kernel::Result;
use rmcp::serde_json::Value;
use std::path::Path;

#[cfg(test)]
mod tests;

fn one<'a>(v: &'a Value, what: &str) -> Result<&'a Value> {
    match v.as_array().map(Vec::as_slice) {
        Some([value]) => Ok(value),
        _ => Err(format!("expected exactly one {what}").into()),
    }
}
pub(super) fn number(v: &Value, what: &str) -> Result<usize> {
    v.as_u64()
        .and_then(|n| usize::try_from(n).ok())
        .ok_or_else(|| format!("invalid glTF {what}").into())
}
pub(super) fn optional(v: &Value, key: &str, default: usize) -> Result<usize> {
    v.get(key).map_or(Ok(default), |n| number(n, key))
}

/// Keep descriptive metadata, but never silently discard a feature of
/// the imported mesh or material. Required values are checked by the reader.
pub(super) fn fields(value: &Value, kind: &str, supported: &[&str]) -> Result<()> {
    if let Some(object) = value.as_object()
        && let Some(key) = object
            .keys()
            .find(|k| !matches!(k.as_str(), "name" | "extras") && !supported.contains(&k.as_str()))
    {
        return Err(format!("unsupported glTF {kind} property `{key}`").into());
    }
    Ok(())
}

/// Plain padded bytes for data URIs in local glTF providers.
pub(super) fn base64(bytes: &[u8]) -> String {
    const ALPHABET: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut out = String::with_capacity(bytes.len().div_ceil(3) * 4);
    for chunk in bytes.chunks(3) {
        let mut block = [0; 4];
        block[1..1 + chunk.len()].copy_from_slice(chunk);
        let bits = u32::from_be_bytes(block);
        for i in 0..4 {
            out.push(if i > chunk.len() {
                '='
            } else {
                ALPHABET[((bits >> (18 - 6 * i)) & 63) as usize] as char
            });
        }
    }
    out
}

pub(super) fn embedded(uri: &str) -> Result<Vec<u8>> {
    let bad = "invalid base64 in glTF buffer";
    let bytes = uri.as_bytes();
    if !bytes.len().is_multiple_of(4) {
        return Err(bad.into());
    }
    let mut out = Vec::with_capacity(bytes.len() / 4 * 3);
    for (i, c) in bytes.as_chunks::<4>().0.iter().enumerate() {
        let mut bits = 0_u32;
        let mut pad = 0;
        for (j, &b) in c.iter().enumerate() {
            if pad != 0 && b != b'=' {
                return Err(bad.into());
            }
            let digit = match b {
                b'A'..=b'Z' => b - b'A',
                b'a'..=b'z' => b - b'a' + 26,
                b'0'..=b'9' => b - b'0' + 52,
                b'+' => 62,
                b'/' => 63,
                b'=' if i + 1 == bytes.len() / 4 && j >= 2 => {
                    pad += 1;
                    0
                }
                _ => return Err(bad.into()),
            };
            bits = (bits << 6) | digit as u32;
        }
        if bits & ((1 << (8 * pad)) - 1) != 0 {
            return Err(bad.into());
        }
        out.extend_from_slice(&bits.to_be_bytes()[1..4 - pad]);
    }
    Ok(out)
}

pub(super) fn buffer(root: &Value, dir: &Path, path: &Path) -> Result<Vec<u8>> {
    document(root, false)?;
    payload(root, Some((dir, path)))
}

fn document(root: &Value, skinned: bool) -> Result<()> {
    if root["asset"]["version"] != "2.0"
        || root["asset"].get("minVersion").is_some_and(|v| v != "2.0")
    {
        return Err("expected glTF 2.0".into());
    }
    if root.get("extensionsRequired").is_some()
        || (!skinned && (root.get("skins").is_some() || root.get("animations").is_some()))
    {
        if skinned {
            return Err("rig cannot use required extensions".into());
        }
        return Err("only static glTF without required extensions is supported".into());
    }
    fields(
        root,
        "document",
        &[
            "asset",
            "scene",
            "scenes",
            "nodes",
            "meshes",
            "buffers",
            "bufferViews",
            "accessors",
            "materials",
            "textures",
            "images",
            "samplers",
            "skins",
            "animations",
        ],
    )?;
    fields(
        &root["asset"],
        "asset",
        &["version", "minVersion", "generator", "copyright"],
    )
}

fn payload(root: &Value, external: Option<(&Path, &Path)>) -> Result<Vec<u8>> {
    let b = one(&root["buffers"], "glTF buffer")?;
    fields(b, "buffer", &["uri", "byteLength"])?;
    let uri = b["uri"]
        .as_str()
        .ok_or("glTF buffer needs a local .bin or data URI")?;
    let bytes = if let Some(base64) = uri
        .strip_prefix("data:application/octet-stream;base64,")
        .or_else(|| uri.strip_prefix("data:application/gltf-buffer;base64,"))
    {
        embedded(base64)?
    } else {
        let (dir, path) = external.ok_or("rig needs embedded glTF geometry")?;
        if !uri.ends_with(".bin") || uri.contains(['/', '\\', ':', '%']) {
            return Err("glTF buffer must be a sibling .bin file or an embedded data URI".into());
        }
        asset::bytes(dir, &path.with_file_name(uri), ASSET_BYTES)?
    };
    if number(&b["byteLength"], "buffer length")? != bytes.len() {
        return Err("glTF buffer size differs from byteLength".into());
    }
    Ok(bytes)
}

// Limit the sum across all channels, including repeated uses of one sampler.
const MAX_ANIMATION_KEYS: usize = 200_000;

struct Accessor<'a> {
    bytes: &'a [u8],
    component: usize,
    count: usize,
    stride: usize,
}

fn access<'a>(root: &Value, bin: &'a [u8], id: &Value, kind: &str) -> Result<Accessor<'a>> {
    read_accessor(root, bin, id, kind, false)
}

fn read_accessor<'a>(
    root: &Value,
    bin: &'a [u8],
    id: &Value,
    kind: &str,
    animation: bool,
) -> Result<Accessor<'a>> {
    let a = &root["accessors"][number(id, "accessor index")?];
    if a["type"] != kind
        || a.get("sparse").is_some()
        || a.get("normalized").is_some_and(|v| v != false)
    {
        return Err(format!("expected a dense glTF {kind} accessor").into());
    }
    fields(
        a,
        "accessor",
        &[
            "type",
            "componentType",
            "normalized",
            "count",
            "bufferView",
            "byteOffset",
            "min",
            "max",
        ],
    )?;
    let count = number(&a["count"], "accessor count")?;
    if animation && (count == 0 || count > MAX_ANIMATION_KEYS) {
        return Err("animation accessor exceeds key budget or is empty".into());
    }
    if !animation && (count == 0 || count > MAX_SOURCE_TRIANGLES * 3) {
        return Err(format!("glTF accessor count {count} outside triangle budget").into());
    }
    let component = number(&a["componentType"], "component type")?;
    if animation && component != 5126 {
        return Err("animation requires float time and rotation accessors".into());
    }
    let (width, alignment) = match (kind, component) {
        ("SCALAR", 5126) if animation => (4, 4),
        ("MAT4", 5126) => (64, 4),
        ("VEC4", 5126) => (16, 4),
        ("VEC4", 5123) => (8, 4),
        ("VEC3", 5126) => (12, 4),
        ("VEC2", 5126) => (8, 4),
        ("SCALAR", 5121) => (1, 1),
        ("SCALAR", 5123) => (2, 2),
        ("SCALAR", 5125) => (4, 4),
        _ => return Err(format!("unsupported glTF {kind} component type {component}").into()),
    };
    let view = &root["bufferViews"][number(&a["bufferView"], "bufferView index")?];
    if view["buffer"] != 0 {
        return Err("missing glTF buffer view or invalid buffer index".into());
    }
    fields(
        view,
        "buffer view",
        &["buffer", "byteOffset", "byteLength", "byteStride", "target"],
    )?;
    let target = if kind == "SCALAR" { 34963 } else { 34962 };
    if animation || kind == "MAT4" {
        if view.get("byteStride").is_some() || view.get("target").is_some() {
            let usage = if animation {
                "animation keys"
            } else {
                "inverse bind matrices"
            };
            return Err(format!("{usage} need a packed non-vertex buffer view").into());
        }
    } else if optional(view, "target", target)? != target {
        return Err(format!("invalid glTF buffer view target for {kind}").into());
    }
    let stride = optional(view, "byteStride", width)?;
    if stride < width || stride > 252 || !stride.is_multiple_of(alignment) {
        return Err("invalid glTF byteStride".into());
    }
    let from = optional(view, "byteOffset", 0)?;
    let offset = optional(a, "byteOffset", 0)?;
    if !from.is_multiple_of(alignment) || !offset.is_multiple_of(alignment) {
        return Err("misaligned glTF accessor".into());
    }
    let len = number(&view["byteLength"], "bufferView length")?;
    let bytes = bin
        .get(from..)
        .and_then(|s| s.get(..len))
        .and_then(|s| s.get(offset..))
        .ok_or("glTF buffer view or offset out of bounds")?;
    // count and stride have small hard bounds above.
    if bytes.len() < (count - 1) * stride + width {
        return Err("glTF accessor reaches beyond its buffer view".into());
    }
    Ok(Accessor {
        bytes,
        component,
        count,
        stride,
    })
}

fn vectors(root: &Value, bin: &[u8], id: &Value) -> Result<Vec<[f32; 3]>> {
    let a = access(root, bin, id, "VEC3")?;
    Ok(a.bytes
        .chunks(a.stride)
        .take(a.count)
        .map(|p| {
            std::array::from_fn(|i| f32::from_le_bytes(p[4 * i..4 * i + 4].try_into().unwrap()))
        })
        .collect())
}

pub(super) fn mesh(root: &Value, bin: &[u8], spec: &Recipe, budget: usize) -> Result<Model> {
    geometry(root, bin, spec, budget, false)
}

fn geometry(
    root: &Value,
    bin: &[u8],
    spec: &Recipe,
    budget: usize,
    skinned: bool,
) -> Result<Model> {
    let mesh = one(&root["meshes"], "connected mesh")?;
    fields(mesh, "mesh", &["primitives"])?;
    let triangle = one(&mesh["primitives"], "triangle primitive")?;
    if optional(triangle, "mode", 4)? != 4 || triangle.get("targets").is_some() {
        return Err("model needs a static TRIANGLES primitive".into());
    }
    fields(
        triangle,
        "primitive",
        &["mode", "indices", "material", "attributes"],
    )?;
    let mut size = [spec.scale; 3];
    if skinned {
        // The rig reader verifies every node and all inverse binds.
        if triangle.get("indices").is_none() {
            return Err("rig requires an indexed mesh".into());
        }
    } else if let Some(nodes) = root.get("nodes") {
        let node = one(nodes, "mesh node")?;
        if node["mesh"] != 0
            || ["matrix", "rotation", "translation", "children", "skin"]
                .iter()
                .any(|k| node.get(*k).is_some())
        {
            return Err(
                "bake node rotation and translation into the single mesh before import".into(),
            );
        }
        fields(node, "node", &["mesh", "scale"])?;
        if let Some(s) = node.get("scale") {
            if s.as_array().map(Vec::len) != Some(3) {
                return Err("invalid glTF node scale".into());
            }
            for (i, d) in size.iter_mut().enumerate() {
                *d = check_scale(*d * s[i].as_f64().ok_or("invalid glTF scale")? as f32)?;
            }
        }
        if let Some(scenes) = root.get("scenes") {
            let scene = &scenes[optional(root, "scene", 0)?];
            fields(scene, "scene", &["nodes"])?;
            if one(&scene["nodes"], "root node")? != 0 {
                return Err("glTF scene must show the mesh node".into());
            }
        } else if root.get("scene").is_some() {
            return Err("glTF scene index needs a scene list".into());
        }
    } else if root.get("scenes").is_some() || root.get("scene").is_some() {
        return Err("glTF scene needs a mesh node".into());
    }
    let attrs = &triangle["attributes"];
    if let Some(attributes) = attrs.as_object()
        && let Some(key) = attributes.keys().find(|key| {
            !matches!(
                key.as_str(),
                "POSITION" | "NORMAL" | "TEXCOORD_0" | "COLOR_0"
            ) && !(skinned && matches!(key.as_str(), "JOINTS_0" | "WEIGHTS_0"))
        })
    {
        return Err(format!("unsupported glTF vertex attribute `{key}`").into());
    }
    let mut positions = vectors(
        root,
        bin,
        attrs
            .get("POSITION")
            .ok_or("model needs POSITION vertices")?,
    )?;
    let mut normals = vectors(
        root,
        bin,
        attrs
            .get("NORMAL")
            .ok_or("missing normals: glTF needs a NORMAL accessor")?,
    )
    .map_err(|e| format!("invalid normals: {e}"))?;
    for p in &mut positions {
        for i in 0..3 {
            p[i] *= size[i];
        }
    }
    for n in &mut normals {
        super::check_normal(n)?;
        // Inverse transpose of the diagonal scale, then normalize again.
        for i in 0..3 {
            n[i] /= size[i];
        }
        let length = n.iter().map(|x| x * x).sum::<f32>().sqrt();
        for v in n {
            *v /= length;
        }
    }
    let indices: Vec<u32> = if let Some(id) = triangle.get("indices") {
        let a = access(root, bin, id, "SCALAR")?;
        a.bytes
            .chunks(a.stride)
            .take(a.count)
            .map(|v| match a.component {
                5121 => v[0] as u32,
                5123 => u16::from_le_bytes(v[..2].try_into().unwrap()) as u32,
                _ => u32::from_le_bytes(v[..4].try_into().unwrap()),
            })
            .collect()
    } else {
        (0..positions.len() as u32).collect()
    };
    let uvs = if let Some(id) = attrs.get("TEXCOORD_0") {
        let a = access(root, bin, id, "VEC2").map_err(|e| format!("bad TEXCOORD_0: {e}"))?;
        a.bytes
            .chunks(a.stride)
            .take(a.count)
            .map(|p| {
                std::array::from_fn(|i| f32::from_le_bytes(p[4 * i..4 * i + 4].try_into().unwrap()))
            })
            .collect()
    } else {
        if triangle.get("material").is_some() {
            return Err("material needs TEXCOORD_0".into());
        }
        Vec::new()
    };
    let colours = attrs
        .get("COLOR_0")
        .map(|id| vectors(root, bin, id))
        .transpose()
        .map_err(|e| format!("bad COLOR_0: {e}"))?
        .unwrap_or_default();
    let mut model = Model {
        file: String::new(),
        revision: 0,
        positions,
        normals,
        source_triangles: indices.len() / 3,
        indices,
        uvs,
        colours,
        ..Model::default()
    };
    model.validate_parts(budget, spec.parts)?;
    if !model.uvs.is_empty() {
        super::basis::check(&model)?;
    }
    if let Some(metres) = spec.longest {
        model.set_longest(metres, size)?;
        model.validate_parts(budget, spec.parts)?;
    }
    Ok(model)
}

#[test]
fn data_uri_payloads_must_decode_exactly() {
    for (text, bytes) in [
        ("AA==", &[0][..]),
        ("AQA=", &[1, 0]),
        ("AQID/w==", &[1, 2, 3, 255]),
    ] {
        assert_eq!(embedded(text).unwrap(), bytes);
        assert_eq!(base64(bytes), text);
    }
    for bad in ["A", "=Q==", "A===", "AAB=", "AQ==AQ==", "AQ=_"] {
        assert!(embedded(bad).is_err(), "{bad}");
    }
}
