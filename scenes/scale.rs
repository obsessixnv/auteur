//! Shared fixture for the determinism, throughput and transport tests.
//! No static scenery. Both members of every pair drift up the screen
//! while travelling toward one another at a pair-specific speed.
use kernel::Scene;
use std::fmt::Write as _;

pub fn moving(count: usize) -> Scene {
    let (columns, rows, eye) = match count {
        500 => (10, 25, 41),
        2000 => (25, 40, 65),
        5000 => (50, 50, 86),
        _ => panic!("unsupported scale {count}"),
    };
    let mut scene = format!("gravity 0 0 0\nview 1 43 at 0 1.5 {eye} target 0 1.5 0\n");
    for pair in 0..(columns * rows) {
        let x = (pair % columns) as f32 * 2.15 - (columns - 1) as f32 * 1.075;
        let y = (pair / columns) as f32 * 1.10 - (rows - 1) as f32 * 0.55;
        let z = (pair % 5) as f32 * 0.17;
        let speed = 0.075 + ((pair * 17) % 47) as f32 * 0.004;
        let shape = if pair % 4 == 0 {
            "ball 0.29"
        } else {
            "box 0.58 0.57 0.56"
        };
        for side in [0, 1] {
            let id = 10 + 2 * pair + side;
            let sign = if side == 0 { -1.0 } else { 1.0 };
            let start = x + sign * 0.59;
            let vx = -sign * speed;
            let drive = match id {
                10 => " driven 0.02 player 2",
                12 => " driven 0.02 player 3",
                14 => " driven 0.02 player 4",
                _ => "",
            };
            writeln!(
                scene,
                "body {id} dynamic {shape} at {start} {y} {z} vel {vx} 0.3 0{drive}"
            )
            .unwrap();
        }
    }
    Scene::parse(&scene).unwrap()
}
