//! A rotating joint can strike a floor while the two centres descend
//! more slowly than the linear fall detector requires.
use kernel::{BodyState, ContactMode, Edit, ImpactMode, Input, Kernel, Scene, Snapshot};
use std::path::Path;
use store::{Store, changes, edits, parse, to_text};

#[test]
fn one_impact_policy_is_accepted_in_a_world_scene_or_snapshot() {
    for old in ["linear", "rotating"] {
        let line = format!("impacts {old}");
        let mode = Scene::parse(&line).unwrap().impacts;
        assert_eq!(Edit::parse(&line, 1).unwrap(), Edit::Impacts(mode));
        assert_eq!(Edit::Impacts(mode).to_text(), line);
        for next in ["linear", "rotating"] {
            let text = format!("{line}\ncontacts fresh\nimpacts {next}\n");
            let err = Scene::parse(&text).unwrap_err().to_string();
            assert!(err.contains("impacts") && err.contains("twice"), "{err}");
            let snap = format!("eng-snapshot 1\nepoch 0\ntick 0\n{text}");
            assert!(Snapshot::parse(&snap).is_err());
            let world = format!("world.{line}\nworld.impacts {next}\nworld.complete\n");
            assert!(parse(&world).is_err());
        }
    }
    for bad in ["", "fresh", "angular", "rotating linear", "0"] {
        let line = format!("impacts {bad}");
        assert!(parse(&format!("world.{line}\nworld.complete\n")).is_err());
        assert!(Scene::parse(&line).is_err());
        assert!(Edit::parse(&line, 1).is_err());
    }
}

#[test]
fn the_impact_policy_survives_removal_and_defaulting_attempts() {
    let path = Path::new("../../scenes/body/signal/game.world");
    let store = Store::open(path).unwrap();
    let source = std::fs::read_to_string(path).unwrap().replace("\r\n", "\n");
    let lock = store.world().fixed_by("world.impacts").unwrap();
    for replace in ["", "world.impacts linear\n"] {
        let proposed = source.replace("world.impacts rotating\n", replace);
        let err = store.proposal(&proposed).unwrap_err().to_string();
        assert!(
            err.contains("world.impacts") && err.contains(&lock),
            "{err}"
        );
    }
    assert_eq!(store.world().scene.impacts, ImpactMode::Rotating);
    store.proposal(&source).unwrap();
}

#[test]
fn impact_and_contact_policies_round_trip_independently() {
    for contacts in ["fresh", "cached"] {
        let initial = format!("world.contacts {contacts}\nworld.complete\n");
        let base = parse(&initial).unwrap();
        assert_eq!(base.scene.impacts, ImpactMode::Linear);
        assert_eq!(
            base,
            parse(&format!("world.impacts linear\n{initial}")).unwrap()
        );
        assert!(!to_text(&base).contains("world.impacts"));
        let new = parse(&format!("world.impacts rotating\n{initial}")).unwrap();
        assert_eq!(new.scene.contacts.word(), contacts);
        let text = to_text(&new);
        assert_eq!(text.matches("world.impacts rotating\n").count(), 1);
        assert_eq!(parse(&text).unwrap(), new);
        for (old, next, mode, change) in [
            (
                &base,
                &new,
                ImpactMode::Rotating,
                "+ world.impacts rotating",
            ),
            (&new, &base, ImpactMode::Linear, "- world.impacts rotating"),
        ] {
            let delta = changes(old, next);
            assert_eq!(delta.len(), 1);
            assert_eq!(delta[0].to_string(), change);
            let steps = edits(&old.scene, &next.scene);
            assert_eq!(steps, [Edit::Impacts(mode)]);
            let mut applied = old.scene.clone();
            applied.apply(&steps[0]).unwrap();
            assert_eq!(applied, next.scene);
        }
    }
}

// Both initial velocities agree at the hinge. After one tick the
// nearest corner is still beyond the ordinary 2 cm contact search.
// The turning lower link will hit the floor in the following tick.
fn drop_pair(seed: u32) -> Scene {
    let mut state = seed.wrapping_mul(0x9e37_79b9);
    let mut next = || {
        state = state.wrapping_mul(1664525).wrapping_add(1013904223);
        (state >> 8) as f32 / 16_777_216.
    };
    let down = 1.77 + next() * 0.20;
    let spin = (2.85 + 1.81 * next()) * if seed.is_multiple_of(2) { 1. } else { -1. };
    let y = 0.136 + next() * 0.002;
    let z = next() - 0.5;
    let upper = y + 0.18;
    let vz = 0.18 * spin;
    parse(&format!(
        "\
world.impacts rotating
world.contacts fresh
world.gravity 0 -9.81 0
world.substeps 48
1.body static
1.shape box 4 .12 4
1.position 0 -0.06 0
2.body dynamic
2.shape box .25 .14 .216
2.position 0 {y} {z}
2.velocity 0 -{down} 0
2.angular_velocity {spin} 0 0
2.mass 10
3.body dynamic
3.shape box .25 .22 .216
3.position 0 {upper} {z}
3.velocity 0 -{down} {vz}
3.angular_velocity {spin} 0 0
3.mass 22
4.joint revolute 2 3
4.anchor1 0 .070 0
4.anchor2 0 -0.110 0
4.axis 1 0 0
4.limits -0.7 .7
world.complete
"
    ))
    .unwrap()
    .scene
}

