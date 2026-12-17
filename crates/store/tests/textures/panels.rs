use super::*;

const HUD: &str = "world.atlas art/hud.png
value.visible 1
value.gear 1
value.rpm 18
value.heat .25
value.alpha .75
4.panel 100 330 42 17
4.crop 0 0 2 4
4.show visible 1
4.digits rpm 3
4.opacity alpha
5.panel 20 20 16 24
5.crop 0 0 12 3
5.fill heat y
6.panel 230 20 32 40
6.crop 1 1 5 2
6.frame gear 3
6.show visible
7.panel 150 120 64 4
7.crop 0 0 20 2
7.fill heat x
world.complete";

fn draw(w: &store::World, id: u64) -> Vec<store::panel::Quad> {
    let mut out = vec![];
    w.lighting.panels[&id].draw(&w.scene.values, |q| out.push(q));
    out
}

fn fixture(name: &str) -> Flag {
    let flag = Flag::new(name);
    fs::write(
        flag.dir.join("art/hud.png"),
        png(20, 4, ColorType::Rgba, &[10, 12, 16, 58].repeat(80)),
    )
    .unwrap();
    fs::write(flag.file(), HUD).unwrap();
    flag
}

#[test]
fn crop_fill_digits_and_transparency_come_from_only_the_current_values() {
    let flag = fixture("panel_values");
    let (mut w, files) = store::package::load_with_files(&flag.file()).unwrap();
    assert!(files.contains(&PathBuf::from("art/hud.png")));
    assert_eq!(
        store::parse_in(&flag.dir, &store::to_text(&w), "").unwrap(),
        w
    );
    assert!(w.scene.bodies.is_empty() && w.scene.controls.is_empty());
    assert_eq!(w.lighting.atlas.as_ref().unwrap().texture.rgba[3], 58);
    let digits = draw(&w, 4);
    assert_eq!(digits.len(), 3);
    assert_eq!(digits[0].rect, [100., 330., 14., 17.]);
    assert_eq!(digits[1].rect[0], 114.);
    assert_eq!(digits[2].rect[0], 128.);
    assert_eq!(
        digits.iter().map(|d| d.crop[0]).collect::<Vec<_>>(),
        [0., 2., 16.]
    );
    assert_eq!(digits[2].opacity, 0.75);
    assert_eq!(draw(&w, 5)[0].rect, [20., 38., 16., 6.]);
    assert_eq!(draw(&w, 5)[0].crop, [0., 2.25, 12., 0.75]);
    assert_eq!(draw(&w, 6)[0].crop, [6., 1., 5., 2.]);
    assert_eq!(draw(&w, 7)[0].rect, [150., 120., 16., 4.]);
    assert_eq!(draw(&w, 7)[0].crop, [0., 0., 5., 2.]);
    for (key, value) in [("gear", 1e20), ("rpm", 1e20), ("heat", -7.), ("alpha", 2.)] {
        w.scene.values.insert(key.into(), value);
    }
    assert!(
        draw(&w, 4)
            .iter()
            .all(|d| d.crop[0] == 18. && d.opacity == 1.)
    );
    assert!(draw(&w, 5).is_empty() && draw(&w, 7).is_empty());
    assert_eq!(draw(&w, 6)[0].crop[0], 11.);
    w.scene.values.insert("visible".into(), 2.);
    assert!(draw(&w, 4).is_empty() && !draw(&w, 6).is_empty());
    w.scene.values.insert("visible".into(), 0.);
    assert!(draw(&w, 6).is_empty());
    w.scene.values.remove("heat");
    assert!(draw(&w, 7).is_empty());
}

#[test]
fn shared_panels_still_check_files_and_release_their_last_owner() {
    let flag = fixture("campaign_panel");
    let later = flag.dir.join("later.world");
    let source = flag.dir.join("art/hud.png");
    let alias = flag.dir.join("art/alias.png");
    fs::copy(&source, &alias).unwrap();
    fs::write(&later, HUD).unwrap();
    store::package::campaign(|batch| {
        let read = |batch: &mut store::package::Campaign, path: &std::path::Path| {
            let (world, files) = batch.load_with_files(path).unwrap();
            let sheet = world.lighting.atlas.unwrap();
            assert!(files.contains(&PathBuf::from(&sheet.file)));
            sheet
        };
        let first = read(batch, &flag.file());
        // The PNG table is local to this thread. Reading on a fresh
        // thread forces an independent decode, as after key eviction.
        let next = std::thread::scope(|scope| scope.spawn(|| read(batch, &later)).join().unwrap());
        assert!(Arc::ptr_eq(&first, &next));
        let weak = Arc::downgrade(&first);
        drop((first, next));
        assert!(weak.upgrade().is_none());

        let original = read(batch, &later);
        fs::write(&later, HUD.replace("hud.png", "alias.png")).unwrap();
        let other = read(batch, &later);
        assert_eq!(other.file, "art/alias.png");
        assert_eq!(original.revision, other.revision);
        fs::write(
            &alias,
            png(20, 4, ColorType::Rgba, &[10, 12, 16, 59].repeat(80)),
        )
        .unwrap();
        let changed = read(batch, &later);
        assert_eq!(other.texture.rgba[3], 58);
        assert_eq!(changed.texture.rgba[3], 59);
        fs::remove_file(alias).unwrap();
        let err = batch.load_with_files(&later).unwrap_err().to_string();
        assert!(err.contains("alias.png"), "{err}");
    });
}

