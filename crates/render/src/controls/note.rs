//! The editor belongs to the window. Keep its draft, caret and keys out
//! of the game's controls, even in a picture of a paused conversation.
use super::{Canvas, Ink};
use crate::{
    dialogue::{BRASS, INSET, IVORY, NAVY, PITCH, RIM, SHADOW, SLATE, VERMILION, plate, typeset},
    subtitle::{DOT, Glyph, draw_line, width},
};
use kernel::interface::{HEIGHT, WIDTH};

/// Limit in Unicode scalar values, shared with the authoring commands.
pub const MAX_NOTE_CHARS: usize = 160;

const LEFT: usize = 40;
const W: usize = WIDTH as usize - 2 * LEFT;
const BOTTOM: usize = HEIGHT as usize - 20;
const TEXT_X: usize = LEFT + 2 * INSET;

// Keep every space, including one just typed. Break at the last space
// when possible. A minimum fill before a soft break bounds the draft at
// five rows even for very long words. Reserve the caret on every row.
fn rows(mut glyphs: &[Glyph]) -> Vec<&[Glyph]> {
    let mut lines = Vec::new();
    loop {
        let mut advance = 0;
        let mut end = 0;
        let mut space = 0;
        for g in glyphs {
            advance += (g.width + 1) * DOT;
            if advance + DOT > W - 4 * INSET {
                break;
            }
            end += 1;
            if g.space() {
                space = end;
            }
        }
        if end == glyphs.len() {
            lines.push(glyphs);
            return lines;
        }
        if space >= MAX_NOTE_CHARS.div_ceil(5) {
            end = space;
        }
        lines.push(&glyphs[..end]);
        glyphs = &glyphs[end..];
    }
}

fn hint(canvas: &mut Canvas, left: usize, key: &str, action: &str, face: Ink) {
    let glyphs = typeset(key);
    let w = width(&glyphs) + 16;
    let y = BOTTOM - 36;
    plate(canvas, [left, y, w, 26], 6., face);
    draw_line(canvas, &glyphs, left + 8, y + 6, 7., NAVY);
    draw_line(canvas, &typeset(action), left + w + 8, y + 6, 7., IVORY);
}

pub(super) fn draw(canvas: &mut Canvas, draft: &str) {
    let glyphs: Vec<_> = draft
        .chars()
        .take(MAX_NOTE_CHARS)
        .map(Glyph::accented)
        .collect();
    let lines = rows(&glyphs);
    let extra = (lines.len() - 1) * PITCH;
    let h = 118 + extra;
    let y = BOTTOM - h;
    let x = LEFT + INSET;
    plate(canvas, [LEFT - 2, y - 2, W + 4, h + 6], 3., SHADOW);
    plate(canvas, [LEFT, y, W, h], 4., RIM);
    plate(canvas, [LEFT + 1, y + 1, W - 2, h - 2], 5., NAVY);

    // Pause button and plate echo the speaker tab in a dialogue.
    plate(canvas, [x, y + 8, 112, 26], 6., BRASS);
    canvas.rect([x as f32, (y + 8) as f32, 26., 26.], 7., VERMILION);
    for dx in [7, 15] {
        canvas.rect([(x + dx) as f32, (y + 14) as f32, 4., 14.], 8., IVORY);
    }
    draw_line(canvas, &typeset("PAUSED"), x + 34, y + 14, 7., NAVY);
    draw_line(
        canvas,
        &typeset("Director note"),
        x + 126,
        y + 14,
        6.,
        IVORY,
    );
    let empty = draft.trim().is_empty();
    let count = glyphs.len();
    let status = if count == MAX_NOTE_CHARS {
        "FULL  "
    } else if empty {
        "EMPTY  "
    } else {
        ""
    };
    let counter = typeset(&format!("{status}{count}/{MAX_NOTE_CHARS}"));
    draw_line(
        canvas,
        &counter,
        x + W - 2 * INSET - width(&counter),
        y + 14,
        6.,
        BRASS,
    );

    plate(canvas, [x, y + 40, W - 2 * INSET, 34 + extra], 6., SLATE);
    for (i, line) in lines.iter().enumerate() {
        draw_line(canvas, line, TEXT_X, y + 49 + i * PITCH, 7., IVORY);
    }
    let end = lines.last().unwrap();
    let caret = TEXT_X + width(end) + if end.is_empty() { 0 } else { DOT };
    canvas.rect(
        [caret as f32, (y + 47 + extra) as f32, DOT as f32, 19.],
        7.,
        BRASS,
    );

    hint(
        canvas,
        x,
        "Enter",
        "Save",
        if empty { IVORY } else { BRASS },
    );
    hint(canvas, x + 166, "Backspace", "Delete", IVORY);
    hint(canvas, x + 418, "F8", "Cancel", IVORY);
}

#[cfg(test)]
mod tests;
