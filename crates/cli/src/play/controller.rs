//! Platform input ends here. A pad supplies named controls or the keys of
//! an existing game's table. Only the resulting Input reaches the kernel.
use super::Keys;
use kernel::{Input, Result};

mod sample;
pub(crate) use sample::PadSample;

const STICK_DEAD: i32 = 7849;
const STICK_RANGE: i32 = i16::MAX as i32 - STICK_DEAD;
const TRIGGER_DEAD: i32 = 30;
const TRIGGER_RANGE: i32 = u8::MAX as i32 - TRIGGER_DEAD;
const FACE: [(&str, &str); 5] = [
    ("pad_south", "space"),
    ("pad_east", "q"),
    ("pad_west", "e"),
    ("pad_north", "1"),
    ("pad_start", "enter"),
];
const EXTRA: [&str; 5] = ["pad_l1", "pad_r1", "pad_back", "pad_ls", "pad_rs"];

/// Signed thousandths after the left stick's dead zone. Widen before
/// taking the magnitude so the negative endpoint (-32768) is safe too.
fn stick_value(raw: i16) -> i32 {
    let raw = i32::from(raw);
    if raw.abs() <= STICK_DEAD {
        return 0;
    }
    let value = ((raw.abs() - STICK_DEAD) * 1000 + STICK_RANGE / 2) / STICK_RANGE;
    raw.signum() * value.clamp(1, 1000)
}

// Both platforms use the same byte scale before removing the soft stop.
fn trigger_value(raw: u8) -> i32 {
    ((i32::from(raw) - TRIGGER_DEAD).max(0) * 1000 + TRIGGER_RANGE / 2) / TRIGGER_RANGE
}

#[derive(Debug, Default, PartialEq)]
struct State {
    stick: [i16; 2],
    view: [i16; 2],
    triggers: [u8; 2],
    hat: [i16; 2],
    buttons: [bool; 5],
    extra: [bool; 5],
}

impl State {
    fn input(&self, keys: &Keys, keyboard: &[String]) -> Input {
        let mut held = keyboard.to_vec();
        let mut give = |pressed: bool, pad: &str, fallback: &str| {
            // On a shared keyboard, the fallback key can belong to
            // another player. Only explicit pad bindings are safe then.
            if pressed && keys.bindings.contains_key(pad) {
                held.push(pad.into());
            } else if pressed && !keys.split {
                held.push(fallback.into());
            }
        };
        // Each axis can opt into a continuous value instead of arrows.
        // The hat still gives digital directions on both axes.
        let axes = ["pad_axis_x", "pad_axis_y", "pad_view_x", "pad_view_y"]
            .map(|key| keys.bindings.get(key));
        let [x, y] = std::array::from_fn(|i| if axes[i].is_some() { 0 } else { self.stick[i] });
        // A little over a third of the stick's range. D-pad events can
        // supply either +/-1 or full-scale deflections.
        give(self.hat[0] < 0 || x < -12000, "pad_left", "left");
        give(self.hat[0] > 0 || x > 12000, "pad_right", "right");
        give(self.hat[1] < 0 || y < -12000, "pad_up", "up");
        give(self.hat[1] > 0 || y > 12000, "pad_down", "down");
        for (down, (name, fallback)) in self.buttons.into_iter().zip(FACE) {
            give(down, name, fallback);
        }
        for (down, name) in self.extra.into_iter().zip(EXTRA) {
            if down && keys.bindings.contains_key(name) {
                held.push(name.into());
            }
        }
        held.sort_unstable();
        let mut input = keys.input(&held);
        let sticks = self
            .stick
            .into_iter()
            .chain(self.view)
            .map(stick_value)
            .zip(axes);
        let triggers = self
            .triggers
            .into_iter()
            .map(trigger_value)
            .zip(["pad_l2", "pad_r2"].map(|key| keys.bindings.get(key)));
        for (value, bindings) in sticks.chain(triggers) {
            let Some(bindings) = bindings else { continue };
            if value != 0 {
                for binding in bindings {
                    // The axis supplies the magnitude. A negative binding inverts it.
                    input.hold(
                        binding.player,
                        &binding.action,
                        value * binding.value.signum(),
                    );
                }
            }
        }
        input
    }

