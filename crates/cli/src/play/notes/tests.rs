use super::{Editor, MAX_NOTE_CHARS, NoteKey::*, Rehearsal};
use crate::play::Pace;

#[test]
fn the_note_takes_its_own_turn_without_stealing_time() {
    for seed in 81221u64..81245 {
        let tick = seed * 43;
        let mut pace = Pace {
            dropped: seed,
            ..Default::default()
        };
        let mut editor = Editor::default();
        assert!(!editor.process([Type('a'), Enter]));
        assert!(editor.text.is_none());
        assert!(editor.process([Toggle, Enter]));
        assert!(!editor.save);
        let text = format!("Tick {seed} · Ještě krok 🎨");
        for ch in text.chars() {
            pace.hold(tick);
            assert!(editor.process([Type(ch)]));
            assert!(editor.process([]));
        }
        let len = editor.frames;
        assert!(editor.process([
            Type('\u{85}'),
            Type('\u{2028}'),
            Type('b'),
            Backspace,
            Enter,
            Type('c')
        ]));
        assert!(editor.save);
        assert_eq!(editor.text, Some(text));
        assert_eq!(editor.frames, len + 1);
        assert_eq!(pace.origin, tick);
        assert_eq!(pace.dropped, 0);
        assert!(pace.start.is_none());
        // Establish a fresh game clock. No wall-clock time has accrued.
        assert_eq!(pace.due(tick, Some(tick + 100)), 0);
    }
    println!("24 paused clocks, no catch-up on return, notes retain Unicode and editing order");
}

#[test]
fn cancel_or_a_full_line_never_overflows_into_a_second_note() {
    for seed in 71501..71525 {
        let mut editor = Editor::default();
        let mark = char::from_u32(0x410 + seed % 26).unwrap();
        let count = (seed % MAX_NOTE_CHARS as u32) as usize;
        assert!(editor.process([Toggle]));
        assert!(editor.process(std::iter::repeat_n(Type(mark), count)));
        assert!(editor.process([if seed % 2 == 0 { Toggle } else { Cancel }, Enter]));
        assert!(!editor.save && editor.text.is_none());
        assert!(!editor.process([Type(mark), Enter]));
        assert!(editor.process([Toggle, Backspace, Type(' '), Enter]));
        assert!(!editor.save);
        assert!(editor.process([Backspace]));
        assert!(editor.process(std::iter::repeat_n(Type(mark), MAX_NOTE_CHARS + count)));
        assert_eq!(
            editor.text.as_deref().unwrap().chars().count(),
            MAX_NOTE_CHARS
        );
        assert!(editor.process([Backspace, Type('!'), Enter]));
        assert!(editor.save);
        assert_eq!(
            editor.text,
            Some(format!("{}!", mark.to_string().repeat(MAX_NOTE_CHARS - 1)))
        );
    }
    println!("24 cancelled notes, blank confirmations refused and exactly 160 characters saved");
}

#[test]
fn rehearsal_cannot_skip_a_tick_or_an_edit_frame() {
    for seed in 1..=24 {
        let at = seed * 34;
        let text = format!("First {seed}");
        let mut script = Rehearsal::parse(
            &format!("# practice\n{at} cancel {text}\n{at} save ok\n"),
            at - 1,
            Some(at),
        )
        .unwrap();
        assert!(script.edge(at - 1).is_none());
        assert_eq!(script.until(at - 1), 1);
        let expected = std::iter::once(Toggle)
            .chain(text.chars().map(Type))
            .chain([Cancel, Toggle, Type('o'), Type('k'), Enter]);
        for key in expected {
            assert_eq!(script.until(at), 0);
            assert_eq!(script.edge(at), Some(key));
        }
        assert_eq!(script.until(at), u64::MAX);
        assert!(script.edge(at).is_none());
        for bad in [
            "",
            "save x",
            "2 cancel ",
            "2 save   ",
            "2 save \n",
            "2 done no",
            "2 save a\tb",
            "4 save a\n2 save b",
            "1 save a",
            "6 save a",
            &format!("3 save {}", "ž".repeat(161)),
        ] {
            assert!(Rehearsal::parse(bad, 2, Some(5)).is_err(), "{bad}");
        }
    }
}
