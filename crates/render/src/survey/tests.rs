use super::*;
use kernel::Kernel;

const SET: &str = "1.body static
1.shape box 4 2 .12
1.position 0 0 -3
2.body static
2.shape box .9 .9 .5
2.position 0 0 -1.6
2.opacity open
value.open 1
7.view 90
7.position 0 0 0
7.target 0 0 -4
world.complete
";

fn read(world: &store::World, mode: RenderMode) -> Survey {
    let bodies = Kernel::new(&world.scene).bodies();
    let grid = Grid::new(
        Size {
            width: 160,
            height: 120,
        },
        1,
    )
    .unwrap();
    measure(
        world,
        &world.scene,
        &bodies,
        &world.scene.views[0],
        grid,
        &[vec![[1, 1]], vec![[2, 2]], vec![[1, 2]]],
        mode,
    )
    .unwrap()
}

#[test]
fn the_nearest_surface_and_all_projected_subjects_are_independent() {
    let mut world = store::parse(SET).unwrap();
    let full = read(&world, RenderMode::Balanced);
    let centre = 60 * 160 + 80;
    assert_eq!(full.samples[centre].projected, 7);
    assert_eq!(full.samples[centre].slot, 2);
    assert!((full.samples[centre].depth_m - 1.35).abs() < 0.00001);
    let count = |s: &Survey| s.samples.iter().filter(|p| p.slot == 2).count();
    assert_eq!(count(&full), 1600);
    world.scene.values.insert("open".into(), 0.5);
    let half = read(&world, RenderMode::Balanced);
    assert_eq!(count(&half), 800);
    world.scene.values.insert("open".into(), 0.);
    let clear = read(&world, RenderMode::Balanced);
    assert_eq!(count(&clear), 0);
    assert_eq!(clear.samples[centre].projected, 5);
    assert_eq!(clear.samples[centre].slot, 1);
    assert!((clear.samples[centre].depth_m - 2.94).abs() < 0.00001);
    assert_eq!(read(&world, RenderMode::Judge), full);
}

fn chart() -> Model {
    Model {
        positions: vec![[-1., -1., 0.], [1., -1., 0.], [1., 1., 0.], [-1., 1., 0.]],
        uvs: vec![[0., 1.], [1., 1.], [1., 0.], [0., 0.]],
        indices: vec![0, 1, 2, 0, 2, 3],
        ..Default::default()
    }
}

#[test]
fn the_angular_footprint_depends_on_uvs_distance_and_delivery_resolution() {
    let mut world = store::parse(SET).unwrap();
    world.scene.values.insert("open".into(), 0.);
    let mut card = chart();
    world.models.insert(1, card.clone().into());
    let mut bodies = Kernel::new(&world.scene).bodies();
    for step in [1, 3, 5, 7, 9, 11, 13, 15] {
        for h in [120, 480] {
            for z in [2., 3., 5.] {
                bodies[0].position[2] = -z;
                let grid = Grid::new(
                    Size {
                        width: h,
                        height: h,
                    },
                    step,
                )
                .unwrap();
                let m = measure(
                    &world,
                    &world.scene,
                    &bodies,
                    &world.scene.views[0],
                    grid,
                    &[],
                    RenderMode::Balanced,
                )
                .unwrap();
                let p = m.samples[(grid.rows / 2 * grid.columns + grid.columns / 2) as usize];
                assert_eq!(p.slot, 1);
                let scale = z / h as f32;
                for (d, e) in p.duv.into_iter().zip([scale, 0., 0., scale]) {
                    assert!((d - e).abs() < 1e-6);
                }
            }
        }
    }
    for i in [1, 4] {
        card.indices.swap(i, i + 1);
    }
    world.models.insert(1, card.into());
    assert!(
        read(&world, RenderMode::Balanced)
            .samples
            .iter()
            .all(|p| p.slot == 0)
    );
}

#[test]
fn near_plane_clips_a_sloping_surface_with_perspective_correct_derivatives() {
    let mut world = store::parse(SET).unwrap();
    world.scene.values.insert("open".into(), 0.);
    let mut card = chart();
    // In camera coordinates positive depth is 1 + x. The left edge is on
    // the eye plane. On a scan line, x = t/(1-t), t=(column-80)/60.
    for p in &mut card.positions {
        p[2] = 2. - p[0];
    }
    world.models.insert(1, card.into());
    let m = read(&world, RenderMode::Balanced);
    for col in 2..108 {
        let p = m.samples[60 * 160 + col];
        assert_eq!(p.slot, 1, "{col}");
        // The clipped quad from face zero is still one source face.
        // On this row the shared diagonal runs through column 79.
        if col != 79 {
            assert_eq!(p.triangle, u32::from(col < 79), "column {col}");
        }
        let d = 1. / (1. - (col as f32 + 0.5 - 80.) / 60.);
        assert!((p.depth_m - d).abs() < 0.00005, "{p:?} at {col}");
        assert!((p.duv[0] - d * d / 120.).abs() < 0.00001);
        assert!(p.duv[2].abs() < 0.00001);
        assert!((p.duv[3] - d / 120.).abs() < 0.00001);
    }
    assert_eq!(m.samples[60 * 160 + 111].slot, 0);
}

