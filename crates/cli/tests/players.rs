//! Change signs and station assignments under the players. Replaying a
//! fixed winning input log would fail these checks on the first move.
#[path = "../../../games/party_players.rs"]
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
