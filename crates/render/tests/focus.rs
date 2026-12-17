//! Two striped panels have the same size on screen at different depths.
//! Pull focus between them, then seek through the same edit in reverse.
use kernel::Kernel;
use render::{Looks, RenderMode, Renderer, Size, View};
use std::fmt::Write;

const SIZE: Size = Size {
    width: 577,
    height: 325,
};

fn set() -> String {
    // Keep an unlit black field behind the caption. A sky gradient and
    // atmospheric detail would themselves be legitimate blur sources.
    let mut scene = String::from(
        "1.body static\n1.shape box 30 20 .1\n1.position 0 0 -12\n1.colour 0 0 0\n1.unlit on\n",
    );
    for (layer, depth) in [1.25, 5.].into_iter().enumerate() {
        for i in 0..32 {
            let id = (layer + 1) * 100 + i;
            let x = depth * (if layer == 0 { -0.35 } else { 0.35 } + (i as f64 - 15.5) * 0.013);
            let ink = if i % 2 == 0 {
                ".88 .83 .75"
            } else {
                ".03 .04 .06"
            };
            writeln!(scene, "{id}.body static").unwrap();
            writeln!(
                scene,
                "{id}.shape box {} {} .005",
                depth * 0.013,
                depth * 0.53
            )
            .unwrap();
            writeln!(scene, "{id}.position {x} 0 {}", -depth - 0.0025).unwrap();
            writeln!(scene, "{id}.unlit on\n{id}.colour {ink}").unwrap();
        }
    }
    scene
}

fn contrast(image: &[u8], x: usize) -> f64 {
    let mut diff = 0u32;
    for row in 92..232 {
        for col in x - 64..x + 64 {
            let index = 4 * (row * SIZE.width as usize + col);
            diff += u32::from(image[index].abs_diff(image[index + 4]));
        }
    }
    f64::from(diff) / (140. * 128.)
}

#[test]
fn the_iris_changes_the_plane_of_focus_and_closes_without_history() {
    let scene = set();
    for mode in [
        RenderMode::Balanced,
        RenderMode::Pbr(Default::default()),
        RenderMode::Judge,
    ] {
        let Some(mut renderer) = Renderer::with_mode(SIZE, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for focus");
            return;
        };
        let mut frame = |setting: &str, target: f32, opening: f32| {
            let world = store::parse(&format!(
                "{scene}{setting}\nvalue.iris {opening}\nvalue.rack {target}\nworld.complete\n"
            ))
            .unwrap();
            let bodies = Kernel::new(&world.scene).bodies();
            let view = View {
                id: 7,
                position: [0., 0., 0.],
                target: [0., 0., -1.],
                fov: 46.,
            };
            renderer
                .frame(
                    &world.scene,
                    &bodies,
                    &view,
                    &[],
                    Looks::from(&world)
                        .at_tick(75)
                        .with_subtitle(Some("A light beneath the arch")),
                )
                .unwrap()
                .rgba
        };
        let focus = "world.focus rack iris";
        let sharp = frame("", 1.25, 0.);
        let near = frame(focus, 1.25, 58.);
        let far = frame(focus, 5., 58.);
        assert!(sharp == frame(focus, 2., 0.), "iris left a residual blur");
        assert!(near == frame(focus, 1.25, 58.), "rack did not seek");
        assert!(sharp == frame("", 5., 58.), "lens survived the edit");
        if mode == RenderMode::Judge {
            assert!(near == sharp && far == sharp);
            continue;
        }
        for (x, clear, soft) in [(154, &near, &far), (423, &far, &near)] {
            let base = contrast(&sharp, x);
            let focused = contrast(clear, x);
            let blurred = contrast(soft, x);
            println!(
                "{mode:?} at {x} contrast {base:.1}, focused {focused:.1}, blurred {blurred:.1}"
            );
            assert!(base > 10. && focused >= base * 0.95 && blurred <= base * 0.72);
        }
        // The title camera draws after the lens over the unlit field.
        let bottom = SIZE.width as usize * 4 * 285;
        assert!(
            sharp[bottom..]
                .chunks_exact(4)
                .filter(|p| p[0] > 170)
                .count()
                > 40
        );
        assert!(sharp[bottom..] == near[bottom..] && sharp[bottom..] == far[bottom..]);
    }
}
