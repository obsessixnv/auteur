use super::super::base64;
use super::*;
use crate::model::surface;
use rmcp::serde_json::{self, json};

const RECIPE: &str = "provider fixture\nprompt folded sheet\nseed 817\ntriangles 12\n";
const STRIDE: usize = 56;
const INDICES: [u16; 9] = [0, 1, 2, 1, 3, 2, 4, 5, 6];
type Row = ([f32; 2], [f32; 2], [u16; 4], [f32; 4]);
// The mesh node sits between joints, and the deepest joint comes first.
const PIVOTS: [[f32; 3]; 4] = [[1., 0., 0.25], [0., 1., -0.5], [0., 1., 0.], [1., 1., 0.]];

fn png(rgb: [u8; 3]) -> Vec<u8> {
    let mut bytes = vec![];
    let mut encoder = png::Encoder::new(&mut bytes, 1, 1);
    encoder.set_color(png::ColorType::Rgb);
    let mut writer = encoder.write_header().unwrap();
    writer.write_image_data(&rgb).unwrap();
    writer.finish().unwrap();
    bytes
}

fn image(rgb: [u8; 3]) -> Value {
    json!({"uri":format!("data:image/png;base64,{}", base64(&png(rgb)))})
}

fn inverse([x, y, z]: [f32; 3]) -> [f32; 16] {
    [
        1., 0., 0., 0., 0., 1., 0., 0., 0., 0., 1., 0., -x, -y, -z, 1.,
    ]
}

#[derive(Clone)]
struct Fixture {
    data: Value,
    bin: Vec<u8>,
}

impl Fixture {
    fn sheet() -> Self {
        // The first two faces share a mirrored UV seam. The third face
        // touches the seam at a vertex with independent skinning.
        let rows: [Row; 7] = [
            ([0., 0.], [0., 0.], [2, 0, 0, 0], [1., 0., 0., 0.]),
            ([1., 0.], [1., 0.], [1, 0, 2, 3], [0.125, 0.25, 0.5, 0.125]),
            ([0., 1.], [0., 1.], [2, 1, 0, 0], [0.75, 0.25, 0., 0.]),
            ([1., 1.], [0., 0.], [0, 2, 0, 0], [0.6, 0.4, 0., 0.]),
            ([1., 0.], [0., 0.], [3, 0, 0, 0], [1., 0., 0., 0.]),
            ([2., 0.], [1., 0.], [2, 0, 0, 0], [1., 0., 0., 0.]),
            ([2., 1.], [1., 1.], [1, 0, 0, 0], [1., 0., 0., 0.]),
        ];
        let mut f = Self::mesh(&rows, &INDICES, &PIVOTS);
        f.data["scene"] = json!(0);
        f.data["scenes"] = json!([{"nodes":[1,3]}]);
        f.data["nodes"] = json!([
            {"translation":[1,0,0],"children":[2]}, {"mesh":0,"skin":0},
            {"translation":[0,-1,0.25]}, {"translation":[0,1,0],"children":[0,4]},
            {"translation":[0,0,-0.5]}
        ]);
        f.data["skins"] = json!([{"skeleton":3,"joints":[2,4,3,0],"inverseBindMatrices":6}]);
        f
    }