    #[cfg(test)]
    fn xinput(left: [i16; 2], buttons: u16) -> Self {
        Self::xinput_gamepad(left, [0; 2], [0; 2], buttons)
    }

    #[cfg(any(windows, test))]
    fn xinput_gamepad(left: [i16; 2], right: [i16; 2], triggers: [u8; 2], buttons: u16) -> Self {
        let button = |mask: u16| (buttons & mask != 0) as i16;
        Self {
            stick: [left[0], left[1].saturating_neg()],
            view: [right[0], right[1].saturating_neg()],
            triggers,
            hat: [button(8) - button(4), button(2) - button(1)],
            buttons: [4096, 8192, 16384, 32768, 16].map(|b| button(b) != 0),
            extra: [256, 512, 32, 64, 128].map(|b| button(b) != 0),
        }
    }

    #[cfg(any(target_os = "linux", test))]
    fn event(&mut self, event: [u8; 8]) {
        // Linux js_event: timestamp, native signed value, kind, number.
        let v = i16::from_ne_bytes([event[4], event[5]]);
        let n = event[7] as usize;
        match (event[6] & !0x80, n) {
            (1, 0..=3) => self.buttons[n] = v != 0,
            (1, 4..=6) => self.extra[n - 4] = v != 0,
            (1, 7) => self.buttons[4] = v != 0,
            (1, 9..=10) => self.extra[n - 6] = v != 0,
            (2, 0..=1) => self.stick[n] = v,
            (2, 2 | 5) => {
                // Xbox layout. Released is -32767. Also accept i16::MIN.
                let offset = (i32::from(v) + 32767).max(0);
                self.triggers[(n - 2) / 3] = ((offset * 255 + 32767) / 65534) as u8;
            }
            (2, 3..=4) => self.view[n - 3] = v,
            (2, 6..=7) => self.hat[n - 6] = v,
            _ => {}
        }
    }
}

pub(super) struct Pad {
    index: Option<u8>,
    state: State,
    #[cfg(target_os = "linux")]
    device: Option<std::fs::File>,
    #[cfg(target_os = "linux")]
    retry: u8,
}

impl Pad {
    /// Guest seats 2, 3 and 4 get distinct devices on the shared machine.
    pub fn for_guest(option: Option<&str>, seat: u32) -> Result<Self> {
        if !(2..=4).contains(&seat) {
            return Err("guest seat must be between 2 and 4".into());
        }
        Self::new(option, Some((seat - 2) as u8))
    }

    pub fn new(option: Option<&str>, default: Option<u8>) -> Result<Self> {
        let index = match option {
            None => default,
            Some("off") => None,
            Some(s) => Some(
                s.parse::<u8>()
                    .ok()
                    .filter(|n| *n < 4)
                    .ok_or("--pad expects a device number 0 to 3, or off")?,
            ),
        };
        #[cfg(not(any(target_os = "linux", windows)))]
        if option.is_some() && index.is_some() {
            return Err("controllers currently support Linux and Windows".into());
        }
        Ok(Self {
            index,
            state: State::default(),
            #[cfg(target_os = "linux")]
            device: None,
            #[cfg(target_os = "linux")]
            retry: 0,
        })
    }

    pub fn input(&mut self, keys: &Keys, held: &[String]) -> Input {
        if let Some(index) = self.index {
            self.poll(index);
            self.state.input(keys, held)
        } else {
            keys.input(held)
        }
    }

    #[cfg(target_os = "linux")]
    fn poll(&mut self, index: u8) {
        use std::{
            fs::OpenOptions,
            io::{ErrorKind, Read},
            os::unix::fs::OpenOptionsExt,
        };
        if self.device.is_none() {
            if self.retry > 0 {
                self.retry -= 1;
                return;
            }
            const O_NONBLOCK: i32 = 0o4000;
            self.device = OpenOptions::new()
                .read(true)
                .custom_flags(O_NONBLOCK)
                .open(format!("/dev/input/js{index}"))
                .ok();
            self.retry = 60;
        }
        let Some(file) = &mut self.device else { return };
        for _ in 0..256 {
            let mut event = [0; 8];
            match file.read(&mut event) {
                Ok(8) => self.state.event(event),
                Err(e) if e.kind() == ErrorKind::WouldBlock => return,
                Err(e) if e.kind() == ErrorKind::Interrupted => continue,
                _ => {
                    self.device = None;
                    self.state = State::default();
                    return;
                }
            }
        }
    }

