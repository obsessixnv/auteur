//! Draw real PBR pictures across a cold seek, motion, drying and expiry.
use kernel::{BodyState, Effect, EffectKind, Kernel};
use render::{Blood, Looks, PbrSettings, Picture, RenderMode, Renderer, Size};

const SIZE: Size = Size {
    width: 640,
    height: 360,
};

fn frame(r: &mut Renderer, w: &store::World, states: &[BodyState], tick: u64) -> Picture {
    r.frame(
        &w.scene,
        states,
        &w.scene.views[0],
        &[],
        Looks::from(w).at_tick(tick),
    )
    .unwrap()
}

fn coverage(a: &Picture, b: &Picture) -> [usize; 2] {
    let mut count = [0; 2];
    for (i, (x, y)) in a
        .rgba
        .chunks_exact(4)
        .zip(b.rgba.chunks_exact(4))
        .enumerate()
    {
        if (0..3).any(|c| x[c].abs_diff(y[c]) > 10) {
            let below = i / SIZE.width as usize >= (SIZE.height * 2 / 3) as usize;
            count[usize::from(below)] += 1;
        }
    }
    count
}

#[test]
fn pigment_strikes_wall_and_floor_then_drains_dries_and_disappears() {
    let mut w = store::parse(include_str!("../../../scenes/impact/rig.world")).unwrap();
    let states = Kernel::new(&w.scene).bodies();
    w.scene.effects = vec![
        Effect {
            tick: 0,
            kind: EffectKind::Pigment,
            origin: [-0.84, 1.2, 0.21],
            normal: [5.6, 1.62, -7.77],
        },
        Effect {
            tick: 45,
            kind: EffectKind::Pigment,
            origin: [-0.9, 1.06, 0.53],
            normal: [5.1, -6.5, -3.4],
        },
    ];
    let mode = RenderMode::Pbr(PbrSettings {
        bloom: false,
        ..Default::default()
    });
    let Some(mut r) = Renderer::with_mode(SIZE, mode).unwrap() else {
        println!("SKIPPED: no graphics adapter for material impacts");
        return;
    };
    let cold = frame(&mut r, &w, &states, 170);
    let bare = frame(&mut r, &w, &states, 0);
    let air = frame(&mut r, &w, &states, 6);
    let wall = frame(&mut r, &w, &states, 37);
    let wet = frame(&mut r, &w, &states, 170);
    let dry = frame(&mut r, &w, &states, 2750);
    let clear = frame(&mut r, &w, &states, 3646);
    let onset = coverage(&bare, &air);
    let first = coverage(&bare, &wall);
    let both = coverage(&bare, &wet);
    let drying = coverage(&wet, &dry);
    println!("air {onset:?}, first {first:?}, both {both:?}, drying {drying:?}");
    assert!(cold == wet, "cold and sequential draws disagree");
    assert!(bare == clear, "expired material changed the picture");
    assert!(onset[0] > 35 && first[0] > 90);
    assert!(both[0] > 90 && both[1] > 80);
    assert!(drying[0] > 50 && drying[1] > 30);
    assert!(
        frame(&mut r, &w, &states, 6) == air,
        "reversed flight changed"
    );
    r.set_blood(Blood::Reduced);
    let small = frame(&mut r, &w, &states, 6);
    let reduced = coverage(&bare, &small);
    println!("reduced airborne {reduced:?}");
    assert!(reduced[0] > 0 && reduced[0] * 4 < onset[0]);
    assert!(frame(&mut r, &w, &states, 170) == bare);
    r.set_blood(Blood::Full);
    assert!(frame(&mut r, &w, &states, 170) == wet);
    r.set_blood(Blood::Off);
    for tick in [170, 6, 37] {
        assert!(frame(&mut r, &w, &states, tick) == bare);
    }
    w.scene.effects[0].kind = EffectKind::Spray;
    w.scene.effects[1].kind = EffectKind::HotMetal;
    let water = frame(&mut r, &w, &states, 6);
    let sparks = frame(&mut r, &w, &states, 51);
    assert!(water != bare && sparks != bare);
    for choice in [Blood::Reduced, Blood::Full] {
        r.set_blood(choice);
        assert!(frame(&mut r, &w, &states, 6) == water);
        assert!(frame(&mut r, &w, &states, 51) == sparks);
    }
}
