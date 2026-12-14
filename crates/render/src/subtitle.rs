//! Dialogue shares the screen-space mesh used by controls. Rebuild only
//! when the text or controls change. All layout is in logical pixels.

mod font;
use crate::{
    controls::{Canvas, Controls, Ink},
    letters,
};
pub(super) use font::Glyph;
use kernel::interface::{HEIGHT, WIDTH};
use store::timeline::MAX_SUBTITLE_CHARS;

pub(super) const DOT: usize = 2;
const PAD_X: usize = 12;
const PAD_Y: usize = 8;
const SAFE_X: usize = WIDTH as usize / 20;
const SAFE_Y: usize = HEIGHT as usize / 16;
const MAX_DOTS: usize = (WIDTH as usize - 2 * (SAFE_X + PAD_X)) / DOT;
const PITCH: usize = (letters::HEIGHT + 4) * DOT;
const PLATE: [f32; 4] = [0.007, 0.012, 0.024, 1.];
const TYPE: [f32; 4] = [1., 0.90, 0.74, 1.];

pub(super) fn width(line: &[Glyph]) -> usize {
    line.iter()
        .map(|g| g.width + 1)
        .sum::<usize>()
        .saturating_sub(1)
        * DOT
}

fn wrap(glyphs: &[Glyph]) -> Vec<&[Glyph]> {
    wrap_at(glyphs, MAX_DOTS)
}

/// Prefer whole words, then the fewest lines, then an even balance of ink.
/// Keep the best break for each suffix. A long word can break between
/// letters without shrinking the type or losing the end of the sentence.
pub(super) fn wrap_at(glyphs: &[Glyph], max_dots: usize) -> Vec<&[Glyph]> {
    let n = glyphs.len();
    let mut best = vec![((0, 0, 0), n); n + 1];
    for start in (0..n).rev() {
        if glyphs[start].space() {
            best[start] = best[start + 1];
            continue;
        }
        let mut choice = ((usize::MAX, 0, 0), n);
        let mut dots = 0;
        for end in start..n {
            dots += glyphs[end].width + usize::from(end > start);
            if dots > max_dots {
                break;
            }
            if glyphs[end].space() {
                continue;
            }
            let next = end + 1;
            let split = next < n && !glyphs[next].space();
            let ((cuts, count, slack), _) = best[next];
            let cost = (
                cuts + usize::from(split),
                count + 1,
                slack + (max_dots - dots).pow(2),
            );
            choice = choice.min((cost, next));
        }
        best[start] = choice;
    }
    let mut lines = Vec::new();
    let mut start = 0;
    while start < n {
        if glyphs[start].space() {
            start += 1;
        } else {
            let end = best[start].1;
            lines.push(&glyphs[start..end]);
            start = end;
        }
    }
    lines
}

/// Use the lowest free space, with a four-pixel gap around controls. If a
/// full-screen control leaves no room, keep the dialogue in its usual place.
fn bounds(lines: &[&[Glyph]], controls: &Controls) -> [usize; 4] {
    let w = lines.iter().map(|line| width(line)).max().unwrap() + 2 * PAD_X;
    let h = (lines.len() - 1) * PITCH + letters::HEIGHT * DOT + 2 * PAD_Y;
    let x = (WIDTH as usize - w) / 2;
    let lowest = HEIGHT as usize - SAFE_Y - h;
    let y = (SAFE_Y..=lowest)
        .rev()
        .find(|&y| {
            controls.values().all(|c| {
                let [left, top, cw, ch] = c.rect.map(usize::from);
                left + cw + 4 <= x || x + w + 4 <= left || top + ch + 4 <= y || y + h + 4 <= top
            })
        })
        .unwrap_or(lowest);
    [x, y, w, h]
}

pub(super) fn draw(canvas: &mut Canvas, text: &str, controls: &Controls) {
    let glyphs: Vec<_> = text
        .chars()
        .take(MAX_SUBTITLE_CHARS)
        .map(Glyph::new)
        .collect();
    let lines = wrap(&glyphs);
    let [x, y, w, h] = bounds(&lines, controls).map(|p| p as f32);
    // Small stepped corners. Layers zero through two belong to controls.
    canvas.rect([x + 2., y, w - 4., h], 3., PLATE);
    canvas.rect([x, y + 2., 2., h - 4.], 3., PLATE);
    canvas.rect([x + w - 2., y + 2., 2., h - 4.], 3., PLATE);
    for (i, line) in lines.into_iter().enumerate() {
        let left = (WIDTH as usize - width(line)) / 2;
        let top = y as usize + PAD_Y + i * PITCH;
        draw_line(canvas, line, left, top, 4., TYPE);
    }
}

pub(super) fn draw_line(
    canvas: &mut Canvas,
    line: &[Glyph],
    mut left: usize,
    top: usize,
    z: f32,
    color: Ink,
) {
    for glyph in line {
        for (row, bits) in glyph.rows.iter().enumerate() {
            for col in 0..glyph.width {
                if bits & (1 << (glyph.width - 1 - col)) != 0 {
                    let x = left + col * DOT;
                    let y = top + (glyph.offset + row) * DOT;
                    canvas.rect([x as f32, y as f32, DOT as f32, DOT as f32], z, color);
                }
            }
        }
        glyph.accent(canvas, left, top, z, color);
        left += (glyph.width + 1) * DOT;
    }
}

#[cfg(test)]
mod tests;
