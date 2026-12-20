//! Change signs and station assignments under the players. Replaying a
//! fixed winning input log would fail these checks on the first move.
#[path = "../../../fixtures/party_players.rs"]
mod players;
use players::Crew;
use std::collections::BTreeSet;

#[test]
fn the_scoop_must_land_and_the_called_cook_must_respond() {
    for (seat, height, sign) in [
        (1, "LOW", -1),
        (2, "HIGH", 1),
        (4, "LOW", -1),
        (1, "HIGH", 1),
    ] {
        let mut crew = Crew::new(4, 0, true);
        let cue = format!("3/4 < P{seat} TOSS {height}");
        let ready = cue.replace("TOSS", "READY");
        for _ in 0..180 {
            assert_eq!(
                crew.respond(|id| (id == "cue").then_some(ready.as_str())),
                [0; 4]
            );
        }
        let mut press = [0; 4];
        press[seat - 1] = sign;
        for t in 1..=90 {
            let keys = crew.respond(|id| (id == "cue").then_some(cue.as_str()));
            assert_eq!(keys, if (16..24).contains(&t) { press } else { [0; 4] });
        }
    }
}

#[test]
fn exhaust_the_first_two_reaction_times_and_reverse_on_the_current_arrow() {
    let mut pairs = BTreeSet::new();
    for trial in 0..100 {
        let mut team = Crew::new(2, trial, true);
        let mut start = [None; 2];
        for t in 1..=20 {
            let keys = team.respond(|id| (id == "trim").then_some("RIGHT > 1S  NEXT <"));
            for p in 0..2 {
                if keys[p] != 0 {
                    assert_eq!(keys[p], 1);
                    start[p].get_or_insert(t);
                }
            }
            if t == 20 {
                assert_eq!(keys, [1, 1, 0, 0]);
            }
        }
        assert!(pairs.insert(start));
        for t in 1..=20 {
            let keys = team.respond(|id| (id == "trim").then_some("< LEFT 3S  NEXT >"));
            if t < 6 {
                assert_eq!(keys, [1, 1, 0, 0]);
            }
            if t >= 15 {
                assert_eq!(keys, [-1, -1, 0, 0]);
            }
        }
    }
    for a in 6..=15 {
        for b in 6..=15 {
            assert!(pairs.contains(&[Some(a), Some(b)]));
        }
    }
}

#[test]
fn new_labels_after_a_refill_change_both_valves() {
    for follow in [true, false] {
        // Trial 0 is synchronous on the first bath and changes both
        // reaction times on the next. Trial 75 repeats both delays.
        for (trial, first, second) in [(0, [0, 0], [4, 3]), (75, [5, 7], [5, 7])] {
            let mut team = Crew::new(2, trial, follow);
            for (a, b, side, jitter) in [("P1 >", "P2 <", 1, first), ("P1 <", "P2 >", -1, second)] {
                for t in 1..=189 {
                    let keys = team.respond(|id| match id {
                        "foam" => Some("2/3  FOAM 4"),
                        "pump0" => Some(a),
                        "pump1" => Some(b),
                        _ => None,
                    });
                    let direction = |delay: i32| match t - delay {
                        ..=16 => 0,
                        17..=98 => side,
                        _ if !follow => side,
                        99..=158 => -side,
                        _ => 0,
                    };
                    assert_eq!(
                        keys,
                        [direction(jitter[0]), -direction(jitter[1]), 0, 0],
                        "trial {trial} at {t}"
                    );
                }
                assert_eq!(
                    team.respond(|id| (id == "foam").then_some("3/3  REFILL")),
                    [0; 4]
                );
            }
        }
    }
}

#[test]
fn same_level_same_team_different_course_requires_different_buttons() {
    use kernel::{Input, Kernel};
    use std::{fs, path::Path};
    let games = Path::new("../../fixtures");
    let staged = Path::new(env!("CARGO_TARGET_TMPDIR")).join("new-cues");
    let shared = staged.join("shared");
    fs::create_dir_all(&shared).unwrap();
    for file in ["party.ts", "crew.ts"] {
        fs::copy(games.join("shared").join(file), shared.join(file)).unwrap();
    }
    for (name, file, old, new, expected) in [
        (
            "sundae",
            "serve.ts",
            "owner(w, (back",
            "owner(w, 1 + (back",
            [0, -1],
        ),
        (
            "piggy",
            "fly.ts",
            "[-beat,beat,-beat,beat]",
            "[beat,-beat,beat,-beat]",
            [1, 1],
        ),
        (
            "tub",
            "rinse.ts",
            "if (level === 1) return false",
            "if (level === 1) return true",
            [1, 1],
        ),
    ] {
        let dir = games.join(name);
        let world = store::load(&dir.join("game.world")).unwrap();
        let original = dir.join("rules");
        let course = staged.join(name).join("rules");
        fs::create_dir_all(&course).unwrap();
        let src = fs::read_to_string(original.join(file)).unwrap();
        assert_eq!(src.matches(old).count(), 1);
        fs::write(course.join(file), src.replace(old, new)).unwrap();
        // Copy the same unmodified team into two worlds. The only change
        // is the assignment of pans, the wind sequence or the wiring.
        let mut moves = Vec::new();
        for folder in [&original, &course] {
            let code = script::compile(folder, &staged.join("js")).unwrap();
            let mut k = Kernel::new(&world.scene);
            let mut rules = script::Rules::load(&code).unwrap();
            let mut team = Crew::new(2, 0, true);
            let mut previous = [0; 2];
            let mut presses = Vec::new();
            for t in 0..1200 {
                let mut input = Input::default();
                if (30..33).contains(&t) {
                    input.hold(1, "crew", 2);
                    input.hold(1, "go", 1);
                }
                let s = k.structure();
                let [a, b, c, d] = team.respond(|id| s.controls.get(id).map(|p| p.label.as_str()));
                assert_eq!([c, d], [0; 2]);
                let now = [a, b];
                if now != previous {
                    presses.push(now);
                    previous = now;
                }
                for (p, key) in now.into_iter().enumerate() {
                    if key != 0 {
                        input.hold(1 + p as u32, if key < 0 { "left" } else { "right" }, 1);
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
            assert_eq!(
                k.structure().outcome.as_ref().unwrap().result,
                "won",
                "{name}"
            );
            assert_eq!(k.structure().values["level"], 1.);
            assert_eq!(k.structure().values["crew"], 2.);
            moves.push(presses);
        }
        assert_eq!(moves[1][0], expected);
        assert_ne!(moves[0][0], moves[1][0]);
        println!(
            "{name} first buttons {:?} to {:?}, both won",
            moves[0][0], moves[1][0]
        );
    }
}
