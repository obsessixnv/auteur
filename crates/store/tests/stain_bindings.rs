use kernel::{Input, Kernel};
use std::{fs, path::Path};
use store::{Store, changes, director_path, parse_in, skin::Binding, to_text};

const RIBBON: &str = include_str!("../../../scenes/pennant/ribbon.world");
const DIR: &str = "../../scenes/pennant";

#[test]
fn weighted_receivers_are_explicit_and_never_change_physics() {
    let dir = Path::new(DIR);
    let bare = parse_in(dir, RIBBON, "").unwrap();
    let marked = format!("10.stains bind\n{RIBBON}");
    let bound = parse_in(dir, &marked, "").unwrap();
    assert_eq!(bound.scene, bare.scene);
    assert_eq!(bound, parse_in(dir, &to_text(&bound), "").unwrap());
    assert_eq!(changes(&bare, &bound).len(), 1);
    assert_eq!(changes(&bare, &bound)[0].key, "10.stains");
    parse_in(dir, &marked, "800.fixed 10.stains\n").unwrap();
    let mesh = Binding::deform(&bound.deforms[&10]);
    assert_eq!(mesh.parts, [10, 11]);
    assert_eq!(&*mesh.centres, &[[-1., 0., 0.], [1., 0., 0.]]);
    assert_eq!(&*mesh.positions, mesh.mesh.positions);
    for line in [
        "11.stains bind",
        "10.stains rigid",
        "10.stains bind 11",
        "10.stains bind\n10.stains bind",
        "20.stains bind",
    ] {
        assert!(
            parse_in(dir, &format!("{line}\n{RIBBON}"), "").is_err(),
            "{line}"
        );
    }
    let plain = marked.replace("10.deform ribbon.gltf 11\n", "");
    assert!(parse_in(dir, &plain, "").is_err());
    let ambiguous = format!("10.skin hiker 11 12 13 14 15 16 17 18 19 21 22 23\n{marked}");
    assert!(parse_in(dir, &ambiguous, "").is_err());
    let unsafe_id = marked.replace("11", "9007199254740992");
    assert!(parse_in(dir, &unsafe_id, "").is_err());
}

#[test]
fn live_selection_and_refused_edits_preserve_the_running_scene() {
    let dir = Path::new(env!("CARGO_TARGET_TMPDIR")).join(format!("cloth-{}", std::process::id()));
    fs::create_dir(&dir).unwrap();
    for file in ["ribbon.gltf", "ribbon.recipe"] {
        fs::copy(Path::new(DIR).join(file), dir.join(file)).unwrap();
    }
    let path = dir.join("ribbon.world");
    let write = |field: &str| fs::write(&path, format!("{field}{RIBBON}")).unwrap();
    write("");
    let mut store = Store::open(&path).unwrap();
    let mut kernel = Kernel::new(&store.world().scene);
    kernel.step(Input::default());
    let hash = kernel.state_hash();
    write("10.stains bind\n");
    assert_eq!(store.sync(&mut kernel).unwrap().len(), 1);
    write("11.stains bind\n");
    assert!(store.sync(&mut kernel).is_err());
    assert!(store.world().lighting.stains.contains(&10));
    write("");
    assert_eq!(store.sync(&mut kernel).unwrap().len(), 1);
    assert!(store.world().lighting.stains.is_empty());
    fs::write(director_path(&path), "99.fixed 10.stains\n").unwrap();
    let mut locked = Store::open(&path).unwrap();
    write("10.stains bind\n");
    let err = locked.sync(&mut kernel).unwrap_err().to_string();
    assert!(err.contains("fixed") && err.contains("10.stains"), "{err}");
    assert!(locked.world().lighting.stains.is_empty());
    assert_eq!(kernel.state_hash(), hash);
    fs::remove_dir_all(dir).unwrap();
}

#[test]
fn standing_rigs_use_the_fitted_body_centres() {
    for (path, id) in [
        ("../../fixtures/sundae", 1010),
        ("../../scenes/body/porter", 10),
    ] {
        let dir = Path::new(path);
        let source = std::fs::read_to_string(dir.join("game.world")).unwrap();
        let world = parse_in(dir, &format!("{id}.stains bind\n{source}"), "").unwrap();
        let h = &world.skins[&id];
        let binding = Binding::skin(h, &world.rigs[&id]);
        assert_eq!(&*binding.centres, h.rest);
        assert_eq!(binding.parts, h.parts);
        assert_eq!(binding.weights.len(), binding.positions.len());
        assert_eq!(world, parse_in(dir, &to_text(&world), "").unwrap());
        let bad = format!("{id}.stains bind position 0 0 0\n{source}");
        assert!(parse_in(dir, &bad, "").is_err());
    }
}

#[test]
fn receiver_count_is_checked_before_drawing() {
    let mut source = String::new();
    for n in 0..129 {
        let a = 1000 + n * 2;
        let b = a + 1;
        source.push_str(&format!(
            "{a}.body static\n{a}.shape ball .1\n{b}.body static\n{b}.shape ball .1\n\
             {a}.deform ribbon.gltf {b}\n{a}.stains bind\n"
        ));
        if n == 127 {
            parse_in(Path::new(DIR), &format!("{source}world.complete\n"), "").unwrap();
        }
    }
    let err = parse_in(Path::new(DIR), &format!("{source}world.complete\n"), "").unwrap_err();
    assert!(err.to_string().contains("at most 128 .stains"), "{err}");
}
