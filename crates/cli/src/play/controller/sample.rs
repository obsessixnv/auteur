//! A playtest drives a virtual device, with no access to the game's actions.
//! Pick raw deflections that the same device could produce in a window.
use super::{
    EXTRA, FACE, Input, Keys, Result, STICK_DEAD, STICK_RANGE, State, TRIGGER_DEAD, TRIGGER_RANGE,
};

#[derive(Debug, PartialEq)]
pub(crate) struct PadSample(State);

impl PadSample {
    pub(crate) fn new(axes: [&str; 6], buttons: &[&str]) -> Result<Self> {
        fn magnitude(word: &str) -> Result<i32> {
            if word.bytes().all(|c| c.is_ascii_digit())
                && let Ok(value @ 0..=1000) = word.parse::<i32>()
            {
                return Ok(value);
            }
            Err("pad deflection must be from 0 to 1000, signed only for sticks".into())
        }
        fn stick(word: &str) -> Result<i16> {
            let value = magnitude(word.strip_prefix('-').unwrap_or(word))?;
            if value == 0 {
                return Ok(0);
            }
            let raw = STICK_DEAD + (value * STICK_RANGE + 500) / 1000;
            Ok(if word.starts_with('-') { -raw } else { raw } as i16)
        }
        fn trigger(word: &str) -> Result<u8> {
            let value = magnitude(word)?;
            if value == 0 {
                return Ok(0);
            }
            // Preserve a light press. A trigger has only 225 live steps.
            Ok((TRIGGER_DEAD + ((value * TRIGGER_RANGE + 500) / 1000).max(1)) as u8)
        }

        let [lx, ly, rx, ry, lt, rt] = axes;
        let mut state = State {
            stick: [stick(lx)?, stick(ly)?],
            view: [stick(rx)?, stick(ry)?],
            triggers: [trigger(lt)?, trigger(rt)?],
            ..Default::default()
        };
        for &name in buttons {
            if let Some(i) = FACE.iter().position(|&(button, _)| button == name) {
                if !std::mem::replace(&mut state.buttons[i], true) {
                    continue;
                }
            } else if let Some(i) = EXTRA.iter().position(|&button| button == name) {
                if !std::mem::replace(&mut state.extra[i], true) {
                    continue;
                }
            } else {
                let (axis, sign) = match name {
                    "pad_left" => (0, -1),
                    "pad_right" => (0, 1),
                    "pad_up" => (1, -1),
                    "pad_down" => (1, 1),
                    _ => return Err(format!("unknown pad button `{name}`").into()),
                };
                if state.hat[axis] == 0 {
                    state.hat[axis] = sign;
                    continue;
                }
            }
            return Err("duplicate or opposing pad buttons".into());
        }
        Ok(Self(state))
    }

    pub(crate) fn input(&self, keys: &Keys) -> Input {
        self.0.input(keys, &[])
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::play::controller::{stick_value, trigger_value};

    #[test]
    fn all_stick_positions_and_physical_pressures_are_reproducible() {
        for n in -1000..=1000 {
            let word = n.to_string();
            let at = PadSample::new([&word, &word, &word, &word, "0", "0"], &[])
                .unwrap()
                .0;
            assert_eq!(at.stick.map(stick_value), [n; 2]);
            assert_eq!(at.view.map(stick_value), [n; 2]);
        }
        let keys = Keys::parse("pad_l2 ward\npad_r2 pull=-1 2").unwrap();
        for n in 0..=255 {
            let left = trigger_value(n).to_string();
            let right = trigger_value(255 - n).to_string();
            let at = PadSample::new(["0", "0", "0", "0", &left, &right], &[]).unwrap();
            let hardware = State::xinput_gamepad([0; 2], [0; 2], [n, 255 - n], 0);
            assert_eq!(at.input(&keys), hardware.input(&keys, &[]));
        }
    }

    #[test]
    fn mappings_share_conflicts_fallbacks_and_signed_seats_with_windows() {
        let keys = Keys::parse("pad_axis_x pitch\npad_axis_y run\npad_view_x pitch=-1\npad_view_y crane 2\npad_up north\npad_south pull=7\npad_l2 pull\npad_r2 bow=-1 2\npad_rs focus\npad_l1 protect 2\nq keyboard_only").unwrap();
        let frame = PadSample::new(
            ["1000", "-500", "-297", "801", "1", "400"],
            &["pad_up", "pad_south", "pad_rs", "pad_l1", "pad_east"],
        )
        .unwrap();
        assert_eq!(
            frame.input(&keys).to_text(),
            "1:focus 1:north 1:pitch=297 1:pull=4 1:run=-500 2:bow=-400 2:crane=801 2:protect"
        );
        let zero = PadSample::new(["0"; 6], &[]).unwrap();
        assert!(zero.input(&keys).is_empty());
        let arrows = Keys::parse("q exit\nleft slow\nright fast\nup forward\nenter go").unwrap();
        let previous = PadSample::new(
            ["-1000", "0", "0", "0", "0", "0"],
            &["pad_up", "pad_east", "pad_start"],
        )
        .unwrap();
        assert_eq!(
            previous.input(&arrows).to_text(),
            "1:exit 1:forward 1:go 1:slow"
        );
        for (i, button) in FACE.iter().map(|p| p.0).chain(EXTRA).enumerate() {
            let mask = [4096, 8192, 16384, 32768, 16, 256, 512, 32, 64, 128][i];
            let keys = Keys::parse(&format!("{button} press")).unwrap();
            let button = PadSample::new(["0"; 6], &[button]).unwrap().input(&keys);
            assert!(button.held(1, "press"));
            assert_eq!(
                button,
                State::xinput_gamepad([0; 2], [0; 2], [0; 2], mask).input(&keys, &[])
            );
        }
    }
}
