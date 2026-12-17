//! Contact shading follows a moving caster and leaves lifted or distant receivers clean.
use bevy::math::Quat;
use kernel::Kernel;
use render::{Looks, PbrSettings, RenderMode, Renderer, Size, View};

#[test]
fn the_capsule_turns_and_lifts_with_its_body() {
    let size = Size {
        width: 320,
        height: 240,
    };
    let world = store::parse(
        "1.body static
1.shape box 14 .1 14
1.position 0 -.05 0
1.colour .68 .68 .68
1.unlit on
2.body static
2.shape ball .04
2.position 0 .24 0
2.capsule_shadow .22 .93 -.48 0 0 .48 0 0
world.complete\n",
    )
    .unwrap();
    let mut before = world.clone();
    before.lighting.capsule_shadows.clear();
    let view = View {
        id: 4,
        position: [0., 4., 0.03],
        target: [0.; 3],
        fov: 48.,
    };
    for mode in [
        RenderMode::Pbr(PbrSettings {
            fog: false,
            ..Default::default()
        }),
        RenderMode::Balanced,
        RenderMode::Pbr(PbrSettings {
            occlusion: false,
            ..Default::default()
        }),
        RenderMode::Judge,
    ] {
        let Some(mut r) = Renderer::with_mode(size, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for capsule occlusion");
            return;
        };
        let mut shot = |w: &store::World, y, angle| {
            let mut poses = Kernel::new(&w.scene).bodies();
            poses[1].position[1] = y;
            poses[1].rotation = Quat::from_rotation_y(angle).to_array();
            r.frame(&w.scene, &poses, &view, &[], Looks::from(w))
                .unwrap()
        };
        let a = shot(&world, 0.24, 0.);
        let plain = shot(&before, 0.24, 0.);
        let b = shot(&world, 0.24, std::f32::consts::FRAC_PI_2);
        let mut horizontal = 0;
        let mut vertical = 0;
        let mut changed = 0;
        for y in 0..size.height {
            for x in 0..size.width {
                let dry = plain.pixel(x, y)[0];
                if dry.saturating_sub(a.pixel(x, y)[0]) > 8 {
                    changed += 1;
                    if y.abs_diff(120) < 7 && x.abs_diff(160) > 21 {
                        horizontal += 1;
                    }
                    assert!(x.abs_diff(160) < 100 && y.abs_diff(120) < 70);
                }
                if dry.saturating_sub(b.pixel(x, y)[0]) > 8
                    && x.abs_diff(160) < 7
                    && y.abs_diff(120) > 21
                {
                    vertical += 1;
                }
            }
        }
        println!("{mode:?} contact pixels {changed}, horizontal {horizontal}, vertical {vertical}");
        if matches!(
            mode,
            RenderMode::Judge
                | RenderMode::Pbr(PbrSettings {
                    occlusion: false,
                    ..
                })
        ) {
            assert_eq!(changed, 0);
        } else {
            assert!(changed > 700 && horizontal > 240 && vertical > 240);
            assert!(a.pixel(190, 120)[0].saturating_add(20) < b.pixel(190, 120)[0]);
        }
        assert!(
            shot(&world, 1.3, 0.) == shot(&before, 1.3, 0.),
            "lifted caster still darkened the ground"
        );
        assert!(
            shot(&world, 0.24, 0.) == a,
            "contact left a history after a cut"
        );
    }
}