    fn mesh(rows: &[Row], indices: &[u16], pivots: &[[f32; 3]]) -> Self {
        let mut bin = Vec::new();
        for ([x, y], [u, v], ids, amounts) in rows.iter().copied() {
            bin.extend(
                [x, y, 0., 0., 0., 1., u, v]
                    .into_iter()
                    .flat_map(f32::to_le_bytes),
            );
            bin.extend(ids.into_iter().flat_map(u16::to_le_bytes));
            bin.extend(amounts.into_iter().flat_map(f32::to_le_bytes));
        }
        let faces = bin.len();
        bin.extend(indices.iter().copied().flat_map(u16::to_le_bytes));
        bin.resize(bin.len().next_multiple_of(4), 0);
        let matrices = bin.len();
        for &pivot in pivots {
            bin.extend(inverse(pivot).into_iter().flat_map(f32::to_le_bytes));
        }
        let n = rows.len();
        let width = rows.iter().map(|(p, ..)| p[0]).fold(0., f32::max);
        let data = json!({
            "asset":{"version":"2.0"},
            "meshes":[{"primitives":[{"attributes":{
                "POSITION":0,"NORMAL":1,"TEXCOORD_0":2,"JOINTS_0":3,"WEIGHTS_0":4
            },"indices":5,"material":0}]}],
            "bufferViews":[
                {"buffer":0,"byteLength":faces,"byteStride":STRIDE,"target":34962},
                {"buffer":0,"byteOffset":faces,"byteLength":indices.len()*2,"target":34963},
                {"buffer":0,"byteOffset":matrices,"byteLength":pivots.len()*64}
            ],
            "accessors":[
                {"bufferView":0,"componentType":5126,"count":n,"type":"VEC3","min":[0,0,0],"max":[width,1,0]},
                {"bufferView":0,"componentType":5126,"count":n,"type":"VEC3","byteOffset":12},
                {"bufferView":0,"componentType":5126,"count":n,"type":"VEC2","byteOffset":24},
                {"bufferView":0,"componentType":5123,"count":n,"type":"VEC4","byteOffset":32},
                {"bufferView":0,"componentType":5126,"count":n,"type":"VEC4","byteOffset":40},
                {"bufferView":1,"componentType":5123,"count":indices.len(),"type":"SCALAR"},
                {"bufferView":2,"componentType":5126,"count":pivots.len(),"type":"MAT4"}
            ],
            "materials":[{"pbrMetallicRoughness":{
                "baseColorTexture":{"index":0},"metallicRoughnessTexture":{"index":2}
            },"normalTexture":{"index":1}}],
            "textures":[{"source":0},{"source":1},{"source":2}],
            "images":[image([88,14,17]),image([128,128,255]),image([70,165,14])]
        });
        Self { data, bin }
    }

    fn document(&self) -> Value {
        let mut data = self.data.clone();
        data["buffers"] = json!([{
            "uri":format!("data:application/octet-stream;base64,{}",base64(&self.bin)),
            "byteLength":self.bin.len()
        }]);
        data
    }

    fn read(&self, recipe: &str) -> Result<DeformMesh> {
        import(&self.document(), recipe)
    }

    fn floats(&mut self, offset: usize, values: &[f32]) {
        for (i, v) in values.iter().enumerate() {
            self.bin[offset + i * 4..][..4].copy_from_slice(&v.to_le_bytes());
        }
    }
}

fn import(data: &Value, recipe: &str) -> Result<DeformMesh> {
    decode(Input::parse(
        "sheet.gltf",
        recipe.as_bytes(),
        &serde_json::to_vec(data)?,
        surface::Files::Bundle(&[]),
    )?)
}

fn refused<T>(result: Result<T>, reason: &str) {
    match result {
        Ok(_) => panic!("accepted defect in {reason}"),
        Err(e) => assert!(e.to_string().contains(reason), "expected {reason}, got {e}"),
    }
}

