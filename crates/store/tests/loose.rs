//! A free load can cross a contact margin between two discrete observations.
use kernel::{ImpactMode, Input, Kernel, Snapshot};
use store::{edits, parse, to_text};

fn ball(z: f32, x: f32, speed: f32, mode: &str) -> store::World {
    parse(&format!(
        "world.impacts {mode}
world.contacts fresh
world.gravity 0 0 0
world.substeps 48
1.body static
1.shape box 1.7 2.235 .05
1.position 0 0 0
2.body dynamic
2.shape ball .31
2.position {x} 0 {z}
2.mass 65
2.velocity 0 0 {speed}
world.complete
"
    ))
    .unwrap()
}

fn restore(k: &Kernel) -> Kernel {
    let snap = k.snapshot();
    let file = Snapshot::parse(&snap.to_text()).unwrap();
    assert_eq!(file, snap);
    Kernel::restore(&file).unwrap()
}

#[test]
fn the_approaching_load_reaches_the_surface_without_a_deep_overlap() {
    let mut worst = 0_f32;
    let mut old = f32::INFINITY;
    for seed in 51001_u32..51021 {
        let n = seed.wrapping_mul(2654435761);
        let unit = |shift| ((n >> shift) & 255_u32) as f32 / 255.;
        let gap = 0.021 + unit(0) * 0.007;
        let x = 0.9 * unit(8) - 0.45;
        let speed = -(3.24 + unit(16) * 0.42);
        let tested = ball(0.335 + gap, x, speed, "loose");
        let initial = ball(0.335 + gap, x, speed, "linear");
        let printed = to_text(&tested);
        assert!(printed.contains("world.impacts loose\n"));
        assert_eq!(parse(&printed).unwrap().scene, tested.scene);
        let mut predicted = Kernel::new(&tested.scene);
        let mut after = Kernel::new(&initial.scene);
        after.apply(&edits(&initial.scene, &tested.scene)).unwrap();
        let mut control = Kernel::new(&initial.scene);
        let mut away = Kernel::new(&ball(0.335 + gap, x, -speed, "loose").scene);
        let mut plain = Kernel::new(&ball(0.335 + gap, x, -speed, "linear").scene);
        for tick in 1..=4 {
            for k in [
                &mut predicted,
                &mut after,
                &mut control,
                &mut away,
                &mut plain,
            ] {
                k.step(Input::default());
            }
            assert_eq!(
                predicted.state_hash(),
                after.state_hash(),
                "seed {seed} tick {tick}"
            );
            assert_eq!(
                away.state_hash(),
                plain.state_hash(),
                "outgoing load {seed}"
            );
            let separation = predicted
                .bodies()
                .into_iter()
                .find(|b| b.id == 2)
                .unwrap()
                .position[2]
                - 0.335;
            worst = worst.max(-separation);
            assert!(
                separation > -0.020,
                "{seed} tick {tick} separation {separation}"
            );
            if tick == 1 {
                // Stopping the load in place could otherwise meet the lower bound.
                assert!(separation < 0.005, "{seed} stopped early {separation}");
                let legacy = 0.335
                    - control
                        .bodies()
                        .into_iter()
                        .find(|b| b.id == 2)
                        .unwrap()
                        .position[2];
                old = old.min(legacy);
                assert!(legacy >= 0.020, "{seed} missing negative control {legacy}");
                after = restore(&after);
                assert_eq!(after.structure().impacts, ImpactMode::Loose);
            }
        }
    }
    println!(
        "20/20 impacts, minimum linear overlap {old:.7} m, peak loose overlap {worst:.7} m, 80/80 restores and outgoing controls"
    );
}
