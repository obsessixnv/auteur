//! Probe the two ends of a skinned ribbon and its evenly weighted centre.
use kernel::Kernel;
use render::{Looks, Picture, RenderMode, Renderer, Size, View};
use std::path::Path;

fn centre(picture: &Picture, x: u32) -> f32 {
    let line: Vec<_> = (0..320)
        .filter(|&y| {
            let [r, g, b, _] = picture.pixel(x, y);
            r > 55 && r > g.saturating_add(32) && r > b.saturating_add(32)
        })
        .collect();
    assert!(
        (48..86).contains(&line.len()),
        "ribbon at {x} covers {} pixels",
        line.len()
    );
    line.iter().sum::<u32>() as f32 / line.len() as f32
}

#[test]
fn the_ends_follow_different_bodies_and_the_middle_blends_both() {
    let w = store::load(Path::new("../../scenes/pennant/ribbon.world")).unwrap();
    let mut bare = w.clone();
    bare.deforms.clear();
    let original = Kernel::new(&w.scene).bodies();
    let mut next = original.clone();
    next[1].position[1] += 0.8;
    let view = View {
        id: 20,
        position: [0., 0., 4.],
        target: [0.; 3],
        fov: 40.,
    };
    for mode in [
        RenderMode::Judge,
        RenderMode::Pbr(Default::default()),
        RenderMode::Balanced,
    ] {
        let size = Size {
            width: 512,
            height: 320,
        };
        let Some(mut renderer) = Renderer::with_mode(size, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for joint palette");
            return;
        };
        let mut frame = |w: &store::World, bodies: &[kernel::BodyState]| {
            renderer
                .frame(&w.scene, bodies, &view, &[], Looks::from(w))
                .unwrap()
        };
        let a = frame(&w, &original);
        let b = frame(&w, &next);
        let offsets = [168, 256, 344].map(|x| centre(&a, x) - centre(&b, x));
        // The offline geometry pass must track the actual rendered strip,
        // including the sloped section between independently posed ends.
        let grid = render::survey::Grid::new(size, 1).unwrap();
        for (frame, poses) in [(&a, &original), (&b, &next)] {
            let map =
                render::survey::measure(&w, &w.scene, poses, &view, grid, &[vec![[10, 10]]], mode)
                    .unwrap();
            for x in [168, 256, 344] {
                let column: Vec<_> = (0..size.height)
                    .filter(|&y| map.samples[(y * size.width + x) as usize].projected == 1)
                    .collect();
                let estimated = column.iter().sum::<u32>() as f32 / column.len() as f32;
                assert!((estimated - centre(frame, x)).abs() < 2., "{mode:?} at {x}");
            }
        }
        println!("{mode:?} shifts in pixels {offsets:?}");
        for (shift, expected) in offsets.into_iter().zip([9., 44., 79.]) {
            assert!((shift - expected).abs() < 2.);
        }
        let removed = frame(&bare, &next);
        assert!(removed != b);
        assert!(frame(&w, &original) == a);
        assert!(frame(&w, &next) == b);
        // Missing joints cannot leave the previous skinned mesh in view.
        assert!(frame(&w, &original[..1]) == frame(&bare, &original[..1]));
        assert!(frame(&w, &next) == b);
        let mut recoloured = w.clone();
        recoloured.colours.insert(10, [0.25, 1., 1.]);
        assert!(frame(&recoloured, &next) != b);
        assert!(frame(&w, &next) == b);
    }
}
