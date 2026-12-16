//! A cold shot, camera cut and return through moving air and a wall.
use kernel::Kernel;
use render::{Looks, PbrSettings, RenderMode, Renderer, Size, View};

const SIZE: Size = Size {
    width: 384,
    height: 216,
};
const MIST: &str = "world.mist .55 .7 .83 .08 0 1.4 1 0";
const HALOS: &str = "world.halos 1.4";

fn draw(renderer: &mut Renderer, weather: &str, tick: u64, eye: [f32; 3], z: f32) -> Vec<u8> {
    let world = store::parse(&format!(
        "1.body static
1.shape box 96 96 .1
1.position 0 0 {z}
1.colour .08 .09 .12
1.unlit on
2.body static
2.shape box .04 .04 .04
2.position 0 0 -7
2.light 1 .38 .12 12000 5
{weather}
world.complete\n"
    ))
    .unwrap();
    let bodies = Kernel::new(&world.scene).bodies();
    let view = View {
        id: 8,
        position: eye,
        target: [eye[0], eye[1], eye[2] - 1.],
        fov: 58.,
    };
    renderer
        .frame(
            &world.scene,
            &bodies,
            &view,
            &[],
            Looks::from(&world)
                .at_tick(tick)
                .with_subtitle(Some("Last ferry")),
        )
        .unwrap()
        .rgba
}

fn changed(a: &[u8], b: &[u8]) -> usize {
    a.chunks_exact(4)
        .zip(b.chunks_exact(4))
        .filter(|(p, q)| p[..3].iter().zip(&q[..3]).any(|(x, y)| x.abs_diff(*y) > 6))
        .count()
}

#[test]
fn the_layer_stops_at_walls_disperses_with_height_and_follows_local_time() {
    for mode in [RenderMode::Pbr(Default::default()), RenderMode::Balanced] {
        let Some(mut r) = Renderer::with_mode(SIZE, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for mist");
            return;
        };
        let eye = [0.; 3];
        let first = draw(&mut r, MIST, 0, eye, -20.);
        let dry = draw(&mut r, "", 0, eye, -20.);
        let low = changed(&first, &dry);
        let high = [0., 25., 0.];
        let clear = changed(
            &draw(&mut r, MIST, 0, high, -20.),
            &draw(&mut r, "", 0, high, -20.),
        );
        let near = changed(
            &draw(&mut r, MIST, 0, eye, -0.18),
            &draw(&mut r, "", 0, eye, -0.18),
        );
        let drifted = changed(&first, &draw(&mut r, MIST, 600, eye, -20.));
        println!(
            "{mode:?} changed pixels at ground {low}, high {clear}, near {near}, wind {drifted}"
        );
        assert!(low > 44_000 && clear < 100);
        assert!(drifted > 2_000);
        // Use the *amount* of attenuation here. Even a very short ray in
        // dense mist can lift near-black channels by several sRGB steps.
        let sum = |image: &[u8]| image.chunks_exact(4).map(|p| i64::from(p[2])).sum::<i64>();
        let surface =
            sum(&draw(&mut r, MIST, 0, eye, -0.18)) - sum(&draw(&mut r, "", 0, eye, -0.18));
        assert!(sum(&first) - sum(&dry) > 8 * surface);
        assert!(
            first == draw(&mut r, MIST, 0, eye, -20.),
            "mist changed across a cut"
        );
        assert!(
            dry == draw(&mut r, "", 0, eye, -20.),
            "mist remained after removal"
        );
    }
}

#[test]
fn a_lamp_scattering_volume_is_finite_and_hidden_by_a_nearer_wall() {
    for mode in [
        RenderMode::Balanced,
        RenderMode::Pbr(PbrSettings {
            fog: false,
            ..Default::default()
        }),
    ] {
        let Some(mut r) = Renderer::with_mode(SIZE, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for halos");
            return;
        };
        let eye = [0.; 3];
        let lit = draw(&mut r, HALOS, 12, eye, -20.);
        let baseline = draw(&mut r, "", 12, eye, -20.);
        let coverage = changed(&lit, &baseline);
        println!("{mode:?} lamp scattering over {coverage} pixels");
        if mode == RenderMode::Balanced {
            assert!((120..15000).contains(&coverage));
        } else {
            assert!(lit == baseline, "disabled fog must disable halos");
            assert!(draw(&mut r, MIST, 12, eye, -20.) == baseline);
        }
        let behind = [0., 0., -10.];
        assert!(
            draw(&mut r, HALOS, 12, eye, -4.) == draw(&mut r, "", 12, eye, -4.),
            "halo crossed the wall"
        );
        assert!(
            draw(&mut r, HALOS, 12, behind, -20.) == draw(&mut r, "", 12, behind, -20.),
            "lamp behind camera"
        );
        assert!(
            draw(&mut r, HALOS, 12, eye, -20.) == lit,
            "lamp changed after cut"
        );
    }
}
