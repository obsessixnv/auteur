use bevy::math::{Quat, Vec3};
use kernel::{Input, Kernel};
use render::{Renderer, Size};

const STAGE: &str = "world.gravity 0 0 0
1.body dynamic
1.shape ball .08
1.velocity 3 0 0
2.mount 1
2.position 1 0 0
2.model models/star.gltf
2.show fitted
2.slide y lift
2.rotate -y steer x spin
value.lift .25
value.steer 0
value.spin 0
value.fitted 1
90.view 45
90.position 0 0 6
90.target 0 0 0
world.complete";

fn stage() -> store::World {
    store::parse_in("../../scenes".as_ref(), STAGE, "").unwrap()
}

#[test]
fn span_drives_apply_in_each_body_frame_before_sampling_the_curve() {
    let text=STAGE.replace("2.rotate -y steer x spin",
        "2.span 3 0 0 -2\n2.end_slide -x steer z spin\n2.section .5 1\n2.sag lift\n3.body static\n3.shape ball .2\n3.position 9 2 -4");
    let mut world = store::parse_in("../../scenes".as_ref(), &text, "").unwrap();
    let mut poses = Kernel::new(&world.scene).bodies();
    poses[1].rotation = Quat::from_rotation_y(std::f32::consts::FRAC_PI_2).to_array();
    let line = &world.lighting.mounts[&2];
    let values = &mut world.scene.values;
    let rest = render::part_pose(line, &poses, values).unwrap();
    values.insert("spin".into(), 1.);
    values.insert("steer".into(), 3.);
    let moved = render::part_pose(line, &poses, values).unwrap();
    let start = Vec3::from_array(moved.position);
    let end = start + Quat::from_array(moved.rotation) * Vec3::NEG_Z * moved.scale_z;
    assert!(start.distance(Vec3::new(4.5, 0.875, -0.5)) < 1e-5);
    assert!(end.distance(Vec3::new(8., 2., -1.)) < 1e-5);
    values.remove("steer");
    assert!(render::part_pose(line, &poses, values).is_none());
    values.insert("steer".into(), f64::MAX);
    assert!(render::part_pose(line, &poses, values).is_none());
    values.insert("spin".into(), 0.);
    values.insert("steer".into(), 0.);
    assert_eq!(render::part_pose(line, &poses, values).unwrap(), rest);
}

#[test]
fn two_sections_meet_between_current_anchors() {
    let text=STAGE.replace("2.rotate -y steer x spin",
        "2.span 3 0 0 -2\n2.section 0 .5\n2.sag spin\n3.body static\n3.shape ball .2\n3.position 9 2 -4");
    let mut world = store::parse_in("../../scenes".as_ref(), &text, "").unwrap();
    let mut poses = Kernel::new(&world.scene).bodies();
    poses[1].rotation = Quat::from_rotation_y(std::f32::consts::FRAC_PI_2).to_array();
    let mut line = world.lighting.mounts[&2].as_ref().clone();
    let values = &mut world.scene.values;
    let segment = |part: &store::mount::Mount,
                   poses: &[kernel::BodyState],
                   values: &std::collections::BTreeMap<String, f64>| {
        let pose = render::part_pose(part, poses, values).unwrap();
        let start = Vec3::from_array(pose.position);
        (
            start,
            start + Quat::from_array(pose.rotation) * Vec3::NEG_Z * pose.scale_z,
        )
    };
    values.insert("spin".into(), 1.25);
    let (a, b) = segment(&line, &poses, values);
    assert!(a.distance(Vec3::new(1., 0.25, 0.)) < 1e-5);
    assert!(b.distance(Vec3::new(4., -0.125, -2.)) < 1e-5);
    line.span.as_mut().unwrap().section = [0.5, 1.];
    let (c, d) = segment(&line, &poses, values);
    assert!(c.distance(b) < 1e-5);
    assert!(d.distance(Vec3::new(7., 2., -4.)) < 1e-5);
    values.insert("spin".into(), -2.);
    assert!(segment(&line, &poses, values).0.distance((a + d) / 2.) < 1e-5);
    assert!(render::part_pose(&line, &poses[..1], values).is_none());
    assert!(render::part_pose(&line, &poses[1..], values).is_none());
    poses[1].rotation = Quat::IDENTITY.to_array();
    poses[1].position = [1., 4., 2.];
    assert!(
        segment(&line, &poses, values)
            .1
            .distance(Vec3::new(1., 4., 0.))
            < 1e-5
    );
    poses[1].position = [1., 0.25, 2.];
    values.insert("spin".into(), 1.);
    assert!(render::part_pose(&line, &poses, values).is_none());
}

