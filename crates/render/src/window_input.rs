//! Ordered edges bridge two clocks. A frame may produce no tick or many.
//! Keep each primary press at the position it happened, and deliver it once.
use bevy::{
    ecs::message::MessageCursor,
    input::keyboard::KeyboardInput,
    prelude::*,
    window::{Ime, PrimaryWindow, WindowEvent},
};
use kernel::{
    Input,
    interface::{HEIGHT, WIDTH},
};
use std::collections::{BTreeSet, VecDeque};

mod motion;

#[derive(Debug)]
enum Edge {
    Click([i32; 2]),
    Text(i32),
}

/// Ordered editor input for one frame. Text uses the active keyboard
/// layout and may produce several characters from one key press.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum NoteKey {
    Toggle,
    Cancel,
    Enter,
    Backspace,
    Type(char),
}

#[derive(Default)]
pub struct WindowInput {
    pub(crate) preparing: bool,
    adapter: Option<String>,
    reader: MessageCursor<WindowEvent>,
    keys: Vec<String>,
    muted: BTreeSet<String>,
    edges: VecDeque<Edge>,
    cursor: Option<[i32; 2]>,
    down: bool,
    note_keys: Vec<NoteKey>,
    note_held: BTreeSet<String>,
    note_mouse: bool,
    toggle_down: bool,
    motion: motion::Motion,
    relative: bool,
}

fn point(pos: Vec2, w: f32, h: f32) -> Option<[i32; 2]> {
    (pos.x >= 0. && pos.y >= 0. && pos.x < w && pos.y < h).then(|| {
        [
            ((pos.x / w * WIDTH as f32) as i32).min(i32::from(WIDTH) - 1),
            ((pos.y / h * HEIGHT as f32) as i32).min(i32::from(HEIGHT) - 1),
        ]
    })
}

impl WindowInput {
    /// The window is still preparing its opening picture. A local game
    /// can keep this pose on screen before it starts its clock.
    pub fn preparing(&self) -> bool {
        self.preparing
    }

    /// Device and backend selected by this window, for launch reports.
    pub fn adapter(&self) -> Option<&str> {
        self.adapter.as_deref()
    }

    /// Ask for raw motion instead of the absolute cursor in this window.
    pub fn relative_mouse(&mut self, active: bool) {
        self.relative = active;
    }

    pub(crate) fn capturing(&self) -> bool {
        self.relative
    }

    /// Take one tick's displacement, then left, right and middle buttons.
    pub fn mouse_sample(&mut self, typing: bool) -> ([i32; 2], [bool; 3]) {
        if typing {
            self.motion.mute();
        }
        self.motion.take()
    }

    /// Drop buffered events that arrived before the game existed. The
    /// first live read will still see controls which remain held.
    pub(crate) fn skip_loading(&mut self, world: &World) {
        self.reader.clear(world.resource::<Messages<WindowEvent>>());
    }

    pub(crate) fn read(&mut self, world: &mut World) {
        if self.adapter.is_none() {
            self.adapter = world
                .get_resource::<bevy::render::renderer::RenderAdapterInfo>()
                .map(crate::adapter_label);
        }
        // Network windows do not poll the editor. Its frame must never
        // accumulate across reads like the game's zero-tick input queue.
        self.note_keys.clear();
        self.keys = world
            .resource::<ButtonInput<KeyCode>>()
            .get_pressed()
            .map(|key| crate::key_name(*key))
            .collect();
        self.keys.sort();
        self.muted.retain(|key| self.keys.contains(key));
        let mut windows = world.query_filtered::<&Window, With<PrimaryWindow>>();
        let Ok(win) = windows.single(world) else {
            return;
        };
        let (w, h) = (win.width().max(1.), win.height().max(1.));
        let mut reader = std::mem::take(&mut self.reader);
        for event in reader.read(world.resource::<Messages<WindowEvent>>()) {
            self.event(event, w, h);
        }
        self.reader = reader;
        if !win.focused {
            self.motion.unfocus();
        }
        self.toggle_down &= self.keys.iter().any(|key| key == "f8");
        self.note_held.retain(|key| self.keys.contains(key));
        self.keys.retain(|key| !self.note_held.contains(key));
        self.cursor = win.cursor_position().and_then(|pos| point(pos, w, h));
        self.down = world
            .resource::<ButtonInput<MouseButton>>()
            .pressed(MouseButton::Left);
        self.note_mouse &= self.down;
        self.down &= !self.note_mouse;
    }

