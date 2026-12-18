use super::*;

#[test]
fn bundled_rig_has_an_influence_for_every_visible_part() -> Result<()> {
    let a = porter()?;
    assert!(Arc::ptr_eq(&a, &porter()?));
    assert!(a.mesh.material.is_some());
    assert_eq!(a.mesh.positions.len(), a.mesh.tangents.len());
    assert_eq!(a.mesh.positions.len(), a.joints.len());
    assert_eq!(a.weights.len(), a.joints.len());
    let mut count = [0; 13];
    for (&ids, &weights) in a.joints.iter().zip(&a.weights) {
        for (index, w) in ids.into_iter().zip(weights) {
            if w >= 0.5 {
                count[usize::from(index)] += 1;
            }
        }
    }
    println!(
        "{} vertices, {} triangles, dominant coverage {count:?}",
        a.joints.len(),
        a.mesh.indices.len() / 3
    );
    assert!(count.into_iter().all(|n| n > 0));
    Ok(())
}

use rmcp::serde_json::{Value, json};
use std::collections::BTreeMap;

fn raw() -> Result<Value> {
    Ok(serde_json::from_slice(PORTER_GLTF)?)
}
fn import(data: &Value) -> Result<Rig> {
    decode(
        "test.gltf",
        PORTER_RECIPE,
        &serde_json::to_vec(data)?,
        surface::Files::Bundle(TEXTURES),
    )
}
fn refused<T>(result: Result<T>, reason: &str) {
    match result {
        Err(err) => assert!(
            err.to_string().contains(reason),
            "expected {reason}, got {err}"
        ),
        Ok(_) => panic!("accepted a defect in {reason}"),
    }
}

#[test]
fn dye_and_baked_shade_cannot_share_a_channel() -> Result<()> {
    let mut data = raw()?;
    data["asset"]["extras"]["auteurTint"] = json!("roughness.r");
    data["materials"][0]["occlusionTexture"] =
        data["materials"][0]["pbrMetallicRoughness"]["metallicRoughnessTexture"].clone();
    refused(
        import(&data),
        "auteurTint needs a separate occlusionTexture",
    );
    data["asset"]["extras"]
        .as_object_mut()
        .unwrap()
        .remove("auteurTint");
    assert_eq!(
        import(&data)?.mesh.material.unwrap().occlusion,
        Some(crate::model::Occlusion::Packed)
    );
    Ok(())
}

#[test]
fn weighted_vertices_cannot_request_static_lod() {
    let recipe = [PORTER_RECIPE, b"\nlod 2000 200\n"].concat();
    refused(
        decode(
            "test.gltf",
            &recipe,
            PORTER_GLTF,
            surface::Files::Bundle(TEXTURES),
        ),
        "rig recipe cannot use lod",
    );
}

#[test]
fn the_same_asset_is_checked_when_loaded_locally() -> Result<()> {
    let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../scenes/body/porter");
    let mut disk = load_rig(&dir, "mara.gltf")?;
    let package = porter()?;
    assert_eq!(disk.mesh.file, "mara.gltf");
    assert_eq!(package.mesh.file, "hiker");
    assert_eq!(package.mesh.revision, disk.mesh.revision);
    disk.mesh.file.clone_from(&package.mesh.file);
    assert!(disk == *package);
    refused(crate::model::load(&dir, "mara.gltf"), "static glTF");
    refused(load_rig(&dir, "../mara.gltf"), "relative asset");
    Ok(())
}