    #[cfg(windows)]
    fn poll(&mut self, index: u8) {
        #[repr(C)]
        #[derive(Default)]
        struct XInputState {
            packet: u32,
            buttons: u16,
            triggers: [u8; 2],
            left: [i16; 2],
            right: [i16; 2],
        }
        // Import directly from the system DLL. This does not depend on
        // the Windows SDK having a matching xinput1_4.lib import library.
        #[link(name = "xinput1_4.dll", kind = "raw-dylib", modifiers = "+verbatim")]
        unsafe extern "system" {
            fn XInputGetState(index: u32, state: *mut XInputState) -> u32;
        }
        let mut pad = XInputState::default();
        // SAFETY: XINPUT_STATE is a packet number followed by the 12-byte
        // XINPUT_GAMEPAD. The system writes to our live buffer for this call.
        if unsafe { XInputGetState(index.into(), &mut pad) } != 0 {
            self.state = State::default();
            return;
        }
        self.state = State::xinput_gamepad(pad.left, pad.right, pad.triggers, pad.buttons);
    }

    #[cfg(not(any(target_os = "linux", windows)))]
    fn poll(&mut self, _index: u8) {}
}

#[test]
fn gamepad_events_use_the_games_key_table_and_release_cleanly() {
    fn event(kind: u8, index: u8, value: i16) -> [u8; 8] {
        let [lo, hi] = value.to_ne_bytes();
        [0, 0, 0, 0, lo, hi, kind, index]
    }
    let mut pad = State::default();
    let keys = Keys::parse(super::KEYS).unwrap();
    pad.event(event(0x82, 0, 1000));
    assert!(pad.input(&keys, &[]).is_empty());
    for e in [event(2, 0, -25000), event(2, 7, -1), event(1, 0, 1)] {
        pad.event(e);
    }
    let held = pad.input(&keys, &["e".into()]);
    assert_eq!(held.axes(1), [-1, 0, -1]);
    for action in ["left", "forward", "jump", "fire", "on"] {
        assert!(held.held(1, action));
    }
    let custom = Keys::parse("pad_south power=80\nspace fire\n").unwrap();
    assert_eq!(pad.input(&custom, &[]).to_text(), "1:power=80");
    for e in [event(2, 0, 0), event(2, 7, 0), event(1, 0, 0)] {
        pad.event(e);
    }
    assert!(pad.input(&keys, &[]).is_empty());
    assert!(Pad::new(Some("4"), None).is_err());
    assert!(Pad::new(Some("off"), Some(0)).unwrap().index.is_none());
}

#[cfg(test)]
#[path = "../../tests/support/party_controls.rs"]
mod party_controls;

#[cfg(test)]
#[path = "../../tests/support/helm_controls.rs"]
mod helm_controls;

#[cfg(test)]
#[path = "../../tests/support/look_controls.rs"]
mod look_controls;

#[test]
fn separate_local_windows_do_not_share_the_first_controller_by_default() {
    for seat in 2..=4 {
        assert_eq!(
            Pad::for_guest(None, seat).unwrap().index,
            Some((seat - 2) as u8)
        );
        assert_eq!(Pad::for_guest(Some("off"), seat).unwrap().index, None);
    }
    assert!(Pad::for_guest(None, 1).is_err());
    assert!(Pad::for_guest(None, 5).is_err());
    #[cfg(any(target_os = "linux", windows))]
    assert_eq!(Pad::for_guest(Some("3"), 2).unwrap().index, Some(3));
}

#[cfg(test)]
#[path = "../../tests/support/shared_controls.rs"]
mod shared_controls;
