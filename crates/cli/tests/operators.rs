//! A key alone must not produce a reach or a lean.
use kernel::{BodyKind, Edit, InputLog, Kernel};
use std::path::Path;

fn operators(game: &str) {
    let dir = Path::new("../../fixtures").join(game);
    let world = store::load(&dir.join("game.world")).unwrap();
    let rig = store::load(Path::new("../../scenes/body/walk.world"))
        .unwrap()
        .scene;
    let code = script::compile(
        &dir.join("rules"),
        &Path::new(env!("CARGO_TARGET_TMPDIR")).join(game),
    )
    .unwrap();
    let log = InputLog::load(&dir.join("team4.log")).unwrap();
    for p in 1..=4 {
        for b in rig.bodies.iter().filter(|b| b.kind == BodyKind::Dynamic) {
            let crew = world
                .scene
                .bodies
                .iter()
                .find(|c| c.id == b.id + 1000 * p)
                .unwrap();
            assert_eq!(
                (b.mass, b.shape, b.kind),
                (crew.mass, crew.shape, crew.kind)
            );
            assert!(crew.load.is_none() && crew.driven.is_none());
        }
        for joint in &rig.joints {
            let drive = world
                .scene
                .joints
                .iter()
                .find(|j| j.id == joint.id + 1000 * p)
                .unwrap();
            assert_eq!((joint.kind, joint.motor), (drive.kind, drive.motor));
        }
    }

    for powered in [true, false] {
        let mut scene = world.scene.clone();
        if !powered {
            // Keep the standing support intact, disable only the requested
            // shoulder, elbow and waist motions. The keys still arrive.
            for j in &mut scene.joints {
                if j.id >= 1000 && matches!(j.id % 1000, 40 | 53 | 54 | 63 | 64) {
                    j.motor.as_mut().unwrap().stiffness = 0.;
                }
            }
        }
        let mut rules = script::Rules::load(&code).unwrap();
        let mut k = Kernel::new(&scene);
        k.keep_edits();
        let mut work = [0.0_f32; 4];
        let mut low = 10.0_f32;
        for t in 0..1000 {
            let controls = log.at(t);
            rules
                .run_with_sounds(&mut k, &controls, |s| world.sounds.contains_key(s))
                .unwrap();
            for edit in k.take_edits() {
                match edit {
                    Edit::Set(id, _) | Edit::Remove(id) if id >= 1000 => {
                        panic!("direct edit to operator {id}")
                    }
                    _ => {}
                }
            }
            k.step(controls);
            let bodies = k.bodies();
            let at = |id| bodies.iter().find(|b| b.id == id).unwrap().position;
            for (p, maximum) in work.iter_mut().enumerate() {
                let base = 1000 * (p as u64 + 1);
                let chest = at(base + 10);
                let start = scene
                    .bodies
                    .iter()
                    .find(|b| b.id == base + 10)
                    .unwrap()
                    .position;
                low = low.min(chest[1] - start[1]);
                *maximum = maximum.max(if game == "piggy" {
                    (chest[0] - at(base + 12)[0]).abs()
                } else {
                    at(base + 24)[2].max(at(base + 34)[2]) - chest[2]
                });
            }
            if k.structure().outcome.is_some() {
                break;
            }
        }
        let out = k.structure().outcome.as_ref().unwrap();
        println!(
            "{game} powered={powered} {} {} after {} ticks, movement {work:.3?} m, worst height change {low:.3} m",
            out.result,
            out.score,
            k.tick()
        );
        assert_eq!(out.result, if powered { "won" } else { "lost" });
        if powered {
            assert!(low > -0.15, "an operator fell");
            assert!(
                work.iter()
                    .all(|&d| d > if game == "piggy" { 0.014 } else { 0.075 })
            );
        }
    }
}

#[test]
fn hands_release_the_pan() {
    operators("sundae")
}
#[test]
fn torso_leans_to_trim() {
    operators("piggy")
}
#[test]
fn arms_run_the_pumps() {
    operators("tub")
}