#[test]
fn palette_order_scale_and_exact_influences_survive_mirrored_uv_splits() -> Result<()> {
    let fixture = Fixture::sheet();
    let a = fixture.read(RECIPE)?;
    let b = fixture.read(&format!("{RECIPE}scale 0.5\n"))?;
    assert_eq!(a, fixture.read(RECIPE)?);
    assert_ne!(a.mesh.revision, b.mesh.revision);
    assert_eq!(a.inverse, PIVOTS.map(inverse));
    assert_eq!(
        b.inverse,
        PIVOTS.map(|pivot| inverse(pivot.map(|v| v * 0.5)))
    );
    assert_eq!(b.joints, a.joints);
    assert_eq!(b.weights, a.weights);
    assert_eq!(a.mesh.source_triangles, 3);
    assert!(a.mesh.detail.is_none());
    assert_eq!(a.mesh.positions.len(), 9);
    assert_eq!(a.mesh.tangents.len(), a.joints.len());
    assert_eq!(a.joints.len(), a.weights.len());
    assert_eq!(a.joints.len(), a.mesh.positions.len());
    assert_eq!(a.mesh.positions[1], a.mesh.positions[4]);
    assert_ne!(a.joints[1], a.joints[4]);
    assert_ne!(a.weights[1], a.weights[4]);
    assert_eq!(a.joints[1], [1, 0, 2, 3]);
    assert_eq!(a.weights[1], [0.125, 0.25, 0.5, 0.125]);
    for (original, &actual) in INDICES.into_iter().zip(&a.mesh.indices) {
        let (src, dst) = (usize::from(original), actual as usize);
        assert_eq!(a.joints[dst], a.joints[src]);
        assert_eq!(a.weights[dst], a.weights[src]);
        assert_eq!(
            b.mesh.positions[dst],
            a.mesh.positions[src].map(|v| v * 0.5)
        );
    }
    assert_eq!(&*a.mesh.material.unwrap().colour.rgba, &[88, 14, 17, 255]);
    Ok(())
}

#[test]
fn disjoint_open_surfaces_need_the_exact_part_count() -> Result<()> {
    let mut fixture = Fixture::sheet();
    let two = format!("{RECIPE}parts 2\n");
    refused(fixture.read(&two), "found 1 connected");
    for (i, x) in [3., 4., 4.].into_iter().enumerate() {
        fixture.floats((i + 4) * STRIDE, &[x]);
    }
    fixture.data["accessors"][0]["max"] = json!([4, 1, 0]);
    refused(fixture.read(RECIPE), "found 2 connected");
    let split = fixture.read(&two)?;
    assert_eq!(split.mesh.indices.len(), 9);
    assert_eq!(split.mesh.positions.len(), split.weights.len());
    assert_eq!(split.mesh.positions[4], [3., 0., 0.]);
    // Neither part may be dropped to meet a lower budget.
    refused(
        fixture.read(&two.replace("triangles 12", "triangles 2")),
        "triangle budget",
    );
    fixture.bin[7 * STRIDE..][..2].copy_from_slice(&1u16.to_le_bytes());
    refused(fixture.read(&two), "degenerate triangle");
    Ok(())
}

