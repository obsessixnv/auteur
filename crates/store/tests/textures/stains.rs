use super::*;

const GEAR: &str = "1.body static
1.shape ball .01
1.collision off
2.body static
2.shape ball .01
3.mount 1
3.model art/flag.gltf
3.position 0 .11 -.23
4.mount 1
4.model art/flag.gltf
value.spin 0
world.complete
";

#[test]
fn an_explicit_fixed_mount_can_take_its_parents_contacts() {
    let flag = Flag::new("mount-stain");
    let plain = store::parse_in(&flag.dir, GEAR, "").unwrap();
    let src = format!("1.stains mount 3\n{GEAR}");
    fs::write(flag.file(), &src).unwrap();
    let (a, paths) = store::package::load_with_files(&flag.file()).unwrap();
    assert!(paths.contains(&PathBuf::from("art/flag.gltf")));
    assert_eq!(a.lighting.stain_mounts[&1], 3);
    assert!(a.lighting.stains.is_empty());
    assert_eq!(a.scene, plain.scene);
    assert_eq!(store::changes(&a, &plain).len(), 1);
    assert_eq!(store::changes(&a, &plain)[0].key, "1.stains");
    assert_eq!(
        store::parse_in(&flag.dir, &store::to_text(&a), "").unwrap(),
        a
    );

    let mut store = store::Store::open(&flag.file()).unwrap();
    let mut kernel = Kernel::new(&a.scene);
    kernel.step(Input::default());
    let hash = kernel.state_hash();
    fs::write(flag.file(), format!("1.stains mount 4\n{GEAR}")).unwrap();
    assert_eq!(store.sync(&mut kernel).unwrap()[0].key, "1.stains");
    assert_eq!(store.world().lighting.stain_mounts[&1], 4);
    fs::write(flag.file(), format!("1.stains mount 9\n{GEAR}")).unwrap();
    assert!(store.sync(&mut kernel).is_err());
    assert_eq!(store.world().lighting.stain_mounts[&1], 4);
    assert_eq!(kernel.state_hash(), hash);

    fs::write(flag.file(), &src).unwrap();
    fs::write(store::director_path(&flag.file()), "7.fixed 1.stains\n").unwrap();
    let mut locked = store::Store::open(&flag.file()).unwrap();
    fs::write(flag.file(), GEAR).unwrap();
    let err = locked.sync(&mut kernel).unwrap_err().to_string();
    assert!(err.contains("fixed") && err.contains("1.stains"), "{err}");
    assert_eq!(locked.world().lighting.stain_mounts[&1], 3);
}

#[test]
fn refuse_a_different_owner_an_ambiguous_route_or_a_moving_surface() {
    let flag = Flag::new("mount-stain-checks");
    for line in [
        "1.stains mount",
        "1.stains mount 3 4",
        "1.stains mount -1",
        "1.stains mount 3 position 0 0 0",
        "1.stains mount 2",
        "1.stains mount 3\n1.stains bind",
        "1.stains mount 3\n1.stains mount 4",
        "2.stains mount 3",
        "3.stains mount 4",
        "1.stains mount 7",
    ] {
        let src = format!("{line}\n{GEAR}");
        assert!(store::parse_in(&flag.dir, &src, "").is_err(), "{line}");
    }
    fs::write(
        flag.dir.join("art/finish.png"),
        png(2, 2, ColorType::Rgb, &[9, 134, 212].repeat(4)),
    )
    .unwrap();
    for line in [
        "3.slide x spin",
        "3.rotate y spin",
        "3.show spin",
        "3.span 2 0 0 0",
        "3.opacity spin",
        "3.unlit on",
        "3.emission 4 2 .3 mask",
        "3.emission 4 2 .3 mask\n3.additive on",
    ] {
        let src = format!("{line}\n{GEAR}");
        store::parse_in(&flag.dir, &src, "").unwrap_or_else(|e| panic!("{line}: {e}"));
        let err = store::parse_in(&flag.dir, &format!("1.stains mount 3\n{src}"), "").unwrap_err();
        assert!(err.to_string().contains("fixed opaque"), "{line}: {err}");
    }
    let large = format!("1.stains mount 3\n{GEAR}")
        .replace("1.", "9007199254740992.")
        .replace("mount 1\n", "mount 9007199254740992\n");
    let err = store::parse_in(&flag.dir, &large, "").unwrap_err();
    assert!(err.to_string().contains("representable"), "{err}");
}
