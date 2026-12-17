use super::*;

const MARK: &str = "1.decal 2.5 3 .32 7 .9 1 0 1 2\n1.fade wake\nvalue.wake 1\n";
const INK: &str = "world.decals art/ink.png\n";

#[test]
fn decal_sheet_is_packaged_and_can_be_repainted_without_moving_the_body() {
    let flag = Flag::new("decal");
    let file = flag.dir.join("art/ink.png");
    let paint = |v: u8| {
        fs::write(
            &file,
            png(2, 2, ColorType::Rgba, &[10, 31, 87, v].repeat(4)),
        )
        .unwrap()
    };
    paint(117);
    let src = format!("{MARK}{INK}world.projections art/flag.png\n{WORLD}");
    fs::write(flag.file(), &src).unwrap();
    let (a, paths) = store::package::load_with_files(&flag.file()).unwrap();
    assert!(paths.contains(&PathBuf::from("art/ink.png")));
    assert_eq!(a.lighting.decals[&1].crop, Some([1, 0, 1, 2]));
    assert_eq!(a.lighting.fades[&1], "wake");
    assert_eq!(
        a.lighting.decal_sheet.as_ref().unwrap().texture.rgba[3],
        117
    );
    assert_eq!(
        store::parse_in(&flag.dir, &store::to_text(&a), "").unwrap(),
        a
    );
    let mut store = store::Store::open(&flag.file()).unwrap();
    let mut kernel = Kernel::new(&a.scene);
    kernel.step(Input::default());
    let hash = kernel.state_hash();
    paint(26);
    let diff = store.sync(&mut kernel).unwrap();
    assert_eq!(diff.len(), 1);
    assert_eq!(diff[0].key, "world.decals");
    assert_ne!(diff[0].old, diff[0].new);
    assert_eq!(kernel.state_hash(), hash);
    fs::write(
        flag.dir.join("flag.director"),
        "75.fixed world.decals 1.decal\n",
    )
    .unwrap();
    let mut store = store::Store::open(&flag.file()).unwrap();
    paint(255);
    refused_sync(&mut store, &mut kernel, &["world.decals", "fixed by 75"]);
    paint(26);
    fs::write(flag.file(), src.replace(".32 7 .9", ".32 3 .9")).unwrap();
    refused_sync(&mut store, &mut kernel, &["1.decal", "fixed by 75"]);
}

#[test]
fn decal_has_a_finite_volume_checked_crop_and_bounded_draw_count() {
    let flag = Flag::new("decal_limit");
    let parse = |extra: &str| store::parse_in(&flag.dir, &format!("{extra}{WORLD}"), "");
    let image = "world.decals art/flag.png\n";
    assert!(parse(MARK).is_err());
    assert!(parse(&format!("{image}{image}")).is_err());
    assert!(parse(&format!("{image}1.decal 1 2 .4 0 1\n")).is_ok());
    for args in [
        "1 1 1 1",
        "1 1 1 1 1 1",
        "0 2 .2 1 1",
        "1 0 .1 1 1",
        "1 1 0 2 .7",
        "1 1 9 2 .7",
        "1 1 .2 NaN .7",
        "1 1 .2 33 .7",
        "1 1 1 1 -1",
        "1 1 1 1 2",
        "1 2 .3 1 1 0 0 0 1",
        "1 2 .3 1 1 1 0 2 2",
        "1 1 1 1 1 4294967295 0 1 1",
    ] {
        assert!(
            parse(&format!("{image}1.decal {args}\n")).is_err(),
            "{args}"
        );
    }
    let mut many = image.to_owned();
    for i in 1..=store::lighting::MAX_DECALS + 1 {
        if i > 1 {
            many.push_str(&format!("{i}.body static\n{i}.shape ball .1\n"));
        }
        many.push_str(&format!("{i}.decal 1 1 .5 1 .6\n"));
        if i == store::lighting::MAX_DECALS {
            assert!(parse(&many).is_ok());
        }
    }
    assert!(parse(&many).unwrap_err().to_string().contains("decals"));
}
