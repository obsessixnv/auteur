//! Exercise the real Bevy input systems and our ordered frame reader.
//! Winit writes both device messages and one ordered WindowEvent stream.
use super::*;
use bevy::input::{
    ButtonState::{self, Pressed, Released},
    InputPlugin,
    keyboard::Key,
    mouse::MouseButtonInput,
};

fn window() -> (App, Entity) {
    let mut app = App::new();
    app.add_plugins(InputPlugin).add_message::<WindowEvent>();
    let mut win = Window::default();
    win.set_cursor_position(Some(Vec2::new(200., 125.)));
    let id = app.world_mut().spawn((win, PrimaryWindow)).id();
    (app, id)
}

fn frame(app: &mut App, input: &mut WindowInput, events: impl IntoIterator<Item = WindowEvent>) {
    for event in events {
        match &event {
            WindowEvent::KeyboardInput(e) => {
                app.world_mut().write_message(e.clone()).unwrap();
            }
            WindowEvent::MouseButtonInput(e) => {
                app.world_mut().write_message(*e).unwrap();
            }
            _ => {}
        }
        app.world_mut().write_message(event).unwrap();
    }
    app.update();
    input.read(app.world_mut());
}

fn key(
    window: Entity,
    key_code: KeyCode,
    state: ButtonState,
    repeat: bool,
    text: &str,
) -> WindowEvent {
    let logical_key = match key_code {
        KeyCode::F8 => Key::F8,
        KeyCode::Enter | KeyCode::NumpadEnter => Key::Enter,
        KeyCode::Backspace | KeyCode::NumpadBackspace => Key::Backspace,
        KeyCode::Escape => Key::Escape,
        _ => Key::Character(text.into()),
    };
    WindowEvent::KeyboardInput(KeyboardInput {
        key_code,
        logical_key,
        state,
        text: (!text.is_empty()).then(|| text.into()),
        repeat,
        window,
    })
}

fn quiet(input: &mut WindowInput, seed: usize) {
    assert!(!input.escape(), "Escape leaked on {seed}");
    assert!(
        input.shortcuts(false).is_empty(),
        "shortcut leaked on {seed}"
    );
    let mut game = Input::default();
    input.tick(&mut game, true);
    assert!(game.held(1, "pointer_inside"));
    assert!(
        !game.held(1, "pointer_click") && !game.held(1, "pointer_down"),
        "{seed}"
    );
    assert!(!game.held(1, "text_0") && input.edges.is_empty(), "{seed}");
}

