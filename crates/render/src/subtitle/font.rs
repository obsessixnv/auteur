//! Add lowercase and the rest of printable ASCII to the label alphabet.
//! Only dialogue uses proportional spacing and descenders.

use super::DOT;
use crate::{
    controls::{Canvas, Ink},
    letters,
};
use store::dialogue::base_letter;

#[derive(Debug, PartialEq, Eq)]
pub(crate) struct Glyph {
    pub rows: [u8; letters::HEIGHT],
    pub offset: usize,
    pub width: usize,
    mark: Option<(char, char)>,
}

impl Glyph {
    pub fn new(c: char) -> Self {
        let rows = match c {
            'a' => [0, 0, 0b01110, 0b00001, 0b01111, 0b10001, 0b01111],
            'b' => [
                0b10000, 0b10000, 0b10110, 0b11001, 0b10001, 0b10001, 0b11110,
            ],
            'c' => [0, 0, 0b01110, 0b10001, 0b10000, 0b10001, 0b01110],
            'd' => [
                0b00001, 0b00001, 0b01101, 0b10011, 0b10001, 0b10001, 0b01111,
            ],
            'e' => [0, 0, 0b01110, 0b10001, 0b11111, 0b10000, 0b01110],
            'f' => [
                0b00110, 0b01001, 0b01000, 0b11100, 0b01000, 0b01000, 0b01000,
            ],
            'g' => [
                0b01111, 0b10001, 0b10001, 0b10001, 0b01111, 0b00001, 0b01110,
            ],
            'h' => [
                0b10000, 0b10000, 0b10110, 0b11001, 0b10001, 0b10001, 0b10001,
            ],
            'i' => [0b00100, 0, 0b01100, 0b00100, 0b00100, 0b00100, 0b01110],
            'j' => [0b00010, 0, 0b00110, 0b00010, 0b00010, 0b10010, 0b01100],
            'k' => [
                0b10000, 0b10000, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010,
            ],
            'l' => [
                0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110,
            ],
            'm' => [0, 0, 0b11010, 0b10101, 0b10101, 0b10101, 0b10101],
            'n' => [0, 0, 0b10110, 0b11001, 0b10001, 0b10001, 0b10001],
            'o' => [0, 0, 0b01110, 0b10001, 0b10001, 0b10001, 0b01110],
            'p' => [
                0b11110, 0b10001, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000,
            ],
            'q' => [
                0b01111, 0b10001, 0b10001, 0b10001, 0b01111, 0b00001, 0b00001,
            ],
            'r' => [0, 0, 0b10110, 0b11001, 0b10000, 0b10000, 0b10000],
            's' => [0, 0, 0b01111, 0b10000, 0b01110, 0b00001, 0b11110],
            't' => [
                0b01000, 0b01000, 0b11110, 0b01000, 0b01000, 0b01001, 0b00110,
            ],
            'u' => [0, 0, 0b10001, 0b10001, 0b10001, 0b10011, 0b01101],
            'v' => [0, 0, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100],
            'w' => [0, 0, 0b10001, 0b10001, 0b10101, 0b10101, 0b01010],
            'x' => [0, 0, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001],
            'y' => [
                0b10001, 0b10001, 0b10001, 0b10011, 0b01101, 0b00001, 0b01110,
            ],
            'z' => [0, 0, 0b11111, 0b00010, 0b00100, 0b01000, 0b11111],
            '"' => [0b01010, 0b01010, 0b01010, 0, 0, 0, 0],
            '#' => [
                0b01010, 0b01010, 0b11111, 0b01010, 0b11111, 0b01010, 0b01010,
            ],
            '$' => [
                0b00100, 0b01111, 0b10100, 0b01110, 0b00101, 0b11110, 0b00100,
            ],
            '&' => [
                0b01100, 0b10010, 0b10100, 0b01000, 0b10101, 0b10010, 0b01101,
            ],
            '\'' => [0b00010, 0b00010, 0b00100, 0, 0, 0, 0],
            '*' => [0, 0b00100, 0b10101, 0b01110, 0b10101, 0b00100, 0],
            ';' => [0, 0b00100, 0b00100, 0, 0b00100, 0b00100, 0b01000],
            '@' => [
                0b01110, 0b10001, 0b10111, 0b10101, 0b10111, 0b10000, 0b01110,
            ],
            '[' => [
                0b01110, 0b01000, 0b01000, 0b01000, 0b01000, 0b01000, 0b01110,
            ],
            '\\' => [
                0b10000, 0b10000, 0b01000, 0b00100, 0b00010, 0b00001, 0b00001,
            ],
            ']' => [
                0b01110, 0b00010, 0b00010, 0b00010, 0b00010, 0b00010, 0b01110,
            ],
            '^' => [0b00100, 0b01010, 0b10001, 0, 0, 0, 0],
            '_' => [0, 0, 0, 0, 0, 0, 0b11111],
            '\x60' => [0b01000, 0b00100, 0, 0, 0, 0, 0],
            '{' => [
                0b00011, 0b00100, 0b00100, 0b01000, 0b00100, 0b00100, 0b00011,
            ],
            '|' => [0b00100; 7],
            '}' => [
                0b11000, 0b00100, 0b00100, 0b00010, 0b00100, 0b00100, 0b11000,
            ],
            '~' => [0, 0, 0b01000, 0b10101, 0b00010, 0, 0],
            _ => letters::rows(c),
        };
        let offset = match c {
            'g' | 'p' | 'q' | 'y' => 2,
            'j' => 1,
            _ => 0,
        };
        // Trim blank columns at each side. Leave two dots inside a space.
        let ink = rows.iter().fold(0u8, |mask, row| mask | row);
        let shift = if ink == 0 { 0 } else { ink.trailing_zeros() };
        let width = if ink == 0 {
            2
        } else {
            (u8::BITS - ink.leading_zeros() - shift) as usize
        };
        Self {
            rows: rows.map(|bits| bits >> shift),
            offset,
            width,
            mark: None,
        }
    }