#[test]
fn bind_pose_cannot_discard_unknown_transforms_or_malformed_nodes() -> Result<()> {
    let valid = raw()?;
    let cases = [
        ("/nodes/9/name", json!("LeftLowerLeg"), "RightLowerLeg"),
        ("/nodes/0/children", json!([1, 6, 6]), "children"),
        ("/nodes/2/children", json!([2, 3, 8]), "children"),
        (
            "/nodes/7/translation",
            json!([0, 0, 0]),
            "standing translation",
        ),
        (
            "/nodes/10/translation",
            json!([0, -0.4, -0.03]),
            "standing translation",
        ),
        (
            "/nodes/3/translation",
            json!([0.11, -0.085, 0]),
            "standing translation",
        ),
        (
            "/nodes/6/translation",
            json!([-0.33, 0.36, 0]),
            "inverse bind",
        ),
        ("/nodes/18/skin", json!(1), "mesh node"),
        ("/scenes/0/nodes", json!([2, 2]), "nodes"),
        ("/skins/0/skeleton", json!(1), "Hips root"),
        ("/skins/0/joints/12", json!(11), "binding order"),
        ("/accessors/6/count", json!(12), "13 joints"),
        ("/accessors/4/count", json!(10), "every vertex"),
        ("/accessors/3/componentType", json!(5121), "JOINTS_0"),
        ("/accessors/3/type", json!("VEC3"), "JOINTS_0"),
        ("/bufferViews/4/byteLength", json!(32), "WEIGHTS_0"),
        ("/bufferViews/6/byteOffset", json!(1), "misaligned"),
        (
            "/buffers/0/uri",
            json!("body.bin"),
            "embedded glTF geometry",
        ),
        ("/images/1/uri", json!("../outside.png"), "sibling"),
        (
            "/images/2/uri",
            json!("unknown.png"),
            "unknown bundled texture",
        ),
        ("/asset/extras/auteurTint", json!("normal.r"), "auteurTint"),
    ];
    for (field, substitute, message) in &cases {
        let mut bad = valid.clone();
        *bad.pointer_mut(field).unwrap() = substitute.clone();
        refused(import(&bad), message);
    }
    let mut bad = valid.clone();
    bad["nodes"][6]["rotation"] = json!([0., 0., 0., 1.]);
    refused(import(&bad), "rotation");
    let mut bad = valid;
    bad["meshes"][0]["primitives"][0]["attributes"]["JOINTS_1"] = json!(3);
    refused(import(&bad), "JOINTS_1");
    println!("{} invalid rig fields refused", cases.len() + 2);
    Ok(())
}

// The fixture is tightly packed. The offsets are still read from the glTF
// so normal edits and packing changes cannot silently move a mutation.
fn offset(data: &Value, index: &Value) -> Result<usize> {
    let accessor = &data["accessors"][number(index, "accessor")?];
    let view = &data["bufferViews"][number(&accessor["bufferView"], "view")?];
    assert!(view.get("byteStride").is_none());
    Ok(optional(view, "byteOffset", 0)? + optional(accessor, "byteOffset", 0)?)
}

fn corrupt(data: &Value, bytes: &[u8], reason: &str) -> Result<()> {
    let mut changed = data.clone();
    changed["buffers"][0]["uri"] = json!(format!(
        "data:application/octet-stream;base64,{}",
        super::super::base64(bytes)
    ));
    refused(import(&changed), reason);
    Ok(())
}

#[test]
fn twenty_perturbed_bind_matrices_weights_indices_and_seams() -> Result<()> {
    let data = raw()?;
    let bin = payload(&data, None)?;
    let skin = &data["skins"][0];
    let attr = &data["meshes"][0]["primitives"][0]["attributes"];
    let inverse = offset(&data, &skin["inverseBindMatrices"])?;
    let weights = offset(&data, &attr["WEIGHTS_0"])?;
    let joints = offset(&data, &attr["JOINTS_0"])?;
    let positions = super::super::vectors(&data, &bin, &attr["POSITION"])?;
    let mut seen = BTreeMap::new();
    let mut duplicates = Vec::new();
    for (i, p) in positions.iter().enumerate() {
        let key = p.map(|x| if x == 0. { 0 } else { x.to_bits() });
        if seen.insert(key, i).is_some() {
            duplicates.push(i);
        }
    }
    assert!(duplicates.len() >= 20);
    for seed in 87101..=87120u64 {
        let mut state = seed;
        let mut sample = |n: usize| {
            state = state
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            (state >> 32) as usize % n
        };
        let mut bytes = bin.clone();
        let k = inverse + (16 * sample(13) + sample(16)) * 4;
        bytes[k..k + 4].copy_from_slice(&f32::NAN.to_le_bytes());
        corrupt(&data, &bytes, "inverse bind matrix")?;
        bytes.copy_from_slice(&bin);
        let k = weights + 16 * sample(positions.len());
        bytes[k..k + 16].fill(0);
        if seed % 2 == 0 {
            bytes[k..k + 4].copy_from_slice(&f32::INFINITY.to_le_bytes());
        }
        corrupt(&data, &bytes, "rig weights")?;
        bytes.copy_from_slice(&bin);
        let k = joints + 8 * sample(positions.len()) + 2 * sample(4);
        bytes[k..k + 2].copy_from_slice(&13u16.to_le_bytes());
        corrupt(&data, &bytes, "out of range")?;
        bytes.copy_from_slice(&bin);
        let at = duplicates.swap_remove(sample(duplicates.len()));
        // Rotate the palette for just one copy of the position. Weights
        // still sum to one, and every index remains in range.
        for pair in bytes[joints + 8 * at..][..8].as_chunks_mut::<2>().0 {
            *pair = ((u16::from_le_bytes(*pair) + 1) % 13).to_le_bytes();
        }
        corrupt(&data, &bytes, "rig seam")?;
    }
    println!("20/20 each refused for matrix, weight, joint and seam damage");
    Ok(())
}

