//! Changing the normals must move real light, respect the authored material,
//! survive a cut to a forward-rendered world and support arbitrary seeks.
use kernel::Kernel;
use render::{Looks, RenderMode, Renderer, Size, View};

const WET: &str = "world.reflections on\nworld.ripples 1.6 .36";
const DRY: &str = "world.reflections on";

fn pixels(a: &[u8], b: &[u8]) -> usize {
    a.chunks_exact(4)
        .zip(b.chunks_exact(4))
        .filter(|(p, q)| p[..3].iter().zip(&q[..3]).any(|(x, y)| x.abs_diff(*y) > 4))
        .count()
}

// On software DX12 a pair of settled, unlit pictures has occasionally
// differed. Keep the byte comparison, but distinguish isolated rounding
// from a missing draw. Include alpha and even a single changed bit.
fn difference(a: &[u8], b: &[u8], width: usize) -> String {
    assert_eq!(a.len(), b.len());
    let mut count = 0;
    let mut largest = 0;
    let mut at = 0;
    for (i, (x, y)) in a.iter().zip(b).enumerate() {
        let delta = x.abs_diff(*y);
        count += usize::from(delta != 0);
        if delta > largest {
            largest = delta;
            at = i / 4;
        }
    }
    if count == 0 {
        return "identical".to_owned();
    }
    let rgba = at * 4..at * 4 + 4;
    format!(
        "{count} bytes, RGB pixels above 4 = {}, peak {largest} at ({}, {}), {:?} vs {:?}",
        pixels(a, b),
        at % width,
        at / width,
        &a[rgba.clone()],
        &b[rgba]
    )
}

#[test]
fn differences_include_small_deltas_and_alpha() {
    let a = [0; 24];
    let mut b = a;
    assert_eq!(difference(&a, &b, 3), "identical");
    b[4] = 1;
    b[16] = 6;
    b[23] = 7;
    assert_eq!(
        difference(&a, &b, 3),
        "3 bytes, RGB pixels above 4 = 1, peak 7 at (2, 1), [0, 0, 0, 0] vs [0, 0, 0, 7]"
    );
}

#[test]
fn rain_catches_the_light_only_on_smooth_lit_surfaces() {
    // A failed map returns only BufferAsyncError. This integration binary
    // owns the logger, so keep the driver version and any earlier DXGI or
    // device error without changing the engine's process-wide logging.
    bevy::log::tracing_subscriber::fmt()
        .with_env_filter("error,bevy_render::renderer=info")
        .with_ansi(false)
        .with_writer(std::io::stderr)
        .init();
    for mode in [
        RenderMode::Balanced,
        RenderMode::Pbr(Default::default()),
        RenderMode::Judge,
    ] {
        let size = Size {
            width: 512,
            height: 288,
        };
        let Some(mut renderer) = Renderer::with_mode(size, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for rain impacts");
            return;
        };
        println!("{mode:?} on {}", renderer.adapter());
        let mut draw = |effect: &str, surface: &str, tick| {
            let w = store::parse(&format!(
                "1.body static
1.shape box 14 .2 16
1.position 0 -.1 0
1.colour .08 .12 .16
{surface}
2.body static
2.shape box .15 .32 .15
2.position -.42 .91 -.2
2.colour 1 .26 .1
2.emission 4 .72 .18
2.light 1 .42 .18 4800 5
3.body static
3.shape box .11 .22 .11
3.position 1 .77 .64
3.light .19 .46 1 2700 4
world.sun .17 .45 -1 1 .57 .3 4000
world.skylight .4
world.ambient .45 .64 1 120
{effect}
world.complete\n"
            ))
            .unwrap();
            let bodies = Kernel::new(&w.scene).bodies();
            let view = View {
                id: 7,
                position: [0., 1.25, 3.],
                target: [0., 0., 0.6],
                fov: 51.,
            };
            renderer
                .frame(&w.scene, &bodies, &view, &[], Looks::from(&w).at_tick(tick))
                .unwrap_or_else(|error| {
                    panic!("{mode:?} at tick {tick}, {surface:?}, {effect:?}: {error}")
                })
                .rgba
        };

        let polished = "1.roughness .17";
        let dry = draw(DRY, polished, 31);
        let wet = draw(WET, polished, 31);
        let hits = pixels(&dry, &wet);
        let moving = pixels(&wet, &draw(WET, polished, 40));
        println!("{mode:?} changed pixels {hits}, moving {moving}");
        if mode == RenderMode::Judge {
            assert!(dry == wet && moving == 0);
            continue;
        }
        assert!((60..20000).contains(&hits) && moving > 60);
        let cycle = 128 * u64::from(kernel::TICKS_PER_SECOND);
        assert!(wet == draw(WET, polished, cycle + 31), "seam at the repeat");
        for surface in ["1.roughness .76", "1.roughness .17\n1.unlit on"] {
            let a = draw(DRY, surface, 31);
            let b = draw(WET, surface, 31);
            if a != b {
                let compare = |x: &[u8], y: &[u8]| difference(x, y, size.width as usize);
                eprintln!("{mode:?}, {surface:?}, dry vs wet {}", compare(&a, &b));
                // Repeat for diagnosis only. A matching repeat still fails.
                let c = draw(DRY, surface, 31);
                let d = draw(WET, surface, 31);
                panic!(
                    "dry vs dry {}, wet vs wet {}, second dry vs wet {}",
                    compare(&a, &c),
                    compare(&b, &d),
                    compare(&c, &d)
                );
            }
        }
        assert!(dry == draw(DRY, polished, 31), "wet normals persisted");
        draw("", polished, 75);
        assert!(
            wet == draw(WET, polished, 31),
            "different after a cut and seek"
        );
    }
}
