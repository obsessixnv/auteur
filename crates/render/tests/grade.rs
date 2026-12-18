//! Step from a bright deck to a dark hall, then seek through the cut.
use kernel::Kernel;
use render::{Looks, PbrSettings, RenderMode, Renderer, Size, View};

#[test]
fn the_grade_belongs_to_the_current_picture_and_leaves_the_caption_alone() {
    let size = Size {
        width: 512,
        height: 288,
    };
    for mode in [
        RenderMode::Pbr(Default::default()),
        RenderMode::Balanced,
        RenderMode::Pbr(PbrSettings {
            tone_mapping: false,
            ..Default::default()
        }),
        RenderMode::Judge,
    ] {
        let Some(mut renderer) = Renderer::with_mode(size, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for colour grading");
            return;
        };
        let mut frame = |setting: &str, stops: f32, saturation: f32| {
            let w = store::parse(&format!(
                "1.body static\n1.shape box 30 20 .1\n1.position 0 0 -12\n1.colour 0 0 0\n1.unlit on\n\
                 2.body static\n2.shape box 1.65 1.05 .1\n2.position 0 .1 -2.6\n2.colour .48 .25 .09\n2.unlit on\n\
                 {setting}\nvalue.stops {stops}\nvalue.chroma {saturation}\nworld.complete\n"
            )).unwrap();
            let bodies = Kernel::new(&w.scene).bodies();
            let view = View {
                id: 7,
                position: [0.; 3],
                target: [0., 0., -1.],
                fov: 51.,
            };
            renderer
                .frame(
                    &w.scene,
                    &bodies,
                    &view,
                    &[],
                    Looks::from(&w).with_subtitle(Some("The last lantern")),
                )
                .unwrap()
        };
        let grade = "world.grade stops chroma";
        let normal = frame("", 4., 0.);
        let brighter = frame(grade, 1., 1.);
        let darker = frame(grade, -1., 1.);
        let gray = frame(grade, 0., 0.);
        let middle = |p: &render::Picture| p.pixel(size.width / 2, size.height / 2);
        let [a, b, c, d] = [&darker, &normal, &brighter, &gray].map(middle);
        println!("{mode:?} at centre {a:?} {b:?} {c:?} {d:?}");
        assert!(normal.rgba == frame(grade, 0., 1.).rgba);
        assert!(brighter.rgba == frame(grade, 1., 1.).rgba);
        assert!(normal.rgba == frame("", -1., 1.).rgba);
        if matches!(
            mode,
            RenderMode::Judge
                | RenderMode::Pbr(PbrSettings {
                    tone_mapping: false,
                    ..
                })
        ) {
            assert!(
                darker.rgba == normal.rgba
                    && normal.rgba == brighter.rgba
                    && normal.rgba == gray.rgba
            );
            continue;
        }
        assert!(b[1] > a[1].saturating_add(5) && c[1] > b[1].saturating_add(5));
        assert!(b[0].abs_diff(b[2]) > 25);
        assert!(d[0].abs_diff(d[1]) <= 1 && d[0].abs_diff(d[2]) <= 1);
        assert!(frame(grade, -8., -3.).rgba == frame(grade, -4., 0.).rgba);
        assert!(frame(grade, 7., 8.).rgba == frame(grade, 4., 2.).rgba);
        let bottom = 4 * size.width as usize * 246;
        let caption = &normal.rgba[bottom..];
        assert!(caption.chunks_exact(4).filter(|p| p[0] > 170).count() > 40);
        for shot in [brighter, darker, gray] {
            assert!(caption == &shot.rgba[bottom..]);
        }
    }
}
