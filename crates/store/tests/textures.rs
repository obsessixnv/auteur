//! A hand-built glTF independent of the model providers and renderer.
use kernel::{Input, Kernel, Shape};
use png::ColorType;
use rmcp::serde_json::{Value, json};
use std::{fs, path::PathBuf, sync::Arc};

#[path = "textures/decals.rs"]
mod decals;
#[path = "textures/detail.rs"]
mod detail;
#[path = "textures/occlusion.rs"]
mod occlusion;
#[path = "textures/opacity.rs"]
mod opacity;
#[path = "textures/panels.rs"]
mod panels;
#[path = "textures/projectors.rs"]
mod projectors;
#[path = "textures/stains.rs"]
mod stains;

const WORLD: &str = "1.body dynamic
1.shape fit
1.model art/flag.gltf
1.position 3 6 1
1.velocity 0.125 0 0
world.complete
";
const RECIPE: &str = "provider fixture\nprompt folded flag\nseed 78\ntriangles 2\n";
const COLOUR: [u8; 12] = [231, 15, 60, 12, 97, 33, 72, 131, 215, 83, 91, 67];
const PREFIX: usize = 4;
const STRIDE: usize = 36;

fn png(width: u32, height: u32, kind: ColorType, data: &[u8]) -> Vec<u8> {
    let mut bytes = vec![];
    let mut encoder = png::Encoder::new(&mut bytes, width, height);
    encoder.set_color(kind);
    let mut writer = encoder.write_header().unwrap();
    writer.write_image_data(data).unwrap();
    writer.finish().unwrap();
    bytes
}

struct Flag {
    dir: PathBuf,
    data: Value,
    bin: Vec<u8>,
}

impl Flag {
    fn new(name: &str) -> Self {
        let dir = PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join(format!("textures-{name}"));
        let art = dir.join("art");
        fs::create_dir_all(&art).unwrap();
        fs::write(dir.join("flag.world"), WORLD).unwrap();
        fs::write(dir.join("flag.director"), "").unwrap();
        fs::write(art.join("flag.recipe"), RECIPE).unwrap();
        fs::write(art.join("flag.png"), png(2, 2, ColorType::Rgb, &COLOUR)).unwrap();
        fs::write(
            art.join("finish.png"),
            png(1, 1, ColorType::Rgb, &[9, 134, 212]),
        )
        .unwrap();
        // Two triangles on a slope. UVs fold back on the second triangle,
        // so the two vertices on the diagonal each need both tangent signs.
        let mut bin = vec![255; PREFIX];
        let q = 1. / 5_f32.sqrt();
        for [x, y, z, u, v] in [
            [2., 3., 4., 0., 0.],
            [4., 3., 5., 1., 0.],
            [2., 4., 4., 0., 1.],
            [4., 4., 5., 0., 0.],
        ] {
            for f in [x, y, z, -q, 0., 2. * q, u, v, f32::NAN] {
                bin.extend(f.to_le_bytes());
            }
        }
        let indices = bin.len();
        for i in [0_u16, 1, 2, 2, 1, 3] {
            bin.extend(i.to_le_bytes());
        }
        let normal = bin.len();
        bin.extend(png(2, 1, ColorType::Rgb, &[128, 128, 255, 200, 128, 232]));
        let data = json!({
            "asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0]}],
            "nodes":[{"mesh":0,"scale":[2,3,1]}],
            "meshes":[{"primitives":[{"indices":3,"material":0,
                "attributes":{"POSITION":0,"NORMAL":1,"TEXCOORD_0":2}}]}],
            "buffers":[{"uri":"flag.bin","byteLength":bin.len()}],
            "bufferViews":[
                {"buffer":0,"byteOffset":PREFIX,"byteLength":4*STRIDE,"byteStride":STRIDE},
                {"buffer":0,"byteOffset":indices,"byteLength":normal-indices},
                {"buffer":0,"byteOffset":normal,"byteLength":bin.len()-normal}
            ],
            "accessors":[
                {"bufferView":0,"count":4,"type":"VEC3","componentType":5126,"min":[2,3,4],"max":[4,4,5]},
                {"bufferView":0,"count":4,"type":"VEC3","componentType":5126,"byteOffset":12},
                {"bufferView":0,"count":4,"type":"VEC2","componentType":5126,"byteOffset":24},
                {"bufferView":1,"count":6,"type":"SCALAR","componentType":5123}
            ],
            "images":[{"uri":"flag.png"},{"bufferView":2,"mimeType":"image/png"},{"uri":"finish.png"}],
            "textures":[{"source":0,"sampler":0},{"source":1},{"source":2}],
            "samplers":[{"wrapS":10497,"wrapT":10497}],
            "materials":[{"normalTexture":{"index":1},
                "pbrMetallicRoughness":{"baseColorTexture":{"index":0},
                    "metallicRoughnessTexture":{"index":2},
                    "baseColorFactor":[1,0.5,0.25,1],"roughnessFactor":0.75,"metallicFactor":0.5}}]
        });
        let flag = Self { dir, data, bin };
        flag.write();
        flag
    }

    fn write(&self) {
        fs::write(self.dir.join("art/flag.gltf"), self.data.to_string()).unwrap();
        fs::write(self.dir.join("art/flag.bin"), &self.bin).unwrap();
    }

    fn file(&self) -> PathBuf {
        self.dir.join("flag.world")
    }

    fn reject(&self, case: &str, reason: &str) {
        let err = store::load(&self.file()).expect_err(case).to_string();
        assert!(
            err.contains("1.model art/flag.gltf") && err.contains(reason),
            "{case}: expected {reason:?} with the model path, got {err}"
        );
        println!("{case} rejected: {reason}");
    }
}

