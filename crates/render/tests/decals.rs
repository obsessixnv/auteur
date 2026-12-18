//! A floor marking spans a step, sits behind a pillar and leaves the same
//! scene untouched after a seek or an edit. No flat mesh above the floor.
use bevy::math::Quat;
use kernel::Kernel;
use render::{Looks, PbrSettings, Picture, RenderMode, Renderer, Size, View};
use store::{lighting::Decal, model::Texture, panel::Atlas};

const SIZE: Size = Size {
    width: 384,
    height: 216,
};

fn room() -> store::World {
    let mut scene = store::parse(
        "1.body static
1.shape box 12 .2 12
1.position 0 -.1 0
1.unlit on
1.colour .36 .36 .36
2.body static
2.shape box 4 .14 6
2.position 2 .07 0
2.unlit on
2.colour .24 .24 .24
3.body static
3.shape box .9 .95 .94
3.position 0 .475 0
3.colour .42 .41 .4
3.unlit on
5.body static
5.shape ball .01
5.position 0 -.02 0
5.collision off
6.body static
6.shape ball .01
6.position 0 -.02 0
6.collision off
value.wake 1
world.complete\n",
    )
    .unwrap();
    scene.lighting.decal_sheet = Some(
        Atlas {
            file: "paint.png".into(),
            revision: 71,
            texture: Texture {
                width: 4,
                height: 1,
                base_level_only: true,
                rgba: [
                    255u8, 0, 0, 255, 0, 0, 255, 255, 0, 255, 0, 255, 255, 255, 255, 0,
                ]
                .into(),
            },
        }
        .into(),
    );
    scene.lighting.decals.insert(
        5,
        Decal {
            width: 4.,
            length: 2.6,
            thickness: 0.56,
            intensity: 2.85,
            opacity: 1.,
            crop: Some([0, 0, 2, 1]),
        },
    );
    scene.lighting.fades.insert(5, "wake".to_string());
    scene
}

fn shot(renderer: &mut Renderer, scene: &store::World, turn: f32) -> Picture {
    let view = View {
        id: 7,
        position: [0., 5., 0.53],
        target: [0.; 3],
        fov: 48.,
    };
    let mut poses = Kernel::new(&scene.scene).bodies();
    poses[3].rotation = Quat::from_rotation_y(turn).to_array();
    renderer
        .frame(&scene.scene, &poses, &view, &[], Looks::from(scene))
        .unwrap()
}

fn changed(a: &Picture, b: &Picture) -> usize {
    a.rgba
        .chunks_exact(4)
        .zip(b.rgba.chunks_exact(4))
        .filter(|(l, r)| (0..3).any(|c| l[c].abs_diff(r[c]) > 8))
        .count()
}

#[test]
fn a_decal_reaches_both_treads_and_stays_behind_the_pillar() {
    for mode in [
        RenderMode::Pbr(PbrSettings {
            bloom: false,
            ..Default::default()
        }),
        RenderMode::Balanced,
        RenderMode::Pbr(Default::default()),
        RenderMode::Judge,
    ] {
        let Some(mut r) = Renderer::with_mode(SIZE, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for surface marks");
            return;
        };
        let w = room();
        let mut bare = w.clone();
        bare.lighting.decals.clear();
        let plain = shot(&mut r, &bare, 0.);
        let full = shot(&mut r, &w, 0.);
        let pixels = changed(&plain, &full);
        println!(
            "{mode:?} covered {pixels}, lower {:?}, upper {:?}",
            full.pixel(120, 108),
            full.pixel(264, 108)
        );
        if mode == RenderMode::Judge {
            assert!(plain == full);
            continue;
        }
        assert!((16600..28500).contains(&pixels));
        // Bloom spreads the bright pattern over nearby pixels after the
        // depth test. Require exact isolation in the pass without bloom.
        let unchanged = |a: &Picture, b: &Picture, x, y| {
            let left = a.pixel(x, y);
            let right = b.pixel(x, y);
            let spread = left
                .iter()
                .zip(right)
                .map(|(l, r)| l.abs_diff(r))
                .max()
                .unwrap();
            let limit = if matches!(mode, RenderMode::Pbr(PbrSettings { bloom: false, .. })) {
                0
            } else {
                5
            };
            assert!(spread <= limit, "{mode:?} at {x},{y} {left:?} vs {right:?}");
        };
        for (x, y) in [(192, 108), (53, 123), (312, 103), (156, 19)] {
            unchanged(&plain, &full, x, y);
        }
        // Open the view onto the decal. Hiding the projector's own
        // geometry leaves the mark, while its fade still removes it.
        let mut cut = w.clone();
        cut.lighting.opacities.insert(3, "cover".into());
        cut.lighting.opacities.insert(5, "cover".into());
        cut.scene.values.insert("cover".into(), 0.);
        let exposed = shot(&mut r, &cut, 0.);
        cut.scene.values.insert("wake".into(), 0.);
        let clear = shot(&mut r, &cut, 0.);
        assert!(exposed.pixel(179, 108)[0] > clear.pixel(179, 108)[0].saturating_add(25));
        assert!(exposed.pixel(205, 108)[2] > clear.pixel(205, 108)[2].saturating_add(25));
        let reversed = shot(&mut r, &w, std::f32::consts::PI);
        for (x, channel) in [(120, 0), (264, 2)] {
            let a = full.pixel(x, 108);
            let b = reversed.pixel(x, 108);
            assert!(a[channel] > a[2 - channel].saturating_add(20));
            assert!(b[2 - channel] > b[channel].saturating_add(20));
        }
        let mut half = w.clone();
        half.scene.values.insert("wake".into(), 0.25);
        let partial = shot(&mut r, &half, 0.);
        let red = |p: &Picture| p.pixel(120, 108)[0];
        assert!(red(&plain) < red(&partial) && red(&partial) < red(&full));
        half.scene.values.insert("wake".into(), 0.);
        assert!(plain == shot(&mut r, &half, 0.));
        let mut shallow = w.clone();
        shallow.lighting.decals.get_mut(&5).unwrap().thickness = 0.14;
        let low = shot(&mut r, &shallow, 0.);
        unchanged(&low, &full, 120, 108);
        unchanged(&low, &plain, 264, 108);
        let mut overlay = w.clone();
        let mut top = overlay.lighting.decals[&5];
        top.crop = Some([2, 0, 1, 1]);
        overlay.lighting.decals.insert(6, top);
        let paint = shot(&mut r, &overlay, 0.);
        assert!(paint.pixel(120, 108)[1] > paint.pixel(120, 108)[0].saturating_add(40));
        overlay.lighting.decals.get_mut(&6).unwrap().crop = Some([3, 0, 1, 1]);
        assert!(full == shot(&mut r, &overlay, 0.));
        assert!(plain == shot(&mut r, &bare, 0.));
        assert!(full == shot(&mut r, &w, 0.));
    }
}
