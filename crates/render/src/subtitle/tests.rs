use super::*;
use crate::{Colours, Looks};
use kernel::Control;

#[test]
fn every_printable_ascii_character_is_distinct() {
    let mut seen = Vec::new();
    for c in ' '..='~' {
        let glyph = Glyph::new(c);
        assert_eq!(glyph.space(), c == ' ');
        assert!((1..=5).contains(&glyph.width));
        assert!(glyph.offset <= 2);
        assert!(!seen.contains(&glyph), "duplicate shape for {c}");
        seen.push(glyph);
    }
    let light = |[r, g, b, _]: [f32; 4]| 0.2126 * r + 0.7152 * g + 0.0722 * b;
    assert!((light(TYPE) + 0.05) / (light(PLATE) + 0.05) > 14.);
}

#[test]
fn keep_words_whole_and_balance_a_long_unbroken_name() {
    let lengths = |s: &str| {
        let glyphs: Vec<_> = s.chars().map(Glyph::new).collect();
        wrap(&glyphs)
            .iter()
            .map(|line| line.len())
            .collect::<Vec<_>>()
    };
    assert_eq!(lengths("We're here!"), [11]);
    assert_eq!(lengths(&"W".repeat(MAX_SUBTITLE_CHARS)), [44, 44]);
    assert_eq!(
        lengths(&["W".repeat(26), "A".repeat(25), "M".repeat(23)].join(" ")),
        [26, 25, 23]
    );
    assert_eq!(
        lengths(&["hello".repeat(5), "moon".repeat(6)].join("   ")),
        [25, 24]
    );
}

#[test]
fn twenty_seeded_cues_keep_every_glyph_above_the_controls() {
    let colours = Colours::new();
    for seed in 0..20u32 {
        let mut state = seed;
        let mut next = || {
            state = state.wrapping_mul(1664525).wrapping_add(1013904223);
            state >> 16
        };
        let text: String = (0..MAX_SUBTITLE_CHARS)
            .map(|i| {
                if i > 0 && next().is_multiple_of(9) {
                    ' '
                } else {
                    char::from(b'!' + (next() % 94) as u8)
                }
            })
            .collect();
        let looks = Looks::from(&colours)
            .with_subtitle(Some(&text))
            .at_tick(u64::from(seed));
        assert_eq!(looks.subtitle, Some(text.as_str()));
        assert!(looks.with_subtitle(None).subtitle.is_none());

        let top = 300 + (next() % 30) as u16;
        let button = Control {
            player: 1,
            rect: [256, top, 128, 24],
            hovered: false,
            active: false,
            label: "NEXT".into(),
            text: None,
        };
        let controls = Controls::from([("next".into(), button)]);
        let glyphs: Vec<_> = text.chars().map(Glyph::new).collect();
        let lines = wrap(&glyphs);
        let visible = lines.iter().copied().flatten().filter(|g| !g.space());
        assert!(
            visible.eq(glyphs.iter().filter(|g| !g.space())),
            "seed {seed}"
        );
        assert!((1..=3).contains(&lines.len()), "seed {seed}");
        let [x, y, w, h] = bounds(&lines, &controls);
        assert!(x >= SAFE_X && 2 * x + w == WIDTH as usize, "seed {seed}");
        assert!(
            y > HEIGHT as usize / 2 && y + h + 4 == usize::from(top),
            "seed {seed}"
        );
        for line in &lines {
            assert!(width(line) + 2 * PAD_X <= w);
        }
    }
}
