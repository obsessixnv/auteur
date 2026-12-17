//! A moving slide, a tinted shaft and a wall between it and the eye.
use bevy::math::Quat;
use kernel::Kernel;
use render::{Looks, PbrSettings, Picture, RenderMode, Renderer, Size, View};
use store::{lighting::Projector, model::Texture, panel::Atlas};

const SIZE: Size = Size {
    width: 320,
    height: 180,
};
const WALL: &str = "1.body static
1.shape box 48 48 .1
1.position 0 0 -7
1.colour .24 .24 .24
1.unlit on
2.body static
2.shape ball .012
2.position 0 0 -3
3.body static
3.shape box 48 48 .1
3.position 0 0 20
3.colour .2 .2 .2
3.unlit on
world.complete\n";

fn base() -> store::World {
    let mut world = store::parse(WALL).unwrap();
    // Two pixels of red and blue, then one green and one transparent slide.
    let texture = Texture {
        width: 4,
        height: 1,
        base_level_only: true,
        rgba: [
            255u8, 0, 0, 255, 0, 0, 255, 255, 0, 255, 0, 255, 255, 255, 255, 0,
        ]
        .into(),
    };
    world.lighting.projections = Some(
        Atlas {
            file: "light.png".into(),
            texture,
            revision: 7,
        }
        .into(),
    );
    world.lighting.projectors.insert(
        2,
        Projector {
            width: 4.,
            height: 2.4,
            reach: 6.,
            gain: 5.,
            scatter: 0.,
            crop: Some([0, 0, 2, 1]),
        },
    );
    world
}

fn shot(r: &mut Renderer, w: &store::World, turn: f32, wall: f32) -> Picture {
    let view = View {
        id: 7,
        position: [0.; 3],
        target: [0., 0., -1.],
        fov: 48.,
    };
    let mut poses = Kernel::new(&w.scene).bodies();
    poses[1].rotation = Quat::from_rotation_z(turn).to_array();
    poses[2].position[2] = wall;
    r.frame(&w.scene, &poses, &view, &[], Looks::from(w))
        .unwrap()
}

fn visible(original: &Picture, screen: &Picture) -> usize {
    original
        .rgba
        .chunks_exact(4)
        .zip(screen.rgba.chunks_exact(4))
        .filter(|(a, b)| (0..3).any(|c| a[c].abs_diff(b[c]) > 8))
        .count()
}

#[test]
fn the_slide_rotates_with_the_owner_and_stops_at_its_far_face() {
    for mode in [
        RenderMode::Pbr(PbrSettings {
            fog: false,
            ..Default::default()
        }),
        RenderMode::Balanced,
        RenderMode::Judge,
    ] {
        let Some(mut r) = Renderer::with_mode(SIZE, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for projected light");
            return;
        };
        let w = base();
        let mut plain = w.clone();
        plain.lighting.projectors.clear();
        let a = shot(&mut r, &w, 0., 20.);
        let b = shot(&mut r, &plain, 0., 20.);
        let count = visible(&a, &b);
        println!(
            "{mode:?} projected pixels {count}, left {:?}, right {:?}",
            a.pixel(126, 90),
            a.pixel(194, 90)
        );
        if mode == RenderMode::Judge {
            assert!(a == b);
            continue;
        }
        assert!((4800..10500).contains(&count));
        let left = a.pixel(126, 90);
        let right = a.pixel(194, 90);
        assert!(left[0] > left[2].saturating_add(12));
        assert!(right[2] > right[0].saturating_add(12));
        let c = shot(&mut r, &w, std::f32::consts::FRAC_PI_2, 20.);
        assert!(c.pixel(160, 56)[2] > c.pixel(160, 56)[0].saturating_add(12));
        let mut slide = w.clone();
        slide.lighting.projectors.get_mut(&2).unwrap().crop = Some([2, 0, 1, 1]);
        let green = shot(&mut r, &slide, 0., 20.).pixel(128, 85);
        assert!(green[1] > green[0].max(green[2]).saturating_add(20));
        slide.lighting.projectors.get_mut(&2).unwrap().crop = Some([3, 0, 1, 1]);
        assert!(shot(&mut r, &slide, 0., 20.) == b);
        slide.lighting.projectors.get_mut(&2).unwrap().reach = 2.;
        slide.lighting.projectors.get_mut(&2).unwrap().crop = None;
        assert!(shot(&mut r, &slide, 0., 20.) == b);
        // Keep the filename but replace the actual sheet between two shots.
        let mut changed = w.clone();
        let sheet = std::sync::Arc::make_mut(changed.lighting.projections.as_mut().unwrap());
        sheet.revision += 1;
        sheet.texture.rgba = [0u8, 255, 0, 255].repeat(4).into();
        assert!(shot(&mut r, &changed, 0., 20.).pixel(126, 90)[1] > left[1] + 20);
        assert!(
            shot(&mut r, &w, 0., 20.) == a,
            "a cut left the wrong texture or pose"
        );
    }
}

#[test]
fn an_opaque_receiver_in_front_cuts_off_the_whole_column() {
    let mut w = base();
    let p = w.lighting.projectors.get_mut(&2).unwrap();
    p.gain = 0.;
    p.scatter = 0.11;
    let mut blank = w.clone();
    blank.lighting.projectors.clear();
    for fog in [true, false] {
        let mode = RenderMode::Pbr(PbrSettings {
            fog,
            ..Default::default()
        });
        let Some(mut r) = Renderer::with_mode(SIZE, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for projected scattering");
            return;
        };
        let first = shot(&mut r, &w, 0., 20.);
        let neutral = shot(&mut r, &blank, 0., 20.);
        let count = visible(&first, &neutral);
        println!("scattering with fog={fog} touched {count} pixels");
        if fog {
            assert!(count > 12000);
        } else {
            assert!(first == neutral);
        }
        assert!(shot(&mut r, &w, 0., -1.5) == shot(&mut r, &blank, 0., -1.5));
        assert!(first == shot(&mut r, &w, 0., 20.));
    }
}
