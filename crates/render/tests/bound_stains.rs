//! A contact spans the two-joint seam. The named pivot stays still.
use kernel::{BodyState, Effect, EffectKind, Kernel};
use render::{Blood, Looks, PbrSettings, Picture, RenderMode, Renderer, Size, View};
use std::{path::Path, sync::Arc};

const SIZE: Size = Size {
    width: 640,
    height: 360,
};

fn frame(r: &mut Renderer, w: &store::World, states: &[BodyState], tick: u64, z: f32) -> Picture {
    let view = View {
        id: 20,
        position: [0., 0., z],
        target: [0.; 3],
        fov: 40.,
    };
    r.frame(&w.scene, states, &view, &[], Looks::from(w).at_tick(tick))
        .unwrap()
}

fn spot(a: &Picture, b: &Picture) -> (usize, f32) {
    let mut total = 0;
    let mut count = 0;
    for (i, (x, y)) in a
        .rgba
        .chunks_exact(4)
        .zip(b.rgba.chunks_exact(4))
        .enumerate()
    {
        if (0..3).any(|c| x[c].abs_diff(y[c]) > 10) {
            total += i / SIZE.width as usize;
            count += 1;
        }
    }
    (count, total as f32 / count.max(1) as f32)
}

// On z = x + y, the direct hit has no tangent. In float32 a tiny
// residual parallel to the normal used to produce a zero-width brush.
fn perpendicular_strike(r: &mut Renderer, bare: &store::World, states: &[BodyState]) {
    let mut w = bare.clone();
    let binding = Arc::make_mut(w.deforms.get_mut(&10).unwrap());
    let mesh = &mut Arc::make_mut(&mut binding.asset).mesh;
    mesh.revision += 1;
    for [x, y, z] in &mut mesh.positions {
        *y = 0.25 * y.signum();
        *z = *x + *y;
    }
    let s = 1. / 3f32.sqrt();
    mesh.normals.fill([-s, -s, s]);
    let clean = frame(r, &w, states, 30, 2.);
    for x in [3., 3.01] {
        w.scene.effects = vec![Effect {
            tick: 0,
            kind: EffectKind::Stain(10),
            origin: [1., 0., 0.],
            normal: [x, 3., -3.],
        }];
        let (count, _) = spot(&frame(r, &w, states, 30, 2.), &clean);
        println!("sloped strip, incoming x {x}, coverage {count} pixels");
        assert!(count > 50, "missing footprint at x {x}");
    }
}

/// A fixed plate on the moving, covered tip has its own surface. The root
/// keeps its weighted cloth binding throughout.
fn plate_on_tip(r: &mut Renderer, bare: &store::World, states: &[BodyState]) {
    let mut w = bare.clone();
    let position = [-1., -0.32, 0.09];
    w.lighting.mounts.insert(
        21,
        Arc::new(store::mount::Mount {
            parent: 11,
            position,
            slide: Vec::new(),
            rotate: Vec::new(),
            show: None,
            span: None,
            appearance: Default::default(),
            model: Arc::new(store::model::Model {
                revision: 21,
                positions: vec![
                    [-0.17, -0.12, 0.],
                    [0.17, -0.12, 0.],
                    [0.17, 0.12, 0.],
                    [-0.17, 0.12, 0.],
                ],
                indices: vec![0, 1, 2, 0, 2, 3],
                normals: vec![[0., 0., 1.]; 4],
                ..Default::default()
            }),
        }),
    );
    let clean = frame(r, &w, states, 30, 2.);
    w.scene.effects = vec![Effect {
        tick: 0,
        kind: EffectKind::Stain(11),
        origin: position,
        normal: [2., 1., -9.],
    }];
    assert!(frame(r, &w, states, 30, 2.) == clean);
    w.lighting.stain_mounts.insert(11, 21);
    let first = frame(r, &w, states, 30, 2.);
    let (a, y) = spot(&first, &clean);
    let mut next = states.to_vec();
    next[1].position[1] += 0.64;
    let last = frame(r, &w, &next, 30, 2.);
    r.set_blood(Blood::Off);
    let clear = frame(r, &w, &next, 30, 2.);
    let (b, moved) = spot(&last, &clear);
    let shift = 0.64 * 180. / ((2. - position[2]) * 20f32.to_radians().tan());
    println!(
        "fixed plate {a} and {b} pixels, shift {}, expected {shift}",
        y - moved
    );
    assert!(a > 100 && b > 100 && ((y - moved) - shift).abs() < 3.);
    r.set_blood(Blood::Reduced);
    let small = spot(&frame(r, &w, &next, 30, 2.), &clear).0;
    assert!(small > 0 && 4 * small < b);
    r.set_blood(Blood::Full);
    assert!(frame(r, &w, states, 30, 2.) == first);
}

#[test]
fn weighted_mark_moves_with_the_centre_and_never_appears_behind_the_strip() {
    let mut w = store::load(Path::new("../../scenes/pennant/ribbon.world")).unwrap();
    w.lighting.stains.insert(10);
    let initial = Kernel::new(&w.scene).bodies();
    let mut next = initial.clone();
    next[1].position[1] += 0.64;
    next[1].rotation = [0., 0.2f32.sin(), 0., 0.2f32.cos()];
    let bare = w.clone();
    w.scene.effects.push(Effect {
        tick: 0,
        kind: EffectKind::Stain(10),
        origin: [1., 0., 0.],
        normal: [3., 1., -9.],
    });
    let mut plain = w.clone();
    plain.lighting.stains.clear();
    for mode in [
        RenderMode::Pbr(PbrSettings {
            bloom: false,
            ..Default::default()
        }),
        RenderMode::Balanced,
    ] {
        let Some(mut r) = Renderer::with_mode(SIZE, mode).unwrap() else {
            println!("SKIPPED: no graphics adapter for bound stains");
            return;
        };
        let cold = frame(&mut r, &w, &next, 30, 2.);
        let on = frame(&mut r, &w, &initial, 30, 2.);
        let off = frame(&mut r, &bare, &initial, 30, 2.);
        let base = frame(&mut r, &bare, &next, 30, 2.);
        let (a, y) = spot(&on, &off);
        let (b, moved) = spot(&cold, &base);
        println!(
            "{mode:?}, coverage {a} and {b} pixels, centre shift {}",
            y - moved
        );
        assert!(a > 180 && b > 180);
        // The middle moved 32 cm upward and sin(0.4) / 2 toward the lens.
        let expected = 0.32 * 180. / ((2. - 0.4f32.sin() * 0.5) * 20f32.to_radians().tan());
        assert!(((y - moved) - expected).abs() < 7.);
        assert!(frame(&mut r, &w, &next, 30, 2.) == cold);
        assert!(frame(&mut r, &plain, &next, 30, 2.) == base);
        assert!(frame(&mut r, &w, &next, 30, 2.) == cold);
        assert!(frame(&mut r, &w, &initial, 30, -2.) == frame(&mut r, &bare, &initial, 30, -2.));
        r.set_blood(Blood::Reduced);
        let small = frame(&mut r, &w, &next, 30, 2.);
        let reduced = spot(&small, &base).0;
        assert!(reduced > 0 && reduced * 4 < b);
        r.set_blood(Blood::Off);
        assert!(frame(&mut r, &w, &next, 30, 2.) == base);
        r.set_blood(Blood::Full);
        assert!(frame(&mut r, &w, &next, 30, 2.) == cold);
        perpendicular_strike(&mut r, &bare, &initial);
        plate_on_tip(&mut r, &bare, &initial);
    }
}
