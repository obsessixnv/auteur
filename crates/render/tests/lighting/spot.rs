//! A wall in an otherwise dark room. The beam moves left to right with
//! a fixed camera, then a small post crosses the path from lamp to wall.
use kernel::Kernel;
use render::{Picture, RenderMode, Renderer, Size};

const ROOM: &str = "world.skylight 0
world.ambient 0 0 0 0
world.sun 0 1 0 1 1 1 0
1.body static
1.shape box 14 8 .1
1.position 0 0 -.05
1.colour .72 .72 .72
8.view 50
8.position 0 0 6
8.target 0 0 0
";
const BEAM: &str = "4.spot 1 .18 .035 110000 6 8 16 .083 shadow .08
4.position 0 0 3
4.target -1.2 0 0
";
const POST: &str = "6.body static
6.shape box .23 1.4 .16
6.position -.6 0 1.5
6.colour .16 .16 .16
";

fn read(extra: &str) -> store::World {
    store::parse(&format!("{ROOM}{extra}world.complete")).unwrap()
}

fn draw(r: &mut Renderer, w: &store::World, settled: bool) -> Picture {
    let states = Kernel::new(&w.scene).bodies();
    let v = &w.scene.views[0];
    if settled {
        r.frame(&w.scene, &states, v, &[], w)
    } else {
        r.single_frame(&w.scene, &states, v, &[], w)
    }
    .unwrap()
}

#[test]
fn the_beam_lands_on_the_authored_side_and_the_post_intercepts_it() {
    let dark = read("");
    let left = read(BEAM);
    let right = read(&BEAM.replace("-1.2", "1.2"));
    let cover = read(&format!("{BEAM}{POST}"));
    let exposed = read(&format!("{}{POST}", BEAM.replace(" shadow .08", "")));
    let short = read(&BEAM.replace("6 8 16", "2 8 16"));
    assert_eq!(dark.scene, left.scene);
    for mode in [
        RenderMode::Pbr(Default::default()),
        RenderMode::Balanced,
        RenderMode::Judge,
    ] {
        let Some(mut r) = Renderer::with_mode(
            Size {
                width: 384,
                height: 216,
            },
            mode,
        )
        .unwrap() else {
            println!("SKIPPED: no graphics adapter for spotlights");
            return;
        };
        let base = draw(&mut r, &dark, true);
        let a = draw(&mut r, &left, true);
        let b = draw(&mut r, &right, false);
        if mode == RenderMode::Judge {
            assert!(a == base && b == base);
            continue;
        }
        let l = |p: &Picture| p.pixel(146, 108)[0];
        let rgt = |p: &Picture| p.pixel(238, 108)[0];
        println!(
            "{mode:?} left {:?}, right {:?}",
            a.pixel(146, 108),
            a.pixel(238, 108)
        );
        assert!(l(&a) > 100 && l(&a) > rgt(&a).saturating_add(80));
        assert!(rgt(&b) > 100 && rgt(&b) > l(&b).saturating_add(80));
        assert!(l(&draw(&mut r, &short, false)) < 10);
        assert!(a == draw(&mut r, &left, false), "first rewound pose");
        let blocked = draw(&mut r, &cover, true);
        let open = draw(&mut r, &exposed, true);
        let hits = (144..149)
            .flat_map(|x| (95..121).map(move |y| (x, y)))
            .filter(|&(x, y)| open.pixel(x, y)[0] > blocked.pixel(x, y)[0].saturating_add(50))
            .count();
        println!(
            "shadow {hits}/130 samples, centre {} vs {}",
            l(&blocked),
            l(&open)
        );
        assert!(hits > 110);
        assert!(blocked == draw(&mut r, &cover, true));
        assert!(base == draw(&mut r, &dark, true), "light survived removal");
        assert!(a == draw(&mut r, &left, true), "changed after recreation");
    }
}