#[test]
fn mirrored_seams_and_maps_survive_fitting_and_a_text_round_trip() {
    let flag = Flag::new("roundtrip");
    let source = WORLD.replace(
        "world.complete",
        "2.body static
2.shape ball 0.6
2.model art/flag.gltf
3.body static
3.shape fit
3.model art/flag.gltf
world.complete",
    );
    fs::write(flag.file(), source).unwrap();
    let world = store::load(&flag.file()).unwrap();
    let model = &world.models[&1];
    let original = &world.models[&2];
    assert!(Arc::ptr_eq(model, &world.models[&3]));
    assert_ne!(original.revision, model.revision);
    assert_eq!(original.bounds(), ([4., 9., 4.], [8., 12., 5.]));
    assert_eq!(original.fitted, None);
    assert_eq!(model.bounds(), ([-2., -1.5, -0.5], [2., 1.5, 0.5]));
    assert_eq!(model.fitted, Some([4., 3., 1.]));
    assert_eq!(world.scene.bodies[0].shape, Shape::Box([4., 3., 1.]));
    assert_eq!(world.scene.bodies[1].shape, Shape::Ball(0.6));
    assert_eq!(model.positions.len(), 6);
    assert_eq!(model.indices.len(), 6);
    let s = 1. / 17_f32.sqrt();
    let uv = [[0., 0.], [1., 0.], [0., 1.], [0., 1.], [1., 0.], [0., 0.]];
    for (corner, &index) in model.indices.iter().enumerate() {
        let i = index as usize;
        assert_eq!(model.uvs[i], uv[corner]);
        let expected = if corner < 3 {
            [4. * s, 0., s, -1.]
        } else {
            [0., -1., 0., 1.]
        };
        let tangent = model.tangents[i];
        for j in 0..4 {
            assert!(
                (tangent[j] - expected[j]).abs() < 1e-6,
                "corner {corner}: {tangent:?}"
            );
        }
    }
    for (left, right) in [(1, 4), (2, 3)] {
        let [a, b] = [left, right].map(|i| model.indices[i] as usize);
        assert_ne!(a, b);
        assert_eq!(model.positions[a], model.positions[b]);
        assert_eq!(model.normals[a], model.normals[b]);
    }
    let material = model.material.as_ref().unwrap();
    assert_eq!(
        material.colour.rgba.as_ref(),
        [
            231, 15, 60, 255, 12, 97, 33, 255, 72, 131, 215, 255, 83, 91, 67, 255
        ]
    );
    assert_eq!(
        material.normal.rgba.as_ref(),
        [128, 128, 255, 255, 200, 128, 232, 255]
    );
    assert_eq!(material.roughness.rgba.as_ref(), [9, 134, 212, 255]);
    assert_eq!(material.tint, [1., 0.5, 0.25]);
    assert_eq!(
        (material.roughness_factor, material.metallic_factor),
        (0.75, 0.5)
    );
    assert_eq!(original.material, model.material);
    let before_fit = original.material.as_ref().unwrap();
    assert!(Arc::ptr_eq(&before_fit.colour.rgba, &material.colour.rgba));
    assert!(Arc::ptr_eq(&before_fit.normal.rgba, &material.normal.rgba));
    let text = store::to_text(&world);
    assert!(text.contains("1.shape fit\n") && text.contains("3.shape fit\n"));
    assert_eq!(store::parse_in(&flag.dir, &text, "").unwrap(), world);
}

fn refused_sync(store: &mut store::Store, kernel: &mut Kernel, reasons: &[&str]) {
    let world = store.world().clone();
    let scene = kernel.structure().clone();
    let bodies = kernel.bodies();
    let tick = kernel.tick();
    let hash = kernel.state_hash();
    let err = store.sync(kernel).unwrap_err().to_string();
    assert!(
        reasons.iter().all(|s| err.contains(s)),
        "expected {reasons:?}, got {err}"
    );
    assert_eq!(*store.world(), world);
    assert_eq!(kernel.structure(), &scene);
    assert_eq!(kernel.bodies(), bodies);
    assert_eq!(kernel.tick(), tick);
    assert_eq!(kernel.state_hash(), hash);
    println!("sync rejected {reasons:?} at tick {tick}, unchanged hash {hash:016x}");
}

#[test]
fn spanning_meshes_require_a_known_end_and_an_ordered_interval() {
    let flag = Flag::new("span");
    let src = "1.body static
1.shape ball .1
2.body dynamic
2.shape box 1 1 1
3.mount 1
3.span 2 -.4 .9 0
3.end_slide x lift -z drop
3.sag drop
3.section .4 .8
3.model art/flag.gltf
value.drop .5
value.lift .1
world.complete";
    let a = store::parse_in(&flag.dir, src, "").unwrap();
    let span = a.lighting.mounts[&3].span.as_ref().unwrap();
    assert_eq!(span.section, [0.4, 0.8]);
    assert_eq!(span.target, 2);
    assert_eq!(span.offset, [-0.4, 0.9, 0.]);
    assert_eq!(span.slide.len(), 2);
    assert_eq!(span.slide[0].value, "lift");
    assert_eq!(span.slide[1].axis, [0., 0., -1.]);
    assert_eq!(
        store::parse_in(&flag.dir, &store::to_text(&a), "").unwrap(),
        a
    );
    for (field, replacement) in [
        ("3.span 2 -.4 .9 0", ""),
        ("3.span 2 -.4 .9 0\n3.end_slide x lift -z drop", ""),
        (
            "3.span 2 -.4 .9 0\n3.end_slide x lift -z drop\n3.sag drop\n3.section .4 .8",
            "3.end_slide x lift",
        ),
        ("end_slide x lift -z drop", "end_slide x lift y absent"),
        ("end_slide x lift -z drop", "end_slide v lift"),
        ("end_slide x lift -z drop", "end_slide x lift -z"),
        (
            "end_slide x lift -z drop",
            "end_slide x lift y lift z lift x drop",
        ),
        ("span 2", "span 3"),
        ("span 2", "span 91"),
        ("span 2", "span other"),
        ("-.4 .9 0", "-.4 .9"),
        ("-.4 .9 0", "-.4 .9 0 1"),
        ("sag drop", "sag missing"),
        ("sag drop", "rotate x drop"),
        (".4 .8", "0 1 2"),
        (".4 .8", "-1 0"),
        (".4 .8", "1 0"),
        (".4 .8", "0 0"),
        (".4 .8", ".4 1.1"),
        (".4 .8", "NaN 1"),
    ] {
        assert!(
            store::parse_in(&flag.dir, &src.replace(field, replacement), "").is_err(),
            "{replacement}"
        );
    }
}

