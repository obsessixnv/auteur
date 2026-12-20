//! Exercise the actual textured import, including the path to the reducer.
use super::*;
use crate::model::checked;
use kernel::Fnv64;
use rmcp::serde_json::{self, json};
use std::fs;

fn flask() -> Result<(Value, Recipe)> {
    let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../scenes/enamel");
    let bytes = fs::read(dir.join("flask.gltf"))?;
    let recipe = Recipe::parse(&fs::read_to_string(dir.join("flask.recipe"))?)?;
    Ok((serde_json::from_slice(&bytes)?, recipe))
}

fn import(data: &Value, recipe: &Recipe) -> Result<Model> {
    checked(
        Path::new("."),
        Path::new("flask.gltf"),
        recipe,
        &serde_json::to_vec(data)?,
        &mut Fnv64::new(),
    )
}

fn reverse(bytes: &mut [u8]) {
    for face in bytes.as_chunks_mut::<6>().0 {
        face.swap(0, 4);
        face.swap(1, 5);
    }
}

#[test]
fn flask_rejects_twenty_reversed_patches_and_twenty_opposed_normals_before_reduction() -> Result<()>
{
    let (mut data, recipe) = flask()?;
    let valid = import(&data, &recipe)?;
    assert_eq!(
        (valid.source_triangles, valid.indices.len() / 3),
        (3456, 1800)
    );
    let bytes = buffer(&data, Path::new("."), Path::new("flask.gltf"))?;
    let primitive = &data["meshes"][0]["primitives"][0];
    let faces = &data["accessors"][number(&primitive["indices"], "indices")?];
    let normal = &data["accessors"][number(&primitive["attributes"]["NORMAL"], "normal")?];
    let view = |a: &Value| &data["bufferViews"][a["bufferView"].as_u64().unwrap() as usize];
    let start = |a: &Value| -> Result<_> {
        Ok(optional(view(a), "byteOffset", 0)? + optional(a, "byteOffset", 0)?)
    };
    assert_eq!(faces["componentType"], 5123);
    let offset = start(faces)?;
    let normals = start(normal)?;
    let stride = optional(view(normal), "byteStride", 12)?;
    let vertices = number(&normal["count"], "normal count")?;

    for seed in 56101_u64..=56120 {
        let mut state = seed;
        let mut sample = |n: usize| {
            state = state
                .wrapping_mul(6364136223846793005)
                .wrapping_add(1442695040888963407);
            (state >> 32) as usize % n
        };
        let count = 25 + sample(126);
        let first = sample(valid.source_triangles - count + 1);
        let mut broken = bytes.clone();
        reverse(&mut broken[offset + first * 6..][..count * 6]);
        let reject = |bin: &[u8], reason: &str| {
            // Stop at the source reader. A refusal by the reducer alone
            // would miss a defect at a less restrictive triangle budget.
            let err = mesh(&data, bin, &recipe, MAX_SOURCE_TRIANGLES).unwrap_err();
            assert!(err.to_string().contains(reason), "seed {seed}: {err}");
        };
        reject(&broken, "winding");
        let vertex = sample(vertices);
        broken.copy_from_slice(&bytes);
        for value in broken[normals + vertex * stride..][..12]
            .as_chunks_mut::<4>()
            .0
        {
            *value = (-f32::from_le_bytes(*value)).to_le_bytes();
        }
        reject(&broken, "opposes all adjacent triangles");
        println!(
            "seed {seed} rejected {count} reversed triangles from {first} and reversed normal {vertex}"
        );
    }
    let mut reversed = bytes;
    reverse(&mut reversed[offset..]);
    data["buffers"][0]["uri"] = json!(format!(
        "data:application/octet-stream;base64,{}",
        base64(&reversed)
    ));
    let err = import(&data, &recipe).unwrap_err().to_string();
    assert!(err.contains("triangle 0 winding"), "{err}");
    Ok(())
}