#[test]
fn the_projected_mesh_follows_animated_pivots_including_the_centre_blend() {
    let w = store::load(std::path::Path::new("../../scenes/pennant/ribbon.world")).unwrap();
    let mut bodies = Kernel::new(&w.scene).bodies();
    let grid = Grid::new(
        Size {
            width: 512,
            height: 320,
        },
        1,
    )
    .unwrap();
    let centres = |poses: &[BodyState]| {
        let map = measure(
            &w,
            &w.scene,
            poses,
            &w.scene.views[0],
            grid,
            &[vec![[10, 10]]],
            RenderMode::Balanced,
        )
        .unwrap();
        assert_eq!(map.owners.len(), 1);
        assert_eq!(map.owners[0].id, 10);
        assert_eq!(map.owners[0].kind, "deform");
        [168, 256, 344].map(|x| {
            let hits: Vec<_> = (0..320)
                .filter(|r| map.samples[r * 512 + x].projected == 1)
                .collect();
            assert!((48..86).contains(&hits.len()));
            hits.iter().sum::<usize>() as f32 / hits.len() as f32
        })
    };
    let a = centres(&bodies);
    bodies[1].position[1] += 0.8;
    let b = centres(&bodies);
    for (i, d) in [9., 44., 79.].into_iter().enumerate() {
        assert!((a[i] - b[i] - d).abs() < 2.);
    }
}

#[test]
fn visible_mounts_use_their_own_ids_and_dither_and_lod_follow_the_camera() {
    use store::{model::Detail, mount::Mount};
    let mut world = store::parse(SET).unwrap();
    let mut m = chart();
    let mut reduced = chart();
    reduced.indices.truncate(3);
    m.detail = Some(Box::new(Detail {
        pixels: 60,
        reduced,
    }));
    world.lighting.mounts.insert(
        12,
        Mount {
            parent: 1,
            position: [0., 0., 0.3],
            slide: vec![],
            rotate: vec![],
            show: Some("door".into()),
            span: None,
            model: m.into(),
            appearance: Default::default(),
        }
        .into(),
    );
    world.scene.values.insert("door".into(), 1.);
    world.scene.values.insert("open".into(), 0.);
    let a = read(&world, RenderMode::Balanced);
    assert_eq!(a.owners[2].id, 12);
    assert!(a.owners[2].reduced);
    assert_eq!(a.owners[2].triangles, 1);
    let count = |s: &Survey| s.samples.iter().filter(|p| p.slot == 3).count();
    assert!(count(&a) > 880);
    world.lighting.opacities.insert(12, "open".into());
    assert_eq!(count(&read(&world, RenderMode::Balanced)), 0);
    world.scene.values.insert("open".into(), 0.5);
    let half = read(&world, RenderMode::Balanced);
    assert!(count(&half) > 0 && count(&half) < count(&a));
    world.scene.views[0].fov = 45.;
    let close = read(&world, RenderMode::Balanced);
    assert!(!close.owners[2].reduced);
    world.scene.values.insert("door".into(), 0.);
    assert_eq!(read(&world, RenderMode::Balanced).owners.len(), 2);
}

#[test]
fn empty_or_unbounded_measurements_are_refused() {
    let sz = Size {
        width: 1920,
        height: 1080,
    };
    for step in [0, 1, 2, 4, 16, 17] {
        assert!(Grid::new(sz, step).is_err());
    }
    assert!(
        Grid::new(
            Size {
                width: 0,
                height: 1
            },
            3
        )
        .is_err()
    );
    let g = Grid::new(sz, 3).unwrap();
    let w = store::parse(SET).unwrap();
    let b = Kernel::new(&w.scene).bodies();
    for parts in [
        vec![vec![]],
        vec![vec![[9, 1]]],
        vec![vec![[1, 1]]; 33],
        vec![vec![[1, 1]; 257]],
    ] {
        assert!(
            measure(
                &w,
                &w.scene,
                &b,
                &w.scene.views[0],
                g,
                &parts,
                RenderMode::Judge
            )
            .is_err()
        );
    }
    assert!(
        measure(
            &w,
            &w.scene,
            &b[..1],
            &w.scene.views[0],
            g,
            &[],
            RenderMode::Judge
        )
        .is_err()
    );
}