#[test]
fn fading_emitters_have_separate_values_on_the_body_and_its_mount() {
    let flag = Flag::new("emission-fade");
    let input = format!(
        "1.emission 4 2 .3 mask\n1.additive on\n1.fade first\n2.mount 1\n2.model art/flag.gltf\n2.emission 4 2 .3 mask\n2.additive on\n2.fade other\nvalue.first 0.3\nvalue.other 1\n{WORLD}"
    );
    let fixed = "8.fixed 1.fade 1.additive 2.fade 2.additive\n";
    assert!(
        store::parse_in(&flag.dir, &input, fixed)
            .unwrap_err()
            .to_string()
            .contains("matching colour and finish maps")
    );
    fs::write(
        flag.dir.join("art/finish.png"),
        png(2, 2, ColorType::Rgb, &[9, 134, 212].repeat(4)),
    )
    .unwrap();
    let a = store::parse_in(&flag.dir, &input, fixed).unwrap();
    assert_eq!(a.lighting.fades[&1], "first");
    assert_eq!(a.lighting.fades[&2], "other");
    assert!(a.lighting.mounts[&2].appearance.finish.additive);
    assert_eq!(
        a,
        store::parse_in(&flag.dir, &store::to_text(&a), fixed).unwrap()
    );
    // Either surface can keep its opaque response as its glow recedes.
    let opaque = input
        .replace("1.additive on\n", "")
        .replace("2.additive on\n", "");
    let fixed = "9.fixed 1.fade 2.fade\n";
    let both = store::parse_in(&flag.dir, &opaque, fixed).unwrap();
    assert_eq!(a.lighting.fades, both.lighting.fades);
    assert!(!both.lighting.bodies[&1].finish.additive);
    assert!(!both.lighting.mounts[&2].appearance.finish.additive);
    assert_eq!(
        both,
        store::parse_in(&flag.dir, &store::to_text(&both), fixed).unwrap()
    );
    for bad in [
        input.replace("2.fade other", "2.fade wrong"),
        input.replace("1.fade first", "1.fade first other"),
        opaque.replace("1.emission 4 2 .3 mask\n", ""),
        opaque.replace("2.emission 4 2 .3 mask\n", ""),
        opaque.replace("1.fade first", "1.fade missing"),
        opaque.replace("2.fade other", "2.fade"),
    ] {
        assert!(store::parse_in(&flag.dir, &bad, "").is_err());
    }
}

#[test]
fn a_mounted_lamp_shares_the_world_shadow_budget() {
    let flag = Flag::new("shadow-lamp");
    let light = "light 1 .5 .25 1250 4 shadow .11";
    let src = format!("1.{light}\n2.mount 1\n2.model art/flag.gltf\n2.{light}\n{WORLD}");
    let locks = "7.fixed 1.light 2.light\n";
    let a = store::parse_in(&flag.dir, &src, locks).unwrap();
    assert_eq!(a.lighting.mounts[&2].appearance.shadow_near, Some(0.11));
    let b = store::parse_in(&flag.dir, &store::to_text(&a), locks).unwrap();
    assert_eq!(a, b);
    let more = format!("3.mount 1\n3.model art/flag.gltf\n3.{light}\n{src}");
    let err = store::parse_in(&flag.dir, &more, locks).unwrap_err();
    assert!(err.to_string().contains("at most two point lights"));
    store::parse_in(&flag.dir, &more.replacen(" shadow .11", "", 1), locks).unwrap();
}

#[test]
fn relief_and_its_scale_are_optional_per_copy_and_independent_of_fitting() {
    let flag = Flag::new("relief");
    let base = store::parse_in(&flag.dir, WORLD, "").unwrap();
    let src = format!("1.relief .009\n2.mount 1\n2.model art/flag.gltf\n2.relief .018\n{WORLD}");
    let a = store::parse_in(&flag.dir, &src, "7.fixed 1.relief 2.relief\n").unwrap();
    assert_eq!(a.scene, base.scene);
    assert_eq!(a.lighting.bodies[&1].finish.relief, Some(0.009));
    let b = store::parse_in(
        &flag.dir,
        &store::to_text(&a),
        "7.fixed 1.relief 2.relief\n",
    )
    .unwrap();
    assert_eq!(a, b);
    for bad in [
        "0",
        ".051",
        "-1",
        "NaN",
        "1 0",
        ".01\n1.unlit on",
        ".01\n1.emission 1 1 1\n1.additive on",
        ".01\n1.relief .02",
    ] {
        assert!(
            store::parse_in(&flag.dir, &src.replace(".009", bad), "").is_err(),
            "{bad}"
        );
    }
}

#[test]
fn mounted_meshes_share_art_without_adding_a_body_or_collider() {
    let flag = Flag::new("mounted");
    let base = "1.body dynamic\n1.shape box 1 1 2\nvalue.spin 0\nvalue.lift .1\nvalue.visible 1\nworld.complete\n";
    let src = format!(
        "3.mount 1
3.position -.4 -.1 .5
3.slide y lift
3.rotate -y lift x spin
3.model art/flag.gltf
3.emission 1 2 3
3.show visible
2.model art/flag.gltf
2.mount 1
{base}"
    );
    fs::write(flag.file(), &src).unwrap();
    let (a, paths) = store::package::load_with_files(&flag.file()).unwrap();
    assert!(paths.contains(&PathBuf::from("art/flag.png")));
    assert_eq!(a.scene, store::parse(base).unwrap().scene);
    assert!(a.models.is_empty());
    let m = &a.lighting.mounts;
    assert!(Arc::ptr_eq(&m[&2].model, &m[&3].model));
    assert_eq!(m[&3].rotate[0].axis, [0., -1., 0.]);
    assert_eq!(
        store::parse_in(&flag.dir, &store::to_text(&a), "").unwrap(),
        a
    );
    for (field, replacement) in [
        ("3.mount 1", "3.mount 2"),
        ("3.mount 1", "3.mount 99"),
        ("y lift", "w lift"),
        ("y lift", "y missing"),
        ("x spin", "x"),
        ("x spin", "x spin y spin z spin"),
        ("3.show visible", "3.show gone"),
        ("3.emission 1 2 3", "3.emission 1 2 3 mask"),
        ("3.model art/flag.gltf", ""),
        ("2.mount 1", "2.mount 1\n2.shape box 1 2 3"),
    ] {
        assert!(
            store::parse_in(&flag.dir, &src.replace(field, replacement), "").is_err(),
            "{replacement}"
        );
    }
    let director = flag.dir.join("flag.director");
    fs::write(&director, "76.fixed 3.model 3.slide 3.rotate\n").unwrap();
    let mut store = store::Store::open(&flag.file()).unwrap();
    let mut k = Kernel::new(&a.scene);
    k.step(Input::default());
    fs::write(flag.file(), src.replace("x spin", "-x spin")).unwrap();
    refused_sync(&mut store, &mut k, &["3.rotate", "fixed by 76"]);
    fs::write(flag.file(), src).unwrap();
    let mut changed = COLOUR;
    changed[0] -= 2;
    fs::write(
        flag.dir.join("art/flag.png"),
        png(2, 2, ColorType::Rgb, &changed),
    )
    .unwrap();
    refused_sync(&mut store, &mut k, &["3.model", "fixed by 76"]);
}

