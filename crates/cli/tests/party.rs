//! Night 4 co-op prototypes. Reproduce the outcomes and inspect the
//! contacts or motion. Remove each seat in turn from genuine winning runs.
use kernel::{InputLog, Kernel};
use std::path::Path;

#[derive(Debug, Clone, Copy)]
enum Run {
    Team(u32),
    Absent(u32, u32),
    Shared,
    Idle,
    Backwards,
}

fn play(game: &str, mode: Run, files: &[(String, String)]) {
    let dir = Path::new("../../fixtures").join(game);
    let world = store::load(&dir.join("game.world")).unwrap();
    let mut rules = script::Rules::load(files).unwrap();
    let mut k = Kernel::new(&world.scene);
    let log = match mode {
        Run::Shared => "shared.log".to_owned(),
        Run::Idle => "idle.log".to_owned(),
        Run::Team(n) | Run::Absent(n, _) => format!("team{n}.log"),
        Run::Backwards => "team4.log".to_owned(),
    };
    let log = InputLog::load(&dir.join(log)).unwrap();
    let win = matches!(mode, Run::Team(_) | Run::Shared);
    let mut seen = [false; 5];
    let mut tilts = [0.0_f32; 2];
    let mut washed = [false; 4];
    let mut flight = [false; 4];
    for t in 0..1000 {
        let mut input = log.at(t);
        if let Run::Absent(_, p) = mode {
            input.hold(p, "left", 0);
            input.hold(p, "right", 0);
        }
        if matches!(mode, Run::Backwards) {
            for p in 1..=4 {
                let left = input.value(p, "left");
                input.hold(p, "left", input.value(p, "right"));
                input.hold(p, "right", left);
            }
        }
        if game == "sundae" {
            for (i, s) in seen.iter_mut().enumerate() {
                *s |= k.touching().contains(&(10, 20 + i as u64));
            }
            let scoop = k.bodies().into_iter().find(|b| b.id == 10).unwrap();
            for (i, moved) in flight.iter_mut().enumerate() {
                if (scoop.position[0] - (-5.7 + i as f32 * 3.8)).abs() < 0.1 {
                    *moved |= if i % 2 == 0 {
                        scoop.position[1] > 0.
                    } else {
                        scoop.position[1] > 1.6
                    };
                }
            }
        } else if game == "piggy" {
            let wing = k.bodies().into_iter().find(|b| b.id == 10).unwrap();
            let roll = wing.rotation[2];
            tilts[0] = tilts[0].min(roll);
            tilts[1] = tilts[1].max(roll);
        } else {
            for b in k.bodies() {
                if (10..14).contains(&b.id) && b.position[0].hypot(b.position[1]) < 1.02 {
                    washed[(b.id - 10) as usize] = true;
                }
            }
        }
        rules
            .run_with_sounds(&mut k, &input, |s| world.sounds.contains_key(s))
            .unwrap();
        k.step(input);
        if k.structure().outcome.is_some() {
            break;
        }
    }
    let out = k.structure().outcome.as_ref().expect("game must end");
    println!(
        "{game} {mode:?} {} {} after {} ticks",
        out.result,
        out.score,
        k.tick()
    );
    assert_eq!(
        out.result,
        if win { "won" } else { "lost" },
        "{game} {mode:?}"
    );
    if win {
        match game {
            "sundae" => {
                assert!(seen.into_iter().all(|v| v), "missed a pan or cup");
                assert!(flight.into_iter().all(|v| v), "missed an arc");
            }
            "piggy" => {
                assert!(tilts[0] < -0.003 && tilts[1] > 0.003, "{tilts:?}");
                for (a, b) in [(10, 11), (11, 12), (12, 13)] {
                    assert!(k.touching().contains(&(a, b)), "lost physical support");
                }
            }
            "tub" => {
                assert!(washed.into_iter().all(|v| v));
                assert!(!k.bodies().iter().any(|b| (10..14).contains(&b.id)));
            }
            _ => unreachable!(),
        }
    }
}

fn suite(game: &str) {
    let dir = Path::new("../../fixtures").join(game);
    let files = script::compile(
        &dir.join("rules"),
        &Path::new(env!("CARGO_TARGET_TMPDIR")).join(game),
    )
    .unwrap();
    for n in 2..=4 {
        play(game, Run::Team(n), &files);
        for p in 1..=n {
            play(game, Run::Absent(n, p), &files);
        }
    }
    for mode in [Run::Shared, Run::Idle, Run::Backwards] {
        play(game, mode, &files);
    }
}

#[test]
fn a_relay_across_four_pans() {
    suite("sundae");
}

#[test]
fn a_plane_that_loses_its_load() {
    suite("piggy");
}

#[test]
fn four_jets_one_drain() {
    suite("tub");
}
