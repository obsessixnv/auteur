//! The geometry for each case is built here. No graphics adapter is needed.
use kernel::Kernel;
use rmcp::serde_json::{Value, json};
use std::{
    fs,
    path::{Path, PathBuf},
};

const SOURCE: &str = "1.body dynamic\n1.shape ball 0.1\n1.model part.gltf\nworld.complete\n";
const RECIPE: &str =
    "provider fixture\nprompt two joined triangles\nseed 59\nscale 1\ntriangles 2\n";

fn project(name: &str) -> PathBuf {
    let dir = Path::new(env!("CARGO_TARGET_TMPDIR")).join(format!("gltf-{name}"));
    fs::create_dir_all(&dir).unwrap();
    fs::write(dir.join("test.world"), SOURCE).unwrap();
    dir
}

fn triangle_pair(shift: f32) -> (Value, Vec<u8>) {
    let vertices = [
        [0., 0., 0.],
        [1., 0., 0.],
        [0., 1., 0.],
        [0. + shift, 1., 0.],
        [1. + shift, 0., 0.],
        [1. + shift, 1., 0.],
    ];
    let mut bytes = Vec::new();
    for [x, y, z] in vertices {
        for component in [x, y, z, 0., 0., 1.] {
            bytes.extend(f32::to_le_bytes(component));
        }
    }
    let data = json!({
        "asset":{"version":"2.0"},"scene":0, "scenes":[{"nodes":[0]}],
        "nodes":[{"mesh":0}],"meshes":[{"primitives":[{"attributes":{"POSITION":0,"NORMAL":1}}]}],
        "buffers":[{"uri":"part.bin","byteLength":bytes.len()}],
        "bufferViews":[{"buffer":0,"byteLength":bytes.len(),"byteStride":24}],
        "accessors":[
            {"bufferView":0,"count":6,"type":"VEC3","componentType":5126,"min":[0,0,0],"max":[1.+shift,1,0]},
            {"bufferView":0,"count":6,"type":"VEC3","componentType":5126,"byteOffset":12}
        ]
    });
    (data, bytes)
}

fn write(dir: &Path, data: &Value, bin: &[u8], recipe: &str) {
    fs::write(dir.join("part.gltf"), data.to_string()).unwrap();
    fs::write(dir.join("part.bin"), bin).unwrap();
    fs::write(dir.join("part.recipe"), recipe).unwrap();
}

#[test]
fn rigid_parts_are_exact_and_do_not_change_the_collider() {
    let dir = project("assembly");
    let file = dir.join("test.world");
    let (separate, points) = triangle_pair(2.);
    let joined = triangle_pair(0.);
    let recipe = format!("{RECIPE}parts 2\n");
    write(&dir, &separate, &points, &recipe);
    let loaded = store::load(&file).unwrap();
    assert_eq!(loaded.models[&1].indices.len(), 6);
    assert_eq!(loaded.scene.bodies.len(), 1);
    assert_eq!(loaded.scene.bodies[0].shape, kernel::Shape::Ball(0.1));
    let refuses = |data: &Value, bytes: &[u8], spec: &str, reason: &str| {
        write(&dir, data, bytes, spec);
        let error = store::load(&file).unwrap_err().to_string();
        assert!(error.contains(reason), "{error}");
    };
    refuses(&separate, &points, RECIPE, "one connected mesh");
    refuses(
        &joined.0,
        &joined.1,
        &recipe,
        "expected 2 rigid parts, found 1",
    );
    refuses(
        &separate,
        &points,
        &format!("{RECIPE}parts 0\n"),
        "recipe parts",
    );
    refuses(
        &separate,
        &points,
        &format!("{RECIPE}parts 3\n"),
        "recipe parts",
    );
    refuses(
        &separate,
        &points,
        &format!("{recipe}parts 2\n"),
        "duplicate key",
    );
    let mut broken = points.clone();
    broken[3 * 24..3 * 24 + 12].copy_from_slice(&points[4 * 24..4 * 24 + 12]);
    refuses(&separate, &broken, &recipe, "degenerate triangle");
}