#[test]
fn distant_art_is_packaged_fixed_and_independent_of_physics() {
    let flag = Flag::new("sky");
    let sky = flag.dir.join("art/dawn.png");
    let paint = |colour: &[u8]| fs::write(&sky, png(2, 2, ColorType::Rgb, colour)).unwrap();
    paint(&COLOUR);
    let base = store::load(&flag.file()).unwrap();
    let text = format!("world.horizon art/dawn.png 180 .8 -35\n{WORLD}");
    fs::write(flag.file(), &text).unwrap();
    let (a, paths) = store::package::load_with_files(&flag.file()).unwrap();
    assert!(paths.contains(&PathBuf::from("art/dawn.png")));
    assert_eq!(a.scene, base.scene);
    assert_eq!(store::changes(&base, &a)[0].key, "world.horizon");
    assert_eq!(
        store::parse_in(&flag.dir, &store::to_text(&a), "").unwrap(),
        a
    );
    let mut store = store::Store::open(&flag.file()).unwrap();
    let mut kernel = Kernel::new(&a.scene);
    kernel.step(Input::default());
    let hash = kernel.state_hash();
    let mut changed = COLOUR;
    changed[5] += 1;
    paint(&changed);
    let diff = store.sync(&mut kernel).unwrap();
    assert_eq!(diff.len(), 1);
    assert_eq!(diff[0].key, "world.horizon");
    assert_ne!(diff[0].old, diff[0].new);
    assert_eq!(kernel.state_hash(), hash);
    fs::write(flag.dir.join("flag.director"), "73.fixed world.horizon\n").unwrap();
    let mut store = store::Store::open(&flag.file()).unwrap();
    paint(&COLOUR);
    refused_sync(&mut store, &mut kernel, &["world.horizon", "fixed by 73"]);
    fs::write(&sky, b"broken").unwrap();
    fs::write(flag.file(), text.replace("3 6 1", "3 12 1")).unwrap();
    refused_sync(&mut store, &mut kernel, &["world.horizon", "invalid PNG"]);
}

#[test]
fn a_sky_inset_preserves_alpha_and_tracks_its_pixels_in_the_panorama() {
    let flag = Flag::new("sky-detail");
    let sky = flag.dir.join("art/moon.png");
    let paint = |a| fs::write(&sky, png(1, 1, ColorType::Rgba, &[200, 222, 230, a])).unwrap();
    paint(117);
    let base = store::load(&flag.file()).unwrap();
    let spec = "art/flag.png 360 0.6 -30 blend 7 detail art/moon.png 35 17 10";
    fs::write(flag.file(), format!("world.horizon {spec}\n{WORLD}")).unwrap();
    let (a, paths) = store::package::load_with_files(&flag.file()).unwrap();
    let patch = a
        .lighting
        .horizon
        .as_ref()
        .unwrap()
        .detail
        .as_ref()
        .unwrap();
    assert_eq!(patch.texture.rgba[3], 117);
    assert_eq!(patch.angles, [35., 17., 10.]);
    assert!(paths.contains(&PathBuf::from("art/moon.png")));
    assert_eq!(base.scene, a.scene);
    assert_eq!(
        store::parse_in(&flag.dir, &store::to_text(&a), "").unwrap(),
        a
    );
    let mut store = store::Store::open(&flag.file()).unwrap();
    let mut k = Kernel::new(&a.scene);
    k.step(Input::default());
    let hash = k.state_hash();
    paint(92);
    let changes = store.sync(&mut k).unwrap();
    assert_eq!(changes.len(), 1);
    assert_eq!(changes[0].key, "world.horizon");
    assert_ne!(changes[0].old, changes[0].new);
    assert_eq!(k.state_hash(), hash);
    fs::write(flag.dir.join("flag.director"), "74.fixed world.horizon\n").unwrap();
    let mut fixed = store::Store::open(&flag.file()).unwrap();
    paint(117);
    refused_sync(&mut fixed, &mut k, &["world.horizon", "fixed by 74"]);
    fs::write(sky, b"bad").unwrap();
    refused_sync(
        &mut fixed,
        &mut k,
        &["world.horizon", "invalid sky detail PNG"],
    );
}

#[test]
fn a_detail_has_one_local_image_and_three_bounded_angles() {
    let flag = Flag::new("sky-angle");
    let load = |s: &str| {
        store::parse_in(
            &flag.dir,
            &format!("world.horizon art/flag.png 180 0.6 0 detail {s}\n{WORLD}"),
            "",
        )
    };
    for good in ["art/flag.png -360 -90 120", "art/flag.png 360 90 1"] {
        assert!(load(good).is_ok());
    }
    for bad in [
        "",
        "art/flag.png 0 2",
        "art/flag.png 0 0 -3",
        "art/flag.png 361 0 3",
        "art/flag.png 0 0 121",
        "art/flag.png 0 -91 6",
        "art/flag.png 0 NaN 3",
        "art/flag.png 0 0 inf",
        "art/flag.png 0 0 2 detail art/flag.png 0 0 3",
        "art/flag.png 0 0 2 blend 5",
        "../flag.png 0 0 3",
        "art/flag.gltf 0 0 3",
    ] {
        assert!(load(bad).is_err(), "{bad}");
    }
}

