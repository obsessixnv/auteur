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
fn offsets_clip_selected_tiles_digits_and_fills_in_logical_pixels() {
    let flag = fixture("moving_panels");
    let original = store::load(&flag.file()).unwrap();
    let src = format!(
        "value.dx 0\nvalue.dy 0\n4.offset dx dy\n5.offset dx dy\n6.offset dx dy\n7.offset dx dy\n{HUD}"
    );
    let mut w = store::parse_in(&flag.dir, &src, "").unwrap();
    let canonical = store::to_text(&w);
    assert_eq!(canonical.matches(".offset dx dy").count(), 4);
    assert_eq!(store::parse_in(&flag.dir, &canonical, "").unwrap(), w);
    for id in 4..=7 {
        assert_eq!(draw(&w, id), draw(&original, id));
    }

    let mut resolve = |id, dx, dy| {
        w.scene.values.insert("dx".into(), dx);
        w.scene.values.insert("dy".into(), dy);
        let mut out = vec![];
        w.lighting.panels[&id].draw_tiles(&w.scene.values, |q, tile| {
            out.push((q.rect, q.crop, tile, q.opacity))
        });
        out
    };
    assert_eq!(
        resolve(4, -121., 21.5),
        [
            (
                [0., 351.5, 7., 8.5],
                [3., 0., 1., 2.],
                [2., 0., 2., 4.],
                0.75
            ),
            (
                [7., 351.5, 14., 8.5],
                [16., 0., 2., 2.],
                [16., 0., 2., 4.],
                0.75
            )
        ]
    );
    assert_eq!(
        resolve(5, 605., -41.),
        [(
            [625., 0., 15., 3.],
            [0., 2.625, 11.25, 0.375],
            [0., 0., 12., 3.],
            1.
        )]
    );
    assert_eq!(
        resolve(6, -238., -40.),
        [(
            [0., 0., 24., 20.],
            [7.25, 2., 3.75, 1.],
            [6., 1., 5., 2.],
            1.
        )]
    );
    assert_eq!(
        resolve(7, -158., 238.),
        [(
            [0., 358., 8., 2.],
            [2.5, 0., 2.5, 1.],
            [0., 0., 20., 2.],
            1.
        )]
    );
    assert_eq!(resolve(6, 0.125, -0.75)[0].0, [230.125, 19.25, 32., 40.]);
    for (dx, dy) in [
        (-262., 0.),
        (410., 0.),
        (0., -60.),
        (0., 340.),
        (f64::MAX, 0.),
        (0., f64::MIN),
        (f64::NAN, 0.),
        (0., f64::INFINITY),
    ] {
        assert!(resolve(6, dx, dy).is_empty());
    }
    assert_eq!(resolve(6, 0., 0.)[0].0, [230., 20., 32., 40.]);
    w.scene.values.remove("dx");
    assert!(draw(&w, 6).is_empty());
    w.scene.values.insert("dx".into(), 1.);
    w.scene.values.remove("dy");
    assert!(draw(&w, 6).is_empty());
    w.scene.values.insert("dy".into(), 2.);
    w.scene.values.insert("visible".into(), 0.);
    assert!(draw(&w, 6).is_empty());
}

#[test]
fn offset_bindings_are_director_fields_and_cannot_relax_authored_bounds() {
    let flag = fixture("panel_offsets");
    let src = format!("6.offset gear heat\n{HUD}");
    for bad in [
        "6.offset gear",
        "6.offset gear heat rpm",
        "6.offset 1 2",
        "6.offset gear missing",
        "6.offset missing gear",
        "6.offset gear heat\n6.offset rpm heat",
        "8.offset gear heat\n8.body static\n8.shape ball 1",
    ] {
        assert!(
            store::parse_in(&flag.dir, &format!("{bad}\n{HUD}"), "").is_err(),
            "{bad}"
        );
    }
    for replacement in ["-1 20", "609 20", "230 -1", "230 321"] {
        assert!(store::parse_in(&flag.dir, &src.replace("230 20", replacement), "").is_err());
    }
    fs::write(flag.file(), &src).unwrap();
    fs::write(flag.dir.join("flag.director"), "75.fixed 6.offset\n").unwrap();
    let mut store = store::Store::open(&flag.file()).unwrap();
    let mut kernel = Kernel::new(&store::load(&flag.file()).unwrap().scene);
    fs::write(flag.file(), src.replace("gear heat", "heat gear")).unwrap();
    refused_sync(&mut store, &mut kernel, &["6.offset", "fixed by 75"]);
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

#[test]
fn right_aligned_digits_drop_leading_zeros_and_keep_their_cells() {
    let flag = fixture("trimmed_digits");
    let padded = store::load(&flag.file()).unwrap();
    assert!(!store::to_text(&padded).contains("right"));
    let src = HUD.replace("4.digits rpm 3", "4.digits rpm 3 right");
    let mut w = store::parse_in(&flag.dir, &src, "").unwrap();
    let canonical = store::to_text(&w);
    assert!(canonical.contains("4.digits rpm 3 right\n"));
    assert_eq!(store::parse_in(&flag.dir, &canonical, "").unwrap(), w);
    assert_ne!(w, padded);
    // Screen artwork is outside the simulation.
    assert_eq!(w.scene, padded.scene);
    assert_eq!(
        Kernel::new(&w.scene).state_hash(),
        Kernel::new(&padded.scene).state_hash()
    );

    // 18 keeps the tens and units cells of 018.
    assert_eq!(draw(&w, 4), draw(&padded, 4)[1..]);
    let mut cells = |v: f64| {
        w.scene.values.insert("rpm".into(), v);
        draw(&w, 4)
            .iter()
            .map(|q| (q.rect[0], q.crop[0]))
            .collect::<Vec<_>>()
    };
    assert_eq!(cells(0.), [(128., 0.)]);
    assert_eq!(cells(-3.), [(128., 0.)]);
    assert_eq!(cells(7.), [(128., 14.)]);
    assert_eq!(cells(9.5), [(114., 2.), (128., 0.)]);
    assert_eq!(cells(100.), [(100., 2.), (114., 0.), (128., 0.)]);
    assert_eq!(cells(1e20), [(100., 18.), (114., 18.), (128., 18.)]);
    w.scene.values.remove("rpm");
    assert!(draw(&w, 4).is_empty());

    for (line, bad) in [
        ("4.digits rpm 3", "4.digits rpm 3 left"),
        ("4.digits rpm 3", "4.digits rpm 3 right right"),
        ("4.digits rpm 3", "4.digits rpm right"),
        ("6.frame gear 3", "6.frame gear 3 right"),
        ("5.fill heat y", "5.fill heat y right"),
    ] {
        let error = store::parse_in(&flag.dir, &HUD.replace(line, bad), "")
            .unwrap_err()
            .to_string();
        let field = bad.split(' ').next().unwrap();
        assert!(error.contains(&format!("{field} needs")), "{bad}: {error}");
    }
}