#[test]
fn a_single_tree_must_reach_every_palette_node_exactly_once() {
    let fixture = Fixture::sheet().document();
    for (path, replacement, reason) in [
        ("/scene", json!(1), "scene 0"),
        ("/scenes/0/nodes", json!([3, 3]), "scene 0"),
        ("/scenes/0/nodes", json!([3, 1, 0]), "scene 0"),
        ("/scenes/0/nodes", json!([3, 2]), "scene 0"),
        (
            "/scenes",
            json!([fixture["scenes"][0], {}]),
            "one deform scene",
        ),
        (
            "/skins",
            json!([fixture["skins"][0], {}]),
            "one deform skin",
        ),
        ("/skins/0/skeleton", json!(1), "root must be a joint"),
        ("/skins/0/skeleton", json!(u64::MAX), "skeleton root"),
        ("/skins/0/joints", json!([0]), "2..=64"),
        ("/skins/0/joints", json!(vec![0; 65]), "2..=64"),
        (
            "/skins/0/joints",
            json!([2, 4, 0, 0]),
            "duplicate deform joint",
        ),
        ("/skins/0/joints", json!([2, 4, 3, 5]), "out of range"),
        (
            "/skins/0/joints",
            json!([2, 4, 3, 0, 1]),
            "one node per joint",
        ),
        ("/nodes/1/skin", json!(1), "bind skin 0"),
        ("/nodes/1/mesh", json!(1), "bind skin 0"),
        ("/nodes/0/children", json!([3]), "repeated"),
        ("/nodes/0/children", json!([2, 4]), "repeated"),
        ("/nodes/0/children", json!([2, 2]), "repeated"),
        ("/nodes/0/children", json!([1]), "invalid"),
        ("/nodes/0/children", json!([5]), "invalid"),
        ("/nodes/0/children", json!([0]), "repeated"),
        ("/nodes/0/children", json!(null), "invalid children"),
        ("/nodes/0/children", json!([false]), "joint child"),
        ("/nodes/3/children", json!([4]), "unreachable"),
        ("/nodes/4", json!(null), "invalid deform joint"),
        ("/nodes/0/translation", json!([0, 1]), "three coordinates"),
        (
            "/nodes/0/translation",
            json!([0, 0, "z"]),
            "invalid joint translation",
        ),
        ("/nodes/0/translation", json!([1e100, 0, 0]), "within 100 m"),
        ("/nodes/0/translation", json!([0, 100, 0]), "within 100 m"),
        ("/nodes/0/translation", json!([0, -101, 0]), "within 100 m"),
        (
            "/nodes/0/translation",
            json!([1, 0, 0.01]),
            "inverse bind matrix",
        ),
        (
            "/skins/0/joints",
            json!([4, 2, 3, 0]),
            "inverse bind matrix",
        ),
    ] {
        let mut bad = fixture.clone();
        *bad.pointer_mut(path).unwrap() = replacement;
        refused(import(&bad, RECIPE), reason);
    }
    let mut extra = fixture;
    extra["nodes"].as_array_mut().unwrap().push(json!({}));
    refused(import(&extra, RECIPE), "one node per joint");
}

#[test]
fn rest_pose_must_be_an_exact_translation_with_consistent_inverse_binds() -> Result<()> {
    let fixture = Fixture::sheet();
    let start = fixture.data["bufferViews"][2]["byteOffset"]
        .as_u64()
        .unwrap() as usize;
    for (joint, pivot) in PIVOTS.into_iter().enumerate() {
        for (slot, actual) in inverse(pivot).into_iter().enumerate() {
            let offset = start + (joint * 16 + slot) * 4;
            let mut bad = fixture.clone();
            for value in [actual + 0.0001, f32::NAN, f32::INFINITY] {
                bad.floats(offset, &[value]);
                refused(bad.read(RECIPE), "inverse bind matrix");
            }
        }
    }
    // Only the three translation slots allow rounding noise.
    let mut close = fixture;
    close.floats(start + 12 * 4, &[-1. + 2. * f32::EPSILON]);
    close.read(RECIPE)?;
    close.floats(start + 3 * 4, &[f32::EPSILON]);
    refused(close.read(RECIPE), "inverse bind matrix");
    Ok(())
}

#[test]
fn every_joint_is_used_and_all_four_indices_are_safe_even_at_zero_weight() -> Result<()> {
    let fixture = Fixture::sheet();
    for vertex in 0..7 {
        for slot in 0..4 {
            let offset = STRIDE * vertex + 32 + 2 * slot;
            let mut bad = fixture.clone();
            bad.bin[offset..][..2].copy_from_slice(&4u16.to_le_bytes());
            refused(bad.read(RECIPE), "joint 4 out of range");
        }
    }
    for invalid in [
        [0., 0., 0., 0.],
        [f32::NAN, 1., 0., 0.],
        [f32::INFINITY, 0., 0., 0.],
        [1.01, -0.01, 0., 0.],
        [0.25, 0.25, 0.25, 0.25002],
        [0.25, 0.25, 0.25, 0.24998],
    ] {
        let mut bad = fixture.clone();
        bad.floats(STRIDE + 40, &invalid);
        refused(bad.read(RECIPE), "rig weights");
    }
    let mut close = fixture.clone();
    close.floats(STRIDE + 40, &[0.25, 0.25, 0.25, 0.250009]);
    let near = close.read(RECIPE)?;
    assert_eq!(near.weights[1][3], 0.250009);
    assert_ne!(near.mesh.revision, fixture.read(RECIPE)?.mesh.revision);
    // Two positive slots for joint 0, separated by an inactive copy.
    let mut bad = fixture.clone();
    bad.floats(40, &[0., 0.7, 0., 0.3]);
    refused(bad.read(RECIPE), "counted twice");
    let mut unused = fixture;
    unused.floats(STRIDE + 40, &[0., 0., 1., 0.]);
    unused.floats(4 * STRIDE + 40, &[0., 1., 0., 0.]);
    refused(unused.read(RECIPE), "joint 3 has no positive");
    Ok(())
}

