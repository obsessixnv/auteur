use kernel::Kernel;
use std::{path::Path, sync::Arc};
use store::{changes, parse_in, to_text};

const WORLD: &str = include_str!("../../../scenes/pennant/ribbon.world");
const LINK: &str = "10.deform ribbon.gltf 11";
const DIR: &str = "../../scenes/pennant";

#[test]
fn the_palette_does_not_replace_physics_or_depend_on_a_start_pose() {
    let dir = Path::new(DIR);
    for mode in ["static", "dynamic"] {
        let authored = WORLD
            .replace("static", mode)
            .replace("1 0 0\n11.collision", "1 0.7 -0.5\n11.collision");
        let authored = if mode == "dynamic" {
            authored
                .replace("10.collision off", "")
                .replace("11.collision off", "")
        } else {
            authored
        };
        let off = parse_in(dir, &authored.replace(LINK, ""), "").unwrap();
        let on = parse_in(dir, &authored, "").unwrap();
        assert_eq!(on, parse_in(dir, &to_text(&on), "").unwrap());
        assert_eq!(on.scene, off.scene);
        assert_eq!(on.deforms[&10].parts, [10, 11]);
        let edits = changes(&off, &on);
        assert_eq!(edits.len(), 1);
        assert_eq!(edits[0].key, "10.deform");
        parse_in(dir, &authored, "70.fixed 10.deform\n").unwrap();
        let (mut a, mut b) = (Kernel::new(&off.scene), Kernel::new(&on.scene));
        assert_eq!(a.bodies(), b.bodies());
    }
}

#[test]
fn the_binding_cannot_hide_someone_elses_model_or_use_an_ambiguous_palette() {
    for (row, reason) in [
        ("10.deform ribbon.gltf", "other body IDs"),
        ("10.deform ribbon.gltf 10", "twice"),
        ("10.deform ribbon.gltf 30", "needs body 30"),
        ("10.deform ribbon.gltf trunk", "expects a body ID"),
        ("10.deform ribbon.gltf 11 11", "twice"),
        (
            "10.deform ribbon.gltf 11 12\n12.body static\n12.shape ball .2\n12.position 4 0 0",
            "needs 2 bodies",
        ),
        (
            "10.deform ribbon.gltf 11\n11.deform ribbon.gltf 10",
            "shares",
        ),
        (
            "10.deform ribbon.gltf 11\n11.colour .1 .1 .1",
            "colour and roughness",
        ),
        (
            "10.deform ribbon.gltf 11\n11.roughness .9",
            "colour and roughness",
        ),
        ("10.deform ribbon.gltf 11\n11.unlit on", "rigid surface"),
        (
            "10.deform ribbon.gltf 11\n10.light 1 1 1 700 2",
            "lamp settings",
        ),
        (
            "10.deform ribbon.gltf 11\n10.opacity mask\nvalue.mask 1",
            "rigid surface",
        ),
        (
            "10.deform ribbon.gltf 11\n10.deform ribbon.gltf 11",
            "twice",
        ),
    ] {
        let err = parse_in(Path::new(DIR), &WORLD.replace(LINK, row), "").unwrap_err();
        assert!(err.to_string().contains(reason), "{row}: {err}");
    }
}

#[test]
fn independent_palettes_share_one_asset_and_export_every_original_input() {
    let path = Path::new(DIR).join("ribbon.world");
    let (built, names) = store::package::load_with_files(&path).unwrap();
    let mut keys: Vec<_> = names.iter().map(|p| p.to_str().unwrap()).collect();
    keys.sort();
    assert_eq!(keys, ["ribbon.gltf", "ribbon.recipe", "ribbon.world"]);
    let second = WORLD
        .split("20.view")
        .next()
        .unwrap()
        .replace("10.", "40.")
        .replace("11.", "41.")
        .replace("gltf 11", "gltf 41");
    let both = parse_in(Path::new(DIR), &format!("{second}{WORLD}"), "").unwrap();
    assert_eq!(both.deforms.len(), 2);
    assert!(Arc::ptr_eq(
        &both.deforms[&10].asset,
        &both.deforms[&40].asset
    ));
    assert_ne!(both.deforms[&10].parts, both.deforms[&40].parts);
    let mut next = built.clone();
    let binding = Arc::make_mut(next.deforms.get_mut(&10).unwrap());
    Arc::make_mut(&mut binding.asset).mesh.revision ^= 1;
    let edits = changes(&built, &next);
    assert_eq!(edits.len(), 1);
    assert_eq!(edits[0].key, "10.deform");
    assert_ne!(edits[0].old, edits[0].new);
}
