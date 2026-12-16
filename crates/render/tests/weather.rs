//! Check drawing, occlusion and absolute time on the same live renderer.
use kernel::Kernel;
use render::{Looks, RenderMode, Renderer, Size, View};

const SIZE: Size = Size {
    width: 384,
    height: 216,
};

fn set(weather: &str, z: f32) -> store::World {
    store::parse(&format!(
        "1.body static
1.shape box 64 64 .1
1.position 0 0 {z}
1.colour .08 .09 .12
1.unlit on
{weather}
world.complete\n"
    ))
    .unwrap()
}

fn changed(a: &[u8], b: &[u8]) -> usize {
    a.chunks_exact(4)
        .zip(b.chunks_exact(4))
        .filter(|(p, q)| p[..3].iter().zip(&q[..3]).any(|(x, y)| x.abs_diff(*y) > 6))
        .count()
}

#[test]
fn precipitation_moves_with_wind_and_time_and_stops_at_opaque_geometry() {
    for mode in [RenderMode::Judge, RenderMode::Balanced] {
        let Some(mut renderer) = Renderer::with_mode(SIZE, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for weather");
            return;
        };
        let draw = |renderer: &mut Renderer, sky: &str, tick: u64, x: f32, z: f32| {
            let world = set(sky, z);
            let bodies = Kernel::new(&world.scene).bodies();
            let view = View {
                id: 7,
                position: [x, 0., 0.],
                target: [x, 0., -1.],
                fov: 58.,
            };
            renderer
                .frame(
                    &world.scene,
                    &bodies,
                    &view,
                    &[],
                    // Exercise the second, orthographic camera too.
                    Looks::from(&world)
                        .at_tick(tick)
                        .with_subtitle(Some("North wind")),
                )
                .unwrap()
                .rgba
        };
        let background = draw(&mut renderer, "", 0, 0., -16.);
        let wall = draw(&mut renderer, "", 0, 0., -0.31);
        for effect in ["rain", "ash"] {
            let sky = format!("world.weather {effect} 1 .0625 0");
            let first = draw(&mut renderer, &sky, 0, 0., -16.);
            let active = changed(&first, &background);
            println!("{mode:?} {effect} covered {active} pixels");
            assert!((60..20000).contains(&active));
            let sky_rows = 64 * SIZE.width as usize * 4;
            assert!(
                changed(&first[..sky_rows], &background[..sky_rows]) > 25,
                "precipitation missing from the upper third"
            );
            assert!(changed(&first, &draw(&mut renderer, &sky, 5, 0., -16.)) > 60);
            assert!(changed(&first, &draw(&mut renderer, &sky, 0, 8., -16.)) > 60);
            // After a complete fall cycle the air has travelled eight metres
            // east. Walking that distance must give the same projection.
            assert!(
                first
                    == draw(
                        &mut renderer,
                        &sky,
                        128 * u64::from(kernel::TICKS_PER_SECOND),
                        8.,
                        -16.
                    ),
                "drifted away from world coordinates"
            );
            assert!(
                wall == draw(&mut renderer, &sky, 98, 0., -0.31),
                "weather passed through the wall"
            );
            assert!(
                first == draw(&mut renderer, &sky, 0, 0., -16.),
                "cut changed the first frame"
            );
            assert!(
                background == draw(&mut renderer, "", 0, 0., -16.),
                "weather persisted in a dry scene"
            );
        }
    }
}