#[test]
fn a_panorama_needs_a_local_still_png_and_bounded_projection() {
    let flag = Flag::new("projection");
    let load =
        |spec: &str| store::parse_in(&flag.dir, &format!("world.horizon {spec}\n{WORLD}"), "");
    let sharp = load("art/flag.png 360 0 360").unwrap();
    let soft = load("art/flag.png 360 0 360 blend 7.5").unwrap();
    assert_eq!(sharp.lighting.horizon.as_ref().unwrap().blend, 0.);
    assert_eq!(soft.lighting.horizon.as_ref().unwrap().blend, 7.5);
    let diff = store::changes(&sharp, &soft);
    assert_eq!(diff.len(), 1);
    assert_eq!(diff[0].key, "world.horizon");
    assert!(
        load("art/flag.png 360 0 360")
            .unwrap()
            .lighting
            .horizon
            .unwrap()
            .full
    );
    for spec in [
        "../flag.png 360 .5 0",
        "art/not-present.png 360 .5 0",
        "art/flag.gltf 360 .5 0",
        "art/flag.png 200 .5 0",
        "art/flag.png 180 -.1 0",
        "art/flag.png 180 1.1 0",
        "art/flag.png 180 .5 NaN",
        "art/flag.png 180 NaN 0",
        "art/flag.png 360 .5 -361",
        "art/flag.png 360 .5",
        "art/flag.png 360 .5 0 extra",
        "art/flag.png 180 .5 0 blend 4",
        "art/flag.png 360 .5 0 blend 1 4",
        "art/flag.png 360 .5 0 blend",
        "art/flag.png 360 .5 0 blend 0",
        "art/flag.png 360 .5 0 blend -2",
        "art/flag.png 360 .5 0 blend NaN",
        "art/flag.png 360 .5 0 blend 30.1",
        "art/flag.png 180 .5 0\nworld.horizon art/flag.png 360 .5 0",
    ] {
        assert!(load(spec).is_err(), "{spec}");
    }
}

#[test]
fn fixed_looks_protect_external_pixels_and_a_bad_map_vetoes_a_pose_edit() {
    let flag = Flag::new("live");
    let director = flag.dir.join("flag.director");
    fs::write(&director, "71.fixed 1.model\n").unwrap();
    let mut store = store::Store::open(&flag.file()).unwrap();
    let mut kernel = Kernel::new(&store.world().scene);
    for _ in 0..15 {
        kernel.step(Input::default());
    }
    assert_ne!(kernel.bodies()[0].position, [3., 6., 1.]);
    fs::write(director, "").unwrap();
    fs::write(flag.file(), WORLD.replace("3 6 1", "3 12 1")).unwrap();
    let paint = flag.dir.join("art/flag.png");
    fs::write(&paint, b"broken").unwrap();
    refused_sync(&mut store, &mut kernel, &["colour map", "invalid PNG"]);
    fs::write(flag.file(), WORLD).unwrap();
    let mut changed = COLOUR;
    changed[11] += 1;
    fs::write(&paint, png(2, 2, ColorType::Rgb, &changed)).unwrap();
    refused_sync(&mut store, &mut kernel, &["1.model", "fixed by 71"]);
    fs::write(&paint, png(2, 2, ColorType::Rgb, &COLOUR)).unwrap();
    assert!(store.sync(&mut kernel).unwrap().is_empty());
}

#[test]
fn fixed_shape_allows_repainting_but_protects_the_box_behind_fit() {
    let mut flag = Flag::new("shape");
    fs::write(flag.dir.join("flag.director"), "72.fixed 1.shape\n").unwrap();
    let mut store = store::Store::open(&flag.file()).unwrap();
    let mut kernel = Kernel::new(&store.world().scene);
    kernel.step(Input::default());
    let hash = kernel.state_hash();
    let revision = store.world().models[&1].revision;
    fs::write(
        flag.dir.join("art/finish.png"),
        png(1, 1, ColorType::Rgb, &[9, 133, 212]),
    )
    .unwrap();
    let changes = store.sync(&mut kernel).unwrap();
    assert_eq!(changes.len(), 1);
    assert_eq!(changes[0].key, "1.model");
    let repainted = &store.world().models[&1];
    assert_ne!(repainted.revision, revision);
    assert_eq!(repainted.material.as_ref().unwrap().roughness.rgba[1], 133);
    assert_eq!(kernel.state_hash(), hash);
    let before = store.world().clone();
    flag.data["nodes"][0]["scale"][0] = json!(3);
    flag.write();
    let after = store::load(&flag.file()).unwrap();
    assert_eq!(store::to_text(&after), store::to_text(&before));
    assert_eq!(after.scene.bodies[0].shape, Shape::Box([6., 3., 1.]));
    let changes = store::changes(&before, &after);
    assert_eq!(changes.len(), 2);
    let size = changes.iter().find(|c| c.key == "1.shape").unwrap();
    assert_eq!(size.old.as_deref(), Some("fit (box 4 3 1)"));
    assert_eq!(size.new.as_deref(), Some("fit (box 6 3 1)"));
    assert!(changes.iter().any(|c| c.key == "1.model"));
    refused_sync(&mut store, &mut kernel, &["1.shape", "fixed by 72"]);
}

#[test]
fn longest_side_updates_the_live_collider_and_keeps_the_moving_pose() {
    let flag = Flag::new("metres");
    let mut store = store::Store::open(&flag.file()).unwrap();
    let mut kernel = Kernel::new(&store.world().scene);
    kernel.step(Input::default());
    let bodies = kernel.bodies();
    let recipe = flag.dir.join("art/flag.recipe");
    fs::write(&recipe, format!("{RECIPE}longest 2\n")).unwrap();
    assert_eq!(store.sync(&mut kernel).unwrap().len(), 2);
    assert_eq!(kernel.bodies(), bodies);
    assert_eq!(
        kernel.structure().bodies[0].shape,
        Shape::Box([2., 1.5, 0.5])
    );
    assert_eq!(
        store.world().models[&1].bounds(),
        ([-1., -0.75, -0.25], [1., 0.75, 0.25])
    );
    fs::write(recipe, format!("{RECIPE}longest 2\nscale 2\n")).unwrap();
    refused_sync(&mut store, &mut kernel, &["longest", "scale"]);
}

#[test]
fn an_impossible_budget_preserves_the_world_and_cannot_mask_bad_sources() {
    let flag = Flag::new("budget");
    let mut store = store::Store::open(&flag.file()).unwrap();
    let mut kernel = Kernel::new(&store.world().scene);
    kernel.step(Input::default());
    let recipe = flag.dir.join("art/flag.recipe");
    let one = RECIPE.replace("triangles 2", "triangles 1");
    fs::write(&recipe, &one).unwrap();
    refused_sync(
        &mut store,
        &mut kernel,
        &["triangle budget exceeded", "limit 1"],
    );
    fs::write(&recipe, format!("{one}simplify yes\n")).unwrap();
    refused_sync(
        &mut store,
        &mut kernel,
        &["cannot safely simplify", "stopped at 2"],
    );
    let mut bad = flag.bin.clone();
    let uv = PREFIX + 2 * STRIDE + 24;
    bad[uv..uv + 8].fill(0);
    fs::write(flag.dir.join("art/flag.bin"), bad).unwrap();
    refused_sync(
        &mut store,
        &mut kernel,
        &["triangle 0", "degenerate TEXCOORD_0"],
    );
    flag.write();
    let finish = flag.dir.join("art/finish.png");
    let saved = fs::read(&finish).unwrap();
    fs::remove_file(&finish).unwrap();
    refused_sync(&mut store, &mut kernel, &["roughness map", "cannot open"]);
    fs::write(finish, saved).unwrap();
    fs::write(recipe, RECIPE).unwrap();
    assert!(store.sync(&mut kernel).unwrap().is_empty());
}

