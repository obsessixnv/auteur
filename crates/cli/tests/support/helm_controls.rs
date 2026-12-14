//! Exercise the real key table and both platform decoders without a device.
use super::{Keys, State, stick_value};
use crate::play::changes;
use kernel::{Input, InputLog};

fn linux_events(pad: &mut State, values: [i16; 5]) {
    let controls = [(2, 0), (2, 1), (2, 6), (2, 7), (1, 2)];
    for ((kind, index), value) in controls.into_iter().zip(values) {
        let [a, b] = value.to_ne_bytes();
        pad.event([0, 0, 0, 0, a, b, kind, index]);
    }
}

fn release(pad: &mut State, keys: &Keys, seed: u32) -> Input {
    linux_events(pad, [0; 5]);
    let input = pad.input(keys, &[]);
    assert!(input.is_empty(), "Linux release seed {seed}");
    assert!(
        State::xinput([0, 0], 0).input(keys, &[]).is_empty(),
        "Windows release seed {seed}"
    );
    input
}

#[test]
fn stick_covers_every_thousandth_without_a_jump_or_drift() {
    let mut previous = -1000;
    for raw in i16::MIN..=i16::MAX {
        let value = stick_value(raw);
        assert!((previous..=previous + 1).contains(&value), "raw {raw}");
        assert_eq!(value == 0, (-7849..=7849).contains(&raw), "raw {raw}");
        assert_eq!(value, -stick_value(raw.saturating_neg()), "raw {raw}");
        previous = value;
    }
    assert_eq!(previous, 1000);
}

#[test]
fn each_axis_opts_in_separately_and_leaves_the_hat_digital() {
    let keys = Keys::parse("pad_axis_x pan\npad_axis_x mirror=-1\npad_left tap\nup climb").unwrap();
    let mut pad = State::xinput([20308, 12000], 4);
    assert_eq!(
        pad.input(&keys, &[]).to_text(),
        "1:mirror=-500 1:pan=500 1:tap"
    );
    pad.stick[1] = -12001;
    assert_eq!(
        pad.input(&keys, &[]).to_text(),
        "1:climb 1:mirror=-500 1:pan=500 1:tap"
    );
    let keys = Keys::parse("pad_axis_y pitch\npad_right lean").unwrap();
    pad = State::xinput([i16::MAX, i16::MIN], 0);
    assert_eq!(pad.input(&keys, &[]).to_text(), "1:lean 1:pitch=1000");

    let legacy = Keys::parse(crate::play::KEYS).unwrap();
    pad = State::xinput([-12000, -12000], 0);
    assert!(pad.input(&legacy, &[]).is_empty());
    pad = State::xinput([-12001, -12001], 0);
    assert_eq!(pad.input(&legacy, &[]).axes(1), [-1, 0, 1]);
}