#[test]
fn all_palette_sizes_accept_reversed_chains_with_no_dominance_requirement() -> Result<()> {
    let step = [0.1, -0.07, 0.02];
    for n in 2..=64usize {
        let pivots = (0..n)
            .rev()
            .map(|i| step.map(|v| (v * i as f64) as f32))
            .collect::<Vec<_>>();
        let mut nodes = vec![json!({"children":[1]})]; // origin
        for i in 1..n {
            let mut node = json!({"translation":step});
            if i + 1 < n {
                node["children"] = json!([i + 1]);
            }
            nodes.push(node);
        }
        nodes.push(json!({"mesh":0,"skin":0}));
        let mut rows = vec![];
        for i in 0..18 {
            let [u, v] = [[0., 0.], [1., 0.], [0., 1.]][i % 3];
            let x = 2. * (i / 3) as f32 + u;
            let ids = std::array::from_fn(|k| ((i * 4 + k) % n) as u16);
            let mut amounts = [0.; 4];
            amounts[..n.min(4)].fill(1. / n.min(4) as f32);
            rows.push(([x, v], [u, v], ids, amounts));
        }
        let mut f = Fixture::mesh(&rows, &(0..18).collect::<Vec<_>>(), &pivots);
        f.data["nodes"] = Value::Array(nodes);
        f.data["scenes"] = json!([{"nodes":[0,n]}]);
        f.data["skins"] = json!([{
            "skeleton":0,"joints":(0..n).rev().collect::<Vec<_>>(),"inverseBindMatrices":6
        }]);
        let skin = f.read(&format!("{RECIPE}parts 6\nscale 0.375\n"))?;
        assert_eq!(skin.inverse.len(), n);
        for (i, pivot) in pivots.into_iter().enumerate() {
            assert_eq!(skin.inverse[i], inverse(pivot.map(|v| v * 0.375)));
        }
        for (i, (_, _, ids, amounts)) in rows.into_iter().enumerate() {
            assert_eq!(skin.joints[i], ids);
            assert_eq!(skin.weights[i], amounts);
        }
    }
    Ok(())
}