#[test]
fn malformed_materials_accessors_and_paths_name_the_offending_model() {
    let flag = Flag::new("fields");
    let primitive = "/meshes/0/primitives/0";
    let attrs = "/meshes/0/primitives/0/attributes";
    let mat = "/materials/0";
    let pbr = "/materials/0/pbrMetallicRoughness";
    let normal = "/materials/0/normalTexture";
    let uv = "/accessors/2";
    let view = "/bufferViews/2";
    let image = "/images/0";
    let sampler = "/samplers/0";
    let missing = Value::Null;
    for (object, key, value, reason) in [
        (
            primitive,
            "material",
            missing.clone(),
            "needs its material index",
        ),
        (attrs, "NORMAL", missing.clone(), "missing normals"),
        (attrs, "TEXCOORD_0", missing.clone(), "needs TEXCOORD_0"),
        (
            mat,
            "normalTexture",
            missing.clone(),
            "normal map: missing texture",
        ),
        (
            pbr,
            "baseColorTexture",
            missing.clone(),
            "colour map: missing texture",
        ),
        (
            pbr,
            "metallicRoughnessTexture",
            missing,
            "roughness map: missing texture",
        ),
        (mat, "alphaMode", json!("BLEND"), "opaque single-sided"),
        (mat, "doubleSided", json!(true), "opaque single-sided"),
        (pbr, "baseColorFactor", json!([1, 1, 1, 0]), "opaque alpha"),
        (pbr, "roughnessFactor", json!(-0.1), "factor outside"),
        (pbr, "metallicFactor", json!(1.1), "factor outside"),
        (normal, "scale", json!(2), "normal map scale 1"),
        (normal, "texCoord", json!(1), "untransformed TEXCOORD_0"),
        (
            normal,
            "index",
            json!(4),
            "normal map: invalid glTF texture source",
        ),
        (
            normal,
            "extensions",
            json!({"KHR_texture_transform":{}}),
            "untransformed TEXCOORD_0",
        ),
        (uv, "count", json!(3), "one finite TEXCOORD_0"),
        (uv, "byteOffset", json!(25), "misaligned glTF accessor"),
        (uv, "byteOffset", json!(32), "beyond its buffer view"),
        (uv, "componentType", json!(5123), "unsupported glTF VEC2"),
        (view, "byteOffset", json!(usize::MAX), "outside glTF buffer"),
        (view, "byteLength", json!(usize::MAX), "outside glTF buffer"),
        (view, "byteStride", json!(4), "invalid PNG buffer view"),
        (image, "bufferView", json!(2), "one local PNG source"),
        (image, "mimeType", json!("image/jpeg"), "image/png texture"),
        (
            image,
            "uri",
            json!("data:image/png;base64,AB=="),
            "invalid base64",
        ),
        (
            image,
            "uri",
            json!("https://example.invalid/map.png"),
            "sibling .png",
        ),
        (image, "uri", json!("../flag.png"), "sibling .png"),
        (image, "uri", json!(r"..\flag.png"), "sibling .png"),
        (image, "uri", json!("..%2fflag.png"), "sibling .png"),
        (sampler, "wrapT", json!(33071), "repeat sampler"),
        (sampler, "magFilter", json!(9728), "linear texture filters"),
        (sampler, "minFilter", json!(9987), "linear texture filters"),
    ] {
        let mut data = flag.data.clone();
        let fields = data.pointer_mut(object).unwrap().as_object_mut().unwrap();
        let case = if value.is_null() {
            format!("remove {object}/{key}")
        } else {
            format!("{object}/{key} = {value}")
        };
        if value.is_null() {
            assert!(fields.remove(key).is_some());
        } else {
            fields.insert(key.into(), value);
        }
        fs::write(flag.dir.join("art/flag.gltf"), data.to_string()).unwrap();
        flag.reject(&case, reason);
    }
}

#[test]
fn invalid_geometry_or_uvs_cannot_reach_tangent_generation() {
    let flag = Flag::new("vertices");
    let cases: [(&str, usize, &[f32], &str); 6] = [
        ("duplicate", 0, &[2., 3., 4.], "repeated vertices"),
        ("collinear", 0, &[3., 3., 4.5], "collinear vertices"),
        ("nonfinite", 24, &[f32::NAN], "one finite TEXCOORD_0"),
        ("overflow", 24, &[-65537.], "one finite TEXCOORD_0"),
        ("zero area", 24, &[0.5, 0.], "degenerate TEXCOORD_0"),
        ("tiny area", 24, &[0., 1e-16], "degenerate TEXCOORD_0"),
    ];
    for (case, field, values, reason) in cases {
        let mut bytes = flag.bin.clone();
        let offset = PREFIX + 2 * STRIDE + field;
        for (out, value) in bytes[offset..]
            .as_chunks_mut::<4>()
            .0
            .iter_mut()
            .zip(values)
        {
            out.copy_from_slice(&value.to_le_bytes());
        }
        fs::write(flag.dir.join("art/flag.bin"), bytes).unwrap();
        flag.reject(case, reason);
    }
    let mut flat = flag.bin.clone();
    for i in 0..4 {
        let start = PREFIX + i * STRIDE + 8;
        for (out, f) in flat[start..]
            .as_chunks_mut::<4>()
            .0
            .iter_mut()
            .zip([4_f32, 0., 0., 1.])
        {
            out.copy_from_slice(&f.to_le_bytes());
        }
    }
    fs::write(flag.dir.join("art/flag.bin"), flat).unwrap();
    flag.reject("zero thickness", "shape fit needs a solid model");
    let missing = WORLD.replace("1.model art/flag.gltf\n", "");
    let err = store::parse_in(&flag.dir, &missing, "")
        .unwrap_err()
        .to_string();
    assert!(err.contains("1.shape fit requires 1.model"), "{err}");
}