#[test]
fn helm_keyboard_stick_and_hat_replay_exactly_for_twenty_streams() {
    const TICKS: usize = 18000;
    let keys =
        Keys::parse(&std::fs::read_to_string("../../scenes/body/helm/play.keys").unwrap()).unwrap();
    let positions: [(i16, i32); 11] = [
        (i16::MIN, -1000),
        (-20308, -500),
        (-12000, -167),
        (-7850, -1),
        (-7849, 0),
        (0, 0),
        (7849, 0),
        (7850, 1),
        (12000, 167),
        (20308, 500),
        (i16::MAX, 1000),
    ];
    let directions = [(0, 0, ""), (-1, 4, "left"), (1, 8, "right")];
    let travel = [(0, 0, ""), (-1, 1, "forward"), (1, 2, "back")];
    let keyboard = [
        ("up", "forward"),
        ("w", "forward"),
        ("down", "back"),
        ("s", "back"),
        ("left", "left"),
        ("a", "left"),
        ("right", "right"),
        ("d", "right"),
        ("shift_left", "slow"),
        ("shift_right", "slow"),
    ];
    for seed in 50101..50121 {
        let mut state: u32 = seed;
        let mut next = || {
            state ^= state << 13;
            state ^= state >> 17;
            state ^= state << 5;
            state as usize
        };
        let mut linux = State::default();
        let mut frames = Vec::new();
        let mut pause = None;
        while frames.len() < TICKS {
            let tick = frames.len();
            let (x, steer) = positions[next() % positions.len()];
            let (y, throttle) = positions[next() % positions.len()];
            let (hx, horizontal, turn) = directions[next() % directions.len()];
            let (hy, vertical, movement) = travel[next() % travel.len()];
            let hat = if next() & 1 == 0 { 1 } else { i16::MAX };
            let west = next() & 1 != 0;
            let mut expected = Input::default();
            expected.hold(1, "steer", steer);
            expected.hold(1, "throttle", throttle);
            for name in [turn, movement, if west { "slow" } else { "" }] {
                if !name.is_empty() {
                    expected.hold(1, name, 1);
                }
            }
            let mut held = Vec::new();
            for (key, name) in keyboard {
                if next() & 7 == 0 {
                    held.push(key.into());
                    expected.hold(1, name, 1);
                }
            }
            let sample = |linux: &mut State| {
                linux_events(linux, [x, y, hx * hat, hy * hat, west as i16]);
                let buttons = horizontal | vertical | if west { 0x4000 } else { 0 };
                let windows = State::xinput([x, y.saturating_neg()], buttons);
                let input = linux.input(&keys, &held);
                assert_eq!(input, expected, "Linux seed {seed} tick {tick}");
                assert_eq!(
                    windows.input(&keys, &held),
                    expected,
                    "Windows seed {seed} tick {tick}"
                );
                input
            };
            let mut input = sample(&mut linux);
            let until = (tick + 1 + next() % 15).min(TICKS);
            // Interrupt an actual mixed hold for one tick, then restore it.
            // Random controls alone missed a simultaneous release in seed 50107.
            let mixed =
                steer != 0 && throttle != 0 && (hx != 0 || hy != 0) && west && !held.is_empty();
            if pause.is_none() && tick >= TICKS / 2 && until >= tick + 3 && mixed {
                pause = Some((tick + 1) as u64);
                frames.push(input);
                frames.push(release(&mut linux, &keys, seed));
                input = sample(&mut linux);
            }
            frames.resize(until, input);
        }
        frames.push(release(&mut linux, &keys, seed));
        let together = |a, b| frames.iter().any(|f| f.held(1, a) && f.held(1, b));
        assert!(together("left", "right"), "no opposing turns in {seed}");
        assert!(together("forward", "back"), "no opposing travel in {seed}");
        assert!(together("steer", "throttle"), "no diagonal stick in {seed}");
        let mut record = String::new();
        let mut before = &Input::default();
        for (tick, frame) in frames.iter().enumerate() {
            record += &changes(tick as u64, before, frame);
            before = frame;
        }
        let log = InputLog::parse(&record).unwrap();
        let mid = pause.unwrap_or_else(|| panic!("no midstream release in {seed}"));
        assert!(!log.at(mid - 1).is_empty(), "nothing to release in {seed}");
        assert!(log.at(mid).is_empty(), "no midstream rest in {seed}");
        assert_eq!(log.at(mid - 1), log.at(mid + 1), "no resumption in {seed}");
        assert!(
            log.at(TICKS as u64).is_empty(),
            "no rest on release in {seed}"
        );
        for (tick, frame) in frames.iter().enumerate() {
            assert_eq!(
                &log.at(tick as u64),
                frame,
                "replay seed {seed} tick {tick}"
            );
        }
    }
}

#[test]
fn round_stick_drives_same_diagonals_in_both_backends() {
    let path = "../../docs/milestones/night-5/summit/circle.tsv";
    let samples = std::fs::read_to_string(path).unwrap();
    let mut distinct = std::collections::BTreeSet::new();
    for row in samples.lines() {
        let [seed, x, y, across, forward]: [i32; 5] = row
            .split_whitespace()
            .map(|w| w.parse().unwrap())
            .collect::<Vec<_>>()
            .try_into()
            .unwrap();
        assert!(x > 0 && y < 0 && x * x + y * y <= 32767_i32.pow(2));
        assert!(across > 0 && forward < 0 && distinct.insert((x, y)));
        for course in ["sprint", "ascent", "traverse"] {
            let path = format!("../../scenes/body/summit/{course}/play.keys");
            let keys = Keys::parse(&std::fs::read_to_string(path).unwrap()).unwrap();
            let mut linux = State::default();
            for sign in [1, -1] {
                let x = i16::try_from(x * sign).unwrap();
                let y = i16::try_from(y).unwrap();
                linux_events(&mut linux, [x, y, 0, 0, 0]);
                let windows = State::xinput([x, -y], 0);
                let mut expected = Input::default();
                expected.hold(1, "steer", sign * across);
                expected.hold(1, "throttle", forward);
                for pad in [&linux, &windows] {
                    assert_eq!(pad.input(&keys, &[]), expected, "{course} {seed} {sign}");
                }
                release(&mut linux, &keys, seed as u32);
            }
        }
    }
    assert_eq!(distinct.len(), 20);
    println!("20 round stick positions, both turns on each of three courses, Linux and Windows");
}
