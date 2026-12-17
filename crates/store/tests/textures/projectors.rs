use super::*;

const IMAGE: &str = "world.projections art/lead.png\n";
const LENS: &str = "1.projector 3 6 14 2 .14 0 1 2 1\n";

#[test]
fn glass_travels_with_the_package_and_reload_preserves_the_world() {
    let flag = Flag::new("glass");
    let file = flag.dir.join("art/lead.png");
    let paint = |v: u8| {
        fs::write(
            &file,
            png(2, 2, ColorType::Rgba, &[10, 31, 87, v].repeat(4)),
        )
        .unwrap()
    };
    paint(117);
    let base = store::load(&flag.file()).unwrap();
    // Field order is immaterial. The UI can use a separate sheet.
    fs::write(
        flag.file(),
        format!("{LENS}world.atlas art/flag.png\n{IMAGE}{WORLD}"),
    )
    .unwrap();
    let (a, paths) = store::package::load_with_files(&flag.file()).unwrap();
    assert!(paths.contains(&PathBuf::from("art/lead.png")));
    assert_eq!(a.scene, base.scene);
    assert_eq!(a.lighting.projectors[&1].crop, Some([0, 1, 2, 1]));
    assert_eq!(
        a.lighting.projections.as_ref().unwrap().texture.rgba[3],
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
    paint(21);
    let diff = store.sync(&mut kernel).unwrap();
    assert_eq!(diff.len(), 1);
    assert_eq!(diff[0].key, "world.projections");
    assert_ne!(diff[0].old, diff[0].new);
    assert_eq!(kernel.state_hash(), hash);
    fs::write(
        flag.dir.join("flag.director"),
        "75.fixed world.projections 1.projector\n",
    )
    .unwrap();
    let mut store = store::Store::open(&flag.file()).unwrap();
    paint(255);
    refused_sync(
        &mut store,
        &mut kernel,
        &["world.projections", "fixed by 75"],
    );
    paint(21);
    fs::write(
        flag.file(),
        format!("1.projector 8 6 14 2 .14\nworld.atlas art/flag.png\n{IMAGE}{WORLD}"),
    )
    .unwrap();
    refused_sync(&mut store, &mut kernel, &["1.projector", "fixed by 75"]);
}

#[test]
fn pattern_and_receiver_limits_are_checked_before_play() {
    let flag = Flag::new("beam");
    let image = "world.projections art/flag.png\n";
    let parse = |extra: &str| store::parse_in(&flag.dir, &format!("{extra}{WORLD}"), "");
    for extra in [
        LENS,
        &format!("{image}{image}{LENS}"),
        &format!("{image}{LENS}{LENS}"),
        "world.projections ../flag.png\n",
        "world.projections art/flag.gltf\n",
    ] {
        assert!(parse(extra).is_err(), "{extra}");
    }
    for args in [
        "0 1 2 3 1",
        "2 1 NaN 3 1",
        "1 2 3 0 0",
        "1 2 3 33 .1",
        "1 2 3 4 -.1",
        "1 2 3 4 5",
        "1 2 3 4 0 0 0 1",
        "1 2 3 4 0 0 0 0 1",
        "1 2 3 4 0 0 1 2 2",
        "1 2 3 4 0 -1 0 1 1",
        "1 2 3 4 0 4294967295 0 2 2",
    ] {
        assert!(
            parse(&format!("{image}1.projector {args}\n")).is_err(),
            "{args}"
        );
    }
    let mut many = image.to_owned();
    for i in 1..=store::lighting::MAX_PROJECTORS + 1 {
        if i > 1 {
            many.push_str(&format!("{i}.body static\n{i}.shape ball .1\n"));
        }
        many.push_str(&format!("{i}.projector 1 2 3 0 .1\n"));
        if i == store::lighting::MAX_PROJECTORS {
            assert!(parse(&many).is_ok());
        }
    }
    assert!(parse(&many).unwrap_err().to_string().contains("projectors"));
}