#[test]
fn unsupported_animation_transforms_attributes_and_material_features_fail() {
    let data = Fixture::sheet().document();
    let primitive = "/meshes/0/primitives/0";
    let attributes = "/meshes/0/primitives/0/attributes";
    for (object, key, value, reason) in [
        ("", "animations", json!([]), "animations"),
        (
            "",
            "extensionsRequired",
            json!(["extra"]),
            "required extensions",
        ),
        ("", "cameras", json!([]), "cameras"),
        (
            "/asset",
            "extras",
            json!({"auteurTint":"roughness.r"}),
            "auteurTint",
        ),
        ("/nodes/2", "scale", json!([1, 1, 1]), "scale"),
        ("/nodes/4", "matrix", json!(inverse([0.; 3])), "matrix"),
        ("/nodes/0", "rotation", json!([0, 0, 0, 1]), "rotation"),
        ("/nodes/3", "mesh", json!(0), "mesh"),
        ("/nodes/1", "children", json!([2]), "children"),
        ("/nodes/1", "translation", json!([0, 0, 0]), "translation"),
        (primitive, "mode", json!(5), "TRIANGLES"),
        (primitive, "targets", json!([]), "TRIANGLES"),
        (attributes, "TANGENT", json!(0), "TANGENT"),
        (attributes, "JOINTS_1", json!(3), "JOINTS_1"),
        (attributes, "WEIGHTS_1", json!(4), "WEIGHTS_1"),
        (attributes, "TEXCOORD_1", json!(2), "TEXCOORD_1"),
        ("/materials/0", "doubleSided", json!(true), "single-sided"),
        ("/materials/0", "alphaMode", json!("BLEND"), "opaque"),
        (
            "/materials/0/normalTexture",
            "texCoord",
            json!(1),
            "TEXCOORD_0",
        ),
        ("/images/0", "uri", json!("../x.png"), "sibling"),
        (
            "/images/1",
            "uri",
            json!("data:image/png;base64,AAAA"),
            "invalid PNG",
        ),
        (
            "/images/2",
            "uri",
            json!("https://example.invalid/x.png"),
            "sibling",
        ),
    ] {
        let mut bad = data.clone();
        bad.pointer_mut(object).unwrap()[key] = value;
        refused(import(&bad, RECIPE), reason);
    }
    for (object, key, reason) in [
        (primitive, "indices", "indexed"),
        (primitive, "material", "material index"),
        (attributes, "JOINTS_0", "JOINTS_0"),
        (attributes, "WEIGHTS_0", "WEIGHTS_0"),
        (attributes, "TEXCOORD_0", "TEXCOORD_0"),
        ("/materials/0", "normalTexture", "normal map"),
        ("/skins/0", "inverseBindMatrices", "inverse bind matrices"),
        ("/skins/0", "skeleton", "skeleton root"),
        ("", "scenes", "one deform scene"),
    ] {
        let mut bad = data.clone();
        bad.pointer_mut(object)
            .unwrap()
            .as_object_mut()
            .unwrap()
            .remove(key)
            .unwrap();
        refused(import(&bad, RECIPE), reason);
    }
    let mut bad = data;
    bad["images"][1] = image([128, 128, 127]);
    refused(import(&bad, RECIPE), "invalid tangent-space normal");
}

#[test]
fn weighted_geometry_obeys_accessor_source_and_recipe_limits() {
    let fixture = Fixture::sheet();
    let data = fixture.document();
    for (object, key, value, reason) in [
        ("/asset", "version", json!("1.0"), "glTF 2.0"),
        (
            "/buffers/0",
            "uri",
            json!("sheet.bin"),
            "embedded glTF geometry",
        ),
        ("/buffers/0", "byteLength", json!(0), "buffer size"),
        (
            "/accessors/3",
            "componentType",
            json!(5126),
            "unsigned short",
        ),
        (
            "/accessors/4",
            "componentType",
            json!(5123),
            "float WEIGHTS_0",
        ),
        ("/accessors/3", "count", json!(6), "every vertex"),
        ("/accessors/4", "count", json!(6), "every vertex"),
        ("/accessors/3", "type", json!("VEC3"), "JOINTS_0"),
        ("/accessors/4", "sparse", json!({}), "dense"),
        ("/accessors/4", "normalized", json!(true), "dense"),
        ("/accessors/5", "count", json!(8), "triangle list"),
        ("/accessors/5", "count", json!(240001), "triangle budget"),
        ("/accessors/6", "count", json!(3), "each of 4 joints"),
        ("/accessors/6", "byteOffset", json!(2), "misaligned"),
        ("/bufferViews/0", "byteStride", json!(256), "byteStride"),
        (
            "/bufferViews/0",
            "byteLength",
            json!(7 * STRIDE - 1),
            "WEIGHTS_0",
        ),
        ("/bufferViews/1", "target", json!(34962), "target"),
        ("/bufferViews/2", "target", json!(34962), "non-vertex"),
        ("/bufferViews/2", "byteStride", json!(64), "non-vertex"),
        ("/bufferViews/2", "byteLength", json!(255), "reaches beyond"),
    ] {
        let mut bad = data.clone();
        bad.pointer_mut(object).unwrap()[key] = value;
        refused(import(&bad, RECIPE), reason);
    }
    for (line, reason) in [
        ("simplify yes", "without simplification"),
        ("lod 2 50", "cannot use lod"),
        ("longest 2", "uniform scale"),
        ("scale 0.009", "outside bounds"),
        ("scale 100.1", "outside bounds"),
        ("parts 0", "recipe parts"),
        ("parts 13", "recipe parts"),
        ("seed 999", "duplicate key"),
    ] {
        refused(import(&data, &format!("{RECIPE}{line}\n")), reason);
    }
    refused(import(&data, &" ".repeat(16385)), "byte limit");
    for (offset, value, reason) in [
        (0, 101., "model scale"),
        (12, f32::NAN, "unit vectors"),
        (24, f32::NAN, "finite TEXCOORD_0"),
        (24, 1., "degenerate TEXCOORD_0"),
    ] {
        let mut bad = fixture.clone();
        bad.floats(offset, &[value]);
        refused(bad.read(RECIPE), reason);
    }
    let mut reversed = fixture;
    reversed.bin.swap(7 * STRIDE, 7 * STRIDE + 2);
    refused(reversed.read(RECIPE), "winding");
}

