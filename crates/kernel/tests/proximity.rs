//! Signed geometry, independent of speculative or recycled contact pairs.
use bevy::prelude::{Quat, Vec3};
use kernel::{Edit, Input, Kernel, Proximity, Scene, SceneBody, Shape, Surfaces};

fn measure(frame: &Surfaces, a: u64, b: u64) -> Proximity {
    let p = frame.proximity(a, b).unwrap().unwrap();
    let reverse = frame.proximity(b, a).unwrap().unwrap();
    assert_eq!(p.distance, reverse.distance);
    assert_eq!((p.point_a, p.point_b), (reverse.point_b, reverse.point_a));
    assert_eq!(p.normal, reverse.normal.map(|x| -x));
    let delta = Vec3::from_array(p.point_b) - Vec3::from_array(p.point_a);
    let n = Vec3::from_array(p.normal);
    assert!(n.is_normalized());
    assert!(
        (delta - n * p.distance).length() < 0.00001,
        "{a},{b}: {p:?}"
    );
    p
}

#[test]
fn fresh_geometry_distinguishes_departure_from_the_last_contact() {
    let scene = Scene::parse(
        "gravity 0 0 0
        body 17 static box .63 .074 .065 at 0 1.26 -3.49
        body 24 dynamic ball .08 at 0 1.26 -3.378 vel 0 0 1.8",
    )
    .unwrap();
    let mut k = Kernel::new(&scene);
    let mut control = Kernel::new(&scene);
    let old = k.surfaces();
    let initial = measure(&old, 17, 24);
    assert!((initial.distance + 0.0005).abs() < 0.000001);
    for tick in 1..=60 {
        k.step(Input::default());
        control.step(Input::default());
        let before = k.state_hash();
        let p = measure(&k.surfaces(), 17, 24);
        if tick == 1 {
            assert_eq!(k.touching(), [(17, 24)]);
            assert!((p.distance - 0.0295).abs() < 0.000001);
            assert!((p.point_a[2] + 3.4575).abs() < 0.000001);
            assert!((p.point_b[2] + 3.428).abs() < 0.000001);
        }
        assert!((k.gap(17, 24).unwrap() - p.distance).abs() < 0.000002);
        assert_eq!(k.state_hash(), before);
        assert_eq!(before, control.state_hash());
    }
    let current = measure(&k.surfaces(), 17, 24);
    let mut replay = Kernel::restore(&k.snapshot()).unwrap();
    assert_eq!(measure(&replay.surfaces(), 17, 24), current);
    k.apply(&[Edit::parse("set 17 collision off", 0).unwrap()])
        .unwrap();
    let off = k.surfaces();
    assert_eq!(off.proximity(17, 24).unwrap(), None);
    assert_eq!(off.proximity(24, u64::MAX).unwrap(), None);
    assert!(off.proximity(24, 24).is_err());
    assert_eq!(measure(&old, 17, 24), initial);
}

#[test]
fn tilted_capsule_against_a_sloping_box() {
    let mut scene = Scene::parse(
        "gravity 0 0 0
        body 3 static box 3 .3 2 at -2 5 3 rot 0 0 0.25881904 0.9659258
        body 9 static capsule .22 1.3 at 0 0 0 rot 0 0 0.25881904 0.9659258",
    )
    .unwrap();
    let normal = Quat::from_array(scene.bodies[0].rotation) * Vec3::Y;
    let centre = Vec3::from_array(scene.bodies[0].position);
    for gap in [-0.32, -0.01, 0., 0.0001, 0.03, 0.4] {
        // Box half-height + segment half-length + rounded end = 1.02 m.
        scene.bodies[1].position = (centre + normal * (1.02 + gap)).to_array();
        let mut k = Kernel::new(&scene);
        let p = measure(&k.surfaces(), 3, 9);
        assert!((p.distance - gap).abs() < 0.00001, "{p:?}");
        assert!(
            (Vec3::from_array(p.normal) - normal).length() < 0.00001,
            "{p:?}"
        );
        assert!((k.gap(3, 9).unwrap() - gap.max(0.)).abs() < 0.001);
    }
}

// Independently check that each witness lies on its own solid, including
// coincident centres, parallel faces, crossed capsule axes and exact tangency.
fn surface_error(body: &SceneBody, point: [f32; 3]) -> f32 {
    let v = Quat::from_array(body.rotation).inverse()
        * (Vec3::from_array(point) - Vec3::from_array(body.position));
    match body.shape {
        Shape::Ball(r) => (v.length() - r).abs(),
        Shape::Box(e) => (v.abs() - Vec3::from_array(e) * 0.5).max_element().abs(),
        Shape::Capsule { radius, length } => {
            let axis = Vec3::Y * v.y.clamp(-length * 0.5, length * 0.5);
            (v.distance(axis) - radius).abs()
        }
    }
}

#[test]
fn tied_features_still_return_two_surface_points() {
    let mut source = String::from("gravity 0 0 0\n");
    let mut id = 0;
    for shape in [
        "ball .25",
        "capsule .25 1",
        "box .5 1 .5",
        "box .63 .074 .065",
    ] {
        for rot in [
            "0 0 0 1",
            "0 0 0.25881904 0.9659258",
            "0.70710677 0 0 0.70710677",
        ] {
            for x in [0., 0.005, 0.063, 0.18, 0.499, 0.50, 0.5001, 0.53, 1.3, 25.] {
                id += 1;
                source += &format!(
                    "body {id} static {shape} at {} 1.26 -3.49 rot {rot}\n",
                    2.5 + x
                );
            }
        }
    }
    let scene = Scene::parse(&source).unwrap();
    let frame = Kernel::new(&scene).surfaces();
    let mut counts = [0usize; 3];
    for (i, a) in scene.bodies.iter().enumerate() {
        for b in &scene.bodies[i + 1..] {
            let p = measure(&frame, a.id, b.id);
            let error = surface_error(a, p.point_a).max(surface_error(b, p.point_b));
            assert!(error < 0.00001, "{},{}: {p:?} error {error}", a.id, b.id);
            counts[if p.distance > 0.00001 {
                2
            } else if p.distance < -0.00001 {
                0
            } else {
                1
            }] += 1;
        }
    }
    assert_eq!(counts.iter().sum::<usize>(), 7140);
    assert!(counts.into_iter().all(|n| n >= 20));
}
