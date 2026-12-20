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

const VOLUME: &str = "77.mist_volume 1 .57 .29 .28 1.3 5.4 2.4 4\n77.position 0 0 -7.5";

fn red(image: &[u8], x: usize, y: usize) -> u8 {
    image[(y * SIZE.width as usize + x) * 4]
}

#[test]
fn illuminated_ellipsoids_stop_at_surfaces_even_when_the_lens_is_inside() {
    for mode in [RenderMode::Pbr(Default::default()), RenderMode::Balanced] {
        let Some(mut r) = Renderer::with_mode(SIZE, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for local mist");
            return;
        };
        let eye = [0.; 3];
        let dry = draw(&mut r, "", 12, eye, -20.);
        let lit = draw(&mut r, VOLUME, 12, eye, -20.);
        let full = changed(&lit, &dry);
        let clipped = draw(&mut r, VOLUME, 12, eye, -7.55);
        let inside = draw(&mut r, VOLUME, 12, [0., 0., -7.5], -20.);
        // Sample off the centre ray to avoid the small solid lamp at -7.
        let centre = |img: &[u8]| red(img, 195, 108);
        println!(
            "{mode:?} covered {full}, centre dry {} half {} full {} inside {}",
            centre(&dry),
            centre(&clipped),
            centre(&lit),
            centre(&inside)
        );
        assert!((2300..16000).contains(&full));
        assert!(centre(&clipped) > centre(&dry) + 15);
        assert!(centre(&lit) > centre(&clipped) + 4);
        assert!(centre(&inside).abs_diff(centre(&clipped)) < 6);
        // Equal offsets from the centre on the long and short axes.
        assert!(red(&lit, 235, 108) > red(&dry, 235, 108) + 15);
        assert!(red(&lit, 192, 65).abs_diff(red(&dry, 192, 65)) < 4);
        for (eye, z) in [(eye, -5.), ([0., 0., -11.], -20.), ([0., 0., -7.5], -7.73)] {
            let wet = draw(&mut r, VOLUME, 12, eye, z);
            let clear = draw(&mut r, "", 12, eye, z);
            if z == -7.73 {
                assert!(centre(&wet) > centre(&clear));
                assert!(centre(&wet) < centre(&inside));
            } else {
                assert!(wet == clear, "local mist showed behind the wall or camera");
            }
        }
        let mixed = format!("{MIST}\n{HALOS}\n{VOLUME}");
        assert!(changed(&draw(&mut r, &mixed, 12, eye, -20.), &lit) > 10_000);
        assert!(
            draw(&mut r, VOLUME, 12, eye, -20.) == lit,
            "volume changed after a cut"
        );
        assert!(
            draw(&mut r, "", 12, eye, -20.) == dry,
            "volume survived removal"
        );
    }
}

#[test]
fn all_volume_slots_draw_and_the_fog_switch_disables_them_together() {
    let count = store::lighting::MAX_MIST_VOLUMES;
    let mut banks = String::new();
    for i in 0..count {
        let id = 100 + i;
        // Leave the original 16 banks and their sample points in place.
        // The second group adds two more columns on either side.
        let x = [-3., -1., 1., 3., -7., -5., 5., 7.][i % 4 + 4 * (i / 16)];
        let y = ((i / 4) % 4) as f32 * 2. - 3.;
        banks.push_str(&format!(
            "{id}.mist_volume 1 .54 .18 .67 1.2 1 1 1\n{id}.position {x} {y} -8\n"
        ));
    }
    for mode in [
        RenderMode::Balanced,
        RenderMode::Pbr(PbrSettings {
            fog: false,
            ..Default::default()
        }),
    ] {
        let Some(mut r) = Renderer::with_mode(SIZE, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for mist slots");
            return;
        };
        let eye = [0.; 3];
        let dry = draw(&mut r, "", 2, eye, -20.);
        let lit = draw(&mut r, &banks, 2, eye, -20.);
        if mode == RenderMode::Balanced {
            let samples = |img: &[u8]| {
                let mut hits = 0;
                for y in [35, 84, 132, 181] {
                    for x in [119, 168, 216, 265, 22, 70, 314, 362] {
                        hits += usize::from(red(img, x, y) > red(&dry, x, y) + 35);
                    }
                }
                hits
            };
            println!("visible local volumes {}", samples(&lit));
            assert_eq!(samples(&lit), count);
        } else {
            assert!(lit == dry, "local mist remained when fog was off");
        }
    }
}