#[test]
fn deforming_cloth_can_have_an_independent_visibility_map() -> Result<()> {
    let mut f = Fixture::sheet();
    f.data["images"]
        .as_array_mut()
        .unwrap()
        .push(image([71, 0, 0]));
    f.data["textures"]
        .as_array_mut()
        .unwrap()
        .push(json!({"source":3}));
    f.data["materials"][0]["occlusionTexture"] = json!({"index":3});
    let material = f.read(RECIPE)?.mesh.material.unwrap();
    let Some(crate::model::Occlusion::Separate(map)) = material.occlusion else {
        panic!("lost the cloth occlusion map")
    };
    assert_eq!(&*map.rgba, &[71, 0, 0, 255]);
    f.data["materials"][0]
        .as_object_mut()
        .unwrap()
        .remove("occlusionTexture");
    refused(f.read(RECIPE), "unused glTF textures");
    Ok(())
}

#[test]
fn shared_maps_and_views_are_valid_but_unreferenced_resources_fail() -> Result<()> {
    let mut f = Fixture::sheet();
    let colour = png([120, 47, 28]);
    f.data["bufferViews"].as_array_mut().unwrap().push(json!({
        "buffer":0,"byteOffset":f.bin.len(),"byteLength":colour.len()
    }));
    f.bin.extend(colour);
    f.data["images"][0] = json!({"bufferView":3,"mimeType":"image/png"});
    f.data["images"].as_array_mut().unwrap().pop();
    f.data["textures"] = json!([{"source":0,"sampler":0},{"source":1,"sampler":0}]);
    f.data["samplers"] = json!([{"minFilter":9729}]);
    f.data["materials"][0]["pbrMetallicRoughness"]["metallicRoughnessTexture"]["index"] = json!(0);
    let skin = crate::model::sharing_textures(|| f.read(RECIPE))?;
    let maps = skin.mesh.material.unwrap();
    assert_eq!(&*maps.colour.rgba, &[120, 47, 28, 255]);
    assert!(std::sync::Arc::ptr_eq(
        &maps.colour.rgba,
        &maps.roughness.rgba
    ));
    assert!(maps.colour.base_level_only && maps.normal.base_level_only);
    for (field, reason) in [
        ("materials", "one deform material"),
        ("accessors", "unused glTF accessors"),
        ("bufferViews", "unused glTF bufferViews"),
        ("textures", "unused glTF textures"),
        ("samplers", "unused glTF samplers"),
        ("images", "unused glTF images"),
    ] {
        let mut bad = f.document();
        bad[field].as_array_mut().unwrap().push(json!({}));
        refused(import(&bad, RECIPE), reason);
    }
    Ok(())
}

