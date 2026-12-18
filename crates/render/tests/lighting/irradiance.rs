//! Move the same neutral object across two differently lit cells. No
//! physical emitter or ambient term can explain a change at the centre.
use kernel::Kernel;
use render::{Looks, RenderMode, Renderer, Size, View};
use store::irradiance::{Field, Irradiance, Plan};

const TEST: &str = "world.gravity 0 0 0
world.sun 0 1 0 1 1 1 0
world.skylight 0
world.ambient 0 0 0 0
1.body dynamic
1.shape box .9 .9 .4
1.colour .8 .8 .8
world.complete";

fn field() -> Irradiance {
    let plan = Plan {
        min: [-2., -1., -1.],
        max: [2., 1., 1.],
        size: [2, 1, 1],
        samples: 64,
        include: vec![[2, 2]],
    };
    let mut cubes = vec![[[0.; 3]; 6]; 2];
    cubes[0][4] = [800., 4., 4.];
    cubes[1][4] = [4., 4., 800.];
    cubes[0][5] = [4., 800., 4.];
    cubes[1][5] = [4., 800., 4.];
    Irradiance {
        file: "study.irr".into(),
        gain: 1.,
        revision: 100,
        field: Field {
            plan,
            source: 33,
            cubes,
        }
        .into(),
    }
}

#[test]
fn the_receiver_uses_its_position_and_surface_normal_even_after_a_cut() {
    for mode in [
        RenderMode::Pbr(Default::default()),
        RenderMode::Balanced,
        RenderMode::Judge,
    ] {
        let Some(mut renderer) = Renderer::with_mode(
            Size {
                // Put the measurement on the exact optical axis, with
                // equal interpolation weights between the two cells.
                width: 193,
                height: 121,
            },
            mode,
        )
        .unwrap() else {
            println!("SKIPPED: no graphics adapter for irradiance");
            return;
        };
        let empty = store::parse(TEST).unwrap();
        let mut world = empty.clone();
        world.lighting.irradiance = Some(field());
        let mut poses = Kernel::new(&empty.scene).bodies();
        let mut frame = |w: &store::World, x: f32, eye: f32| {
            let view = View {
                id: 7,
                position: [x, 0., eye],
                target: [x, 0., 0.],
                fov: 36.,
            };
            poses[0].position[0] = x;
            renderer
                .frame(&w.scene, &poses, &view, &[], Looks::from(w))
                .unwrap()
        };
        let left = frame(&world, -1., 4.);
        let from_right = frame(&world, 1., 4.);
        // Compare native trilinear interpolation against a known uniform
        // value before checking the response at higher gain.
        let interpolated = frame(&world, 0., 4.).pixel(96, 60);
        let mut even = world.clone();
        let uniform = even.lighting.irradiance.as_mut().unwrap();
        uniform.revision = 99;
        for cube in &mut std::sync::Arc::make_mut(&mut uniform.field).cubes {
            cube[4] = [402., 4., 402.];
        }
        let reference = frame(&even, 0., 4.).pixel(96, 60);
        assert!(
            reference
                .iter()
                .zip(interpolated)
                .all(|(a, b)| a.abs_diff(b) <= 2),
            "interpolated {interpolated:?} expected {reference:?}"
        );
        let mut brighter = world.clone();
        brighter.lighting.irradiance.as_mut().unwrap().gain = 1.5;
        let both = frame(&brighter, 0., 4.);
        let back = frame(&world, -1., -4.);
        let outside = frame(&world, 3., 4.);
        let control = frame(&empty, -1., 4.);
        let red = left.pixel(96, 60);
        let blue = from_right.pixel(96, 60);
        let green = back.pixel(96, 60);
        let middle = both.pixel(96, 60);
        println!(
            "{mode:?} samples {red:?} {middle:?} {blue:?} {green:?} outside {:?} control {:?}",
            outside.pixel(96, 60),
            control.pixel(96, 60)
        );
        if mode == RenderMode::Judge {
            assert!(left == control);
        } else {
            assert!(middle[0] > interpolated[0] + 10 && middle[2] > interpolated[2] + 10);
            for (p, channel) in [(red, 0usize), (blue, 2), (green, 1)] {
                assert!(
                    p[channel] > 100
                        && p[channel] > p[(channel + 1) % 3].saturating_add(40)
                        && p[channel] > p[(channel + 2) % 3].saturating_add(40),
                    "{p:?}"
                );
            }
            assert!(
                middle[0] > 100 && middle[2] > 100 && middle[0].abs_diff(middle[2]) < 24,
                "{middle:?}"
            );
            assert!(outside.pixel(96, 60)[0] < 20 && control.pixel(96, 60)[0] < 20);
            let mut dimmed = world.clone();
            dimmed.lighting.irradiance.as_mut().unwrap().gain = 0.1;
            assert!(frame(&dimmed, -1., 4.).pixel(96, 60)[0] + 10 < red[0]);
            let mut edit = world.clone();
            let grid = edit.lighting.irradiance.as_mut().unwrap();
            std::sync::Arc::make_mut(&mut grid.field).cubes.reverse();
            grid.revision += 1;
            let changed = frame(&edit, -1., 4.).pixel(96, 60);
            assert!(changed[2] > 100 && changed[0] < red[0], "{changed:?}");
        }
        assert!(
            frame(&world, -1., 4.) == left,
            "a replaced grid survived a cut"
        );
        assert!(
            frame(&empty, -1., 4.) == control,
            "a removed grid survived a cut"
        );
        if mode != RenderMode::Judge {
            let mut wet = world.clone();
            wet.lighting.environment.reflections = true;
            let reflected = frame(&wet, -1., 4.);
            let [r, _, b, _] = reflected.pixel(96, 60);
            assert!(r > 100 && b < 25, "deferred red {r} blue {b}");
            let [r, _, b, _] = frame(&wet, 1., 4.).pixel(96, 60);
            assert!(r < 25 && b > 100, "deferred red {r} blue {b}");
            wet.lighting.irradiance = None;
            assert!(frame(&wet, -1., 4.).pixel(96, 60)[0] < 20);
            wet.lighting.irradiance = Some(field());
            assert!(frame(&wet, -1., 4.) == reflected);
            assert!(frame(&world, -1., 4.) == left);
        }
    }
}
