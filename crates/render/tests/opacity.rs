//! Two pillars share one paint. Only the left one opens the view onto
//! the blue wall. A nearer green rail must stay in front of both.
use kernel::Kernel;
use render::{PbrSettings, Picture, RenderMode, Renderer, Size};

const SIZE: Size = Size {
    width: 320,
    height: 240,
};
// Keep the backdrop and rail below the bloom knee for exact colour controls.
const HALL: &str = "
1.body static
1.shape box 8 6 .1
1.position 0 0 -2
1.colour .05 .12 .75
1.unlit on
2.body static
2.shape box 1.4 3.8 .5
2.position -1 0 0
2.colour .82 .125 .05
2.opacity left
3.body static
3.shape box 1.4 3.8 .5
3.position 1 0 0
3.colour .82 .125 .05
4.body static
4.shape box 5 .3 .1
4.position 0 -.8 1
4.colour .05 .75 .19
4.unlit on
value.left 1
8.view 48
8.position 0 0 5
8.target 0 0 0
world.complete
";

#[track_caller]
fn draw(r: &mut Renderer, w: &store::World) -> Picture {
    let poses = Kernel::new(&w.scene).bodies();
    r.frame(&w.scene, &poses, &w.scene.views[0], &[], w)
        .unwrap()
}

fn red(p: &Picture, start: u32) -> usize {
    (start..start + 48)
        .flat_map(|x| (64..144).map(move |y| p.pixel(x, y)))
        .filter(|[r, _, b, _]| r > b)
        .count()
}

#[test]
fn the_camera_mask_tracks_the_value_on_the_first_draw_and_after_a_cut() {
    // The map callback alone cannot distinguish a lost DX12 device from a
    // buffer error. Keep driver messages in this test binary's log.
    bevy::log::tracing_subscriber::fmt()
        .with_env_filter(
            "error,render=info,bevy_render::renderer=info,wgpu_hal::dx12::instance=debug",
        )
        .with_ansi(false)
        .with_writer(std::io::stderr)
        .init();
    for mode in [
        RenderMode::Pbr(PbrSettings::default()),
        RenderMode::Balanced,
        RenderMode::Pbr(PbrSettings {
            occlusion: false,
            bloom: false,
            antialias: false,
            ..Default::default()
        }),
        RenderMode::Judge,
    ] {
        let Some(mut r) = Renderer::with_mode(SIZE, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for opacity");
            return;
        };
        let mut world = store::parse(HALL).unwrap();
        let poses = Kernel::new(&world.scene).bodies();
        let mut opening = None;
        for (cut, reflected) in [false, true, false].into_iter().enumerate() {
            println!(
                "{mode:?} cut {cut} reflections {reflected} on {}",
                r.adapter()
            );
            world.lighting.environment.reflections = reflected;
            let mut plain = world.clone();
            plain.lighting.opacities.clear();
            let reference = draw(&mut r, &plain);
            world.scene.values.insert("left".into(), 1.);
            let full = draw(&mut r, &world);
            assert!(reference == full, "binding at one changed the original");
            let mut at = |v| {
                world.scene.values.insert("left".into(), v);
                r.single_frame(&world.scene, &poses, &world.scene.views[0], &[], &world)
                    .unwrap_or_else(|error| panic!("cut {cut}, opacity {v}: {error}"))
            };
            let half = at(0.5);
            let clear = at(0.);
            for (value, expected) in [(3., &full), (-1., &clear), (0.5, &half), (1., &full)] {
                let actual = at(value);
                assert!(
                    actual == *expected,
                    "cut {cut}, opacity {value}: {}",
                    difference(&actual, expected)
                );
            }
            if mode == RenderMode::Judge {
                assert!(full == clear && full == half);
                break;
            }
            let counts = [&full, &half, &clear].map(|p| red(p, 80));
            println!("{mode:?} reflections {reflected} covered {counts:?}");
            assert_eq!(counts, [3840, 1920, 0]);
            for p in [&full, &half, &clear] {
                assert_eq!(red(p, 192), 3840);
                assert_eq!(p.pixel(214, 120), full.pixel(214, 120));
                assert_eq!(p.pixel(106, 175), full.pixel(106, 175));
                assert!(p.pixel(106, 175)[1] > 120);
            }
            assert!(clear.pixel(106, 120)[2] > 120);
            if matches!(
                mode,
                RenderMode::Pbr(PbrSettings {
                    antialias: false,
                    ..
                })
            ) {
                for step in 0..=16 {
                    let shot = at(f64::from(step) / 16.);
                    assert_eq!(red(&shot, 80), step as usize * 240);
                }
            }
            world.scene.values.insert("left".into(), 0.);
            assert!(draw(&mut r, &world) == clear);
            assert!(draw(&mut r, &plain) == full, "opacity leaked across edit");
            if !reflected {
                if let Some(first) = opening.take() {
                    assert!(first == clear, "stale depth after leaving reflections");
                } else {
                    opening = Some(clear);
                }
            }
        }
    }
}