#[test]
fn public_import_tracks_sibling_png_bytes_and_keeps_other_importers_strict() -> Result<()> {
    use std::{fs, path::PathBuf};
    struct Scratch(PathBuf);
    impl Drop for Scratch {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }
    let dir = std::env::temp_dir().join(format!("auteur-deform-{}", std::process::id()));
    fs::create_dir(&dir)?;
    let _scratch = Scratch(dir.clone());
    let mut document = Fixture::sheet().document();
    document["images"][0] = json!({"uri":"cloth.png"});
    let file = "sheet.gltf";
    let recipe = dir.join("sheet.recipe");
    let colour = dir.join("cloth.png");
    fs::write(dir.join(file), serde_json::to_vec(&document)?)?;
    fs::write(&recipe, RECIPE)?;
    fs::write(&colour, png([210, 8, 24]))?;
    let a: crate::model::DeformMesh = crate::model::load_deform(&dir, file)?;
    assert_eq!(a.mesh.file, file);
    assert_eq!(a, load_deform(&dir, file)?);
    refused(load_deform(&dir, "../sheet.gltf"), "local relative asset");
    refused(load_deform(&dir, "sheet.glb"), "local .gltf");
    refused(crate::model::load(&dir, file), "static glTF");
    refused(crate::model::load_rig(&dir, file), "Hips root");
    fs::write(&colour, png([145, 10, 70]))?;
    let b = load_deform(&dir, file)?;
    assert_ne!(b.mesh.revision, a.mesh.revision);
    assert_ne!(b.mesh.material, a.mesh.material);
    assert_eq!(b.mesh.positions, a.mesh.positions);
    assert_eq!(b.inverse, a.inverse);
    fs::remove_file(colour)?;
    refused(load_deform(&dir, file), "cloth.png");
    fs::write(&recipe, format!("{RECIPE}parts 2\n"))?;
    refused(crate::model::load_rig(&dir, file), "one connected mesh");
    fs::remove_file(recipe)?;
    refused(load_deform(&dir, file), "sheet.recipe");
    Ok(())
}

#[test]
fn a_full_budget_open_grid_keeps_every_triangle_and_the_scaled_bind() -> Result<()> {
    let mut rows = vec![];
    let mut indices = vec![];
    for y in 0..=100 {
        for x in 0..=100 {
            let uv = [x as f32 / 100., y as f32 / 100.];
            let v = uv[1];
            rows.push((uv, uv, [0, 1, 0, 0], [1. - v, v, 0., 0.]));
            if y < 100 && x < 100 {
                let i = (y * 101 + x) as u16;
                indices.extend([i, i + 1, i + 101, i + 101, i + 1, i + 102]);
            }
        }
    }
    let mut f = Fixture::mesh(&rows, &indices, &[[0.; 3], [0., 1., 0.]]);
    f.data["nodes"] = json!([{"children":[1]},{"translation":[0,1,0]},{"mesh":0,"skin":0}]);
    f.data["scenes"] = json!([{"nodes":[0,2]}]);
    f.data["skins"] = json!([{"skeleton":0,"joints":[0,1],"inverseBindMatrices":6}]);
    let recipe = RECIPE.replace("triangles 12", "triangles 20000\nscale 100");
    let skin = f.read(&recipe)?;
    assert_eq!(skin.mesh.source_triangles, 20_000);
    assert_eq!(skin.mesh.indices.len(), 60_000);
    assert_eq!(skin.mesh.positions[10_200], [100., 100., 0.]);
    assert_eq!(skin.inverse[1][13], -100.);
    assert_eq!(skin.mesh.tangents.len(), skin.weights.len());
    refused(
        f.read(&recipe.replace("20000", "19999")),
        "triangle budget exceeded",
    );
    refused(
        f.read(&recipe.replace("20000", "20001")),
        "recipe triangle budget",
    );
    Ok(())
}