#[test]
fn swapping_weights_between_complete_limb_pairs_fails_coverage() -> Result<()> {
    let data = raw()?;
    let bin = payload(&data, None)?;
    let ids = &data["meshes"][0]["primitives"][0]["attributes"]["JOINTS_0"];
    let start = offset(&data, ids)?;
    let vertices = access(&data, &bin, ids, "VEC4")?.count;
    let mut swaps = 0;
    for left in 3..=7 {
        for right in 8..=12 {
            let mut changed = bin.clone();
            for pair in changed[start..][..8 * vertices].as_chunks_mut::<2>().0 {
                let j = u16::from_le_bytes(*pair);
                *pair = if j == left {
                    right
                } else if j == right {
                    left
                } else {
                    j
                }
                .to_le_bytes();
            }
            corrupt(&data, &changed, "midpoint")?;
            swaps += 1;
        }
    }
    println!("{swaps}/25 complete limb palette swaps refused");
    Ok(())
}

#[test]
fn twenty_scale_changes_move_mesh_endpoints_and_inverse_binds_together() -> Result<()> {
    let source = porter()?;
    let data = raw()?;
    let attr = &data["meshes"][0]["primitives"][0]["attributes"];
    let vertices = number(
        &data["accessors"][number(&attr["POSITION"], "POSITION")?]["count"],
        "source vertices",
    )?;
    let mut revisions = std::collections::BTreeSet::new();
    for seed in 87121..=87140u64 {
        // A non-integral scale between 0.9205 and 1.0805, sampled without repeats.
        let factor = (920 + (seed * 83) % 161) as f32 / 1000. + 0.0005;
        let spec =
            std::str::from_utf8(PORTER_RECIPE)?.replace("scale 1\n", &format!("scale {factor}\n"));
        let rig = decode(
            "scaled.gltf",
            spec.as_bytes(),
            PORTER_GLTF,
            surface::Files::Bundle(TEXTURES),
        )?;
        assert_ne!(rig.mesh.revision, source.mesh.revision);
        assert!(revisions.insert(rig.mesh.revision));
        for (xyz, at) in rig.pivots().iter().zip(source.pivots()) {
            for (&actual, value) in xyz.iter().zip(at) {
                assert!((actual - value * factor).abs() < 2e-6);
            }
        }
        for (a, b) in rig.inverse.iter().zip(source.inverse) {
            for (shift, base) in a[12..15].iter().zip(&b[12..15]) {
                assert!((shift - base * factor).abs() < 2e-6);
            }
        }
        for i in 0..vertices {
            assert_eq!(
                rig.mesh.positions[i],
                source.mesh.positions[i].map(|x| x * factor)
            );
            assert_eq!(rig.joints[i], source.joints[i]);
            assert_eq!(rig.weights[i], source.weights[i]);
        }
    }
    println!("20/20 distinct scale revisions bound to all {vertices} source vertices");
    Ok(())
}