#[test]
fn corrupt_missing_and_over_budget_images_are_not_silently_substituted() {
    let mut flag = Flag::new("images");
    let path = flag.dir.join("art/flag.png");
    let valid = fs::read(&path).unwrap();
    fs::remove_file(&path).unwrap();
    flag.reject("missing file", "colour map: cannot open");
    let mut crc = valid.clone();
    // The last four bytes before IEND are the checksum of IDAT.
    crc[valid.len() - 13] ^= 1;
    let mut animated = vec![];
    let mut encoder = png::Encoder::new(&mut animated, 1, 1);
    encoder.set_animated(2, 0).unwrap();
    let mut writer = encoder.write_header().unwrap();
    writer.write_image_data(&[0]).unwrap();
    writer.write_image_data(&[255]).unwrap();
    writer.finish().unwrap();
    for (case, bytes, reason) in [
        ("IDAT checksum", crc, "colour map: invalid PNG"),
        ("animated", animated, "requires a still PNG"),
        (
            "missing IEND",
            valid[..valid.len() - 12].to_vec(),
            "colour map: invalid PNG",
        ),
        (
            "width limit",
            png(4097, 1, ColorType::Grayscale, &[0; 4097]),
            "4097x1 exceeds",
        ),
        (
            "pixel limit",
            png(2049, 2048, ColorType::Grayscale, &vec![0; 2049 * 2048]),
            "2049x2048 exceeds",
        ),
    ] {
        fs::write(&path, bytes).unwrap();
        flag.reject(case, reason);
    }
    fs::write(&path, valid).unwrap();
    flag.data["images"][1] = json!({"uri":"bump.png"});
    flag.write();
    let bump = flag.dir.join("art/bump.png");
    for (case, pixel) in [
        ("zero", [128, 128, 128]),
        ("inverted", [128, 128, 0]),
        ("too long", [255, 255, 255]),
    ] {
        fs::write(&bump, png(1, 1, ColorType::Rgb, &pixel)).unwrap();
        flag.reject(case, "invalid tangent-space normal");
    }
    fs::write(&bump, png(1, 1, ColorType::Rgb, &[128, 128, 255])).unwrap();
    store::load(&flag.file()).unwrap();
}

#[test]
fn omitted_factors_leave_the_maps_at_full_strength() {
    let mut flag = Flag::new("defaults");
    let pbr = flag.data["materials"][0]["pbrMetallicRoughness"]
        .as_object_mut()
        .unwrap();
    for field in ["baseColorFactor", "roughnessFactor", "metallicFactor"] {
        assert!(pbr.remove(field).is_some());
    }
    flag.data["samplers"][0] = json!({"minFilter":9729,"magFilter":9729});
    flag.write();
    fs::write(
        flag.dir.join("art/flag.png"),
        png(4096, 1, ColorType::Grayscale, &[89; 4096]),
    )
    .unwrap();
    let world = store::load(&flag.file()).unwrap();
    let paint = world.models[&1].material.as_ref().unwrap();
    assert_eq!(paint.tint, [1.; 3]);
    assert_eq!((paint.roughness_factor, paint.metallic_factor), (1., 1.));
    assert_eq!((paint.colour.width, paint.colour.height), (4096, 1));
    assert_eq!(paint.colour.rgba.as_ref(), [89, 89, 89, 255].repeat(4096));
}

#[test]
fn explicit_linear_minification_applies_only_to_the_maps_that_request_it() {
    let mut flag = Flag::new("minification");
    let original = store::load(&flag.file()).unwrap();
    let hash = Kernel::new(&original.scene).state_hash();
    let mut revisions = std::collections::BTreeSet::new();
    flag.data["samplers"] = json!([{"wrapS":10497},{"magFilter":9729},{"minFilter":9729}]);
    for mask in 0..64 {
        // Each map can omit the sampler, specify only wrapping or magnification,
        // or request linear minification without mipmaps.
        let mut single = [false; 3];
        for (i, one) in single.iter_mut().enumerate() {
            let option = (mask >> (i * 2)) & 3;
            let mut texture = json!({"source":i});
            if option != 0 {
                texture["sampler"] = json!(option - 1);
            }
            flag.data["textures"][i] = texture;
            *one = option == 3;
        }
        flag.write();
        let world = store::load(&flag.file()).unwrap();
        let model = &world.models[&1];
        let paint = model.material.as_ref().unwrap();
        assert_eq!(
            [&paint.colour, &paint.normal, &paint.roughness].map(|map| map.base_level_only),
            single,
            "choice {mask}"
        );
        assert!(revisions.insert(model.revision));
        assert_eq!(Kernel::new(&world.scene).state_hash(), hash);
    }
    assert_eq!(revisions.len(), 64);
}

#[test]
fn shared_images_still_check_references_samplers_and_replacements() {
    use std::sync::Arc;
    let mut flag = Flag::new("shared");
    let path = flag.file();
    let load = || store::package::load_with_files(&path).unwrap();
    let first = store::model::sharing_textures(|| {
        let (original, names) = load();
        let texture = &original.models[&1].material.as_ref().unwrap().colour;
        assert!(!texture.base_level_only);
        flag.data["samplers"][0]["minFilter"] = json!(9729);
        flag.write();
        let (second, repeated) = store::model::sharing_textures(load);
        let other = &second.models[&1].material.as_ref().unwrap().colour;
        assert_eq!(names, repeated);
        assert!(other.base_level_only);
        assert!(Arc::ptr_eq(&texture.rgba, &other.rgba));

        let external = flag.dir.join("art/flag.png");
        fs::write(&external, b"broken").unwrap();
        assert!(store::package::load_with_files(&path).is_err());
        let mut changed = COLOUR;
        changed[11] += 1;
        fs::write(&external, png(2, 2, ColorType::Rgb, &changed)).unwrap();
        let (repainted, _) = load();
        assert_ne!(second.models[&1].revision, repainted.models[&1].revision);
        assert_ne!(
            texture.rgba,
            repainted.models[&1].material.as_ref().unwrap().colour.rgba
        );
        fs::write(&external, png(2, 2, ColorType::Rgb, &COLOUR)).unwrap();
        texture.rgba.clone()
    });
    let (fresh, _) = store::model::sharing_textures(load);
    let next = &fresh.models[&1].material.as_ref().unwrap().colour.rgba;
    assert_eq!(&first, next);
    assert!(!Arc::ptr_eq(&first, next));
}

