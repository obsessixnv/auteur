//! Luminous strokes and the emission of solids can dim independently.
use kernel::Kernel;
use render::{Looks, PbrSettings, RenderMode, Renderer, Size, View};

#[test]
fn a_darkened_emitter_stays_opaque_and_keeps_its_neighbours_bright() {
    let size = Size {
        width: 320,
        height: 240,
    };
    let mut scene = store::parse(
        "1.body static
1.shape box 7 5 .05
1.position 0 0 -1
1.colour .04 .13 .91
1.unlit on
2.body static
2.shape box 1.4 2 .12
2.position -1 0 0
2.colour .05 .29 .07
2.emission 1 0 0
2.fade left
3.body static
3.shape box 1.4 2 .12
3.position 1 0 0
3.colour .05 .29 .07
3.emission 1 0 0
3.fade right
value.left 0
value.right 1
world.complete\n",
    )
    .unwrap();
    let poses = Kernel::new(&scene.scene).bodies();
    let view = View {
        id: 9,
        position: [0., 0., 5.],
        target: [0.; 3],
        fov: 48.,
    };
    for mode in [
        RenderMode::Pbr(PbrSettings::default()),
        RenderMode::Balanced,
        RenderMode::Judge,
    ] {
        let Some(mut renderer) = Renderer::with_mode(size, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for solid emitters");
            return;
        };
        let mut shot = |world: &store::World| {
            renderer
                .frame(&world.scene, &poses, &view, &[], Looks::from(world))
                .unwrap()
        };
        let mut reference = scene.clone();
        reference.lighting.fades.clear();
        reference
            .lighting
            .bodies
            .get_mut(&2)
            .unwrap()
            .finish
            .emission = None;
        let reference = shot(&reference);
        let mut adjust = |left, right| {
            scene.scene.values.insert("left".into(), left);
            scene.scene.values.insert("right".into(), right);
            shot(&scene)
        };
        let a = adjust(-1., 2.);
        let b = adjust(1., 0.);
        let half = adjust(0.25, 0.);
        assert!(adjust(0., 1.).rgba == a.rgba);
        assert!(a.rgba == reference.rgba);
        if mode == RenderMode::Judge {
            assert!(a.rgba == b.rgba);
            continue;
        }
        let left = |p: &render::Picture| p.pixel(106, 120);
        let right = |p: &render::Picture| p.pixel(214, 120);
        println!(
            "{mode:?} solid left {:?} -> {:?} -> {:?}",
            left(&a),
            left(&half),
            left(&b)
        );
        assert!(left(&a)[0] < left(&half)[0] && left(&half)[0] < left(&b)[0]);
        assert!(left(&b)[0] > left(&a)[0].saturating_add(40));
        assert!(right(&a)[0] > right(&b)[0].saturating_add(40));
        assert!(a.pixel(160, 120)[2] > left(&a)[2].saturating_add(40));
    }
}

#[test]
fn additive_emitters_are_depth_tested_and_keep_the_backdrop() {
    let size = Size {
        width: 320,
        height: 240,
    };
    let world = store::parse(
        "1.body static
1.shape box 7 5 .05
1.position 0 0 -1
1.colour .08 .36 .67
1.unlit on
2.body static
2.shape box 3.2 1 .05
2.position 0 0 0
2.colour .8 .05 .05
2.emission .25 0 0
2.additive on
3.body static
3.shape box .68 2 .12
3.position 0 0 1
3.colour .15 .15 .15
3.unlit on
world.complete\n",
    )
    .unwrap();
    let mut solid = world.clone();
    solid.lighting.bodies.get_mut(&2).unwrap().finish.additive = false;
    let view = View {
        id: 9,
        position: [0., 0., 5.],
        target: [0.; 3],
        fov: 48.,
    };
    for mode in [
        RenderMode::Pbr(PbrSettings {
            fog: false,
            occlusion: false,
            bloom: false,
            ..Default::default()
        }),
        RenderMode::Balanced,
        RenderMode::Judge,
    ] {
        let Some(mut r) = Renderer::with_mode(size, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for additive surfaces");
            return;
        };
        let mut shot = |w: &store::World, height: f32| {
            let mut poses = Kernel::new(&w.scene).bodies();
            poses[1].position[1] = height;
            r.frame(&w.scene, &poses, &view, &[], Looks::from(w))
                .unwrap()
        };
        let a = shot(&world, 0.);
        let background = shot(&world, 12.);
        let opaque = shot(&solid, 0.);
        assert!(a.rgba == shot(&world, 0.).rgba);
        if mode == RenderMode::Judge {
            assert!(a.rgba == opaque.rgba);
            continue;
        }
        let at = |p: &render::Picture| p.pixel(210, 120);
        let (light, plain, paint) = (at(&a), at(&background), at(&opaque));
        println!("{mode:?} additive {light:?} backdrop {plain:?} solid {paint:?}");
        assert!(light[0] > plain[0].saturating_add(30));
        assert!(light[2] > paint[2].saturating_add(30));
        assert!(light[2].abs_diff(plain[2]) < 16);
        // Central post receives no additive contribution. Allow the small
        // spread of the balanced mode's lens around the nearer silhouette.
        for channel in 0..3 {
            assert!(a.pixel(160, 120)[channel].abs_diff(background.pixel(160, 120)[channel]) < 6);
        }
        let mut controlled = world.clone();
        controlled.lighting.fades.insert(2, "scale".into());
        let mut adjust = |value| {
            controlled.scene.values.insert("scale".into(), value);
            shot(&controlled, 0.)
        };
        let half = adjust(0.5);
        assert!(adjust(-1.).rgba == background.rgba);
        assert!(adjust(1.7).rgba == a.rgba);
        assert!(plain[0] < at(&half)[0] && at(&half)[0] < light[0]);
        assert!(half.rgba == adjust(0.5).rgba);
    }
}
