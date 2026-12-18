//! A slant view of two copies of one patterned panel. Only the upper
//! copy uses its finish texture as a depth field.
use kernel::Kernel;
use render::{Looks, RenderMode, Renderer, Size, View};
use std::sync::Arc;
use store::model::{Model, Occlusion, Surface, Texture};

fn field(sample: impl Fn(u32, u32) -> [u8; 4]) -> Texture {
    let mut rgba = Vec::new();
    for y in 0..64 {
        for x in 0..64 {
            rgba.extend(sample(x, y));
        }
    }
    Texture {
        width: 64,
        height: 64,
        rgba: rgba.into(),
        base_level_only: false,
    }
}

fn panel() -> Arc<Model> {
    Arc::new(Model {
        revision: 1,
        positions: vec![[-4., -1., 0.], [4., -1., 0.], [4., 1., 0.], [-4., 1., 0.]],
        normals: vec![[0., 0., 1.]; 4],
        tangents: vec![[1., 0., 0., -1.]; 4],
        indices: vec![0, 1, 2, 0, 2, 3],
        uvs: vec![[0., 1.], [4., 1.], [4., 0.], [0., 0.]],
        material: Some(Surface {
            colour: field(|x, _| {
                if x % 16 < 8 {
                    [210, 172, 140, 255]
                } else {
                    [30, 27, 41, 255]
                }
            }),
            normal: field(|_, _| [128, 128, 255, 255]),
            roughness: field(|x, _| [if x % 16 < 8 { 80 } else { 202 }, 162, 0, 255]),
            occlusion: None,
            tint: [1.; 3],
            roughness_factor: 1.,
            metallic_factor: 1.,
        }),
        ..Default::default()
    })
}

#[test]
fn ambient_visibility_reaches_the_picture_without_painting_over_direct_light() {
    let size = Size {
        width: 256,
        height: 144,
    };
    for mode in [
        RenderMode::Pbr(Default::default()),
        RenderMode::Balanced,
        RenderMode::Judge,
    ] {
        let Some(mut r) = Renderer::with_mode(size, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for material occlusion");
            return;
        };
        let mut world = store::parse(
            "1.body static\n1.shape box 8 2 .1\n1.colour 1 1 1\n1.roughness 1\nworld.complete\n",
        )
        .unwrap();
        let poses = Kernel::new(&world.scene).bodies();
        let view = View {
            id: 8,
            position: [0., 0., 2.],
            target: [0.; 3],
            fov: 48.,
        };
        // The middle of the visible panel falls on the boundary between
        // two UV repeats. Each central repeat is about 162 pixels wide.
        let mut shot = |kind: u64, direct: bool| {
            let mut tile = panel();
            let m = Arc::make_mut(&mut tile);
            m.revision = 100 + kind;
            let p = m.material.as_mut().unwrap();
            p.colour = field(|_, _| [166, 166, 166, 255]);
            p.roughness = field(|x, _| [if x < 32 { 16 } else { 255 }, 255, 0, 255]);
            p.occlusion = match kind {
                0 => None,
                1 => Some(Occlusion::Packed),
                2 => Some(Occlusion::Separate(field(|x, _| {
                    [if x < 32 { 16 } else { 255 }, 19, 255, 255]
                }))),
                _ => unreachable!(),
            };
            world.models.insert(1, tile);
            let env = &mut world.lighting.environment;
            env.ambient = Some([1., 1., 1., if direct { 0. } else { 1500. }]);
            env.skylight = Some(0.);
            env.sun = Some([0., 0.3, 1., 1., 1., 1., if direct { 3600. } else { 0. }]);
            r.frame(&world.scene, &poses, &view, &[], Looks::from(&world))
                .unwrap()
        };
        let open = shot(0, false);
        let packed = shot(1, false);
        let separate = shot(2, false);
        assert!(packed == separate, "channel layout changed shading");
        assert!(
            open == shot(0, false),
            "stale occlusion after returning to bare material"
        );
        let middle = |p: &render::Picture, x| p.pixel(x, 72)[1];
        let before = middle(&open, 168);
        let after = middle(&packed, 168);
        let control = middle(&open, 88).abs_diff(middle(&packed, 88));
        let sun = shot(0, true);
        let baked = shot(1, true);
        let direct = middle(&sun, 168);
        println!(
            "{mode:?} indirect {before} -> {after}, open change {control}, direct {direct} -> {}",
            middle(&baked, 168)
        );
        assert!(sun == baked, "occlusion affected direct illumination");
        if mode == RenderMode::Judge {
            assert!(open == packed);
        } else {
            assert!(before > 40 && before.saturating_sub(after) > 25);
            assert!(direct > 40 && control <= 1);
        }
    }
}

#[test]
fn the_red_finish_channel_offsets_only_the_selected_pattern() {
    let size = Size {
        width: 384,
        height: 216,
    };
    for mode in [
        RenderMode::Balanced,
        RenderMode::Pbr(Default::default()),
        RenderMode::Judge,
    ] {
        let Some(mut r) = Renderer::with_mode(size, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for surface relief");
            return;
        };
        let mut world = store::parse(
            "1.body static
1.shape box 8 2 .1
1.position 0 1 0
1.colour 1 1 1
2.body static
2.shape box 8 2 .1
2.position 0 -1 0
2.colour 1 1 1
world.ambient 1 1 1 1800
world.complete\n",
        )
        .unwrap();
        let tile = panel();
        world.models.insert(1, tile.clone());
        world.models.insert(2, tile);
        let poses = Kernel::new(&world.scene).bodies();
        let mut shot = |scale| {
            world.lighting.bodies.entry(1).or_default().finish.relief = scale;
            let view = View {
                id: 8,
                position: [2., 0., 2.],
                target: [0.; 3],
                fov: 58.,
            };
            r.frame(&world.scene, &poses, &view, &[], Looks::from(&world))
                .unwrap()
                .rgba
        };
        let flat = shot(None);
        let deep = shot(Some(0.026));
        let changed = |start: usize, end: usize| {
            let channel = |i: usize| i * 4 * size.width as usize;
            flat[channel(start)..channel(end)]
                .chunks_exact(4)
                .zip(deep[channel(start)..channel(end)].chunks_exact(4))
                .filter(|(p, q)| p[0].abs_diff(q[0]) > 8)
                .count()
        };
        let upper = changed(8, 97);
        let lower = changed(120, 209);
        println!("{mode:?} changed pixels above {upper}, below {lower}");
        if mode == RenderMode::Judge {
            assert!(flat == deep, "judge must keep the original sampling");
        } else {
            assert!(upper > 1800 && lower < 100);
        }
        assert!(flat == shot(None), "disabled relief left a stale material");
    }
}
