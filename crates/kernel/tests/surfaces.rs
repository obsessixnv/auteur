use kernel::{Edit, Input, Kernel, Scene};

fn stage() -> Kernel {
    Kernel::new(
        &Scene::parse(
            "gravity 0 0 0
         body 18 static box 20 1 4 at 0 -0.5 0
         body 2 static box 20 1 4 at 0 -0.5 0
         body 3 static ball 1 at 0 7 0 collision off
         body 4 dynamic ball 1 at 0 3 0 vel 6 0 0
         body 5 static capsule 0.5 2 at -4 3 0 rot 0 0 0.70710677 0.70710677
         body 6 static box 4 0.5 1 at 4 3 0 rot 0 0 0.25881904 0.9659258",
        )
        .unwrap(),
    )
}

#[test]
fn the_closest_collider_wins_in_stable_order_with_closed_endpoints() {
    let mut kernel = stage();
    let before = kernel.state_hash();
    let frame = kernel.surfaces();
    let eye = [0., 10., 0.];
    let floor = [0.; 3];
    let first = frame.raycast(eye, floor, &[]).unwrap().unwrap();
    assert_eq!(first.id, 4);
    assert_eq!(first.distance, 6.);
    assert_eq!(first.point, [0., 4., 0.]);
    assert_eq!(first.normal, [0., 1., 0.]);
    assert!(frame.raycast(eye, [0., 4.01, 0.], &[]).unwrap().is_none());
    assert_eq!(frame.raycast(eye, [0., 4., 0.], &[]).unwrap(), Some(first));
    let hit = frame.raycast(eye, floor, &[4]).unwrap().unwrap();
    assert_eq!(hit.id, 2);
    assert_eq!(hit.distance, 10.);
    assert_eq!(frame.raycast(eye, floor, &[4, 2]).unwrap().unwrap().id, 18);
    assert!(frame.raycast(eye, floor, &[4, 2, 18]).unwrap().is_none());
    let inside = frame.raycast([0., 3., 0.], eye, &[]).unwrap().unwrap();
    assert_eq!(
        (inside.id, inside.distance, inside.normal),
        (4, 0., [0.; 3])
    );
    assert_eq!(kernel.state_hash(), before);
}

#[test]
fn probes_respect_rotated_capsules_and_sloping_boxes() {
    let frame = stage().surfaces();
    let cast = |x| {
        frame
            .raycast([x, 8., 0.], [x, 1., 0.], &[])
            .unwrap()
            .unwrap()
    };
    let cap = cast(-4.75);
    assert_eq!(cap.id, 5);
    assert!((cap.point[1] - 3.5).abs() < 0.00001);
    let slope = cast(4.);
    assert_eq!(slope.id, 6);
    assert!((slope.point[1] - 3.288675).abs() < 0.00001);
    assert!((slope.normal[0] + 0.5).abs() < 0.00001);
    assert!((slope.normal[1] - 0.8660254).abs() < 0.00001);
}

#[test]
fn an_old_frame_keeps_its_poses_while_a_new_one_follows_movement_and_edits() {
    let mut kernel = stage();
    let ray =
        |frame: &kernel::Surfaces| frame.raycast([0., 10., 0.], [0.; 3], &[]).unwrap().unwrap();
    let old = kernel.surfaces();
    for _ in 0..15 {
        kernel.step(Input::default());
    }
    assert_eq!(ray(&old).id, 4);
    assert_eq!(ray(&kernel.surfaces()).id, 2);
    kernel
        .apply(&[Edit::parse("set 3 collision on", 0).unwrap()])
        .unwrap();
    let after = ray(&kernel.surfaces());
    assert_eq!(after.id, 3);
    assert_eq!(
        ray(&Kernel::restore(&kernel.snapshot()).unwrap().surfaces()),
        after
    );
    assert_eq!(ray(&old).id, 4);
}

#[test]
fn reject_zero_and_nonfinite_lengths() {
    let frame = stage().surfaces();
    for x in [0., f32::NAN, f32::INFINITY, f32::MAX] {
        assert!(frame.raycast([0.; 3], [x, 0., 0.], &[]).is_err());
    }
}