#[test]
fn shared_models_replay_every_dependency_in_the_next_package_inventory() {
    let flag = Flag::new("batch");
    let later = flag.dir.join("later.world");
    fs::write(&later, WORLD).unwrap();
    // Load the unfitted mesh first, so every dependency is already in
    // this world's inventory by the time the fitted version is imported.
    let both = format!("0.body static\n0.shape ball 1\n0.model art/flag.gltf\n{WORLD}");
    fs::write(flag.file(), both).unwrap();
    let expected = store::package::load_with_files(&later).unwrap();
    store::package::campaign(|batch| {
        let (first, _) = batch.load_with_files(&flag.file()).unwrap();
        let (world, files) = batch.load_with_files(&later).unwrap();
        assert_eq!(files, expected.1);
        assert_eq!(world, expected.0);
        let mesh = &world.models[&1];
        assert!(!Arc::ptr_eq(mesh, &first.models[&0]));
        assert!(Arc::ptr_eq(mesh, &first.models[&1]));

        // The entire dependency chain still undergoes package path checks.
        fs::remove_file(flag.dir.join("art/flag.png")).unwrap();
        let err = batch.load_with_files(&later).unwrap_err().to_string();
        assert!(err.contains("flag.png"), "{err}");
    });
}

#[test]
fn campaign_workers_keep_exact_maps_inventory_and_authored_error_order() {
    campaign_import("workers", 16);
    campaign_import("district", 137);
}

fn campaign_import(name: &str, count: usize) {
    let flag = Flag::new(name);
    let art = flag.dir.join("art");
    let mut text = String::new();
    for i in 1..=count {
        let fit = if i % 2 == 0 { "fit" } else { "ball 1" };
        text.push_str(&format!(
            "{i}.body static\n{i}.shape {fit}\n{i}.model art/m{i}.gltf\n"
        ));
        fs::write(art.join(format!("m{i}.recipe")), RECIPE).unwrap();
        let mut gltf = flag.data.clone();
        if i % 3 == 0 {
            gltf["samplers"][0]["minFilter"] = json!(9729);
        }
        fs::write(art.join(format!("m{i}.gltf")), gltf.to_string()).unwrap();
    }
    text.push_str("world.complete\n");
    fs::write(flag.file(), &text).unwrap();
    let later = flag.dir.join("later.world");
    fs::write(&later, &text).unwrap();
    let expected = store::package::load_with_files(&flag.file()).unwrap();
    let next = store::package::load_with_files(&later).unwrap();
    let local = store::load(&flag.file()).unwrap();
    assert_eq!(local, expected.0);
    let flat = &local.models[&1].material.as_ref().unwrap().colour;
    for model in local.models.values() {
        let rgba = &model.material.as_ref().unwrap().colour.rgba;
        assert!(Arc::ptr_eq(&flat.rgba, rgba));
    }
    store::package::campaign(|batch| {
        let first = batch.load_with_files(&flag.file()).unwrap();
        let second = batch.load_with_files(&later).unwrap();
        assert_eq!(first, expected);
        assert_eq!(second, next);
        let pixels = &first.0.models[&1].material.as_ref().unwrap().colour.rgba;
        for (i, model) in &first.0.models {
            let colour = &model.material.as_ref().unwrap().colour;
            assert_eq!(colour.base_level_only, i % 3 == 0);
            assert!(Arc::ptr_eq(&colour.rgba, pixels));
            assert!(Arc::ptr_eq(model, &second.0.models[i]));
        }
        fs::remove_file(art.join("flag.bin")).unwrap();
        let error = batch.load_with_files(&later).unwrap_err().to_string();
        assert!(error.contains("flag.bin"), "{error}");
    });

    // A cached colour is still invalid as a normal. Its owner precedes an
    // unrelated missing recipe, regardless of which worker finishes first.
    flag.write();
    let mut broken = flag.data.clone();
    broken["materials"][0]["normalTexture"]["index"] = json!(0);
    fs::write(art.join("m2.gltf"), broken.to_string()).unwrap();
    fs::remove_file(art.join("m3.recipe")).unwrap();
    // Interleaving the smaller room can schedule owner five before owner
    // two. A faster failure must never mask the earlier one.
    fs::remove_file(art.join("m5.recipe")).unwrap();
    if count > 128 {
        // Include failures beyond the initial wave of readers as well.
        fs::remove_file(art.join("m19.recipe")).unwrap();
        fs::remove_file(art.join("m37.recipe")).unwrap();
    }
    let serial = store::package::load_with_files(&flag.file())
        .unwrap_err()
        .to_string();
    assert!(
        serial.contains("2.model art/m2.gltf") && serial.contains("invalid tangent-space normal"),
        "{serial}"
    );
    for _ in 0..4 {
        let error =
            store::package::campaign(|batch| batch.load_with_files(&flag.file())).unwrap_err();
        assert_eq!(error.to_string(), serial);
        assert_eq!(store::load(&flag.file()).unwrap_err().to_string(), serial);
    }
}

#[test]
#[cfg(unix)]
fn local_workers_preserve_link_rules_and_reopen_current_art() {
    let flag = Flag::new(&format!("local-workers-{}", std::process::id()));
    let art = flag.dir.join("art");
    let mut scene = String::new();
    for i in 1..=16 {
        scene.push_str(&format!(
            "{i}.body static\n{i}.shape fit\n{i}.model art/m{i}.gltf\n"
        ));
        fs::copy(art.join("flag.gltf"), art.join(format!("m{i}.gltf"))).unwrap();
        fs::write(art.join(format!("m{i}.recipe")), RECIPE).unwrap();
    }
    scene.push_str("world.complete\n");
    fs::write(flag.file(), scene).unwrap();
    let plain = store::load(&flag.file()).unwrap();
    let image = art.join("flag.png");
    let target = art.join("alternate.png");
    fs::rename(&image, &target).unwrap();
    std::os::unix::fs::symlink("alternate.png", &image).unwrap();
    assert_eq!(store::load(&flag.file()).unwrap(), plain);
    assert!(store::package::load_with_files(&flag.file()).is_err());
    let error = store::package::campaign(|batch| batch.load_with_files(&flag.file())).unwrap_err();
    assert!(error.to_string().contains("crosses a link"), "{error}");
    let mut changed = COLOUR;
    changed[0] -= 1;
    fs::write(&target, png(2, 2, ColorType::Rgb, &changed)).unwrap();
    let second = store::load(&flag.file()).unwrap();
    fs::remove_file(&image).unwrap();
    fs::rename(&target, &image).unwrap();
    for id in plain.models.keys() {
        assert_ne!(plain.models[id].revision, second.models[id].revision);
    }
}