#[test]
fn a_large_panel_sheet_cannot_raise_the_projection_or_material_limit() {
    let flag = fixture("panel_limits");
    let file = flag.dir.join("art/hud.png");
    let large = png(
        4096,
        2048,
        ColorType::GrayscaleAlpha,
        &[89, 39].repeat(4096 * 2048),
    );
    fs::write(&file, &large).unwrap();
    let check_other_uses = || {
        for field in ["projections", "decals", "horizon"] {
            let args = if field == "horizon" { " 180 .8 0" } else { "" };
            let src = format!("world.{field} art/hud.png{args}\nworld.complete\n");
            let err = store::parse_in(&flag.dir, &src, "")
                .err()
                .unwrap()
                .to_string();
            assert!(
                err.contains("4096x2048 exceeds") && err.contains("4194304 pixels"),
                "{err}"
            );
        }
    };
    store::model::sharing_textures(|| {
        check_other_uses();
        let edge = HUD.replace("7.crop 0 0 20 2", "7.crop 4076 2046 20 2");
        let w = store::parse_in(&flag.dir, &edge, "").unwrap();
        let sheet = &w.lighting.atlas.as_ref().unwrap().texture;
        assert_eq!((sheet.width, sheet.height), (4096, 2048));
        assert_eq!(sheet.rgba.len(), 32 * 1024 * 1024);
        assert_eq!(&sheet.rgba[sheet.rgba.len() - 4..], &[89, 89, 89, 39]);
        let again = store::parse_in(&flag.dir, HUD, "").unwrap();
        assert!(Arc::ptr_eq(
            &sheet.rgba,
            &again.lighting.atlas.as_ref().unwrap().texture.rgba
        ));
        check_other_uses();
        let overflow = edge.replace("7.crop 4076", "7.crop 4077");
        assert!(store::parse_in(&flag.dir, &overflow, "").is_err());
        fs::write(&file, &large[..large.len() - 4]).unwrap();
        assert!(store::parse_in(&flag.dir, HUD, "").is_err());
    });
    for (width, height) in [(4096, 2049), (4097, 1), (1, 4097)] {
        fs::write(
            &file,
            png(
                width,
                height,
                ColorType::Grayscale,
                &vec![0; (width * height) as usize],
            ),
        )
        .unwrap();
        let err = store::parse_in(&flag.dir, HUD, "")
            .err()
            .unwrap()
            .to_string();
        assert!(
            err.contains(&format!("{width}x{height} exceeds")) && err.contains("8388608 pixels"),
            "{err}"
        );
    }
}

#[test]
fn an_atlas_cannot_reuse_an_opaque_decode_or_evade_a_director_lock() {
    let flag = fixture("panel_change");
    let src = format!("world.horizon art/hud.png 180 .8 0\n{HUD}");
    let w = store::model::sharing_textures(|| store::parse_in(&flag.dir, &src, "")).unwrap();
    assert_eq!(w.lighting.atlas.as_ref().unwrap().texture.rgba[3], 58);
    assert_eq!(w.lighting.horizon.as_ref().unwrap().texture.rgba[3], 255);
    fs::write(
        flag.dir.join("flag.director"),
        "75.fixed world.atlas 4.show 4.digits\n",
    )
    .unwrap();
    let mut store = store::Store::open(&flag.file()).unwrap();
    let mut kernel = Kernel::new(&w.scene);
    fs::write(flag.file(), HUD.replace("4.digits rpm 3", "4.digits rpm 2")).unwrap();
    refused_sync(&mut store, &mut kernel, &["4.digits", "fixed by 75"]);
    fs::write(flag.file(), HUD).unwrap();
    fs::write(
        flag.dir.join("art/hud.png"),
        png(20, 4, ColorType::GrayscaleAlpha, &[40, 0].repeat(80)),
    )
    .unwrap();
    assert_eq!(
        store::load(&flag.file())
            .unwrap()
            .lighting
            .atlas
            .as_ref()
            .unwrap()
            .texture
            .rgba[3],
        0
    );
    refused_sync(&mut store, &mut kernel, &["world.atlas", "fixed by 75"]);
}

#[test]
fn reject_ambiguous_bindings_overflows_and_empty_cells() {
    let flag = fixture("panel_validation");
    for (old, new) in [
        ("world.atlas art/hud.png", ""),
        (
            "world.atlas art/hud.png",
            "world.atlas art/hud.png\nworld.atlas art/hud.png",
        ),
        ("100 330", "NaN 330"),
        ("100 330", "100 -1"),
        ("100 330", "599 330"),
        ("42 17", "0 17"),
        ("42 17", "11 44"),
        ("4.crop 0 0 2 4", ""),
        ("4.crop 0 0 2 4", "4.crop 1 0 2 4"),
        ("4.crop 0 0 2 4", "4.crop 0 0 4294967295 4"),
        ("6.crop 1 1 5 2", "6.crop 1 1 5 0"),
        ("6.frame gear 3", "6.frame gear 0"),
        ("6.frame gear 3", "6.frame gear 4"),
        ("6.frame gear 3", "6.frame gear 4294967295"),
        ("6.frame gear 3", "6.frame gear 3\n6.fill heat y"),
        ("4.show visible 1", "4.show missing"),
        ("4.show visible 1", "4.show visible NaN"),
        ("4.digits rpm 3", "4.digits rpm 10"),
        ("4.opacity alpha", "4.opacity unknown"),
        ("5.fill heat y", "5.fill heat z"),
        ("7.fill heat x", "7.body static"),
    ] {
        assert!(
            store::parse_in(&flag.dir, &HUD.replace(old, new), "").is_err(),
            "{new}"
        );
    }
}