    pub fn accented(c: char) -> Self {
        let Some((base, mark)) = base_letter(c) else {
            return Self::new(c);
        };
        let mut glyph = Self::new(base);
        if base == 'i' {
            glyph.rows[0] = 0; // the accent replaces the dot
        }
        glyph.mark = Some((base, mark));
        glyph
    }

    /// The small marks use half the grid pitch of the main strokes. Keep
    /// a clear row above the letter even under a ring or a capital caron.
    pub(super) fn accent(&self, canvas: &mut Canvas, left: usize, top: usize, z: f32, ink: Ink) {
        let Some((base, mark)) = self.mark else {
            return;
        };
        let small = base.is_ascii_lowercase() && !matches!(base, 'd' | 'l' | 't');
        let mut x = left + self.width * DOT / 2 - 3;
        let mut y = top + if small { 2 * DOT } else { 0 } - 5;
        let mut rows: [u8; 4] = match mark {
            '´' => [0b000011, 0b000110, 0b001100, 0b011000],
            '`' => [0b110000, 0b011000, 0b001100, 0b000110],
            'ˇ' if matches!(base, 'd' | 't') => {
                // In Czech the caron beside an ascender is a short hook.
                x += self.width - 3;
                [0b000011, 0b000011, 0b000110, 0b000100]
            }
            'ˇ' => [0b110011, 0b110011, 0b011110, 0b001100],
            '^' => [0b001100, 0b011110, 0b110011, 0b110011],
            '˚' => [0b011110, 0b110011, 0b110011, 0b011110],
            '¨' => [0, 0b110011, 0b110011, 0],
            '~' => [0b011001, 0b111101, 0b101111, 0b100110],
            '¸' => {
                y = top + letters::HEIGHT * DOT;
                [0b001100, 0b000110, 0b000110, 0b011100]
            }
            _ => unreachable!("unsupported accent from base_letter"),
        };
        // Broaden the tip where a diagonal takes the place of an i dot.
        if base == 'i' && matches!(mark, '´' | '`') {
            rows[0] |= rows[1];
        }
        for (row, bits) in rows.into_iter().enumerate() {
            for col in 0..6 {
                if bits & (0b100000 >> col) != 0 {
                    canvas.rect([(x + col) as f32, (y + row) as f32, 1., 1.], z, ink);
                }
            }
        }
    }

    pub fn space(&self) -> bool {
        self.rows == [0; letters::HEIGHT]
    }
}