#[test]
fn all_sixty_four_cones_reach_the_wall_after_a_cut() {
    use std::fmt::Write;
    let mut scene = String::new();
    let mut centres = Vec::new();
    let scale = 144. / (6. * 25_f32.to_radians().tan());
    // Non-overlapping pools occupy one shared camera frustum. Nearby
    // lights must not push the last row off the renderer's light list.
    for row in 0..8 {
        for col in 0..8 {
            let id = 100 + 8 * row + col;
            let x = (col as f32 - 3.5) * 0.62;
            let y = (row as f32 - 3.5) * 0.62;
            writeln!(
                scene,
                "{id}.spot 1 .18 .035 61000 4 3 6 .04\n{id}.position {x} {y} 2\n{id}.target {x} {y} 0"
            )
            .unwrap();
            centres.push(((144. + x * scale) as u32, (144. - y * scale) as u32));
        }
    }
    let dark = read("");
    let all = read(&scene);
    assert_eq!(all.scene, dark.scene);
    let mut partial = all.clone();
    partial.lighting.spots.retain(|id, _| *id < 132);
    for mode in [RenderMode::Pbr(Default::default()), RenderMode::Balanced] {
        let Some(mut r) = Renderer::with_mode(
            Size {
                width: 288,
                height: 288,
            },
            mode,
        )
        .unwrap() else {
            println!("SKIPPED: no graphics adapter for the spotlight grid");
            return;
        };
        let lit = |p: &Picture| {
            centres
                .iter()
                .map(|&(x, y)| p.pixel(x, y)[0] > 100)
                .collect::<Vec<_>>()
        };
        let first = draw(&mut r, &all, true);
        assert_eq!(lit(&first), [true; 64]);
        let half = draw(&mut r, &partial, false);
        assert_eq!(lit(&half), (0..64).map(|i| i < 32).collect::<Vec<_>>());
        assert_eq!(lit(&draw(&mut r, &dark, false)), [false; 64]);
        assert!(first == draw(&mut r, &all, false));
        println!("{mode:?} 64/64, 32/64, 0/64, restored");
    }
}

#[test]
fn point_and_spot_sums_have_independent_stable_order() {
    use std::fmt::Write as _;
    let mut scene = String::new();
    for i in 0..16u64 {
        let id = (i << 32) + 32;
        let x = -1.2 + i as f32 * 0.16;
        let warm = 0.1 + 0.051 * i as f32;
        let cool = 1. - warm;
        writeln!(scene,"{id}.spot {warm} .4 {cool} 1800 6 13 32 .04\n{id}.position {x} .5 2\n{id}.target {x} 0 0").unwrap();
        let k = id + 1;
        writeln!(scene,"{k}.body static\n{k}.shape box .05 .05 .05\n{k}.position {x} 1 2\n{k}.light {cool} .14 {warm} 6500 6").unwrap();
    }
    let Some(mut r) = Renderer::with_mode(
        Size {
            width: 464,
            height: 262,
        },
        RenderMode::Balanced,
    )
    .unwrap() else {
        println!("SKIPPED: no graphics adapter for mixed lamps");
        return;
    };
    let mixed = read(&scene);
    let mut points = mixed.clone();
    points.lighting.spots.clear();
    let mut beams = mixed.clone();
    for p in beams.lighting.bodies.values_mut() {
        p.light = None;
    }
    let both = draw(&mut r, &mixed, true);
    let point = draw(&mut r, &points, true);
    let beam = draw(&mut r, &beams, true);
    let at = |p: &Picture| p.pixel(232, 131);
    println!(
        "both {:?}, point {:?}, beam {:?}",
        at(&both),
        at(&point),
        at(&beam)
    );
    assert!(at(&both)[0] > at(&point)[0].saturating_add(18));
    assert!(at(&both)[0] > at(&beam)[0].saturating_add(2));
    assert!(both == draw(&mut r, &mixed, true));
    for _ in 0..4 {
        assert!(both == draw(&mut r, &mixed, false), "unstable light sum");
    }
}
