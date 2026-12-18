//! Keep authored visibility independent from the response to direct light.
use super::*;
use store::model::{Occlusion, Surface};

fn loaded(flag: &Flag) -> Surface {
    store::load(&flag.file()).unwrap().models[&1]
        .material
        .clone()
        .unwrap()
}

fn separate(name: &str) -> Flag {
    let mut f = Flag::new(name);
    f.data["images"]
        .as_array_mut()
        .unwrap()
        .push(json!({"uri":"pores.png"}));
    f.data["textures"]
        .as_array_mut()
        .unwrap()
        .push(json!({"source":3}));
    f.data["materials"][0]["occlusionTexture"] = json!({"index":3,"texCoord":0,"strength":0.5});
    fs::write(
        f.dir.join("art/pores.png"),
        png(3, 1, ColorType::Grayscale, &[0, 61, 255]),
    )
    .unwrap();
    f.write();
    f
}

#[test]
fn the_red_finish_channel_is_opt_in_and_linear() {
    let mut f = Flag::new("ao-packed");
    let plain = loaded(&f);
    assert_eq!(plain.occlusion, None);
    store::model::sharing_textures(|| {
        for (strength, expected) in [(0.0, 255), (0.25, 194), (0.5, 132), (1.0, 9)] {
            f.data["materials"][0]["occlusionTexture"] = json!({"index":2, "strength":strength});
            f.write();
            let a = loaded(&f);
            let b = loaded(&f);
            assert_eq!(a.occlusion, Some(Occlusion::Packed));
            assert_eq!(&*a.roughness.rgba, &[expected, 134, 212, 255]);
            assert!(Arc::ptr_eq(&a.roughness.rgba, &b.roughness.rgba));
            assert_eq!(a.normal, plain.normal);
            assert_eq!(a.colour, plain.colour);
        }
        f.data["materials"][0]
            .as_object_mut()
            .unwrap()
            .remove("occlusionTexture");
        f.write();
        assert_eq!(loaded(&f), plain);
    });
}

#[test]
fn separate_occlusion_can_share_a_draw_with_relief_and_updates_in_place() {
    let f = separate("ao-depth");
    fs::write(
        f.file(),
        WORLD.replace("world.complete", "1.relief .014\nworld.complete"),
    )
    .unwrap();
    let (a, paths) = store::package::load_with_files(&f.file()).unwrap();
    assert!(paths.contains(&PathBuf::from("art/pores.png")));
    assert_eq!(store::parse_in(&f.dir, &store::to_text(&a), "").unwrap(), a);
    let mut store = store::Store::open(&f.file()).unwrap();
    let mut kernel = Kernel::new(&store.world().scene);
    kernel.step(Input::default());
    let hash = kernel.state_hash();
    let model = &store.world().models[&1];
    let revision = model.revision;
    let surface = model.material.as_ref().unwrap();
    let Some(Occlusion::Separate(map)) = &surface.occlusion else {
        panic!("no separate map")
    };
    assert_eq!((map.width, map.height), (3, 1));
    assert_eq!(
        map.rgba.iter().step_by(4).copied().collect::<Vec<_>>(),
        [128, 158, 255]
    );
    assert_eq!(&*surface.roughness.rgba, &[9, 134, 212, 255]);
    let path = f.dir.join("art/pores.png");
    fs::write(&path, b"incomplete").unwrap();
    refused_sync(&mut store, &mut kernel, &["occlusion map", "invalid PNG"]);
    fs::write(&path, png(3, 1, ColorType::Grayscale, &[0, 79, 255])).unwrap();
    let changes = store.sync(&mut kernel).unwrap();
    assert_eq!(changes.len(), 1);
    assert_eq!(changes[0].key, "1.model");
    assert_ne!(store.world().models[&1].revision, revision);
    assert_eq!(kernel.state_hash(), hash);
}

#[test]
fn packed_visibility_cannot_also_describe_depth_or_glow() {
    let mut f = Flag::new("ao-conflict");
    fs::write(
        f.dir.join("art/finish.png"),
        png(2, 2, ColorType::Rgb, &COLOUR),
    )
    .unwrap();
    f.data["materials"][0]["occlusionTexture"] = json!({"index":2});
    f.write();
    for field in ["1.relief .01", "1.emission 1 1 1 mask"] {
        fs::write(
            f.file(),
            WORLD.replace("world.complete", &format!("{field}\nworld.complete")),
        )
        .unwrap();
        let err = store::load(&f.file()).unwrap_err().to_string();
        assert!(err.contains("needs a separate occlusionTexture"), "{err}");
    }
}

#[test]
fn invalid_occlusion_never_degrades_to_plain_shading() {
    let mut f = separate("ao-reject");
    for (info, why) in [
        (json!(null), "occlusionTexture index"),
        (json!({"index":2, "texCoord":1}), "TEXCOORD_0"),
        (json!({"index":2, "extensions":{}}), "extensions"),
        (json!({"index":2, "strength":-0.01}), "strength"),
        (json!({"index":3, "strength":1.01}), "strength"),
        (json!({"index":3, "strength":"1"}), "strength"),
        (json!({"index":99}), "occlusion map"),
    ] {
        f.data["materials"][0]["occlusionTexture"] = info;
        f.write();
        f.reject("occlusion", why);
    }
    f.data["textures"][3]["source"] = json!(2);
    f.data["materials"][0]["occlusionTexture"] = json!({"index":3});
    f.write();
    f.reject("occlusion alias", "share its texture index");
}
