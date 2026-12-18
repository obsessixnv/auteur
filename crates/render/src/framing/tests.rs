use super::*;
use kernel::Kernel;
use store::lighting::Appearance;

fn panel(width: f32) -> Model {
    let mut m = Model::default();
    for x in 0..24 {
        let start = x as f32 * width / 12. - width;
        let end = (x + 1) as f32 * width / 12. - width;
        let i = m.positions.len() as u32;
        m.positions.extend([
            [start, -width, 0.],
            [end, -width, 0.],
            [end, width, 0.],
            [start, width, 0.],
        ]);
        m.indices.extend([i, i + 1, i + 2, i, i + 2, i + 3]);
    }
    m
}

fn scene() -> (store::World, Vec<BodyState>, View) {
    let mut world = store::parse(
        "1.body static
1.shape ball .001
1.collision off
1.position 0 0 2
2.body static
2.shape ball .001
2.position 0 0 3
world.complete\n",
    )
    .unwrap();
    let m = Arc::new(panel(2.5));
    world.models.insert(1, m.clone());
    world.models.insert(2, m);
    let poses = Kernel::new(&world.scene).bodies();
    let view = View {
        id: 7,
        position: [0., 0., 5.],
        target: [0.; 3],
        fov: 48.,
    };
    (world, poses, view)
}

#[test]
fn lens_follows_a_plane_instead_of_the_distance_to_an_off_axis_point() {
    let (mut w, b, v) = scene();
    w.lighting.focus = Some(["rack".into(), "iris".into()]);
    let f = Framing::new(&w, |_| true);
    let mut values = BTreeMap::from([("rack".into(), 5.), ("iris".into(), 48.)]);
    let off_axis = f.sample(&v, &b, &values, [1.55, 0., 0.], 10., 0.05);
    assert_eq!(
        f.optics(&v, &values, &off_axis, 900),
        Some([5., 5., 48., 0.])
    );
    let near = f.sample(&v, &b, &values, [0., 0., 3.75], 10., 0.05);
    let a = f.optics(&v, &values, &near, 900).unwrap();
    let big = f.optics(&v, &values, &near, 1800).unwrap();
    assert_eq!(a, [1.25, 5., 48., 11.25]);
    assert_eq!(big[3], 22.);
    values.insert("iris".into(), 0.);
    assert_eq!(f.optics(&v, &values, &near, 900), Some([1.25, 5., 0., 0.]));
    let behind = f.sample(&v, &b, &values, [0., 0., 7.], 10., 0.05);
    assert_eq!(f.optics(&v, &values, &behind, 900), None);
}

#[test]
fn the_nearest_mesh_wins_even_with_a_disabled_or_tiny_collider() {
    let (mut w, mut b, v) = scene();
    let f = Framing::new(&w, |_| true);
    assert_eq!(f.models.len(), 1);
    let shot = |f: &Framing, b: &[BodyState]| f.sample(&v, b, &w.scene.values, v.target, 5., 0.08);
    let first = shot(&f, &b);
    assert_eq!(first.sampled, 0x7fff);
    assert_eq!(first.screen, Some([0.5, 0.5]));
    assert!(first.hits.iter().all(|h| h.unwrap().id == 2));
    assert!((first.hits[7].unwrap().distance - 2.).abs() < 1e-5);
    for seed in 0..24 {
        b[0].position[2] = 3. + (seed % 3) as f32 * 0.1;
        b[0].rotation = Quat::from_rotation_y(seed as f32 * 0.21).to_array();
        let crossing = shot(&f, &b).hits[7].unwrap();
        assert!(
            (crossing.distance - (5. - b[0].position[2])).abs() < 0.0001,
            "pose {seed}, {crossing:?}"
        );
        if seed % 3 != 0 || seed == 0 {
            assert_eq!(crossing.id, 1);
        }
    }
    b[0].position = [0., 0., 2.];
    b[0].rotation = Quat::IDENTITY.to_array();
    assert_eq!(shot(&f, &b), first);
    let mut a = Appearance::default();
    a.finish.additive = true;
    w.lighting.bodies.insert(2, a);
    let f = Framing::new(&w, |_| true);
    assert_eq!(shot(&f, &b).hits[7].unwrap().id, 1);
    assert_eq!(Framing::new(&w, |id| id > 1).parts(), 0);
}

#[test]
fn near_clip_target_and_margin_bound_the_ray() {
    let (w, b, v) = scene();
    let f = Framing::new(&w, |_| true);
    let coverage = |p, reach, margin| f.sample(&v, &b, &w.scene.values, p, reach, margin);
    assert!(coverage([0., 0., 3.02], 7., 0.).hits[7].is_none());
    assert!(coverage([0., 0., 2.98], 7., 0.05).hits[7].is_none());
    assert!(coverage(v.target, 1.98, 0.).hits[7].is_none());
    assert_eq!(coverage([0., 0., 7.], 10., 0.).screen, None);
    assert_eq!(coverage([10., 0., 2.], 10., 0.).sampled, 0);
    assert_eq!(coverage([0., 0., 4.95], 10., 0.).sampled, 0);
    let edge = coverage([3.7, 0., 0.], 5., 0.);
    assert!(edge.sampled.count_ones() > 6 && edge.sampled.count_ones() < 15);
}

#[test]
fn an_opening_through_a_mesh_and_a_hidden_mount_stay_clear() {
    let (mut w, b, v) = scene();
    let mut window = panel(2.5);
    window.indices.drain((10 * 6)..(14 * 6));
    let frame = Arc::new(window);
    w.models.clear();
    w.lighting.mounts.insert(
        12,
        Arc::new(Mount {
            parent: 1,
            position: [0., 0., 0.],
            show: Some("door".into()),
            slide: vec![],
            rotate: vec![],
            span: None,
            model: frame,
            appearance: Appearance::default(),
        }),
    );
    let f = Framing::new(&w, |_| true);
    let mut shot = |show| {
        w.scene.values.insert("door".into(), show);
        f.sample(&v, &b, &w.scene.values, v.target, 5., 0.)
    };
    let a = shot(1.);
    assert!(a.hits[7].is_none());
    assert_eq!(a.hits[1].unwrap().id, 12);
    assert_eq!(shot(0.).hits, [None; 15]);
    assert_eq!(shot(1.), a);
}

#[test]
fn only_zero_coverage_opens_a_sightline_through_a_body_or_a_mount() {
    let (mut w, b, v) = scene();
    let frame = w.models.remove(&2).unwrap();
    w.lighting.mounts.insert(
        12,
        Arc::new(Mount {
            parent: 2,
            position: [0.; 3],
            show: None,
            slide: vec![],
            rotate: vec![],
            span: None,
            model: frame,
            appearance: Appearance::default(),
        }),
    );
    w.lighting.opacities = BTreeMap::from([(1, "wall".into()), (12, "door".into())]);
    let f = Framing::new(&w, |_| true);
    for (wall, door, expected) in [
        (1., 1., Some(12)),
        (1., 0., Some(1)),
        (-1., 0.03, None),
        (0., 0.03125, Some(12)),
        (0., 0., None),
    ] {
        let values = BTreeMap::from([("wall".into(), wall), ("door".into(), door)]);
        let frame = f.sample(&v, &b, &values, v.target, 5., 0.);
        assert_eq!(frame.sampled, 0x7fff);
        assert!(frame.hits.iter().all(|hit| hit.map(|p| p.id) == expected));
    }
}
