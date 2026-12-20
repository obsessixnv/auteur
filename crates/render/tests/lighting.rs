//! Exercise the real GPU through an edit, cut and seek.
#[path = "lighting/irradiance.rs"]
mod irradiance;
#[path = "lighting/reflection.rs"]
mod reflection;
#[path = "lighting/spot.rs"]
mod spot;
use kernel::Kernel;
use render::{Looks, RenderMode, Renderer, Size, View};

const SET: &str = "world.gravity 0 0 0
1.body static
1.shape box 14 .2 15
1.position 0 -.1 0
1.colour .13 .17 .2
1.roughness .13
2.body static
2.shape box 1 1 1
2.position 0 .76 0
2.colour 1 .23 .07
3.body static
3.shape box .55 .55 .55
3.colour .4 .7 .8
3.position 1 .55 1
3.unlit on
4.body static
4.shape box .3 3 3
4.position -1.6 1.5 0
4.colour .8 .8 .8
";
const NIGHT: &str = "world.reflections on
world.sun .3 .4 -1 1 .55 .22 5000
world.skylight .4
world.ambient .45 .64 1 120
world.fog .6 .24 .03 .08
world.particles soft
2.emission 4 .6 .1
2.light 1 .3 .07 38000 4
";

#[test]
fn the_same_reflection_after_a_cut_in_both_directions() {
    for mode in [RenderMode::Pbr(Default::default()), RenderMode::Balanced] {
        verify(mode);
    }
}

#[test]
fn a_panorama_turns_with_the_world_and_relights_the_same_solid() {
    let Some(mut renderer) = Renderer::with_mode(
        Size {
            width: 256,
            height: 144,
        },
        RenderMode::Balanced,
    )
    .unwrap() else {
        println!("SKIPPED: no graphics adapter for the panorama check");
        return;
    };
    let original = store::parse(
        "world.gravity 0 0 0
world.skylight 0.8
world.ambient 0 0 0 0
world.sun 0 1 0 1 1 1 0
1.body static
1.shape ball 1
1.roughness .35
1.colour .8 .8 .8
world.complete",
    )
    .unwrap();
    let mut red = original.clone();
    let pixels = (0..32)
        .flat_map(|i| {
            if (2..6).contains(&(i % 8)) {
                [250, 12, 12, 255]
            } else {
                [12, 12, 250, 255]
            }
        })
        .collect::<Vec<_>>();
    red.lighting.horizon = Some(store::lighting::Horizon {
        file: "test.png".into(),
        revision: 1,
        full: true,
        row: 0.5,
        yaw: 0.,
        blend: 0.,
        detail: None,
        texture: store::model::Texture {
            width: 8,
            height: 4,
            rgba: pixels.into(),
            base_level_only: false,
        },
    });
    let mut blue = red.clone();
    blue.lighting.horizon.as_mut().unwrap().yaw = 180.;
    let bodies = Kernel::new(&original.scene).bodies();
    let mut draw = |world: &store::World, offset: f32| {
        let view = View {
            id: 7,
            position: [offset, 0., 4.],
            target: [offset, 0., 0.],
            fov: 50.,
        };
        renderer
            .frame(&world.scene, &bodies, &view, &[], world)
            .unwrap()
            .rgba
    };
    let base = draw(&original, 0.);
    let a = draw(&red, 0.);
    let b = draw(&blue, 0.);
    let c = draw(&blue, 50.);
    let edge = (72 * 256 + 15) * 4;
    let ball = (72 * 256 + 128) * 4;
    assert!(a[edge] > a[edge + 2].saturating_add(100));
    assert!(b[edge + 2] > b[edge].saturating_add(100));
    assert_eq!(&b[edge..edge + 3], &c[edge..edge + 3]);
    // The front of the sphere faces the half of the sky behind the viewer.
    assert!(a[ball + 2] > a[ball].saturating_add(40));
    assert!(b[ball] > b[ball + 2].saturating_add(40));
    // A detail is fixed to a bearing. Move it behind the camera and
    // check the very same texels contribute to the sphere's lighting.
    let mut inset = red.clone();
    inset.lighting.horizon.as_mut().unwrap().detail = Some(store::lighting::SkyDetail {
        file: "detail.png".into(),
        texture: store::model::Texture {
            width: 24,
            height: 24,
            rgba: [0, 253, 0, 255].repeat(24 * 24).into(),
            base_level_only: true,
        },
        angles: [0., 0., 114.],
    });
    let front = draw(&inset, 0.);
    let translated = draw(&inset, 50.);
    assert!(front[edge + 1] > front[edge].saturating_add(100));
    assert_eq!(front[edge..edge + 3], translated[edge..edge + 3]);
    inset
        .lighting
        .horizon
        .as_mut()
        .unwrap()
        .detail
        .as_mut()
        .unwrap()
        .angles[0] = 180.;
    let behind = draw(&inset, 0.);
    assert_eq!(behind[edge..edge + 3], a[edge..edge + 3]);
    assert!(behind[ball + 1] > a[ball + 1].saturating_add(40));
    assert!(draw(&red, 0.) == a, "panorama changed on seek");
    assert!(draw(&original, 0.) == base, "panorama leaked across cut");
}

