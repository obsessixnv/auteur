use kernel::{Edit, Input, Kernel, Scene, Snapshot};
use store::{changes, edits, parse, to_text};

const WORLD: &str = "1.body static
1.shape box 6 .2 6
1.position 0 0 0
2.body dynamic
2.shape ball .2
2.position 0 1 0
world.complete
";

#[test]
fn collision_defaults_to_on_and_only_static_bodies_can_opt_out() {
    let with = |s: &str| parse(&format!("{s}\n{WORLD}"));
    let solid = parse(WORLD).unwrap();
    assert_eq!(with("1.collision on").unwrap(), solid);
    assert!(!to_text(&solid).contains("collision"));
    for field in [
        "1.collision maybe",
        "2.collision off",
        "1.collision off\n1.collision on",
    ] {
        assert!(with(field).is_err());
    }
    let prop = with("1.collision off").unwrap();
    assert_eq!(parse(&to_text(&prop)).unwrap(), prop);
    assert_eq!(Scene::parse(&prop.scene.to_text()).unwrap(), prop.scene);
    assert_eq!(changes(&solid, &prop)[0].to_string(), "+ 1.collision off");
    for (a, b, setting) in [(&solid, &prop, "off"), (&prop, &solid, "on")] {
        let cmd = format!("set 1 collision {setting}");
        let e = Edit::parse(&cmd, 1).unwrap();
        assert_eq!(e.to_text(), cmd);
        assert_eq!(edits(&a.scene, &b.scene), [e]);
    }
}

#[test]
fn removing_a_support_wakes_its_load_and_restores_exactly() {
    let solid = parse(WORLD).unwrap();
    let mut k = Kernel::new(&solid.scene);
    let set = |s: &str| Edit::parse(s, 1).unwrap();
    for _ in 0..180 {
        k.step(Input::default());
    }
    assert_eq!(k.touching(), [(1, 2)]);
    let hash = k.state_hash();
    assert!(
        k.apply(&[set("set 1 collision off"), set("set 2 collision off")])
            .is_err()
    );
    assert_eq!(hash, k.state_hash());
    assert!(k.gap(1, 2).is_some());
    k.apply(&[set("set 1 collision off"), set("set 1 box 8 .1 8")])
        .unwrap();
    assert!(k.gap(1, 2).is_none());
    for _ in 0..10 {
        k.step(Input::default());
    }
    assert!(k.touching().is_empty());
    let saved = Snapshot::parse(&k.snapshot().to_text()).unwrap();
    let mut replay = Kernel::restore(&saved).unwrap();
    for _ in 0..50 {
        k.step(Input::default());
        replay.step(Input::default());
        assert_eq!(k.state_hash(), replay.state_hash());
    }
    assert!(k.bodies()[1].position[1] < -3.);
    k.apply(&[set("set 1 collision on at 0 -7 0")]).unwrap();
    assert!(k.gap(1, 2).unwrap() > 1.);
    for _ in 0..60 {
        k.step(Input::default());
    }
    assert_eq!(k.touching(), [(1, 2)]);
}

#[test]
fn display_only_geometry_does_not_stop_a_fast_body() {
    let mut k=Kernel::new(&Scene::parse("gravity 0 0 0\nbody 1 static box .1 1 1 collision off\nbody 2 dynamic ball .1 at -1 0 0 vel 120 0 0\n").unwrap());
    assert_eq!(k.bodies().len(), 2);
    k.step(Input::default());
    assert!(k.bodies()[1].position[0] > 0.99);
    assert!(k.touching().is_empty());
    assert!(k.gap(1, 2).is_none());
    assert!(
        k.apply(&[Edit::parse("set 1 dynamic", 1).unwrap()])
            .is_err()
    );
}