// Project each independent body to its hinge in world space.
fn hinge(body: &BodyState, dy: f32) -> [f32; 3] {
    let [x, y, z, w] = body.rotation;
    let vertical = [
        2. * (x * y - z * w),
        1. - 2. * (x * x + z * z),
        2. * (y * z + x * w),
    ];
    std::array::from_fn(|i| body.position[i] + dy * vertical[i])
}

fn restore(k: &Kernel) -> Kernel {
    let original = k.snapshot();
    let text = original.to_text();
    let parsed = Snapshot::parse(&text).unwrap();
    assert_eq!(parsed, original);
    Kernel::restore(&parsed).unwrap()
}

#[test]
fn twenty_turning_pairs_replay_the_actual_contact_and_the_mode_edit() {
    let mut max_gap = 0_f32;
    let mut linear_peak = 0_f32;
    let mut min_impulse = f32::INFINITY;
    for seed in 90121..90141 {
        let turn = drop_pair(seed);
        let linear = Scene {
            impacts: ImpactMode::Linear,
            ..turn.clone()
        };
        let mut protected = Kernel::new(&turn);
        protected.watch_contacts();
        let mut default = Kernel::new(&linear);
        let mut enabled = Kernel::new(&linear);
        enabled.apply(&edits(&linear, &turn)).unwrap();
        let mut disabled = Kernel::new(&turn);
        disabled.apply(&edits(&turn, &linear)).unwrap();
        for tick in 1..=8 {
            for k in [&mut protected, &mut enabled, &mut default, &mut disabled] {
                k.step(Input::default());
            }
            assert_eq!(
                protected.state_hash(),
                enabled.state_hash(),
                "on {seed} at {tick}"
            );
            assert_eq!(
                default.state_hash(),
                disabled.state_hash(),
                "off {seed} at {tick}"
            );
            assert_eq!(protected.touching(), enabled.touching());
            assert_eq!(default.touching(), disabled.touching());
            let separation = |b: &[BodyState]| {
                let a = hinge(&b[1], turn.joints[0].anchor1[1]);
                let c = hinge(&b[2], turn.joints[0].anchor2[1]);
                (a[0] - c[0]).hypot(a[1] - c[1]).hypot(a[2] - c[2])
            };
            let gap = separation(&protected.bodies());
            linear_peak = linear_peak.max(separation(&default.bodies()));
            max_gap = max_gap.max(gap);
            assert!(
                gap <= 0.005,
                "seed {seed} tick {tick} hinge separated {gap} m"
            );
            if tick == 1 {
                let clear = protected.gap(1, 2).unwrap();
                assert!(clear > 0.020, "seed {seed} starts too close, {clear} m");
                assert_eq!(protected.impulse_on(2, 1).unwrap(), [0.; 3]);
                enabled = restore(&enabled);
                disabled = restore(&disabled);
            }
            if tick == 2 {
                let impulse = protected.impulse_on(2, 1).unwrap()[1];
                assert!(impulse > 0.1, "seed {seed} missed impact, {impulse} N s");
                min_impulse = min_impulse.min(impulse);
                assert_ne!(
                    protected.state_hash(),
                    default.state_hash(),
                    "seed {seed} never felt the policy"
                );
                enabled = restore(&enabled);
                assert_eq!(enabled.structure().impacts, ImpactMode::Rotating);
                assert_eq!(enabled.structure().contacts, ContactMode::Fresh);
            }
        }
        // Roll the same live instance back after landing. The snapshot
        // must preserve both edits and their timing through the impact.
        enabled.apply(&edits(&turn, &linear)).unwrap();
        let mut copy = restore(&enabled);
        assert_eq!(copy.structure().impacts, ImpactMode::Linear);
        assert_eq!(
            copy.snapshot().edits,
            [
                (0, Edit::Impacts(ImpactMode::Rotating)),
                (8, Edit::Impacts(ImpactMode::Linear))
            ]
        );
        copy.step(Input::default());
        enabled.step(Input::default());
        assert_eq!(copy.state_hash(), enabled.state_hash());
        assert_eq!(copy.touching(), enabled.touching());
    }
    println!(
        "20/20 rotating impacts, maximum hinge gap {max_gap:.7} m, linear control peak {linear_peak:.7} m, minimum first impulse {min_impulse:.4} N s"
    );
}
