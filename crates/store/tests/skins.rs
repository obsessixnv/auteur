use std::path::Path;
use store::{changes, load, parse, to_text};

const RIG: &str = include_str!("../../../scenes/body/brace.world");
const SKIN: &str = "10.skin hiker 11 12 20 21 22 23 24 30 31 32 33 34";

#[test]
fn skin_is_a_round_tripping_visual_change_only() {
    let a = parse(&RIG.replace(SKIN, "")).unwrap();
    let b = parse(RIG).unwrap();
    assert_eq!(b, parse(&to_text(&b)).unwrap());
    assert_eq!(a.scene, b.scene);
    assert_eq!(changes(&a, &b).len(), 1);
    assert_eq!(changes(&a, &b)[0].key, "10.skin");
    for (name, width) in [("brace", 0.19), ("walk", 0.0835), ("trail", 0.108)] {
        let w = load(&Path::new("../../scenes/body").join(format!("{name}.world"))).unwrap();
        let hiker = w.skins[&10];
        for (i, p) in hiker.parts.iter().enumerate() {
            let body = w.scene.bodies.iter().find(|b| b.id == *p).unwrap();
            assert!((0..3).all(|k| (body.position[k] - hiker.rest[i][k]).abs() < 1e-6));
        }
        assert!((hiker.rest[3][0] + width).abs() < 1e-6);
    }
    let linked = load(Path::new("../../fixtures/sundae/game.world")).unwrap();
    assert_eq!(linked.skins.len(), 4);
}

#[test]
fn bad_bindings_fail_when_read() {
    for (from, to, why) in [
        ("hiker", "robot", "expects hiker"),
        ("hiker 11", "hiker", "12 body IDs"),
        ("hiker 11", "hiker 20", "twice"),
        ("hiker 11", "hiker 555", "dynamic body 555"),
        ("hiker 11", "hiker 1", "dynamic body 1"),
        ("hiker 11 12", "hiker 12 11", "needs the joint"),
        ("0 -0.215 0", "0 -2 0", "wrong spacing"),
        ("50.anchor1 -0.19", "50.anchor1 0", "wrong spacing"),
        ("60.anchor1 0.19", "60.anchor1 0.0001", "wrong spacing"),
        ("60.anchor1 0.19", "60.anchor1 -0.19", "wrong spacing"),
    ] {
        let err = parse(&RIG.replace(from, to)).unwrap_err().to_string();
        assert!(err.contains("10.skin") && err.contains(why), "{err}");
    }
}

#[test]
fn a_joint_shifted_in_depth_cannot_bind_the_hiker() {
    for (id, anchor) in [(40, "0 0.08"), (50, "-0.19 -0.085"), (60, "0.19 -0.085")] {
        for z in [-0.015, 0.015] {
            let from = format!("{id}.anchor1 {anchor} 0\n");
            assert_eq!(RIG.matches(&from).count(), 1);
            let broken = RIG.replace(&from, &format!("{id}.anchor1 {anchor} {z}\n"));
            let result = parse(&broken);
            assert!(result.is_err(), "accepted {z} m depth error at joint {id}");
            let err = result.unwrap_err().to_string();
            assert!(
                err.contains("10.skin")
                    && err.contains(&format!("joint {id} has the wrong spacing")),
                "{err}"
            );
        }
    }
}