fn difference(actual: &Picture, expected: &Picture) -> String {
    assert_eq!(actual.size, expected.size);
    assert_eq!(actual.rgba.len(), expected.rgba.len());
    let mut changed = actual
        .rgba
        .chunks(4)
        .zip(expected.rgba.chunks(4))
        .enumerate()
        .filter(|(_, (a, b))| a != b);
    let (index, (got, wanted)) = changed.next().unwrap();
    let width = actual.size.width as usize;
    format!(
        "{} changed pixels, first at ({}, {}), {got:?} vs {wanted:?}",
        1 + changed.count(),
        index % width,
        index / width
    )
}

#[test]
fn a_hidden_mount_keeps_its_light_and_the_show_switch_still_turns_it_off() {
    let mut scene = store::parse_in(
        "../../scenes".as_ref(),
        "
1.body static
1.shape box 10 8 .1
1.position 0 0 -1
1.colour .47 .8 .9
2.mount 1
2.model models/star.gltf
2.position 0 0 1
2.show on
2.opacity screen
2.unlit on
2.light .25 .65 1 160000 7
value.on 1
value.screen 1
world.skylight 0
world.ambient .15 .15 .15 2
world.sun 0 1 .02 1 1 1 0
8.view 48
8.position 0 0 5
8.target 0 0 0
world.complete",
        "",
    )
    .unwrap();
    let Some(mut r) = Renderer::with_mode(SIZE, RenderMode::Balanced).unwrap() else {
        println!("SKIPPED: no graphics adapter for mounted opacity");
        return;
    };
    let mut at = |show, opacity| {
        scene.scene.values.insert("on".into(), show);
        scene.scene.values.insert("screen".into(), opacity);
        draw(&mut r, &scene)
    };
    let solid = at(1., 1.);
    let light = at(1., 0.);
    let dark = at(0., 0.);
    let changed = |a: &Picture, b: &Picture| {
        a.rgba
            .chunks_exact(4)
            .zip(b.rgba.chunks_exact(4))
            .filter(|(p, q)| (0..3).any(|c| p[c].abs_diff(q[c]) > 25))
            .count()
    };
    println!(
        "mount pixels {} light pixels {} side {:?} {:?} {:?}",
        changed(&solid, &light),
        changed(&light, &dark),
        solid.pixel(240, 120),
        light.pixel(240, 120),
        dark.pixel(240, 120)
    );
    assert!(changed(&solid, &light) > 2500);
    assert!(changed(&light, &dark) > 7500);
    assert!(light.pixel(240, 120)[2] > dark.pixel(240, 120)[2].saturating_add(35));
    assert!(light.pixel(240, 120)[2].abs_diff(solid.pixel(240, 120)[2]) <= 4);
    assert!(at(0., 1.) == dark);
    assert!(at(1., 1.) == solid);
    assert!(at(1., 0.) == light);
}

