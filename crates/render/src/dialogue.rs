//! The lettering and hit regions are in the same logical pixels. The
//! choices stay put while the line and speaker grow upwards to fit.
use crate::{
    controls::{Canvas, Ink},
    subtitle::{DOT, Glyph, draw_line, width, wrap_at},
};
use store::dialogue::{Panel, choice_rect};

pub(super) const NAVY: Ink = [0.007, 0.019, 0.035, 1.];
pub(super) const SLATE: Ink = [0.017, 0.046, 0.071, 1.];
pub(super) const IVORY: Ink = [1., 0.92, 0.76, 1.];
pub(super) const BRASS: Ink = [0.98, 0.57, 0.16, 1.];
pub(super) const RIM: Ink = [0.57, 0.34, 0.12, 1.];
pub(super) const VERMILION: Ink = [0.69, 0.055, 0.02, 1.];
pub(super) const SHADOW: Ink = [0.003, 0.008, 0.014, 1.];

pub(super) const INSET: usize = 12;
pub(super) const PITCH: usize = 26;
const INDENT: usize = 30;

pub(super) fn typeset(s: &str) -> Vec<Glyph> {
    s.chars().map(Glyph::accented).collect()
}

// The sides of the enamel plate step in at the corners.
pub(super) fn plate(canvas: &mut Canvas, [x, y, w, h]: [usize; 4], z: f32, ink: Ink) {
    for (dx, dy, width, height) in [(0, 2, w, h - 4), (2, 0, w - 4, 2), (2, h - 2, w - 4, 2)] {
        canvas.rect(
            [
                (x + dx) as f32,
                (y + dy) as f32,
                width as f32,
                height as f32,
            ],
            z,
            ink,
        );
    }
}

fn tab(canvas: &mut Canvas, x: usize, y: usize, name: &[Glyph]) {
    let w = INDENT + width(name) + 10;
    plate(canvas, [x - 2, y - 2, w + 4, 30], 6., NAVY);
    plate(canvas, [x, y, w, 26], 7., BRASS);
    draw_line(canvas, name, x + INDENT, y + 6, 8., NAVY);

    // Two snowcaps against a vermilion sky.
    canvas.rect([x as f32, y as f32, 24., 26.], 8., VERMILION);
    let peaks = [
        0b0000001000,
        0b0000011100,
        0b0010111110,
        0b0111010110,
        0b1101100011,
        0b1000100001,
        0b1111111111,
    ];
    for (row, bits) in peaks.into_iter().enumerate() {
        for col in 0..10 {
            if bits & (0b1000000000 >> col) != 0 {
                canvas.rect(
                    [(x + 2 + 2 * col) as f32, (y + 6 + 2 * row) as f32, 2., 2.],
                    9.,
                    IVORY,
                );
            }
        }
    }
}

fn choice(canvas: &mut Canvas, rect: [u16; 4], text: &str, active: bool) {
    let [x, y, _, h] = rect.map(f32::from);
    let (background, ink) = if active {
        (IVORY, NAVY)
    } else {
        (SLATE, IVORY)
    };
    canvas.rect(rect.map(f32::from), 6., background);
    if active {
        canvas.rect([x, y, 4., h], 7., VERMILION);
        for col in 0..4 {
            let d = 2. * col as f32;
            canvas.rect([x + 12. + d, y + 5. + d, 2., 15. - 2. * d], 7., VERMILION);
        }
    } else {
        for (dx, dy) in [(0., -3.), (-3., 0.), (3., 0.), (0., 3.)] {
            canvas.rect([x + 14. + dx, y + 11. + dy, 3., 3.], 7., RIM);
        }
    }
    draw_line(
        canvas,
        &typeset(text),
        x as usize + INDENT,
        y as usize + 6,
        7.,
        ink,
    );
}

pub(super) fn draw(canvas: &mut Canvas, panel: &Panel) {
    let count = panel.choices.len();
    let [x, first, w, _] = choice_rect(count, 0).map(usize::from);
    let [_, last, _, h] = choice_rect(count, count - 1).map(usize::from);
    let body = typeset(&panel.line);
    let lines = wrap_at(&body, (w - 2 * INSET) / DOT);
    let top = first - 27 - PITCH * lines.len().saturating_sub(1);
    let left = x - INSET;
    let rail = top - 26;
    let width = w + 2 * INSET;
    let height = last + h + INSET - rail;

    // Controls occupy layers 0 to 2. A fine brass line sits inside a
    // dark lip, so it remains visible against either snow or shadow.
    plate(
        canvas,
        [left - 2, rail - 2, width + 4, height + 6],
        3.,
        SHADOW,
    );
    plate(canvas, [left, rail, width, height], 4., RIM);
    plate(
        canvas,
        [left + 1, rail + 1, width - 2, height - 2],
        5.,
        NAVY,
    );
    tab(canvas, x, rail - 13, &typeset(&panel.speaker));
    for (i, line) in lines.into_iter().enumerate() {
        draw_line(canvas, line, x + INSET, top + i * PITCH, 6., IVORY);
    }
    for (i, text) in panel.choices.iter().enumerate() {
        choice(canvas, choice_rect(count, i), text, i == panel.selected);
    }
}
