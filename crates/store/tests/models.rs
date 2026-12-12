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