#[test]
fn local_translation_and_intrinsic_angles_use_the_current_parent() {
    let mut world = stage();
    let mount = &world.lighting.mounts[&2];
    let mut k = Kernel::new(&world.scene);
    k.step(Input::default());
    let mut state = k.bodies()[0];
    assert!((state.position[0] - 0.05).abs() < 1e-5);
    let values = &mut world.scene.values;
    let half_turn = std::f64::consts::PI;
    values.insert("steer".into(), half_turn / 2.);
    values.insert("spin".into(), half_turn);
    let (at, q) = render::mount_pose(mount, &state, values).unwrap();
    assert!((at[0] - 1.05).abs() < 1e-5 && at[1] == 0.25 && at[2] == 0.);
    let h = std::f32::consts::FRAC_1_SQRT_2;
    for (a, b) in q.into_iter().zip([h, 0., h, 0.]) {
        assert!((a - b).abs() < 1e-5);
    }
    state.rotation = [0., h, 0., h];
    let (at, q) = render::mount_pose(mount, &state, values).unwrap();
    for (a, b) in at.into_iter().zip([0.05, 0.25, -1.]) {
        assert!((a - b).abs() < 1e-5, "turned origin {at:?}");
    }
    assert!((q[0] - 1.).abs() < 1e-5);
    values.remove("lift");
    assert!(render::mount_pose(mount, &state, values).is_none());
}

#[test]
fn removing_and_restoring_the_parent_or_switch_restores_the_picture() {
    let Some(mut renderer) = Renderer::new(Size {
        width: 320,
        height: 180,
    })
    .unwrap() else {
        println!("SKIPPED: no graphics adapter for mounted parts");
        return;
    };
    let mut world = stage();
    let bodies = Kernel::new(&world.scene).bodies();
    let mut draw = |w: &store::World, poses: &[kernel::BodyState]| {
        renderer
            .frame(&w.scene, poses, &w.scene.views[0], &[], w)
            .unwrap()
            .rgba
    };
    let original = draw(&world, &bodies);
    world.scene.values.insert("lift".into(), -1.);
    let shifted = draw(&world, &bodies);
    world.scene.values.insert("fitted".into(), 0.);
    let hidden = draw(&world, &bodies);
    let diff = |a: &[u8], b: &[u8]| {
        a.chunks_exact(4)
            .zip(b.chunks_exact(4))
            .filter(|(p, q)| p != q)
            .count()
    };
    assert!(diff(&original, &shifted) > 1000);
    assert!(diff(&shifted, &hidden) > 1000);
    let mut detached = stage();
    detached.scene.bodies.clear();
    let empty = draw(&detached, &[]);
    let no_parent =
        store::parse("90.view 45\n90.position 0 0 6\n90.target 0 0 0\nworld.complete").unwrap();
    assert!(draw(&no_parent, &[]) == empty);
    assert!(draw(&stage(), &bodies) == original);
}

#[test]
fn a_coloured_part_is_tinted_and_an_uncoloured_one_is_unchanged() {
    let Some(mut renderer) = Renderer::new(Size {
        width: 320,
        height: 180,
    })
    .unwrap() else {
        println!("SKIPPED: no graphics adapter for coloured parts");
        return;
    };
    let plain = stage();
    let tinted = store::parse_in(
        "../../scenes".as_ref(),
        &format!("2.colour 1 0 0\n{STAGE}"),
        "",
    )
    .unwrap();
    assert_eq!(plain.scene, tinted.scene);
    let bodies = Kernel::new(&plain.scene).bodies();
    let mut draw = |w: &store::World| {
        renderer
            .frame(&w.scene, &bodies, &w.scene.views[0], &[], w)
            .unwrap()
            .rgba
    };
    let white = draw(&plain);
    let red = draw(&tinted);
    // Only the part's own pixels change. They lose green and blue, not red.
    let changed: Vec<_> = white
        .chunks_exact(4)
        .zip(red.chunks_exact(4))
        .filter(|(p, q)| p != q)
        .collect();
    let kept = changed
        .iter()
        .filter(|(p, q)| q[0].abs_diff(p[0]) <= 2 && q[1] < p[1] / 2 && q[2] < p[2] / 2)
        .count();
    println!(
        "{} pixels changed, {kept} kept red and lost green and blue",
        changed.len()
    );
    assert!(changed.len() > 1000);
    assert!(kept * 100 >= changed.len() * 95);
    assert!(draw(&plain) == white);
}
