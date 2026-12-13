//! A fast first contact used to displace only part of the assembly.
//! Observe the anchor separation before the next joint solve can hide it.
#[path = "support/anchors.rs"]
mod anchors;
use kernel::{Input, Kernel};
use std::path::Path;

#[test]
fn a_head_impact_does_not_tear_the_neck_or_launch_the_whole_assembly() {
    let mut world = store::load(Path::new("../../scenes/body/brace.world")).unwrap();
    // Extend only the floor to keep any rebound in frame.
    let floor = world.scene.bodies.iter_mut().find(|b| b.id == 1).unwrap();
    floor.shape = kernel::Shape::Box([8., 0.12, 14.]);
    let mut failures = 0;
    for force in [440, 560, 520] {
        let mut k = Kernel::new(&world.scene);
        let mut gap = 0_f32;
        let mut when = 0;
        let mut bouncing = 0_f32;
        let mut low = 10_f32;
        let mut end = 0.;
        let mut worst = 0;
        let mut replay: Option<Kernel> = None;
        for t in 0..250 {
            let mut input = Input::default();
            if (90..105).contains(&t) {
                input.hold(2, "force_z", force);
            }
            if t == 131 {
                replay = Some(Kernel::restore(&k.snapshot()).unwrap());
            }
            k.step(input.clone());
            if let Some(other) = &mut replay {
                other.step(input);
                assert_eq!(
                    other.state_hash(),
                    k.state_hash(),
                    "different contact on tick {t}"
                );
                assert_eq!(other.touching(), k.touching());
            }
            let bodies = k.bodies();
            let at = |id| bodies.iter().find(|b| b.id == id).unwrap();
            end = at(10).position[1];
            low = low.min(end);
            if low < 0.24 {
                bouncing = bouncing.max(end);
            }
            for j in &world.scene.joints {
                let separation = anchors::separation(j, at(j.body1), at(j.body2));
                if separation > gap {
                    gap = separation;
                    when = k.tick();
                    worst = j.id;
                }
            }
        }
        println!(
            "{force} N, peak anchor error {gap:.6} m at tick {when} joint {worst}, chest rebound {bouncing:.4} m, rest {end:.4} m"
        );
        if !(gap < 0.01 && low < 0.19 && bouncing < 0.48 && (0.08..0.25).contains(&end)) {
            failures += 1;
        }
    }
    assert_eq!(failures, 0);
}

#[test]
fn the_forearms_may_arrive_a_tick_after_the_chest() {
    let world = store::load(Path::new("../../scenes/body/rise.world")).unwrap();
    let mut failures = 0;
    for force in (420..=620).step_by(5) {
        let mut k = Kernel::new(&world.scene);
        let mut watch = judges::Watch::new();
        let mut peak = 0_f32;
        for t in 0..185 {
            let mut input = Input::default();
            if (90..105).contains(&t) {
                input.hold(2, "force_z", force);
            }
            k.step(input);
            watch.observe(&mut k, &world);
            let bodies = k.bodies();
            let at = |id| bodies.iter().find(|b| b.id == id).unwrap();
            for j in &world.scene.joints {
                peak = peak.max(anchors::separation(j, at(j.body1), at(j.body2)));
            }
        }
        let verdicts = watch.verdicts();
        assert_eq!(verdicts.len(), 12);
        if peak >= 0.01 || verdicts.iter().any(|j| !j.pass || j.measured != 185) {
            failures += 1;
            println!("{force} N, peak gap {peak:.6} m");
            for j in verdicts.iter().filter(|j| !j.pass) {
                println!("{j}");
            }
        }
    }
    println!("{failures} failures in 41 unassisted impacts");
    assert_eq!(failures, 0);
}
