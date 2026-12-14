//! The same player can be a second set of keys, a Linux joystick or
//! XInput. The other player and a recorded pointer must remain independent.
use super::{Keys, Pad, State};
use crate::play::changes;
use kernel::{Input, InputLog};

const TABLE: &str = "
a left
d right
s back
w forward 1
e grab
left left 2
right right 2
up forward 2
down back 2
enter grab 2
pad_left left 2
pad_right right 2
pad_up forward 2
pad_down back 2
pad_south grab 2
pad_axis_x steer 2
pad_axis_y throttle=-1 2
";

fn event(kind: u8, id: u8, value: i16) -> [u8; 8] {
    let [a, b] = value.to_ne_bytes();
    [0, 0, 0, 0, a, b, kind, id]
}

#[test]
fn shared_keyboard_and_both_pad_decoders_keep_independent_players_in_the_recording() {
    const STICK: [(i16, i32); 6] = [
        (-32767, -1000),
        (-20308, -500),
        (-7849, 0),
        (7849, 0),
        (20308, 500),
        (32767, 1000),
    ];
    let keys = Keys::parse(TABLE).unwrap();
    let mut off = Pad::new(Some("off"), None).unwrap();
    const TICKS: usize = 600;
    let mut totals = [0; 3];
    for seed in 54101..54121_u32 {
        let mut state = seed;
        let mut next = || {
            state = state.wrapping_mul(1664525).wrapping_add(1013904223);
            (state >> 12) as usize
        };
        let mut linux = State::default();
        let mut expected_frames = Vec::new();
        let mut before = Input::default();
        let mut record = String::new();
        let mut coverage = [0; 3];
        let mut window = render::WindowInput::default();
        for tick in 0..TICKS {
            let mut keys1 = Vec::new();
            let mut both = Vec::new();
            let mut digital = Input::default();
            let mut hat = [0_i16; 2];
            let mut buttons = 0;
            for (p, keys_for_player) in [
                (1, ["a", "d", "w", "s", "e"]),
                (2, ["left", "right", "up", "down", "enter"]),
            ] {
                let x = next() % 3;
                let y = next() % 3;
                let grip = next() % 2 == 1;
                let held = [x == 1, x == 2, y == 1, y == 2, grip];
                for ((is_down, key), action) in held
                    .into_iter()
                    .zip(keys_for_player)
                    .zip(["left", "right", "forward", "back", "grab"])
                {
                    if is_down {
                        digital.hold(p, action, 1);
                        both.push(key.to_string());
                        if p == 1 {
                            keys1.push(key.to_string());
                        }
                    }
                }
                if p == 2 {
                    hat = [[0, -1, 1][x], [0, -1, 1][y]];
                    buttons = [0, 4, 8][x] | [0, 1, 2][y] | if grip { 4096 } else { 0 };
                }
            }
            keys1.sort();
            both.sort();
            assert_eq!(off.input(&keys, &both), digital, "keyboard {seed} {tick}");
            assert_eq!(
                State::xinput([0, 0], buttons).input(&keys, &keys1),
                digital,
                "pad buttons {seed} {tick}"
            );
            let (x, sx) = STICK[next() % STICK.len()];
            let (y, sy) = STICK[next() % STICK.len()];
            for sample in [
                event(2, 0, x),
                event(2, 1, y),
                event(2, 6, hat[0]),
                event(2, 7, hat[1]),
                event(1, 0, i16::from(buttons & 4096 != 0)),
            ] {
                linux.event(sample);
            }
            let mut expected = digital;
            expected.hold(2, "steer", sx);
            expected.hold(2, "throttle", -sy);
            let mixed = linux.input(&keys, &keys1);
            assert_eq!(mixed, expected, "Linux {seed} {tick}");
            assert_eq!(
                State::xinput([x, -y], buttons).input(&keys, &keys1),
                expected,
                "XInput {seed} {tick}"
            );
            coverage[0] += usize::from(expected.held(1, "grab") && expected.held(2, "grab"));
            coverage[1] += usize::from(expected.held(1, "forward") && expected.held(2, "back"));
            coverage[2] += usize::from(
                before.held(2, "grab") && !expected.held(2, "grab") && expected.held(1, "grab"),
            );
            let mut sampled =
                Input::parse("1:pointer_x=23 1:pointer_inside 2:ready 3:assist").unwrap();
            expected.merge(&sampled);
            sampled.merge(&mixed);
            window.tick(&mut sampled, false);
            assert_eq!(sampled, expected, "merge {seed} {tick}");
            record += &changes(tick as u64, &before, &sampled);
            expected_frames.push(expected);
            before = sampled;
        }
        record += &changes(TICKS as u64, &before, &Input::default());
        let log = InputLog::parse(&record).unwrap();
        for (tick, expected) in expected_frames.into_iter().enumerate() {
            assert_eq!(log.at(tick as u64), expected, "replay {seed} {tick}");
        }
        assert!(log.at(TICKS as u64).is_empty());
        for i in 0..3 {
            assert!(coverage[i] > 0, "missing sample {seed} {i}");
            totals[i] += coverage[i];
        }
    }
    println!(
        "20/20 streams × {TICKS} ticks, keyboard, Linux, XInput, pointer merge and replay exact. {} simultaneous grips, {} opposite moves, {} independent releases",
        totals[0], totals[1], totals[2]
    );
}

