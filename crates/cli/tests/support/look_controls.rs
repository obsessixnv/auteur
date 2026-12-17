//! Recorded view controls must be the same on both platform paths.
use super::{Keys, State};
use crate::play::changes;
use kernel::{Input, InputLog};

fn event(kind: u8, index: u8, value: i16) -> [u8; 8] {
    let [lo, hi] = value.to_ne_bytes();
    [0, 0, 0, 0, lo, hi, kind, index]
}

#[test]
fn both_analogue_triggers_round_trip_at_every_xinput_pressure() {
    let keys = Keys::parse("pad_l2 ward\npad_r2 wind=-1 2\npad_r2 pull\nj ward").unwrap();
    let legacy = Keys::parse(crate::play::KEYS).unwrap();
    let linux = |byte: u8| ((i32::from(byte) * 65534 + 127) / 255 - 32767) as i16;
    let mut pad = State::default();
    let mut log = String::new();
    let mut frames = Vec::new();
    assert!(pad.input(&keys, &[]).is_empty());
    for left in 0..=u8::MAX {
        let right = 255 - left;
        pad.event(event(0x82, 2, linux(left)));
        pad.event(event(2, 5, linux(right)));
        let windows = State::xinput_gamepad([0; 2], [0; 2], [left, right], 0);
        let held = pad.input(&keys, &[]);
        assert_eq!(held, windows.input(&keys, &[]));
        assert_eq!(held.held(1, "ward"), left > 30);
        assert_eq!(held.held(1, "pull"), right > 30);
        assert_eq!(held.value(1, "pull"), -held.value(2, "wind"));
        assert!(pad.input(&legacy, &[]).is_empty());
        log += &changes(
            frames.len() as u64,
            frames.last().unwrap_or(&Input::default()),
            &held,
        );
        frames.push(held);
    }
    assert_eq!(frames[0].value(2, "wind"), -1000);
    assert_eq!(frames[31].value(1, "ward"), 4);
    assert_eq!(frames[120].value(1, "ward"), 400);
    assert_eq!(frames[255].value(1, "ward"), 1000);
    pad.event(event(2, 2, i16::MIN));
    assert!(pad.input(&keys, &[]).is_empty());
    assert!(pad.input(&keys, &["j".to_string()]).held(1, "ward"));
    log += &changes(256, frames.last().unwrap(), &Input::default());
    let parsed = InputLog::parse(&log).unwrap();
    for (i, frame) in frames.iter().enumerate() {
        assert_eq!(&parsed.at(i as u64), frame);
    }
    assert!(parsed.at(256).is_empty());
}

#[test]
fn right_stick_and_auxiliary_buttons_require_explicit_bindings() {
    let keys=Keys::parse("pad_view_x look\npad_view_y pitch=-1\npad_l1 run\npad_r1 cast\npad_back pause\npad_ls left_stick\npad_rs focus").unwrap();
    let legacy = Keys::parse(crate::play::KEYS).unwrap();
    let mut pad = State::default();
    let mut log = String::new();
    let mut frames = Vec::new();
    for flags in 0..32_u16 {
        let mut mask = 0;
        for (i, (index, bit)) in [(4, 256), (5, 512), (6, 32), (9, 64), (10, 128)]
            .into_iter()
            .enumerate()
        {
            let pressed = flags & (1 << i) != 0;
            pad.event(event(0x81, index, i16::from(pressed)));
            if pressed {
                mask |= bit;
            }
        }
        for d in [
            i16::MIN,
            -20308,
            -7850,
            -7849,
            -1,
            0,
            1,
            7849,
            7850,
            20308,
            i16::MAX,
        ] {
            let y = d.saturating_neg();
            pad.event(event(0x82, 3, d));
            pad.event(event(2, 4, y));
            let xinput = State::xinput_gamepad([0; 2], [d, y.saturating_neg()], [0; 2], mask);
            let held = pad.input(&keys, &[]);
            assert_eq!(held, xinput.input(&keys, &[]));
            assert_eq!(held.value(1, "look"), super::stick_value(d));
            assert_eq!(held.value(1, "pitch"), -super::stick_value(y));
            for (i, name) in ["run", "cast", "pause", "left_stick", "focus"]
                .into_iter()
                .enumerate()
            {
                assert_eq!(held.held(1, name), flags & (1 << i) != 0);
            }
            assert!(pad.input(&legacy, &[]).is_empty());
            log += &changes(
                frames.len() as u64,
                frames.last().unwrap_or(&Input::default()),
                &held,
            );
            frames.push(held);
        }
    }
    let parsed = InputLog::parse(&log).unwrap();
    for (i, frame) in frames.iter().enumerate() {
        assert_eq!(&parsed.at(i as u64), frame);
    }
}

#[test]
fn mouse_counts_and_held_buttons_record_with_their_seats() {
    let keys=Keys::parse("mouse_dx steer\nmouse_dx pan=-2 2\nmouse_dy tilt 2\nmouse_right heavy=6\nmouse_left light\nmouse_middle lock 2").unwrap();
    assert!(keys.relative_mouse());
    let mut sample = Input::default();
    keys.mouse_input(&mut sample, ([-126, 63], [true, true, true]));
    assert_eq!(
        sample.to_text(),
        "1:heavy=6 1:light 1:steer=-126 2:lock 2:pan=126 2:tilt=63"
    );
    let empty = Input::default();
    let log =
        InputLog::parse(&(changes(8, &empty, &sample) + &changes(9, &sample, &empty))).unwrap();
    assert_eq!(log.at(8), sample);
    assert_eq!(log.at(9), empty);
    let absolute = Keys::parse("mouse_right inspect").unwrap();
    assert!(!absolute.relative_mouse());
    let mut empty = Input::default();
    absolute.mouse_input(&mut empty, ([135, 422], [true, false, true]));
    assert!(empty.is_empty());
    assert!(!Keys::parse(crate::play::KEYS).unwrap().relative_mouse());
}