#[test]
fn twenty_openings_in_an_otherwise_connected_coat_fail_import() -> Result<()> {
    let mut data = raw()?;
    let bin = payload(&data, None)?;
    let id = number(&data["meshes"][0]["primitives"][0]["indices"], "indices")?;
    let start = offset(&data, &json!(id))?;
    let count = number(&data["accessors"][id]["count"], "count")?;
    assert_eq!(data["accessors"][id]["componentType"], 5123);
    let indices: Vec<_> = bin[start..][..2 * count]
        .as_chunks::<2>()
        .0
        .iter()
        .map(|b| u16::from_le_bytes(*b))
        .collect();
    let mut degree = BTreeMap::new();
    for &i in &indices {
        *degree.entry(i).or_insert(0) += 1;
    }
    // A UV island can have one unique corner. Keep those, so opening the
    // surface doesn't reject the mesh merely for leaving a vertex unused.
    let mut sites: Vec<_> = indices
        .as_chunks::<3>()
        .0
        .iter()
        .enumerate()
        .filter(|(_, tri)| tri.iter().all(|i| degree[i] >= 2))
        .map(|(i, _)| i)
        .collect();
    assert!(sites.len() >= 20);
    data["accessors"][id]["count"] = json!(count - 3);
    for seed in 87001..=87020usize {
        let i = sites.swap_remove((seed * 1013) % sites.len());
        let mut bytes = bin.clone();
        let end = start + 2 * count;
        bytes[start + 6 * i..][..6].copy_from_slice(&bin[end - 6..end]);
        corrupt(&data, &bytes, "rig surface")?;
    }
    println!("20/20 open shells refused, with every source vertex still in use");
    Ok(())
}

#[test]
fn the_foot_cannot_drag_a_distant_patch_of_glove() -> Result<()> {
    use std::collections::BTreeSet;
    let data = raw()?;
    let bin = payload(&data, None)?;
    let skin = &data["meshes"][0]["primitives"][0]["attributes"];
    let joints = offset(&data, &skin["JOINTS_0"])?;
    let weights = offset(&data, &skin["WEIGHTS_0"])?;
    let vertices = super::super::vectors(&data, &bin, &skin["POSITION"])?;
    let original = import(&data)?;
    let mut selections = BTreeSet::new();
    for seed in 0..20 {
        let (forearm, foot) = if seed % 2 == 0 {
            (12, 10u16)
        } else {
            (7, 5u16)
        };
        let threshold = 0.81 + ((seed * 11) % 20) as f32 * 0.004;
        let slope = ((seed * 7) % 20) as f32 * 0.045 - 0.45;
        let patch: Vec<_> = vertices
            .iter()
            .enumerate()
            .filter_map(|(i, &[x, y, _])| {
                let on_arm = original.joints[i]
                    .iter()
                    .zip(original.weights[i])
                    .any(|(&joint, w)| joint == forearm && w == 1.);
                (on_arm && y + slope * (x.abs() - 0.327) < threshold).then_some(i)
            })
            .collect();
        assert!(patch.len() > 5);
        // Keep both copies of every seam identical, the midpoint covered
        // and every weight normalized. Check lesser influences too.
        for amount in [1.0_f32, 0.25] {
            let mut changed = bin.clone();
            for &i in &patch {
                for (j, id) in [foot, forearm, 0, 0].into_iter().enumerate() {
                    let k = joints + 8 * i + 2 * j;
                    changed[k..k + 2].copy_from_slice(&id.to_le_bytes());
                }
                for (j, w) in [amount, 1. - amount, 0., 0.].into_iter().enumerate() {
                    let k = weights + 16 * i + 4 * j;
                    changed[k..k + 4].copy_from_slice(&w.to_le_bytes());
                }
            }
            corrupt(&data, &changed, "disconnected")?;
        }
        assert!(selections.insert(patch), "two identical edits");
    }
    println!("20/20 distinct patches refused at full strength and 20/20 at quarter strength");
    Ok(())
}
