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
