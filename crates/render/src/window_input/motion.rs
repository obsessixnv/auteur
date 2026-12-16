//! Relative mouse input has no screen coordinates. Carry sub-count motion
//! across ticks and a press across frames with no simulation update.
use bevy::{input::mouse::MouseButton, window::WindowEvent};

#[derive(Default)]
pub(super) struct Motion {
    total: [f64; 2],
    held: [bool; 3],
    pressed: [bool; 3],
    muted: [bool; 3],
    reset: bool,
}

impl Motion {
    pub fn event(&mut self, event: &WindowEvent) {
        match event {
            WindowEvent::MouseMotion(e) => {
                for (sum, delta) in self.total.iter_mut().zip([e.delta.x, e.delta.y]) {
                    if delta.is_finite() {
                        *sum += f64::from(delta);
                    }
                }
            }
            WindowEvent::MouseButtonInput(e) => {
                let i = match e.button {
                    MouseButton::Left => 0,
                    MouseButton::Right => 1,
                    MouseButton::Middle => 2,
                    _ => return,
                };
                let down = e.state.is_pressed();
                self.held[i] = down;
                self.muted[i] &= down;
                self.pressed[i] |= down && !self.muted[i];
            }
            WindowEvent::WindowFocused(e) if !e.focused => self.unfocus(),
            _ => {}
        }
    }

    pub fn unfocus(&mut self) {
        *self = Self {
            reset: true,
            ..Self::default()
        };
    }

    pub fn mute(&mut self) {
        self.total = [0.; 2];
        self.pressed = [false; 3];
        self.muted = self.held;
        self.reset = true;
    }

    pub fn hand_over(&mut self, to: &mut Self) {
        if self.reset {
            to.unfocus();
            self.reset = false;
        }
        for i in 0..2 {
            to.total[i] += std::mem::take(&mut self.total[i]);
        }
        for i in 0..3 {
            to.held[i] = self.held[i];
            to.muted[i] = (to.muted[i] && self.held[i]) || self.muted[i];
            to.pressed[i] |= std::mem::take(&mut self.pressed[i]);
        }
    }

    pub fn take(&mut self) -> ([i32; 2], [bool; 3]) {
        let movement = std::array::from_fn(|i| {
            // Truncation leaves a signed remainder, so two half-counts
            // in consecutive frames give exactly one count in total.
            let d = self.total[i];
            self.total[i] = d.fract();
            d.clamp(-f64::from(i32::MAX), f64::from(i32::MAX)) as i32
        });
        let buttons = std::array::from_fn(|i| {
            (std::mem::take(&mut self.pressed[i]) || self.held[i]) && !self.muted[i]
        });
        (movement, buttons)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use bevy::{
        input::{
            ButtonState,
            mouse::{MouseButtonInput, MouseMotion},
        },
        prelude::*,
        window::WindowFocused,
    };

    fn move_by(x: f32, y: f32) -> WindowEvent {
        WindowEvent::MouseMotion(MouseMotion {
            delta: Vec2::new(x, y),
        })
    }
    fn button(down: bool) -> WindowEvent {
        WindowEvent::MouseButtonInput(MouseButtonInput {
            window: Entity::PLACEHOLDER,
            button: MouseButton::Right,
            state: if down {
                ButtonState::Pressed
            } else {
                ButtonState::Released
            },
        })
    }

    #[test]
    fn motion_is_conserved_across_render_and_session_schedules() {
        let mut window = Motion::default();
        let mut shared = Motion::default();
        let mut session = Motion::default();
        let mut delivered = [0_i64; 2];
        let mut expected = [0.; 2];
        for i in 0..20_000 {
            let x = (i % 14) as f32 * 0.25 - 1.5;
            let y = (i % 11) as f32 * 0.125 - 1.;
            window.event(&move_by(x, y));
            expected[0] += f64::from(x);
            expected[1] += f64::from(y);
            if i % 3 == 0 || i == 19999 {
                window.hand_over(&mut shared);
            }
            if i % 7 == 0 || i == 19999 {
                shared.hand_over(&mut session);
            }
            if i % 5 == 1 || i == 19999 {
                let (d, buttons) = session.take();
                assert_eq!(buttons, [false; 3]);
                for j in 0..2 {
                    delivered[j] += i64::from(d[j]);
                }
                assert_eq!(session.take().0, [0, 0]);
            }
        }
        for i in 0..2 {
            assert!((expected[i] - delivered[i] as f64).abs() < 1.);
        }
    }

    #[test]
    fn short_taps_survive_zero_ticks_and_muted_holds_wait_for_release() {
        let mut window = Motion::default();
        let mut other = Motion::default();
        window.event(&button(true));
        window.hand_over(&mut other);
        window.event(&button(false));
        window.hand_over(&mut other);
        assert_eq!(other.take().1, [false, true, false]);
        assert_eq!(other.take().1, [false; 3]);
        window.event(&button(true));
        window.mute();
        window.hand_over(&mut other);
        assert_eq!(other.take().1, [false; 3]);
        window.event(&button(false));
        window.event(&button(true));
        assert!(window.take().1[1]);
        assert!(window.take().1[1]);
    }

    #[test]
    fn lost_focus_clears_all_pending_samples_even_across_a_thread_boundary() {
        let mut w = Motion::default();
        let mut t = Motion::default();
        w.event(&move_by(30., -70.));
        w.event(&button(true));
        w.hand_over(&mut t);
        w.event(&WindowEvent::WindowFocused(WindowFocused {
            window: Entity::PLACEHOLDER,
            focused: false,
        }));
        w.hand_over(&mut t);
        assert_eq!(t.take(), ([0; 2], [false; 3]));
        w.event(&move_by(f32::NAN, f32::INFINITY));
        w.event(&move_by(-1.5, 2.5));
        assert_eq!(w.take().0, [-1, 2]);
        w.event(&move_by(-0.5, 0.5));
        assert_eq!(w.take().0, [-1, 1]);
    }
}
