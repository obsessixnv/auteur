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