#[test]
fn notes_consume_ordered_edges_and_holds_through_release() {
    use NoteKey::*;
    for seed in 72400..72432 {
        let (mut app, win) = window();
        let mut input = WindowInput::default();
        let mouse = |state| {
            WindowEvent::MouseButtonInput(MouseButtonInput {
                button: MouseButton::Left,
                state,
                window: win,
            })
        };
        let press = |code, text| key(win, code, Pressed, false, text);
        let repeat = |code, text| key(win, code, Pressed, true, text);
        let release = |code| key(win, code, Released, false, "");
        let back = [KeyCode::Backspace, KeyCode::NumpadBackspace][seed / 4 % 2];
        let (close, action) = [
            (KeyCode::Escape, Cancel),
            (KeyCode::Enter, Enter),
            (KeyCode::NumpadEnter, Enter),
            (KeyCode::F8, Toggle),
        ][seed % 4];

        // Zero-tick gameplay frame. Leave a queued click, text, held
        // shortcut and unpolled note events when opening the editor.
        frame(
            &mut app,
            &mut input,
            [mouse(Pressed), mouse(Released), press(KeyCode::KeyS, "s")],
        );
        frame(
            &mut app,
            &mut input,
            [
                press(KeyCode::F8, ""),
                repeat(KeyCode::F8, ""),
                mouse(Pressed),
                press(KeyCode::KeyA, "ůa"),
                repeat(KeyCode::F8, ""),
            ],
        );
        assert_eq!(input.note_keys(), [Toggle, Type('ů'), Type('a')], "{seed}");
        assert!(input.note_keys().is_empty());
        input.consume_note_keys();
        quiet(&mut input, seed);

        // A held letter or backspace may repeat in the draft. A
        // composition delivers only its final Unicode scalars, once.
        let mut state = seed as u32;
        for i in 0..=seed % 7 {
            state = state.wrapping_mul(1664525).wrapping_add(1013904223);
            let text = ["é", "ší", "a\u{301}", " 🏔", "𐀀", "W"][state as usize % 6];
            let mut events = vec![repeat(KeyCode::F8, "")];
            let mut expected = Vec::new();
            for _ in 0..=(state >> 16) % 4 {
                events.push(repeat(KeyCode::KeyA, text));
                expected.extend(text.chars().map(Type));
            }
            events.push(key(win, back, Pressed, i != 0, "\u{8}"));
            events.push(repeat(back, "\u{8}"));
            events.push(WindowEvent::Ime(Ime::Preedit {
                window: win,
                value: "draft".into(),
                cursor: None,
            }));
            events.push(WindowEvent::Ime(Ime::Commit {
                window: win,
                value: "峰\n🙂".into(),
            }));
            expected.extend([Backspace, Backspace, Type('峰'), Type('🙂')]);
            frame(&mut app, &mut input, events);
            assert_eq!(input.note_keys(), expected, "seed {seed} frame {i}");
            input.consume_note_keys();
            quiet(&mut input, seed);
        }

        // Release and press within the same frame counts once. Keep
        // the closing key, mouse, letter and backspace down on resume.
        frame(
            &mut app,
            &mut input,
            [release(KeyCode::F8), press(close, ""), repeat(close, "")],
        );
        assert_eq!(input.note_keys(), [action], "{seed}");
        input.consume_note_keys();
        quiet(&mut input, seed);
        for _ in 0..=seed % 3 {
            frame(
                &mut app,
                &mut input,
                [
                    repeat(close, ""),
                    repeat(KeyCode::KeyA, "a"),
                    repeat(back, ""),
                ],
            );
            quiet(&mut input, seed);
        }

        frame(
            &mut app,
            &mut input,
            [
                release(close),
                release(KeyCode::KeyA),
                release(back),
                release(KeyCode::KeyS),
                mouse(Released),
                mouse(Pressed),
                press(KeyCode::KeyA, "A"),
                press(KeyCode::Enter, "\r"),
                press(KeyCode::Escape, ""),
            ],
        );
        assert_eq!(input.note_keys(), [Type('A'), Enter, Cancel]);
        assert!(input.escape());
        assert_eq!(input.shortcuts(false), ["a", "enter", "escape"]);
        let mut click = Input::default();
        input.tick(&mut click, true);
        assert!(click.held(1, "pointer_down") && click.held(1, "pointer_click"));
        let mut typed = Input::default();
        input.tick(&mut typed, true);
        assert_eq!(typed.value(1, "text_0"), 'A' as i32);
        assert_eq!(typed.value(1, "text_1"), -2);
        assert!(input.edges.is_empty());
    }
    eprintln!("32/32 ordered editor sequences, held input and release");
}

#[test]
fn unread_note_keys_expire_without_eating_game_or_network_text() {
    let (mut app, win) = window();
    let mut input = WindowInput::default();
    let mut game = WindowInput::default();
    for i in 0..32 {
        frame(
            &mut app,
            &mut input,
            [key(win, KeyCode::KeyA, Pressed, i > 0, "Ž😀")],
        );
        input.hand_over(&mut game);
        assert_eq!(input.note_keys.len(), 2);
    }
    frame(&mut app, &mut input, []);
    assert!(input.note_keys().is_empty() && game.note_keys().is_empty());
    assert_eq!(game.shortcuts(false), ["a"]);
    for _ in 0..4 {
        let mut typed = Input::default();
        game.tick(&mut typed, true);
        for i in 0..16 {
            assert_eq!(
                typed.value(1, &format!("text_{i}")),
                ['Ž', '😀'][i % 2] as i32
            );
        }
    }
    assert!(game.edges.is_empty());
}
