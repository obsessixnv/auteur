//! Long waits and repeated direction changes on the full sets.
use kernel::{Input, InputLog, Kernel};
use std::path::Path;

fn stations(game: &str, name: &str, wait: u64, ticks: u64, actions: impl Fn(u64) -> Input) {
    let dir = Path::new("../../fixtures").join(game);
    let world = store::load(&dir.join("game.world")).unwrap();
    let code = script::compile(
        &dir.join("rules"),
        &Path::new(env!("CARGO_TARGET_TMPDIR")).join(name),
    )
    .unwrap();
    let mut rules = script::Rules::load(&code).unwrap();
    let mut k = Kernel::new(&world.scene);
    let mut drop = 0_f32;
    let mut drift = 0_f32;
    let mut moved = 0_f32;
    for t in 0..wait + ticks {
        let mut input = t.checked_sub(wait).map(&actions).unwrap_or_default();
        input.hold(1, "session_players", 4);
        rules
            .run_with_sounds(&mut k, &input, |s| world.sounds.contains_key(s))
            .unwrap();
        k.step(input);
        let bodies = k.bodies();
        for p in 1..=4 {
            let id = p * 1000 + 10;
            let [x, y, z] = bodies.iter().find(|b| b.id == id).unwrap().position;
            let [x0, y0, z0] = world
                .scene
                .bodies
                .iter()
                .find(|b| b.id == id)
                .unwrap()
                .position;
            let offset = (x - x0).hypot(z - z0);
            drop = drop.max(y0 - y);
            assert!(
                y > y0 - 0.15 && offset < 0.50,
                "{name} tick {t} P{p} station ({x}, {y}, {z})"
            );
            if t < wait {
                drift = drift.max(offset);
            } else {
                moved = moved.max(offset);
            }
        }
        if t < wait {
            assert!(k.structure().outcome.is_none());
            assert!(drift < 0.05, "{name} tick {t} drift {drift}");
            if game == "tub" {
                for b in bodies.iter().filter(|b| (10..14).contains(&b.id)) {
                    assert!(
                        (b.position[1].abs() - 2.44).abs() < 0.01,
                        "bubble {} has drifted in the menu at tick {t}",
                        b.id
                    );
                }
            }
        }
    }
    let out = k.structure().outcome.as_ref().unwrap();
    println!(
        "{name} menu drift {drift:.4} m, peak drop {drop:.4} m, excursion {moved:.4} m, {} {}",
        out.result, out.score
    );
    if wait > 0 {
        assert_eq!(out.result, "won");
    }
}

fn after_one_minute(game: &str) {
    let log = InputLog::load(&Path::new("../../fixtures").join(game).join("team4.log")).unwrap();
    stations(game, game, 3600, 1000, |t| log.at(t));
}

#[test]
fn wait_for_the_cooks() {
    after_one_minute("sundae")
}

#[test]
fn wait_for_the_pilots() {
    after_one_minute("piggy")
}

#[test]
fn wait_for_the_plumbers() {
    after_one_minute("tub")
}

#[test]
fn reverse_the_pumps_every_44_ticks() {
    for first in [4, 1] {
        stations("tub", &format!("reversals-{first}"), 0, 650, |t| {
            let mut input = Input::default();
            if (30..33).contains(&t) {
                input.hold(1, "crew", 4);
                input.hold(1, "go", 1);
            }
            if t >= 50 {
                let key = if ((t - 50) / 44) % 2 == 0 {
                    "left"
                } else {
                    "right"
                };
                for p in first..=4 {
                    input.hold(p, key, 1);
                }
            }
            input
        });
    }
}