#[test]
fn ground_fog_integrates_the_ray_between_the_lens_and_the_wall() {
    const BANK: &str = "world.ground_fog 1 .55 .28 .048 0 2";
    for mode in [
        RenderMode::Pbr(Default::default()),
        RenderMode::Balanced,
        RenderMode::Pbr(PbrSettings {
            fog: false,
            ..Default::default()
        }),
    ] {
        let Some(mut r) = Renderer::with_mode(SIZE, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for ground fog");
            return;
        };
        let draw_at = |r: &mut Renderer, weather: &str, y, z| draw(r, weather, 5, [3., y, 0.], z);
        let clear = draw_at(&mut r, "", -12., -20.);
        let full = draw_at(&mut r, BANK, -12., -20.);
        let mixed = format!("{BANK}\n{MIST}\n{VOLUME}");
        // Pixel 108 is half a pixel below the optical axis. Put the
        // midpoint of this ray at exactly one metre above the base.
        let half_pixel = 29_f32.to_radians().tan() / SIZE.height as f32;
        let mid_eye = |distance| 1. + 0.5 * half_pixel * distance;
        let middle = draw_at(&mut r, BANK, mid_eye(19.95), -20.);
        let centre = |img: &[u8]| red(img, 192, 108);
        if matches!(mode, RenderMode::Pbr(PbrSettings { fog: false, .. })) {
            assert!(full == clear, "ground fog stayed below the camera");
            assert!(draw_at(&mut r, &mixed, mid_eye(19.95), -20.) == middle);
            continue;
        }
        // The middle of the taper at full distance and the bottom at
        // half distance have the same integrated density. The box is
        // 10 cm thick, so its front face is at 19.95 or 9.975 metres.
        let near = draw_at(&mut r, BANK, -12., -10.025);
        let above = draw_at(&mut r, BANK, 16., -20.);
        assert!(
            above == draw_at(&mut r, "", 16., -20.),
            "fog reached clear air"
        );
        assert!(centre(&near) > centre(&clear) + 15);
        assert!(centre(&full) > centre(&near) + 12);
        assert!(centre(&middle).abs_diff(centre(&near)) < 4);
        // Trace a diagonal segment through the bottom, taper and clear
        // air. Reverse it, then lay the same path length horizontally at
        // half density. All three integrals have the same optical depth.
        let slope = 79. * half_pixel;
        let delta = 19.95 * slope;
        let up = draw_at(&mut r, BANK, 1. - 0.5 * delta, -20.);
        let down = draw_at(&mut r, BANK, 1. + 0.5 * delta, -20.);
        let distance = 19.95 * slope.hypot(1.);
        let flat = draw_at(&mut r, BANK, mid_eye(distance), -(distance + 0.05));
        let rising = red(&up, 192, 68);
        let falling = red(&down, 192, 147);
        println!(
            "{mode:?} clear {} near {} full {} middle {} up {rising} down {falling} flat {}",
            centre(&clear),
            centre(&near),
            centre(&full),
            centre(&middle),
            centre(&flat)
        );
        assert!(rising.abs_diff(falling) < 4);
        assert!(rising.abs_diff(centre(&flat)) < 4);
        // Cross each boundary on its own. These two triangles of
        // missing or added density each cover a fraction dy / 16.
        let slope = 39. * half_pixel;
        let dy = 19.95 * slope;
        for (height, fraction) in [(0., 1. - dy / 16.), (2., dy / 16.)] {
            let crossing = draw_at(&mut r, BANK, height - 0.5 * dy, -20.);
            let distance = 19.95 * slope.hypot(1.) * fraction;
            let equivalent = draw_at(&mut r, BANK, -12., -(distance + 0.05));
            let actual = red(&crossing, 192, 88);
            println!(
                "boundary {height} crossed {actual} level {}",
                centre(&equivalent)
            );
            assert!(actual.abs_diff(centre(&equivalent)) < 4);
        }
        let together = draw_at(&mut r, &mixed, mid_eye(19.95), -20.);
        assert!(changed(&together, &middle) > 2000);
        assert!(draw_at(&mut r, BANK, -12., -20.) == full);
        assert!(draw_at(&mut r, "", -12., -20.) == clear);
    }
}