#[test]
fn broken_models_are_refused_with_the_specific_import_check() {
    let dir = project("invalid");
    let file = dir.join("test.world");
    let (data, bin) = triangle_pair(0.);
    write(&dir, &data, &bin, RECIPE);
    let ok = store::load(&file).unwrap();
    assert_eq!(ok.models[&1].indices, [0, 1, 2, 3, 4, 5]);
    assert_eq!(store::parse_in(&dir, &store::to_text(&ok), "").unwrap(), ok);
    let expect = |data: &Value, bin: &[u8], recipe: &str, expected: &str| {
        write(&dir, data, bin, recipe);
        let err = store::load(&file).unwrap_err().to_string();
        println!("{err}");
        assert!(
            err.contains("1.model part.gltf") && err.contains(expected),
            "{err}"
        );
    };
    expect(
        &data,
        &bin,
        &RECIPE.replace("scale 1", "scale 0.0001"),
        "scale 0.0001 outside bounds",
    );
    let mut huge = data.clone();
    huge["nodes"][0]["scale"] = json!([1.0, 1000.0, 1.0]);
    expect(&huge, &bin, RECIPE, "scale 1000 outside bounds");
    let mut positions = bin.clone();
    positions[..4].copy_from_slice(&150.0f32.to_le_bytes());
    expect(&data, &positions, RECIPE, "vertex [150");
    let (islands, points) = triangle_pair(2.);
    expect(&islands, &points, RECIPE, "one connected mesh");
    let mut many = data.clone();
    many["meshes"] = json!([data["meshes"][0], data["meshes"][0]]);
    expect(&many, &bin, RECIPE, "one connected mesh");
    expect(
        &data,
        &bin,
        &RECIPE.replace("triangles 2", "triangles 1"),
        "triangle budget exceeded: 2 triangles, limit 1",
    );
    let mut normals = data.clone();
    normals["meshes"][0]["primitives"][0]["attributes"] = json!({"POSITION":0});
    expect(&normals, &bin, RECIPE, "missing normals");
    let mut flat = bin.clone();
    flat[12..24].fill(0);
    expect(&data, &flat, RECIPE, "normals must be finite unit vectors");
    let mut short = data.clone();
    short["accessors"][0]["byteOffset"] = json!(4096);
    expect(&short, &bin, RECIPE, "out of bounds");
    let mut remote = data.clone();
    remote["buffers"][0]["uri"] = json!("https://example.invalid/bad.bin");
    expect(&remote, &bin, RECIPE, "sibling .bin");
    assert!(
        store::parse_in(&dir, &SOURCE.replace("part.gltf", "../part.gltf"), "")
            .unwrap_err()
            .to_string()
            .contains("local relative")
    );
    fs::remove_file(dir.join("part.recipe")).unwrap();
    assert!(
        store::load(&file)
            .unwrap_err()
            .to_string()
            .contains("part.recipe")
    );
}

#[test]
fn a_replaced_model_is_validated_before_sync_and_respects_fixed_values() {
    let dir = project("live");
    let (data, bin) = triangle_pair(0.);
    write(&dir, &data, &bin, RECIPE);
    let file = dir.join("test.world");
    fs::write(dir.join("test.director"), "").unwrap();
    let mut store = store::Store::open(&file).unwrap();
    let start = store.world().clone();
    let mut kernel = Kernel::new(&start.scene);
    kernel.step(kernel::Input::default());
    let hash = kernel.state_hash();
    write(&dir, &data, &bin, &RECIPE.replace("scale 1", "scale 0"));
    assert!(
        store
            .sync(&mut kernel)
            .unwrap_err()
            .to_string()
            .contains("scale")
    );
    assert_eq!(kernel.state_hash(), hash);
    assert_eq!(*store.world(), start);
    write(&dir, &data, &bin, &RECIPE.replace("scale 1", "scale 2"));
    let changes = store.sync(&mut kernel).unwrap();
    assert_eq!(changes.len(), 1);
    assert_eq!(changes[0].key, "1.model");
    assert_eq!(store.world().models[&1].positions[1], [2., 0., 0.]);
    assert_eq!(kernel.state_hash(), hash);
    fs::write(dir.join("test.director"), "33.fixed 1.model\n").unwrap();
    let approved = store::load(&file).unwrap();
    assert_eq!(approved.models, store.world().models);
    assert_eq!(approved.fixed[0].keys, ["1.model"]);
    let mut fixed = store::Store::open(&file).unwrap();
    write(&dir, &data, &bin, RECIPE);
    assert!(
        fixed
            .sync(&mut kernel)
            .unwrap_err()
            .to_string()
            .contains("fixed by 33")
    );
    assert_eq!(*fixed.world(), approved);
    assert_eq!(kernel.state_hash(), hash);
}

/// Tilt the plane to z=x, then stretch its x axis by 4 and z by 2.
/// The normal must be perpendicular to both edges of each imported
/// triangle, even though its direction changes relative to the file.
#[test]
fn a_stretched_mesh_still_has_unit_normals_perpendicular_to_its_faces() {
    let dir = project("oblique");
    let (mut data, mut bin) = triangle_pair(0.);
    data["nodes"][0]["scale"] = json!([4, 3, 2]);
    data["accessors"][0]["max"] = json!([1, 1, 1]);
    let q = std::f32::consts::FRAC_1_SQRT_2;
    for v in bin.chunks_exact_mut(24) {
        v.copy_within(0..4, 8);
        v[12..16].copy_from_slice(&(-q).to_le_bytes());
        v[20..24].copy_from_slice(&q.to_le_bytes());
    }
    write(&dir, &data, &bin, RECIPE);
    let world = store::load(&dir.join("test.world")).unwrap();
    let model = &world.models[&1];
    assert_eq!(model.positions[5], [4., 3., 2.]);
    for tri in model.indices.chunks_exact(3) {
        let start = model.positions[tri[0] as usize];
        for &vertex in tri {
            let n = model.normals[vertex as usize];
            assert!(n[0] < 0. && n[2] > 0.);
            assert!((n.iter().map(|x| x * x).sum::<f32>() - 1.).abs() < 1e-6);
            for &other in &tri[1..] {
                let b = model.positions[other as usize];
                let dot = (0..3).map(|k| n[k] * (b[k] - start[k])).sum::<f32>();
                assert!(
                    dot.abs() < 1e-6,
                    "triangle {tri:?}, normal {n:?}, dot {dot}"
                );
            }
        }
    }
}
