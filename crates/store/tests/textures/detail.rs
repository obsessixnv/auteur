//! A sloping grid away from the origin makes an uncentred LOD jump on
//! screen. Folded UVs require both tangent signs even on the smaller grid.
use super::*;
use store::model::{Model, Recipe};

const BASE: &str = "provider fixture\nprompt folded flag\nseed 78\n";

fn grid(name: &str, n: u16, seed: u32) -> Flag {
    let mut flag = Flag::new(name);
    let views = &mut flag.data["bufferViews"];
    let normal_map = flag
        .bin
        .split_off(views[2]["byteOffset"].as_u64().unwrap() as usize);
    flag.bin.truncate(PREFIX);
    let slope = 0.125 + (seed * 7 % 23) as f32 / 32.;
    let q = 1. / (1. + slope * slope).sqrt();
    let mut indices = vec![];
    for j in 0..=n {
        for i in 0..=n {
            let x = f32::from(i) / f32::from(n);
            let y = f32::from(j) / f32::from(n);
            let u = (2. * x - 1.).abs();
            for f in [2. + x, y - 3., 4. + x * slope, -slope * q, 0., q, u, y, 0.] {
                flag.bin.extend(f.to_le_bytes());
            }
            if i < n && j < n {
                let a = j * (n + 1) + i;
                let b = a + 1;
                let c = a + n + 1;
                let d = c + 1;
                indices.extend(if (u32::from(i + j) + seed).is_multiple_of(2) {
                    [a, b, d, d, c, a]
                } else {
                    [a, b, c, c, b, d]
                });
            }
        }
    }
    views[0]["byteLength"] = json!(flag.bin.len() - PREFIX);
    views[1]["byteOffset"] = json!(flag.bin.len());
    views[1]["byteLength"] = json!(2 * indices.len());
    flag.bin
        .extend(indices.iter().flat_map(|i| i.to_le_bytes()));
    views[2]["byteOffset"] = json!(flag.bin.len());
    flag.bin.extend(normal_map);
    flag.data["buffers"][0]["byteLength"] = json!(flag.bin.len());
    let accessors = &mut flag.data["accessors"];
    accessors[0]["min"] = json!([2, -3, 4]);
    accessors[0]["max"] = json!([3, -2, 4. + slope]);
    for i in 0..3 {
        accessors[i]["count"] = json!((n + 1).pow(2));
    }
    accessors[3]["count"] = json!(indices.len());
    flag.write();
    flag
}

fn check_frames(m: &Model) {
    assert_eq!(m.positions.len(), m.tangents.len());
    assert_eq!(m.positions.len(), m.uvs.len());
    let mut signs = [false; 2];
    for tri in m.indices.as_chunks::<3>().0 {
        let [a, b, c] = tri.map(|i| m.uvs[i as usize]);
        let area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]);
        assert!(area.abs() > 1e-8);
        signs[usize::from(area > 0.)] = true;
        for &i in tri {
            let n = m.normals[i as usize];
            let t = m.tangents[i as usize];
            assert_eq!(t[3], -area.signum());
            assert!((n.iter().map(|x| x * x).sum::<f32>() - 1.).abs() < 1e-5);
            assert!((t[..3].iter().map(|x| x * x).sum::<f32>() - 1.).abs() < 1e-5);
            assert!(n.into_iter().zip(t).map(|(x, y)| x * y).sum::<f32>().abs() < 1e-5);
        }
    }
    assert_eq!(signs, [true; 2]);
}

#[test]
fn seeded_levels_keep_the_same_fitted_box_and_mirrored_tangent_frames() {
    let world = WORLD.replace(
        "world.complete",
        "2.body static\n2.shape ball 1\n2.model art/flag.gltf\nworld.complete",
    );
    for seed in 0..24u32 {
        let n = 12 + 2 * (seed % 5) as u16;
        let source = 2 * usize::from(n).pow(2);
        let full = if seed.is_multiple_of(2) {
            source
        } else {
            source * 3 / 4
        };
        let target = full * (57 + (seed * 7 % 24) as usize) / 100;
        let pixels = match seed {
            0 => 1,
            1 => 4096,
            _ => (seed * 877 % 4096) + 1,
        };
        let longest = 0.5 + seed as f32 * 0.125;
        let flag = grid("detail", n, seed);
        fs::write(flag.file(), &world).unwrap();
        let simplify = if full < source { "yes" } else { "no" };
        let recipe = format!(
            "{BASE}triangles {full}\nsimplify {simplify}\nlongest {longest}\nlod {target} {pixels}\n"
        );
        fs::write(flag.dir.join("art/flag.recipe"), recipe).unwrap();
        let scene = store::load(&flag.file()).unwrap_or_else(|e| panic!("seed {seed}: {e}"));
        let fitted = &scene.models[&1];
        let original = &scene.models[&2];
        assert_ne!(original.bounds(), fitted.bounds());
        assert_ne!(original.revision, fitted.revision);
        assert_eq!(fitted.size()[1], longest);
        assert_eq!(scene.scene.bodies[0].shape, Shape::Box(fitted.size()));
        for m in [original, fitted] {
            let detail = m.detail.as_ref().unwrap();
            let low = &detail.reduced;
            assert_eq!(m.source_triangles, source);
            assert_eq!(m.indices.len(), 3 * full);
            assert_eq!(detail.pixels, pixels);
            assert_eq!(low.source_triangles, full);
            assert_eq!(low.indices.len(), 3 * (target / 2 * 2));
            assert_eq!(low.bounds(), m.bounds());
            assert_eq!(low.fitted, m.fitted);
            assert_eq!(low.file, m.file);
            assert_ne!(low.revision, m.revision);
            assert!(m.material.is_some() && low.material.is_none() && low.detail.is_none());
            check_frames(m);
            check_frames(low);
            for (p, uv) in low.positions.iter().zip(&low.uvs) {
                assert!(m.positions.iter().zip(&m.uvs).any(|pair| pair == (p, uv)));
            }
        }
        assert_ne!(
            original.detail.as_ref().unwrap().reduced.revision,
            fitted.detail.as_ref().unwrap().reduced.revision
        );
        assert!(store::parse_in(&flag.dir, &store::to_text(&scene), "").unwrap() == scene);
    }
    println!(
        "24/24 seeded grids, both fitted and unfitted, retained bounds and both tangent signs"
    );
}

