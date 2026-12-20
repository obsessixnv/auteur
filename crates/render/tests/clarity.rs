//! A low-contrast engraved panel, a flat surround and a separate caption.
use kernel::Kernel;
use render::{Looks, PbrSettings, Picture, RenderMode, Renderer, Size, View};
use std::fmt::Write;

#[test]
fn the_current_lens_preserves_flat_colour_and_avoids_caption_edges() {
    let size = Size {
        width: 513,
        height: 289,
    };
    let mut scene = String::from(
        "1.body static\n1.shape box 30 20 .1\n1.position 0 0 -12\n1.colour 0 0 0\n1.unlit on\n",
    );
    for i in 0..64 {
        let n = 2 + i;
        let x = (i as f32 - 31.5) * 0.024;
        let v = if i % 2 == 0 { 0.37 } else { 0.41 };
        writeln!(scene, "{n}.body static\n{n}.shape box .024 1 .1\n{n}.position {x} 0 -2.6\n{n}.colour {v} {v} {v}\n{n}.unlit on").unwrap();
    }
    let view = View {
        id: 101,
        position: [0.; 3],
        target: [0., 0., -1.],
        fov: 51.,
    };
    for (mode, enabled) in [
        (RenderMode::Pbr(Default::default()), true),
        (RenderMode::Balanced, true),
        (
            RenderMode::Pbr(PbrSettings {
                antialias: false,
                bloom: false,
                ..Default::default()
            }),
            true,
        ),
        (
            RenderMode::Pbr(PbrSettings {
                tone_mapping: false,
                ..Default::default()
            }),
            false,
        ),
        (RenderMode::Judge, false),
    ] {
        let Some(mut renderer) = Renderer::with_mode(size, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for fine detail");
            return;
        };
        let mut frame = |setting: &str| {
            let w = store::parse(&format!("{scene}{setting}\nworld.complete\n")).unwrap();
            let bodies = Kernel::new(&w.scene).bodies();
            renderer
                .frame(
                    &w.scene,
                    &bodies,
                    &view,
                    &[],
                    Looks::from(&w).with_subtitle(Some("North stair")),
                )
                .unwrap()
        };
        let bare = frame("");
        let fine = frame("world.clarity 1 0");
        let curved = frame("world.clarity 0 .75");
        let both = frame("world.clarity 1 .75");
        assert!(bare == frame("world.clarity 0 0"));
        assert!(fine == frame("world.clarity 1 0"));
        assert!(bare == frame(""));
        if !enabled {
            assert!(bare == fine && bare == curved && bare == both);
            continue;
        }
        let detail = |pic: &Picture| -> u32 {
            (188..324)
                .map(|x| u32::from(pic.pixel(x, 144)[0].abs_diff(pic.pixel(x + 1, 144)[0])))
                .sum()
        };
        let before = detail(&bare);
        let after = detail(&fine);
        println!("{mode:?} projected steps {before} to {after}");
        assert!(before > 0 && after * 10 > before * 11);
        assert!(bare != curved && fine != both && curved != both);
        let bottom = 4 * size.width as usize * 246;
        for picture in [&fine, &curved, &both] {
            assert!(bare.rgba[bottom..] == picture.rgba[bottom..]);
        }
    }
}