    fn event(&mut self, event: &WindowEvent, w: f32, h: f32) {
        self.motion.event(event);
        match event {
            WindowEvent::CursorMoved(e) => self.cursor = point(e.position, w, h),
            WindowEvent::CursorLeft(_) => self.cursor = None,
            WindowEvent::MouseButtonInput(e) if e.button == MouseButton::Left => {
                if !e.state.is_pressed() {
                    self.note_mouse = false;
                } else if !self.note_mouse
                    && let Some(pos) = self.cursor
                {
                    self.edges.push_back(Edge::Click(pos));
                }
            }
            WindowEvent::KeyboardInput(e) => self.key(e),
            WindowEvent::Ime(Ime::Commit { value, .. }) => self
                .note_keys
                .extend(value.chars().filter(|c| !c.is_control()).map(NoteKey::Type)),
            _ => {}
        }
        self.edges.truncate(256);
    }

    fn key(&mut self, e: &KeyboardInput) {
        if !e.state.is_pressed() {
            if e.key_code == KeyCode::F8 {
                self.toggle_down = false;
            }
            if !self.note_held.is_empty() {
                self.note_held.remove(&crate::key_name(e.key_code));
            }
            return;
        }
        // Repeat text and backspace while editing. After leaving the
        // editor a repeat cannot type into a game field until key-up.
        let game =
            self.note_held.is_empty() || !self.note_held.contains(&crate::key_name(e.key_code));
        let mut text = |code| {
            if game {
                self.edges.push_back(Edge::Text(code));
            }
        };
        match e.key_code {
            KeyCode::F8 => {
                if !self.toggle_down && !e.repeat {
                    self.note_keys.push(NoteKey::Toggle);
                }
                self.toggle_down = true;
            }
            KeyCode::Escape => {
                if !e.repeat {
                    self.note_keys.push(NoteKey::Cancel);
                }
            }
            KeyCode::Backspace | KeyCode::NumpadBackspace => {
                self.note_keys.push(NoteKey::Backspace);
                text(-1);
            }
            KeyCode::Enter | KeyCode::NumpadEnter => {
                if !e.repeat {
                    self.note_keys.push(NoteKey::Enter);
                }
                text(-2);
            }
            _ => {
                if let Some(s) = &e.text {
                    for c in s.chars().filter(|c| !c.is_control()) {
                        self.note_keys.push(NoteKey::Type(c));
                        text(c as i32);
                    }
                }
            }
        }
    }

    /// Take this frame's ordered editor keys without disturbing the game.
    pub fn note_keys(&mut self) -> Vec<NoteKey> {
        std::mem::take(&mut self.note_keys)
    }

    /// Call on every editor frame, including opening and closing. Discard
    /// pending game edges and silence held keys and clicks until release.
    pub fn consume_note_keys(&mut self) {
        self.motion.mute();
        self.relative = false;
        self.note_keys.clear();
        self.edges.clear();
        self.note_held.extend(self.keys.drain(..));
        self.note_mouse |= self.down;
        self.down = false;
    }

    /// Transfer the latest held state and move all unread edges to the
    /// session thread. The OS message cursor stays with its own window.
    pub fn hand_over(&mut self, to: &mut Self) {
        self.motion.hand_over(&mut to.motion);
        to.relative = self.relative;
        to.keys.clone_from(&self.keys);
        to.muted.retain(|key| to.keys.contains(key));
        to.cursor = self.cursor;
        to.down = self.down;
        to.edges.append(&mut self.edges);
        to.edges.truncate(256);
    }

    pub fn escape(&self) -> bool {
        self.keys.iter().any(|k| k == "escape")
    }

    /// Keep a typed Enter from also activating a shortcut until released.
    pub fn shortcuts(&mut self, typing: bool) -> &[String] {
        if typing {
            self.muted.extend(self.keys.iter().cloned());
        }
        self.keys.retain(|key| !self.muted.contains(key));
        &self.keys
    }

