//! A moving lamp casts a shadow to the opposite side of the post.
//! Losing the caster, turning off shadows and seeking back must be exact.
use kernel::Kernel;
use render::{Looks, RenderMode, Renderer, Size, View};

const SIZE: Size = Size {
    width: 480,
    height: 270,
};

fn light(pixels: &[u8], x: usize, y: usize) -> i32 {
    let mut total = 0;
    for row in y - 3..=y + 3 {
        for col in x - 5..=x + 5 {
            total += i32::from(pixels[4 * (row * SIZE.width as usize + col)]);
        }
    }
    total / 77
}

#[test]
fn the_post_stops_the_lamp_on_the_far_side_only() {
    for mode in [
        RenderMode::Balanced,
        RenderMode::Pbr(Default::default()),
        RenderMode::Judge,
    ] {
        let Some(mut renderer) = Renderer::with_mode(SIZE, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for point shadows");
            return;
        };
        let mut frame = |x: f32, shadow: bool, post: bool, reflections: bool| {
            let suffix = if shadow { " shadow .12" } else { "" };
            let setting = if reflections {
                "world.reflections on"
            } else {
                ""
            };
            let caster = if post { "" } else { "2.unlit on" };
            let w = store::parse(&format!(
                "1.body static
1.shape box 14 .2 12
1.position 0 -.1 0
1.colour .85 .78 .71
1.roughness .9
2.body static
2.shape box .55 1.65 .91
2.position 0 .825 0
2.colour .16 .15 .14
{caster}
3.body static
3.shape ball .05
3.position {x} 2.05 0
3.colour 1 .5 .33
3.unlit on
3.light 1 .68 .27 160000 7{suffix}
4.body static
4.shape ball .04
4.position 0 2 -1
4.light .16 .26 .57 75 4
world.ambient .27 .27 .35 8
world.skylight .03
world.sun 0 1 .02 1 1 1 0
{setting}
world.complete\n"
            ))
            .unwrap();
            let bodies = Kernel::new(&w.scene).bodies();
            let view = View {
                id: 8,
                position: [0., 5., 7.],
                target: [0., 0., 0.],
                fov: 45.,
            };
            renderer
                .frame(&w.scene, &bodies, &view, &[], Looks::from(&w))
                .unwrap()
                .rgba
        };
        for reflections in [false, true] {
            let plain = frame(-1.52, false, true, reflections);
            let left = frame(-1.52, true, true, reflections);
            if mode == RenderMode::Judge {
                assert!(plain == left);
                continue;
            }
            let right = frame(1.52, true, true, reflections);
            let outside = frame(55., true, true, reflections);
            assert!(outside == frame(55., true, true, reflections));
            assert!(outside == frame(55., true, true, reflections));
            assert!(
                left == frame(-1.52, true, true, reflections),
                "shadow lost after the light left the view"
            );
            assert!(
                left == frame(-1.52, true, true, reflections),
                "shadow lost while the camera stood still"
            );
            let free = frame(-1.52, true, false, reflections);
            let gain = light(&plain, 292, 135) - light(&left, 292, 135);
            let reverse = light(&left, 188, 135) - light(&right, 188, 135);
            let near = (light(&plain, 188, 135) - light(&left, 188, 135)).abs();
            let clear = light(&free, 292, 135) - light(&left, 292, 135);
            println!(
                "{mode:?} deferred {reflections} shadow {gain}, reversed {reverse}, near {near}, free {clear}"
            );
            assert!(gain >= 30 && reverse >= 30 && clear >= 30 && near <= 3);
            assert!(
                plain == frame(-1.52, false, true, reflections),
                "shadow remained after edit"
            );
            assert!(
                left == frame(-1.52, true, true, reflections),
                "shadow changed on seek"
            );
        }
    }
}

// A lamp can itself be a shadow caster for another light. Walking past
// its radius may cull the cluster while a sun cascade still sees the bulb.
#[test]
fn the_camera_can_walk_past_a_lit_shrine_and_return() {
    let Some(mut renderer) =
        Renderer::with_mode(SIZE, RenderMode::Pbr(Default::default())).unwrap()
    else {
        println!("SKIPPED: no graphics adapter for the shrine walk");
        return;
    };
    let w = store::parse(
        "1.body static
1.shape box 14 .2 48
1.position 0 -.1 -12
1.colour .5 .5 .54
2.body static
2.shape box .55 1.65 .91
2.position 0 .825 0
3.body static
3.shape box .035 .035 .035
3.position 3 1.72 0
3.collision off
3.emission 2 6 9
3.light .31 .72 1 11860 6.1 shadow .218
4.body static
4.shape ball .04
4.position 0 2 -12
4.light 1 .617 .299 5860 4.65 shadow .106
world.sun .359 .317 -.824 .805 .87 1 2320
world.reflections on
world.complete\n",
    )
    .unwrap();
    let bodies = Kernel::new(&w.scene).bodies();
    let mut walk = |z: f32| {
        let view = View {
            id: 8,
            position: [0., 2.8, z],
            target: [0., 1., z - 6.],
            fov: 48.,
        };
        renderer
            .frame(&w.scene, &bodies, &view, &[], Looks::from(&w))
            .unwrap()
            .rgba
    };
    let shrine = walk(7.);
    let road = walk(-7.);
    assert!(shrine != road);
    assert!(road == walk(-7.));
    assert!(shrine == walk(7.));
}
