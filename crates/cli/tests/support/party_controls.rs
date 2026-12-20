//! The same play log must be achievable through keys and pad events.
//! Include releases and the transitions between opposing directions.
use super::{Keys, State};
use kernel::InputLog;
use std::path::Path;

fn event(kind: u8, index: u8, value: i16) -> [u8; 8] {
    let [lo, hi] = value.to_ne_bytes();
    [0, 0, 0, 0, lo, hi, kind, index]
}

#[test]
fn shared_keyboard_and_gamepad_generate_every_tick_of_each_winning_recording() {
    for name in ["sundae", "piggy", "tub"] {
        let dir = Path::new("../../fixtures").join(name);
        let keys = Keys::parse(&std::fs::read_to_string(dir.join("play.keys")).unwrap()).unwrap();
        let log = InputLog::load(&dir.join("shared.log")).unwrap();
        let mut pad = State::default();
        for t in 0..1000 {
            let frame = log.at(t);
            let held = |action| frame.held(1, action);
            let mut keyboard = Vec::<String>::new();
            for (key, action) in [
                ("j", "p2_left"),
                ("l", "p2_right"),
                ("v", "p3_left"),
                ("n", "p3_right"),
                ("left", "p4_left"),
                ("right", "p4_right"),
            ] {
                if held(action) {
                    keyboard.push(key.into());
                }
            }
            if held("crew") {
                keyboard.push("4".into());
            }
            let mut full = keyboard.clone();
            for (key, action) in [("enter", "go"), ("a", "left"), ("d", "right")] {
                if held(action) {
                    full.push(key.into());
                }
            }
            assert_eq!(frame, keys.input(&full), "{name} keyboard at {t}");
            let axis = 30000 * (i16::from(held("right")) - i16::from(held("left")));
            pad.event(event(2, 0, axis));
            pad.event(event(1, 7, held("go") as i16));
            assert_eq!(frame, pad.input(&keys, &keyboard), "{name} pad at {t}");
        }
        let mut select = State::default();
        select.event(event(1, 1, 1));
        assert!(select.input(&keys, &[]).held(1, "cycle"));
    }
}