fn verify(mode: RenderMode) {
    let Some(mut renderer) = Renderer::with_mode(
        Size {
            width: 400,
            height: 225,
        },
        mode,
    )
    .unwrap() else {
        println!("SKIPPED: no graphics adapter for the lighting check");
        return;
    };
    let load = |settings: &str| store::parse(&format!("{SET}{settings}world.complete\n")).unwrap();
    let plain = load("");
    let lit = load(NIGHT);
    let no_lamp = load(&NIGHT.replace("2.light 1 .3 .07 38000 4\n", ""));
    let no_reflection = load(&NIGHT.replace("world.reflections on\n", ""));
    let mut k = Kernel::new(&plain.scene);
    let bodies = k.bodies();
    let view = View {
        id: 7,
        position: [0., 2.1, 5.],
        target: [0., 0.25, 0.],
        fov: 51.,
    };
    let mut draw = |world: &store::World, tick| {
        renderer
            .frame(
                &world.scene,
                &bodies,
                &view,
                &[],
                Looks::from(world).at_tick(tick),
            )
            .unwrap()
            .rgba
    };
    let original = draw(&plain, 0);
    let image = draw(&lit, 45);
    let changed = |other: &[u8]| {
        image
            .chunks_exact(4)
            .zip(other.chunks_exact(4))
            .filter(|(p, q)| p[..3].iter().zip(&q[..3]).any(|(x, y)| x.abs_diff(*y) > 6))
            .count()
    };
    assert!(changed(&original) > 5000);
    let lamp_delta = changed(&draw(&no_lamp, 57));
    assert!(lamp_delta > 150, "lamp changed {lamp_delta} pixels");
    assert!(changed(&draw(&no_reflection, 60)) > 80);
    assert!(draw(&lit, 45) == image, "reflection changed on seek");
    assert!(
        draw(&plain, 0) == original,
        "previous lighting leaked across a cut"
    );
}

