//! A moving emissive panel above a polished floor. No sky, lamps or
//! ambient can make the red patch below the horizon. Check both the
//! reflection's presence and its continuity, then revisit the same tick.
use kernel::Kernel;
use render::{Looks, PbrSettings, Picture, RenderMode, Renderer, Size};

const ROOM: &str = "world.reflections stable
world.skylight 0
world.sun 0 1 0 1 1 1 0
world.ambient 0 0 0 0
1.body static
1.shape box 12 .2 16
1.position 0 -.1 0
1.roughness .15
1.colour .12 .12 .12
2.body dynamic
2.shape box 2.2 1.8 .12
2.position 0 1.6 -1.4
2.colour 1 .005 .002
2.emission 4 .04 .02
3.body static
3.shape box 13 10 .2
3.position 0 3 -2
3.colour .02 .02 .02
8.view 46
8.position 0 1.3 5
8.target 0 .12 0
world.complete";

fn patch(picture: &Picture) -> (usize, usize) {
    let mut red = 0;
    let mut jumps = 0;
    for y in 147..183 {
        for x in 168..232 {
            let [r, g, b, _] = picture.pixel(x, y);
            red += usize::from(r > g.max(b).saturating_add(38));
            jumps += usize::from(r.abs_diff(picture.pixel(x + 1, y)[0]) > 16);
            jumps += usize::from(r.abs_diff(picture.pixel(x, y + 1)[0]) > 16);
        }
    }
    (red, jumps)
}

#[test]
fn continuous_on_polished_stone_and_absent_on_rough_stone() {
    let polished = store::parse(ROOM).unwrap();
    let load = |a, b| store::parse(&ROOM.replace(a, b)).unwrap();
    let rough = load("roughness .15", "roughness .69");
    let plain = load("world.reflections stable", "");
    let unlit = load("1.roughness .15", "1.roughness .15\n1.unlit on");
    let stock = load("reflections stable", "reflections on");
    let wet = load("world.complete", "world.ripples 1.6 .36\nworld.complete");
    let poses = Kernel::new(&polished.scene).bodies();
    for mode in [
        RenderMode::Pbr(Default::default()),
        RenderMode::Balanced,
        RenderMode::Pbr(PbrSettings {
            sky_light: false,
            occlusion: false,
            ..Default::default()
        }),
    ] {
        let Some(mut r) = Renderer::with_mode(
            Size {
                width: 400,
                height: 240,
            },
            mode,
        )
        .unwrap() else {
            println!("SKIPPED: no graphics adapter for polished stone");
            return;
        };
        let mut frame = |world: &store::World, x, tick, settle| {
            let mut bodies = poses.clone();
            bodies.iter_mut().find(|p| p.id == 2).unwrap().position[0] = x;
            let scene = &world.scene;
            let v = &scene.views[0];
            let looks = Looks::from(world).at_tick(tick);
            if settle {
                r.frame(scene, &bodies, v, &[], looks)
            } else {
                r.single_frame(scene, &bodies, v, &[], looks)
            }
            .unwrap()
        };
        let centre = frame(&polished, 0., 0, true);
        let (red, jumps) = patch(&centre);
        println!("{mode:?} reflected pixels {red}/2304, jumps {jumps}");
        assert!(
            red > 2200 && jumps <= 5,
            "a solid panel must have a continuous interior"
        );
        let away = frame(&polished, 2.4, 1, false);
        assert!(patch(&away).0 < 5, "stale red after a move");
        assert!(frame(&polished, 0., 0, false) == centre);
        for matte in [&rough, &unlit, &plain] {
            assert!(patch(&frame(matte, 0., 0, true)).0 < 5);
        }
        let rain = frame(&wet, 0., 31, true);
        assert!(rain != centre && rain != frame(&wet, 0., 40, false));
        let classic = frame(&stock, 0., 0, true);
        assert!(patch(&classic).0 > 1000, "missing legacy reflection");
        assert!(
            centre == frame(&polished, 0., 0, true),
            "stale legacy lighting"
        );
        assert!(
            classic == frame(&stock, 0., 0, true),
            "changed after a cut to stable"
        );
        assert!(rain == frame(&wet, 0., 31, true));
        assert!(centre == frame(&polished, 0., 0, false));
    }
}
