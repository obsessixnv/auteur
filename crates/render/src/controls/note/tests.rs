use super::*;
use crate::{
    Colours, Looks, View,
    controls::{
        Controls, Layer,
        dialogue::{contrast, pixels, shape},
    },
};
use bevy::prelude::*;
use kernel::Control;
use std::collections::BTreeMap;
use store::dialogue::Panel;

fn draft(seed: usize) -> String {
    match seed {
        0 => String::new(),
        1 => "W".repeat(MAX_NOTE_CHARS),
        2 => ("Š".repeat(31) + " ").repeat(4) + &"ů".repeat(32),
        3 => " ".repeat(MAX_NOTE_CHARS),
        4 => "  Příliš žluťoučký kůň úpěl ďábelské ódy.   ".into(),
        5 => "a\u{301}🙂峰  ".into(),
        _ => {
            let alphabet: Vec<_> = "ŠýťšÁďáçŻŘŽŮpgyqijMW?! |🗻a    ".chars().collect();
            let mut state = seed as u32;
            (0..if seed.is_multiple_of(2) {
                MAX_NOTE_CHARS
            } else {
                seed * 23 % MAX_NOTE_CHARS
            })
                .map(|_| {
                    state = state.wrapping_mul(1664525).wrapping_add(1013904223);
                    alphabet[(state >> 16) as usize % alphabet.len()]
                })
                .collect()
        }
    }
}

#[test]
fn notes_show_the_whole_draft_caret_status_and_keys() {
    let mut sizes = BTreeMap::new();
    let mut ink = |text: &str| {
        text.chars()
            .map(|c| *sizes.entry(c).or_insert_with(|| shape(c).len()))
            .sum::<usize>()
    };
    assert_eq!(shape('🙂'), shape('?'));
    assert_ne!(shape('ů'), shape('u'));
    let lowest = contrast(IVORY, SLATE)
        .min(contrast(BRASS, SLATE))
        .min(contrast(NAVY, BRASS));
    assert!(lowest >= 6.5);
    let mut line_counts = [0; 5];
    for seed in 0..32 {
        let text = draft(seed);
        let glyphs = typeset(&text);
        let lines = rows(&glyphs);
        assert!(
            lines.iter().copied().flatten().eq(&glyphs),
            "lost a space on {seed}"
        );
        assert!((1..=5).contains(&lines.len()));
        line_counts[lines.len() - 1] += 1;
        let mut canvas = Canvas::default();
        draw(&mut canvas, &text);
        let w = WIDTH as usize;
        let mut screen = vec![(0, [0.; 4]); w * HEIGHT as usize];
        pixels(&canvas, |x, y, depth, colour| {
            assert!(
                (32..608).contains(&x) && (100..350).contains(&y),
                "seed {seed}"
            );
            let cell = &mut screen[y * w + x];
            assert!(cell.0 < depth, "overlap at {x},{y} on seed {seed}");
            *cell = (depth, colour);
        });
        // Locate the field by its background on the final mesh. Count
        // visible ink independently of how the words were distributed.
        let top = screen.iter().position(|x| x.1 == SLATE).unwrap() / w;
        let bottom = screen.iter().rposition(|x| x.1 == SLATE).unwrap() / w + 1;
        let area = |start, end, depth, colour| {
            screen[start * w..end * w]
                .iter()
                .filter(|&&c| c == (depth, colour))
                .count()
        };
        assert_eq!(area(top, bottom, 7, IVORY), ink(&text), "draft {seed}");
        assert_eq!(area(top, bottom, 7, BRASS), 2 * 19, "caret {seed}");
        assert_eq!(area(0, top, 7, NAVY), ink("PAUSED"));
        assert_eq!(area(0, top, 6, IVORY), ink("Director note"));
        let n = text.chars().count();
        let state = match n {
            MAX_NOTE_CHARS => "FULL",
            0 => "EMPTY",
            _ => "",
        };
        let status = screen[..top * w]
            .chunks_exact(w)
            .map(|row| row[w / 2..].iter().filter(|&&c| c == (6, BRASS)).count())
            .sum::<usize>();
        assert_eq!(status, ink(&format!("{state}{n}/{MAX_NOTE_CHARS}")));
        assert_eq!(
            area(bottom, HEIGHT as usize, 7, NAVY),
            ink("EnterBackspaceF8")
        );
        assert_eq!(
            area(bottom, HEIGHT as usize, 7, IVORY),
            ink("SaveDeleteCancel")
        );
        // Include trailing spaces in the motion of the caret.
        let caret = screen.iter().position(|&x| x == (7, BRASS)).unwrap();
        let advance: usize = lines
            .last()
            .unwrap()
            .iter()
            .map(|g| (g.width + 1) * DOT)
            .sum();
        assert_eq!(caret % w, TEXT_X + advance, "caret x, seed {seed}");
        assert_eq!(caret / w + 19 + 8, bottom, "caret y, seed {seed}");
    }
    assert!(line_counts.iter().all(|n| *n > 0));
    eprintln!(
        "32/32 note layouts, counts for 1 to 5 lines {line_counts:?}, minimum contrast {lowest:.2}:1"
    );
}

#[test]
fn notes_replace_every_game_panel_and_restore_it_on_close() {
    let mut world = World::new();
    world.init_resource::<Assets<Mesh>>();
    world.init_resource::<Assets<StandardMaterial>>();
    let mut layer = Layer::new(&mut world);
    let view = View {
        id: 1,
        position: [0., 0., 2.],
        target: [0.; 3],
        fov: 40.,
    };
    let controls = Controls::from([(
        "game".into(),
        Control {
            player: 1,
            rect: [0, 0, WIDTH, HEIGHT],
            hovered: false,
            active: true,
            label: "In game".into(),
            text: None,
        },
    )]);
    let panel = Panel {
        speaker: "Porter".into(),
        line: "A ticket?".into(),
        choices: vec!["Yes".into()],
        selected: 0,
    };
    let colours = Colours::new();
    let empty = Controls::new();
    let mut show = |game: bool, note: Option<&str>| {
        let looks = Looks::from(&colours)
            .with_director_note(note)
            .with_subtitle(game.then_some("Wait"))
            .with_dialogue(game.then_some(&panel));
        layer.draw(
            &mut world,
            if game { &controls } else { &empty },
            &view,
            Quat::IDENTITY,
            16. / 9.,
            looks.caption(),
        );
        layer.drawn.as_ref().map(|(id, ..)| {
            let handle = world.get::<Mesh3d>(*id).unwrap();
            (
                *id,
                world
                    .resource::<Assets<Mesh>>()
                    .get(handle)
                    .unwrap()
                    .clone(),
            )
        })
    };
    let original = show(true, None).unwrap().1;
    let open = show(true, Some("")).unwrap();
    assert_ne!(open.1, original);
    assert_eq!(show(false, Some("")).unwrap().0, open.0);
    for seed in 0..32 {
        let draft = draft(seed);
        let note = show(true, Some(&draft)).unwrap();
        assert_eq!(show(false, Some(&draft)).unwrap(), note);
        assert_ne!(note.1, original);
        if !draft.is_empty() {
            assert_ne!(note.1, open.1);
        }
        assert_eq!(show(true, None).unwrap().1, original);
        assert!(show(false, None).is_none());
    }
}
