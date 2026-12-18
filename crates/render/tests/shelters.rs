//! One roof across a glossy floor. Compare both sides with otherwise
//! identical all-wet and all-dry controls on the same renderer.
use kernel::Kernel;
use render::{Looks, PbrSettings, RenderMode, Renderer, Size, View};

const SIZE: Size = Size {
    width: 512,
    height: 288,
};
const HALF: &str = "20.shelter 40 40 60\n20.position -20 1 0";
const RAIN: &str = "world.weather rain 1 20 -4";
const ASH: &str = "world.weather ash 1 -3 1";
const RINGS: &str = "world.ripples 1.6 .36";

fn draw(
    renderer: &mut Renderer,
    view: &View,
    effect: &str,
    shelter: &str,
    extra: &str,
    tick: u64,
) -> Vec<u8> {
    let world = store::parse(&format!(
        "1.body static
1.shape box 24 .2 24
1.position 0 -.1 0
1.colour .08 .12 .16
1.roughness .17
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
world.reflections on
{effect}
{shelter}
{extra}
world.complete\n"
    ))
    .unwrap();
    let bodies = Kernel::new(&world.scene).bodies();
    renderer
        .frame(
            &world.scene,
            &bodies,
            view,
            &[],
            Looks::from(&world).at_tick(tick),
        )
        .unwrap()
        .rgba
}

fn different(p: &[u8], q: &[u8]) -> bool {
    p[..3].iter().zip(&q[..3]).any(|(x, y)| x.abs_diff(*y) > 4)
}

fn split_floor(renderer: &mut Renderer, mode: RenderMode) {
    for z in [3., -3.] {
        let view = View {
            id: 7,
            position: [0., 1.25, z],
            target: [0., 0., 0.],
            fov: 51.,
        };
        let mut frame =
            |effect: &str, shelter: &str| draw(renderer, &view, effect, shelter, "", 31);
        for effect in [RAIN, ASH, RINGS] {
            let half = frame(effect, HALF);
            let wet = frame(effect, "");
            let dry = frame("", "");
            // Lens filters mix light on either side of the threshold. On the
            // sharp pass even a slanting streak must stop at the right pixel.
            let sharp = matches!(mode, RenderMode::Pbr(p) if !p.antialias) && effect != RINGS;
            let centre = SIZE.width as usize / 2;
            let mut active = [0; 2];
            let mut errors = [0; 2];
            for (i, p) in half.chunks_exact(4).enumerate() {
                let x = i % SIZE.width as usize;
                if !sharp && x.abs_diff(centre) < 24 {
                    continue;
                }
                let side = usize::from((x < centre) == (z > 0.));
                let a = &wet[4 * i..4 * i + 4];
                let b = &dry[4 * i..4 * i + 4];
                let expected = [a, b][side];
                active[side] += usize::from(different(a, b));
                errors[side] += usize::from(if sharp {
                    p != expected
                } else {
                    different(p, expected)
                });
            }
            println!("{mode:?} z={z} {effect}, changed {active:?}, wrong side {errors:?}");
            for side in 0..2 {
                assert!(active[side] > 25);
                assert!(errors[side] <= if sharp { 0 } else { active[side] / 50 });
            }
            // Wrapping the pattern must never wrap a roof. A matching XZ
            // footprint over the floor leaves its rings untouched too.
            let distant = if effect == RINGS { 256 } else { 32 };
            assert!(
                wet == frame(
                    effect,
                    &format!("20.shelter 24 40 60\n20.position {distant} 1 0")
                )
            );
            if effect == RINGS {
                assert!(wet == frame(effect, "20.shelter 50 4 50\n20.position 0 2.5 0"));
            }
            assert!(dry == frame(effect, "20.shelter 60 60 60\n20.position 0 0 0"));
            assert!(half == frame(effect, HALF), "stale cover after a live edit");
        }
    }
}

fn doorway(renderer: &mut Renderer, mode: RenderMode) {
    const OPEN: &str = "4.body static
4.shape box .22 3 6
4.position 0 1.5 -4.25
5.body static
5.shape box .22 3 6
5.position 0 1.5 4.25
6.body static
6.shape box .22 5 16
6.position 0 5.5 0";
    let closed = format!("{OPEN}\n8.body static\n8.shape box .1 3 2.5\n8.position 0 1.5 0");
    for x in [-3., 3.] {
        let view = View {
            id: 7,
            position: [x, 1.3, 0.],
            target: [0., 1.3, 0.],
            fov: 51.,
        };
        for effect in [RAIN, ASH] {
            let mut frame =
                |sky: &str, roof: &str, wall: &str| draw(renderer, &view, sky, roof, wall, 419);
            let through = frame(effect, HALF, OPEN);
            let dry = frame("", "", OPEN);
            let wet = frame(effect, "", OPEN);
            let changed = |control: &[u8]| {
                through
                    .chunks_exact(4)
                    .zip(control.chunks_exact(4))
                    .filter(|(p, q)| different(p, q))
                    .count()
            };
            let exposed = changed(&dry);
            let sheltered = changed(&wet);
            println!("{mode:?} x={x} {effect}, exposed {exposed}, sheltered {sheltered}");
            assert!(
                exposed > 20 && sheltered > 20,
                "camera switched all weather at once"
            );
            let control = if x < 0. { "" } else { effect };
            assert!(frame(effect, HALF, &closed) == frame(control, "", &closed));
            assert!(through == frame(effect, HALF, OPEN), "changed after a cut");
        }
    }
}

#[test]
fn weather_stays_out_of_the_room_from_both_sides_of_the_threshold() {
    let view = View {
        id: 7,
        position: [0., 1.25, 3.],
        target: [0.; 3],
        fov: 51.,
    };
    // The last box is the only one affecting the floor. Every other box
    // is in range, above or below the view. Their union spans the scene.
    let mut full = String::new();
    for id in 21..52 {
        let height = if id % 2 == 0 { 14 } else { -14 };
        full.push_str(&format!(
            "{id}.shelter 40 1 40\n{id}.position 0 {height} 0\n"
        ));
    }
    full.push_str(&HALF.replace("20.", "52."));
    for mode in [
        RenderMode::Pbr(PbrSettings {
            bloom: false,
            antialias: false,
            ..Default::default()
        }),
        RenderMode::Balanced,
        RenderMode::Pbr(Default::default()),
    ] {
        let Some(mut renderer) = Renderer::with_mode(SIZE, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for shelters");
            return;
        };
        let both = format!("{RAIN}\n{RINGS}");
        let cold = draw(&mut renderer, &view, &both, &full, "", 31);
        split_floor(&mut renderer, mode);
        doorway(&mut renderer, mode);
        assert!(cold == draw(&mut renderer, &view, &both, HALF, "", 31));
    }
}