#[test]
fn a_bad_lod_cannot_replace_the_world_or_hide_a_bad_source() {
    let flag = grid("lod-lock", 12, 2);
    let recipe = flag.dir.join("art/flag.recipe");
    let set = |line: &str| fs::write(&recipe, format!("{BASE}{line}\n")).unwrap();
    set("lod 200 128");
    fs::write(flag.dir.join("flag.director"), "73.fixed 1.model\n").unwrap();
    let mut store = store::Store::open(&flag.file()).unwrap();
    let mut kernel = Kernel::new(&store.world().scene);
    kernel.step(Input::default());
    for line in ["lod 200 129", "lod 202 128", ""] {
        set(line);
        refused_sync(&mut store, &mut kernel, &["1.model", "fixed by 73"]);
    }
    for (line, reason) in [
        ("lod 288 1", "accepted 288"),
        ("lod 400 1", "accepted 288"),
        ("triangles 251\nsimplify yes\nlod 250 1", "accepted 250"),
        ("triangles 251\nlod 200 1", "triangle budget exceeded"),
        ("lod 1 1", "cannot safely simplify"),
    ] {
        set(line);
        refused_sync(&mut store, &mut kernel, &[reason]);
    }
    // These errors must win over the impossible budget, even on an
    // interior vertex which a cheaper level might otherwise remove.
    let vertex = PREFIX + (4 * 13 + 4) * STRIDE;
    let indices = flag.data["bufferViews"][1]["byteOffset"].as_u64().unwrap() as usize;
    for (offset, len, reason) in [
        (vertex + 12, 12, "finite unit vectors"),
        (vertex + 24, 8, "degenerate TEXCOORD_0"),
        (indices, 6, "repeated vertices"),
    ] {
        let mut bad = flag.bin.clone();
        bad[offset..offset + len].fill(0);
        if offset == vertex + 24 {
            bad.copy_within(offset + STRIDE..offset + STRIDE + len, offset);
        }
        fs::write(flag.dir.join("art/flag.bin"), bad).unwrap();
        refused_sync(&mut store, &mut kernel, &[reason]);
    }
    flag.write();
    set("lod 200 128");
    assert!(store.sync(&mut kernel).unwrap().is_empty());
}

#[test]
fn untextured_levels_need_no_tangents_and_have_no_effect_on_physics() {
    let mut flag = grid("lod-plain", 16, 7);
    for field in ["materials", "textures", "images", "samplers"] {
        flag.data.as_object_mut().unwrap().remove(field);
    }
    let tri = &mut flag.data["meshes"][0]["primitives"][0];
    tri.as_object_mut().unwrap().remove("material");
    tri["attributes"]
        .as_object_mut()
        .unwrap()
        .remove("TEXCOORD_0");
    flag.write();
    let recipe = flag.dir.join("art/flag.recipe");
    fs::write(&recipe, BASE).unwrap();
    fs::write(flag.dir.join("flag.director"), "74.fixed 1.shape\n").unwrap();
    let mut store = store::Store::open(&flag.file()).unwrap();
    let mut kernel = Kernel::new(&store.world().scene);
    kernel.step(Input::default());
    let hash = kernel.state_hash();
    let original = store.world().models[&1].clone();
    assert!(original.detail.is_none());
    fs::write(recipe, format!("{BASE}lod 260 400\n")).unwrap();
    let changes = store.sync(&mut kernel).unwrap();
    assert_eq!(changes.len(), 1);
    assert_eq!(changes[0].key, "1.model");
    assert_eq!(kernel.state_hash(), hash);
    let model = &store.world().models[&1];
    assert_eq!(model.positions, original.positions);
    assert_eq!(model.indices, original.indices);
    assert_ne!(model.revision, original.revision);
    let low = &model.detail.as_ref().unwrap().reduced;
    assert_eq!(low.indices.len(), 260 * 3);
    assert!(low.uvs.is_empty() && low.tangents.is_empty() && low.material.is_none());
}

#[test]
fn lod_needs_a_smaller_triangle_budget_and_a_bounded_pixel_count() {
    for bad in [
        "1",
        "0 1",
        "1 0",
        "1 4097",
        "-1 100",
        "3 -4",
        "2.5 10",
        "20 3.5",
        "20000 1",
        "1 4294967296",
        "5 40 extra",
        "5 40\nlod 4 30",
    ] {
        let err = Recipe::parse(&format!("{BASE}lod {bad}\n")).unwrap_err();
        assert!(err.to_string().contains("lod"), "{bad}: {err}");
    }
}