#[test]
fn distant_lamp_is_lit_on_the_first_frame_and_after_a_cut() {
    let Some(mut renderer) = Renderer::with_mode(
        Size {
            width: 256,
            height: 144,
        },
        RenderMode::Pbr(Default::default()),
    )
    .unwrap() else {
        println!("SKIPPED: no graphics adapter for the distant lamp check");
        return;
    };
    let lit = store::parse(
        "world.gravity 0 0 0
world.sun 0 1 0 1 1 1 0
world.skylight 0
world.ambient 0 0 0 0
1.body static
1.shape box 24 16 .2
1.colour .8 .8 .8
2.body static
2.shape box .1 .1 .1
2.position 0 0 3
2.light 1 .58 .23 63000 8
world.complete",
    )
    .unwrap();
    let mut dark = lit.clone();
    dark.lighting.bodies.get_mut(&2).unwrap().light = None;
    let bodies = Kernel::new(&lit.scene).bodies();
    let mut draw = |world: &store::World, distance| {
        let view = View {
            id: 7,
            position: [0., 0., distance],
            target: [0., 0., 0.],
            fov: 25.,
        };
        renderer
            .frame(&world.scene, &bodies, &view, &[], world)
            .unwrap()
            .rgba
    };
    let first = draw(&lit, 40.);
    let _ = draw(&lit, 60.);
    let seek = draw(&lit, 40.);
    let off = draw(&dark, 40.);
    let brighter = first
        .chunks_exact(4)
        .zip(off.chunks_exact(4))
        .filter(|(p, q)| p[0] > q[0].saturating_add(20))
        .count();
    assert!(brighter > 500, "lamp brightened {brighter} pixels");
    assert!(first == seek, "distant light changed on seek");
}

#[test]
fn overlapping_lamps_keep_their_sum_across_draws_and_recreation() {
    use std::fmt::Write as _;
    let Some(mut renderer) = Renderer::with_mode(
        Size {
            width: 1920,
            height: 1080,
        },
        RenderMode::Pbr(Default::default()),
    )
    .unwrap() else {
        println!("SKIPPED: no graphics adapter for the lamp order check");
        return;
    };
    // Small contributions of different colours on a single wall in darkness.
    let mut data = "world.gravity 0 0 0
world.sun 0 1 0 1 1 1 0
world.skylight 0
world.ambient 0 0 0 0
9.view 43
9.position 0 0 7
9.target 0 0 0
1.body static
1.shape box 24 16 .2
1.roughness .32
1.colour .55 .45 .35
"
    .to_owned();
    for i in 0..96u64 {
        // Several different owners share the low half of their IDs.
        let id = ((i / 12) << 32) + 1000 + (i % 12);
        let x = (i as f32 * 0.71).sin() * 2.2;
        let y = (i as f32 * 0.89).cos() * 1.3;
        let z = 1.1 + ((i * 13) % 53) as f32 / 50.;
        let r = 0.15 + ((i * 3) % 11) as f32 / 13.;
        let g = 0.14 + ((i * 7) % 29) as f32 / 37.;
        let b = 0.13 + ((i * 17) % 47) as f32 / 59.;
        let power = 39000. / 96. * (1. + ((i * 5) % 9) as f32 / 9.);
        writeln!(
            data,
            "{id}.body static\n{id}.shape box .01 .01 .01\n{id}.position {x} {y} {z}\n{id}.light {r} {g} {b} {power} 8.5"
        ).unwrap();
    }
    data.push_str("world.complete\n");
    let lit = store::parse(&data).unwrap();
    let mut half = lit.clone();
    for (id, appearance) in &mut half.lighting.bodies {
        if id % 2 == 0 {
            appearance.light = None;
        }
    }
    let bodies = Kernel::new(&lit.scene).bodies();
    let view = &lit.scene.views[0];
    let first = renderer
        .frame(&lit.scene, &bodies, view, &[], &lit)
        .unwrap();
    for i in 0..24 {
        let repeated = renderer
            .single_frame(&lit.scene, &bodies, view, &[], &lit)
            .unwrap();
        assert!(first == repeated, "light changed on repeat {i}");
        renderer.recycle(repeated);
    }
    let dim = renderer
        .frame(&half.scene, &bodies, view, &[], &half)
        .unwrap();
    let brighter = first
        .rgba
        .chunks_exact(4)
        .zip(dim.rgba.chunks_exact(4))
        .filter(|(p, q)| p[0] > q[0].saturating_add(2))
        .count();
    assert!(brighter > 500, "lamps brightened {brighter} pixels");
    let restored = renderer
        .frame(&lit.scene, &bodies, view, &[], &lit)
        .unwrap();
    assert!(first == restored, "lamp recreation changed the light");
}