#[test]
fn the_opaque_shadow_survives_camera_fades_for_both_sun_and_lamp() {
    // Isolate direct light from screen-space occlusion and bloom.
    let mode = RenderMode::Pbr(PbrSettings {
        occlusion: false,
        bloom: false,
        antialias: false,
        ..Default::default()
    });
    let Some(mut r) = Renderer::with_mode(SIZE, mode).unwrap() else {
        println!("SKIPPED: no graphics adapter for opacity shadows");
        return;
    };
    for source in [
        "world.sun -.85 1 .02 1 1 1 10000",
        "world.sun 0 1 .02 1 1 1 0\n3.light 1 .68 .27 160000 7 shadow .12",
    ] {
        let scene = |fields: &str| {
            store::parse(&format!(
                "
1.body static
1.shape box 14 .2 12
1.position 0 -.1 0
1.colour .85 .78 .71
2.body static
2.shape box .55 1.65 .91
2.position 0 .825 0
2.colour .16 .15 .14
3.body static
3.shape ball .05
3.position -1.52 2.05 0
3.unlit on
world.ambient .27 .27 .35 8
world.skylight .03
8.view 45
8.position 0 5 7
8.target 0 0 0
{fields}
{source}
world.complete"
            ))
            .unwrap()
        };
        let solid = draw(&mut r, &scene(""));
        let exposed = draw(&mut r, &scene("2.opacity cover\nvalue.cover 0"));
        let partial = draw(&mut r, &scene("2.opacity cover\nvalue.cover .5"));
        let unshadowed = draw(&mut r, &scene("2.opacity cover\nvalue.cover 0\n2.unlit on"));
        let mut samples = 0;
        // The post projects to the right of the origin on this floor.
        for x in 180..212 {
            for y in 114..126 {
                let red = solid.pixel(x, y)[0];
                if unshadowed.pixel(x, y)[0] > red.saturating_add(35) {
                    samples += 1;
                    assert_eq!(exposed.pixel(x, y), solid.pixel(x, y));
                    assert_eq!(partial.pixel(x, y), solid.pixel(x, y));
                }
            }
        }
        println!("{source} unchanged shadow pixels {samples}");
        assert!(samples >= 120);
    }
}

#[test]
fn dimming_emission_and_opening_two_aligned_masks_are_independent() {
    // The green panel fits entirely behind the red emitter.
    let mut scene = store::parse(
        "1.body static
1.shape box 8 6 .1
1.position 0 0 -2
1.colour .05 .12 .75
1.unlit on
2.body static
2.shape box 1.4 3.8 .5
2.position -1 0 0
2.colour .29 .14 .09
2.emission .7 .06 .02
2.opacity left
2.fade glow
3.body static
3.shape box 1.4 3.8 .5
3.position 1 0 0
3.colour .29 .14 .09
3.emission .7 .06 .02
4.body static
4.shape box 1.47 3.8 .1
4.position -1.24 0 -1
4.unlit on
4.colour .05 .75 .19
4.opacity rear
value.left 1
value.glow 1
value.rear 0
8.view 48
8.position 0 0 5
8.target 0 0 0
world.complete",
    )
    .unwrap();
    let Some(mut r) = Renderer::with_mode(SIZE, RenderMode::Pbr(PbrSettings::default())).unwrap()
    else {
        println!("SKIPPED: no graphics adapter for stacked opacity");
        return;
    };
    let mut at = |left, glow, rear| {
        for (name, value) in [("left", left), ("glow", glow), ("rear", rear)] {
            scene.scene.values.insert(name.into(), value);
        }
        draw(&mut r, &scene)
    };
    let bright = at(1., 1., 0.);
    let dim = at(1., 0., 0.);
    assert!(bright.pixel(106, 120)[0] > dim.pixel(106, 120)[0].saturating_add(50));
    assert_eq!(bright.pixel(214, 120), dim.pixel(214, 120));
    assert_eq!(red(&dim, 80), 3840);
    let clear = at(0., 0., 0.);
    assert!(clear == at(0., 1., 0.));
    assert_eq!(red(&clear, 80), 0);
    let half = at(0.5, 1., 0.);
    assert_eq!(red(&half, 80), 1920);
    // Both surfaces leave the same holes when given the same value.
    assert!(half == at(0.5, 1., 0.5));
    let green = at(0.5, 1., 1.);
    let exposed = (80..128)
        .flat_map(|x| (64..144).map(move |y| (x, y)))
        .filter(|&(x, y)| {
            let [r, g, b, _] = green.pixel(x, y);
            g > r && g > b
        })
        .count();
    assert_eq!(exposed, 1920);
    assert!(half == at(0.5, 1., 0.));
    assert!(bright == at(1., 1., 0.));
}
