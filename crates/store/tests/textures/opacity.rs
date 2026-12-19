use super::*;

const BINDINGS: &str = "1.opacity arch
1.emission 4 2 .3
1.fade lamp
2.opacity mullion
2.mount 1
2.model art/flag.gltf
2.show installed
2.flow .125 -.5
value.arch 3
value.mullion -.1
value.lamp .2
value.installed 1
";

#[test]
fn opaque_bodies_and_mounts_bind_separately_and_survive_live_edits() {
    let flag = Flag::new("opacity");
    let source = format!("{BINDINGS}{WORLD}");
    fs::write(flag.file(), &source).unwrap();
    let (a, paths) = store::package::load_with_files(&flag.file()).unwrap();
    assert!(paths.contains(&PathBuf::from("art/flag.gltf")));
    assert_eq!(a.lighting.opacities[&1], "arch");
    assert_eq!(a.lighting.opacities[&2], "mullion");
    assert_eq!(a.lighting.fades[&1], "lamp");
    assert_eq!(a.scene.values["arch"], 3.);
    assert_eq!(a.scene.values["mullion"], -0.1);
    assert_eq!(
        store::parse_in(&flag.dir, &store::to_text(&a), "").unwrap(),
        a
    );

    let mut store = store::Store::open(&flag.file()).unwrap();
    let mut kernel = Kernel::new(&a.scene);
    kernel.step(Input::default());
    let hash = kernel.state_hash();
    let next = source.replace("1.opacity arch", "1.opacity mullion");
    fs::write(flag.file(), &next).unwrap();
    let diff = store.sync(&mut kernel).unwrap();
    assert_eq!(diff.len(), 1);
    assert_eq!(diff[0].key, "1.opacity");
    assert_eq!(store.world().lighting.opacities[&1], "mullion");
    assert_eq!(kernel.state_hash(), hash);

    fs::write(
        flag.dir.join("flag.director"),
        "7.fixed 1.opacity 2.opacity\n",
    )
    .unwrap();
    let mut store = store::Store::open(&flag.file()).unwrap();
    fs::write(flag.file(), &source).unwrap();
    refused_sync(&mut store, &mut kernel, &["1.opacity", "fixed by 7"]);
    fs::write(flag.file(), next.replace("2.opacity mullion\n", "")).unwrap();
    refused_sync(&mut store, &mut kernel, &["2.opacity", "fixed by 7"]);
}

#[test]
fn opacity_requires_one_existing_value_and_an_opaque_rigid_owner() {
    let flag = Flag::new("opacity-errors");
    let good = format!("{BINDINGS}{WORLD}");
    for (old, bad, reason) in [
        ("1.opacity arch", "1.opacity", "expects one value name"),
        ("1.opacity arch", "1.opacity .5", "expects one value name"),
        (
            "1.opacity arch",
            "1.opacity value.arch",
            "expects one value name",
        ),
        (
            "1.opacity arch",
            "1.opacity arch lamp",
            "expects one value name",
        ),
        ("1.opacity arch", "1.opacity ARCH", "expects one value name"),
        ("1.opacity arch", "1.opacity other", "needs value.other"),
        (
            "2.opacity mullion",
            "2.opacity absent",
            "needs value.absent",
        ),
        (
            "2.opacity mullion",
            "2.opacity lamp\n2.opacity arch",
            "given twice",
        ),
        (
            "1.opacity arch",
            "1.opacity arch\n1.additive on",
            "excludes 1.additive",
        ),
        (
            "2.opacity mullion",
            "2.opacity arch\n2.emission 1 1 1\n2.additive on",
            "excludes 2.additive",
        ),
        (
            "1.opacity arch",
            "5.view 50\n5.position 0 0 1\n5.target 0 0 0\n5.opacity arch",
            "value of a view",
        ),
        (
            "1.opacity arch",
            "world.opacity arch",
            "unknown world value",
        ),
    ] {
        let err = store::parse_in(&flag.dir, &good.replace(old, bad), "")
            .unwrap_err()
            .to_string();
        assert!(
            err.contains("line ") && err.contains(reason),
            "{bad}: {err}"
        );
    }
    let hiker = include_str!("../../../../scenes/body/helm/game.world");
    for id in [10, 23] {
        let err = store::parse(&format!("{id}.opacity arch\nvalue.arch 1\n{hiker}"))
            .unwrap_err()
            .to_string();
        assert!(
            err.contains(&format!("{id}.opacity")) && err.contains("10.skin"),
            "{err}"
        );
    }
}

#[test]
fn a_mount_takes_the_same_colour_field_as_a_body() {
    let flag = Flag::new("mount_colour");
    let plain = format!("{BINDINGS}{WORLD}");
    let source = format!("2.colour .9 .25 .125\n{plain}");
    fs::write(flag.file(), &source).unwrap();
    let a = store::load(&flag.file()).unwrap();
    assert_eq!(a.colours[&2], [0.9, 0.25, 0.125]);
    assert!(!a.colours.contains_key(&1));
    let canonical = store::to_text(&a);
    assert!(canonical.contains("2.colour 0.9 0.25 0.125\n"));
    assert_eq!(store::parse_in(&flag.dir, &canonical, "").unwrap(), a);
    store::parse_in(&flag.dir, &source, "7.fixed 2.colour\n").unwrap();

    // The tint is drawn, never simulated, and absent unless written.
    let b = store::parse_in(&flag.dir, &plain, "").unwrap();
    assert!(b.colours.is_empty() && !store::to_text(&b).contains("colour"));
    assert_eq!(a.scene, b.scene);
    let (mut ka, mut kb) = (Kernel::new(&a.scene), Kernel::new(&b.scene));
    ka.step(Input::default());
    kb.step(Input::default());
    assert_eq!(ka.state_hash(), kb.state_hash());

    for (bad, needle) in [
        (
            "2.colour 2 0 0",
            "`2.colour` is red, green and blue, each from 0 to 1",
        ),
        ("2.colour .9 .25", "line 1"),
        ("2.colour red", "line 1"),
        ("2.roughness .5", "2.roughness is not a value of a mount"),
    ] {
        let error = store::parse_in(&flag.dir, &format!("{bad}\n{plain}"), "")
            .unwrap_err()
            .to_string();
        assert!(error.contains(needle), "{bad}: {error}");
    }

    let mut store = store::Store::open(&flag.file()).unwrap();
    let mut kernel = Kernel::new(&a.scene);
    kernel.step(Input::default());
    let hash = kernel.state_hash();
    fs::write(flag.file(), source.replace(".9 .25 .125", ".1 .25 .125")).unwrap();
    let diff = store.sync(&mut kernel).unwrap();
    println!("mount colour edit: {diff:?}");
    assert_eq!(diff.len(), 1);
    assert_eq!(diff[0].key, "2.colour");
    assert_eq!(kernel.state_hash(), hash);
    assert_eq!(store.world().colours[&2], [0.1, 0.25, 0.125]);
}