#[test]
fn flask_refuses_material_and_geometry_properties_that_would_be_ignored() -> Result<()> {
    let (mut data, recipe) = flask()?;
    data["materials"][0]["emissiveFactor"] = json!([0, 0, 0]);
    data["materials"][0]["doubleSided"] = json!(false);
    data["materials"][0]["extras"] = json!({"artist":"fixture"});
    import(&data, &recipe)?;
    // The flask's finish map is a valid packed occlusion source. It must
    // survive reduction and the unsupported second UV set must still fail.
    data["materials"][0]["occlusionTexture"] = json!({"index":1});
    let flask = import(&data, &recipe)?;
    assert_eq!(
        flask.material.unwrap().occlusion,
        Some(crate::model::Occlusion::Packed)
    );
    let pbr = "/materials/0/pbrMetallicRoughness";
    let primitive = "/meshes/0/primitives/0";
    let attrs = "/meshes/0/primitives/0/attributes";
    for (object, key, value, reason) in [
        (
            "/materials/0",
            "emissiveFactor",
            json!([1, 0, 1]),
            "emissiveFactor",
        ),
        (
            "/materials/0",
            "emissiveFactor",
            json!([0]),
            "emissiveFactor",
        ),
        (
            "/materials/0",
            "emissiveTexture",
            json!({"index":0}),
            "emissiveTexture",
        ),
        ("/materials/0", "doubleSided", json!("true"), "single-sided"),
        (
            "/materials/0",
            "occlusionTexture",
            json!({"index":1, "texCoord":1}),
            "occlusionTexture",
        ),
        (
            pbr,
            "roughnessTexture",
            json!({"index":1}),
            "roughnessTexture",
        ),
        (pbr, "extensions", json!({}), "extensions"),
        ("/textures/0", "extensions", json!({}), "extensions"),
        ("/images/0", "extensions", json!({}), "extensions"),
        (primitive, "extensions", json!({}), "extensions"),
        (attrs, "COLOR_0", json!(1), "COLOR_0"),
        (attrs, "TANGENT", json!(1), "TANGENT"),
        (attrs, "TEXCOORD_1", json!(2), "TEXCOORD_1"),
        ("/accessors/1", "normalized", json!("false"), "dense glTF"),
        ("/bufferViews/1", "target", json!(34962), "target"),
        ("/nodes/0", "weights", json!([1]), "weights"),
    ] {
        let mut changed = data.clone();
        changed.pointer_mut(object).unwrap()[key] = value;
        let err = import(&changed, &recipe).unwrap_err().to_string();
        assert!(err.contains(reason), "{object}/{key}: {err}");
    }
    Ok(())
}

#[test]
fn painted_corners_keep_their_values_across_seams_reduction_and_lod() -> Result<()> {
    let (mut data, mut recipe) = flask()?;
    // Both meshes must refuse to lose protected seams to hit a low budget.
    recipe.lod = Some((1500, 128));
    let refusal = import(&data, &recipe).unwrap_err().to_string();
    assert!(refusal.contains("triangle budget 1500"), "{refusal}");
    recipe.lod = Some((1700, 128));
    let plain = import(&data, &recipe)?;
    let mut bytes = buffer(&data, Path::new("."), Path::new("flask.gltf"))?;
    let source = mesh(&data, &bytes, &recipe, MAX_SOURCE_TRIANGLES)?;
    let pigment = |p: [f32; 3]| p.map(|x| (x + 0.5).clamp(0., 1.));
    let offset = bytes.len().next_multiple_of(4);
    bytes.resize(offset, 0);
    for &p in &source.positions {
        for c in pigment(p) {
            bytes.extend(c.to_le_bytes());
        }
    }
    let n = source.positions.len();
    let views = data["bufferViews"].as_array_mut().unwrap();
    let view = views.len();
    views.push(json!({"buffer":0, "byteOffset":offset, "byteLength":12*n, "target":34962}));
    let accessors = data["accessors"].as_array_mut().unwrap();
    let id = accessors.len();
    accessors.push(json!({"bufferView":view, "count":n, "type":"VEC3", "componentType":5126}));
    data["meshes"][0]["primitives"][0]["attributes"]["COLOR_0"] = json!(id);
    data["buffers"][0]["byteLength"] = json!(bytes.len());
    data["buffers"][0]["uri"] = json!(format!(
        "data:application/octet-stream;base64,{}",
        base64(&bytes)
    ));
    let display = import(&data, &recipe)?;
    recipe.lod = Some((1500, 128));
    assert_eq!(import(&data, &recipe).unwrap_err().to_string(), refusal);
    let far = &display.detail.as_ref().unwrap().reduced;
    assert!(far.indices.len() < display.indices.len());
    for (model, reference) in [
        (&display, &plain),
        (far, &plain.detail.as_ref().unwrap().reduced),
    ] {
        assert_eq!(model.positions, reference.positions);
        assert_eq!(model.indices, reference.indices);
        assert_eq!(model.tangents, reference.tangents);
        assert_eq!(model.positions.len(), model.colours.len());
        assert_eq!(model.positions.len(), model.tangents.len());
        for (&p, &colour) in model.positions.iter().zip(&model.colours) {
            assert_eq!(colour, pigment(p));
        }
    }
    for (field, value) in [
        ("type", json!("VEC4")),
        ("count", json!(n - 1)),
        ("normalized", json!(true)),
        ("componentType", json!(5121)),
    ] {
        let mut bad = data.clone();
        bad["accessors"][id][field] = value;
        let err = mesh(&bad, &bytes, &recipe, MAX_SOURCE_TRIANGLES).unwrap_err();
        assert!(err.to_string().contains("COLOR_0"), "{field}: {err}");
    }
    for bad in [-0.01_f32, 1.01, f32::NAN, f32::INFINITY] {
        bytes[offset..offset + 4].copy_from_slice(&bad.to_le_bytes());
        let err = mesh(&data, &bytes, &recipe, MAX_SOURCE_TRIANGLES).unwrap_err();
        assert!(err.to_string().contains("COLOR_0"), "{bad}: {err}");
    }
    Ok(())
}