#[test]
fn split_bindings_never_send_a_spare_button_to_another_player() {
    let split=Keys::parse("left left\nright right\nup forward\ndown back\nspace grab\nq slow\ne drop\n1 swap\nenter go\nj grab 2").unwrap();
    let legacy=Keys::single("left left\nright right\nup forward\ndown back\nspace grab\nq slow\ne drop\n1 swap\nenter go").unwrap();
    let mut seen = std::collections::BTreeSet::new();
    for seed in 54101..54121 {
        let buttons = ((seed * 13) % 31 + 1) as u16;
        assert!(seen.insert(buttons));
        let pad = State::xinput([32767, -32767], (buttons << 12) | (buttons & 16));
        assert!(pad.input(&split, &[]).is_empty());
        let own = pad.input(&legacy, &[]);
        assert!(own.held(1, "right") && own.held(1, "back"));
        for (i, key) in ["grab", "slow", "drop", "swap", "go"].iter().enumerate() {
            assert_eq!(own.held(1, key), buttons & (1 << i) != 0);
        }
    }
    println!(
        "20/20 spare-button combinations left shared keyboards alone and preserved single-player fallbacks"
    );
}

#[test]
fn key_table_reports_bad_seats_and_keeps_network_assignments_separate() {
    let keys =
        Keys::parse("a pull=-1 1\na pull=33 2\na pull=-37 3\na pull 4\nd pull 2 # override a")
            .unwrap();
    assert_eq!(
        keys.input(&["a".into(), "d".into()]).to_text(),
        "1:pull=-1 2:pull 3:pull=-37 4:pull"
    );
    assert!(keys.numbered());
    assert!(Keys::single("a grab 1").unwrap().numbered());
    assert!(!Keys::single("a grab # 2").unwrap().numbered());
    for seat in 2..=4 {
        assert!(
            Keys::single(&format!("w forward\na grab {seat}"))
                .unwrap_err()
                .to_string()
                .contains("--keys")
        );
    }
    for bad in [
        "a jump 0",
        "a jump 5",
        "a jump -1",
        "a jump two",
        "a jump 1.5",
        "a jump 1 2",
        "a jump 4294967296",
        "escape jump 2",
        "a jump=0 2",
    ] {
        assert!(
            Keys::parse(&format!("a jump\n{bad}"))
                .unwrap_err()
                .to_string()
                .contains("keys line 2"),
            "{bad}"
        );
    }
}