    /// Player one locally. The same mapping to a remote player applies to
    /// these actions as to the keyboard. Leave recorded coordinates together.
    pub fn tick(&mut self, input: &mut Input, typing: bool) {
        let mut click = None;
        let mut n = 0;
        while let Some(edge) = self.edges.front() {
            match *edge {
                Edge::Click(pos) if n == 0 => {
                    click = Some(pos);
                    self.edges.pop_front();
                    break;
                }
                Edge::Click(_) => break,
                Edge::Text(code) if typing => {
                    input.hold(1, &format!("text_{n}"), code);
                    n += 1;
                    self.edges.pop_front();
                    if n == 16 || code == -2 {
                        break;
                    }
                }
                Edge::Text(_) => {
                    self.edges.pop_front();
                }
            }
        }
        if self.relative
            || input
                .iter()
                .any(|(p, name, _)| p == 1 && name.starts_with("pointer_"))
        {
            return;
        }
        if let Some([x, y]) = click.or(self.cursor) {
            input.hold(1, "pointer_x", x);
            input.hold(1, "pointer_y", y);
            input.hold(1, "pointer_inside", 1);
            input.hold(1, "pointer_click", i32::from(click.is_some()));
            input.hold(1, "pointer_down", i32::from(self.down));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use bevy::{
        input::{ButtonState, mouse::MouseButtonInput},
        window::CursorMoved,
    };

    #[test]
    fn short_clicks_survive_zero_tick_frames_in_original_order_at_any_size() {
        let mut events = WindowInput::default();
        let window = Entity::PLACEHOLDER;
        for (x, y) in [(200., 90.), (500., 240.)] {
            events.event(
                &WindowEvent::CursorMoved(CursorMoved {
                    window,
                    position: Vec2::new(x, y),
                    delta: None,
                }),
                1280.,
                540.,
            );
            for state in [ButtonState::Pressed, ButtonState::Released] {
                events.event(
                    &WindowEvent::MouseButtonInput(MouseButtonInput {
                        window,
                        state,
                        button: MouseButton::Left,
                    }),
                    1280.,
                    540.,
                );
            }
        }
        for (x, y, clicked) in [(100, 60, 1), (250, 160, 1), (250, 160, 0)] {
            let mut input = Input::default();
            events.tick(&mut input, false);
            assert_eq!(input.value(1, "pointer_x"), x);
            assert_eq!(input.value(1, "pointer_y"), y);
            assert_eq!(input.value(1, "pointer_click"), clicked);
            assert!(!input.held(1, "pointer_down"));
        }
        assert_eq!(point(Vec2::new(0., -1.), 640., 360.), None);
        assert_eq!(point(Vec2::new(640., 0.), 640., 360.), None);
    }

    #[test]
    fn local_session_handoff_preserves_held_keys_and_every_edge_once() {
        for seed in 61271..=61290 {
            let mut reader = WindowInput::default();
            let mut pending = WindowInput::default();
            let mut game = WindowInput::default();
            for frame in 1..=12 {
                let x = (frame * seed) % 512;
                reader.cursor = Some([x, seed % 250]);
                reader
                    .edges
                    .extend([Edge::Click(reader.cursor.unwrap()), Edge::Text(frame + 32)]);
                reader.keys = vec!["right".to_owned()];
                reader.hand_over(&mut pending);
                if (frame + seed) % 3 == 0 {
                    pending.hand_over(&mut game);
                }
            }
            pending.hand_over(&mut game);
            assert_eq!(game.shortcuts(false), ["right"]);
            for frame in 1..=12 {
                let mut input = Input::default();
                game.tick(&mut input, true);
                assert!(input.held(1, "pointer_click"));
                assert_eq!(input.value(1, "pointer_x"), (frame * seed) % 512);
                let mut text = Input::default();
                game.tick(&mut text, true);
                assert_eq!(text.value(1, "text_0"), frame + 32);
            }
            reader.keys.clear();
            reader.hand_over(&mut pending);
            pending.hand_over(&mut game);
            assert!(game.shortcuts(false).is_empty());
            let mut held = Input::default();
            game.tick(&mut held, true);
            assert!(!held.held(1, "pointer_click"));
            assert!(!held.held(1, "text_0"));
        }
    }

    #[test]
    fn text_only_reaches_a_focused_field_and_each_character_is_used_once() {
        let mut events = WindowInput::default();
        events.edges.extend([
            Edge::Text(120),
            Edge::Click([0, 0]),
            Edge::Text(97),
            Edge::Text(-2),
        ]);
        let mut input = Input::default();
        events.tick(&mut input, false);
        assert_eq!(input.to_text(), "1:pointer_click 1:pointer_inside");
        let mut input = Input::default();
        events.tick(&mut input, true);
        assert_eq!(input.to_text(), "1:text_0=97 1:text_1=-2");
        let mut input = Input::default();
        events.tick(&mut input, true);
        assert!(input.is_empty());
        events.keys.push("enter".into());
        assert!(events.shortcuts(true).is_empty());
        events.keys.push("enter".into());
        assert!(events.shortcuts(false).is_empty());
    }
}

#[cfg(test)]
mod note_tests;
