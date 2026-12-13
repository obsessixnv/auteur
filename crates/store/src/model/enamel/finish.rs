//! Two impressions of a mountain panorama around the barrel. Paint,
//! finish and relief share a single print, including the chipped edges.
use super::{BASE_ROW, DENSITY, DISC, DISC_ROW, ROWS, SIDES, WIDTH};
use kernel::Result;

type Rgb = [u8; 3];
// sRGB, perceptual roughness, metallic and relief in texels.
#[derive(Clone, Copy)]
struct Ink(Rgb, u8, u8, f32);

const IVORY: Rgb = [255, 237, 191];
const GOLD: Rgb = [255, 177, 64];
const ORANGE: Rgb = [231, 82, 39];
const NIGHT: Rgb = [10, 34, 49];
const GLACIER: Rgb = [109, 188, 184];
const TEAL: Rgb = [25, 99, 108];
const STEEL: Ink = Ink([203, 202, 189], 76, 195, 0.45);
const BRASS: Ink = Ink([233, 161, 67], 85, 145, 0.65);
const RUBBER: Ink = Ink([24, 35, 38], 172, 0, 0.);

fn star(x: f32, y: f32, size: f32) -> bool {
    let (a, b) = (x.abs(), y.abs());
    a.max(b) + 2.8 * a.min(b) < size
}

// Cut the four letters in a 22 mm high slanted block.
fn kora(x: f32, y: f32) -> bool {
    let v = y - 183.;
    let x = x - v * 0.13;
    if v.abs() > 11. {
        return false;
    }
    match x {
        -41.0..=-22. => x < -35.6 || (x + 36.5 - v.abs() * 0.76).abs() < 3.35,
        -20.0..=-1. => {
            let a = ((x + 10.5).abs() - 3.).max(0.);
            let b = (v.abs() - 4.5).max(0.);
            (1.7..42.25).contains(&(a * a + b * b))
        }
        2.0..=20. => {
            let a = (x - 13.).max(0.);
            let b = v - 4.;
            x < 7.5
                || (12.0..49.).contains(&(a * a + b * b)) && (x > 13. || b.abs() > 2.35)
                || v < -0.5 && (x - 10. + v * 0.65).abs() < 3.
        }
        21.0..=42. => {
            let a = (x - 31.5).abs();
            let outer = 7.1 - v * 0.32;
            a < outer && (a > outer - 5.7 || (-5.8..-1.6).contains(&v))
        }
        _ => false,
    }
}

// A die stamped into the skirt below the lake.
fn year(x: f32, y: f32) -> bool {
    let cell = (x + 16.) / 8.;
    let glyph = cell.floor() as i32;
    let u = (cell.fract() - 0.5) * 8.;
    let v = y - 45.;
    let bar = u.abs() < 2.75 && (v.abs() < 0.78 || (v.abs() - 4.2).abs() < 0.78);
    let stem = (u.abs() - 2.35).abs() < 0.8 && v.abs() < 4.25;
    match glyph {
        0 => {
            u.abs() < 0.9 && v.abs() < 5.
                || (-2.8..0.).contains(&u) && (v - 4.1 - 0.8 * u).abs() < 0.95
        }
        1 => bar || stem && (u > 0. || v > 0.),
        2 => bar || stem && (u < 0. || v < 0.),
        3 => bar || stem,
        _ => false,
    }
}

// Height of a cut paper edge, in cylindrical coordinates.
fn ridge(x: f32, path: &[(i16, i16)]) -> f32 {
    let mut last = path[0];
    for &(u, v) in &path[1..] {
        if x <= u as f32 {
            return last.1 as f32 + (v - last.1) as f32 * (x - last.0 as f32) / (u - last.0) as f32;
        }
        last = (u, v);
    }
    last.1 as f32
}

fn fir(x: f32, y: f32, height: f32) -> bool {
    let t = y / height;
    if !(0.0..1.0).contains(&t) {
        return false;
    }
    let spread = (1. - t) * (0.22 - 0.09 * (t * 5.5).fract());
    x.abs() < height * spread
}

struct Print {
    field: Rgb,
    seed: u64,
    sun: f32,
}

impl Print {
    fn panorama(&self, x: f32, y: f32) -> Rgb {
        let a = x.abs();
        let ground = 55. + (a * 0.27).min(16.);
        if y < ground
            || fir(a - 34., y - ground, 39.)
            || fir(a - 43., y - ground, 25.)
            || fir(a - 27., y - ground, 20.)
            || fir(a - 59., y - ground, 29.)
        {
            return NIGHT;
        }
        let bank = 73. + (a - 19.).max(0.) * 0.31;
        let t = (a / 5.).fract() - 0.5;
        let tree = grain(self.seed, (x + 80.) as usize / 5, 0) % 12;
        if y < bank || fir(t * 5., y - bank, 4. + tree as f32) {
            // A hot reflection divided into short horizontal strokes.
            if y < 72. && a < 27. {
                let b = 72. - y;
                if b % 2.6 < 1.3 && (x - self.sun + 4. + b * 0.25).abs() < 14. - (b * 1.9) % 8. {
                    return if b < 8. { GOLD } else { ORANGE };
                }
                return if y % 4. < 0.65 { GLACIER } else { TEAL };
            }
            return [14, 58, 68];
        }
        if y < ridge(
            x,
            &[
                (-80, 96),
                (-53, 100),
                (-41, 95),
                (-30, 96),
                (-14, 86),
                (-4, 85),
                (7, 81),
                (25, 94),
                (34, 95),
                (53, 105),
                (80, 96),
            ],
        ) {
            return TEAL;
        }
        let crest = ridge(
            x,
            &[
                (-80, 115),
                (-61, 123),
                (-56, 121),
                (-49, 110),
                (-39, 120),
                (-32, 118),
                (-28, 124),
                (-22, 126),
                (-12, 144),
                (-9, 143),
                (-4, 135),
                (0, 133),
                (10, 118),
                (15, 121),
                (18, 119),
                (23, 111),
                (35, 117),
                (42, 126),
                (45, 126),
                (56, 109),
                (68, 119),
                (80, 115),
            ],
        );
        if y < crest {
            let snow = ridge(
                x,
                &[
                    (-80, 105),
                    (-58, 113),
                    (-50, 102),
                    (-39, 113),
                    (-33, 102),
                    (-23, 116),
                    (-21, 112),
                    (-14, 127),
                    (-13, 119),
                    (-6, 128),
                    (-3, 122),
                    (0, 123),
                    (8, 107),
                    (15, 115),
                    (23, 103),
                    (39, 115),
                    (42, 114),
                    (45, 120),
                    (54, 102),
                    (66, 110),
                    (80, 105),
                ],
            );
            let face = ridge(
                y,
                &[
                    (60, 22),
                    (95, 12),
                    (107, 0),
                    (112, -1),
                    (119, -8),
                    (122, -6),
                    (133, -10),
                    (144, -12),
                ],
            );
            let shade = (face..11.).contains(&x)
                || (15.0..23.).contains(&x)
                || (44.0..55.).contains(&x)
                || (-39.0..-32.).contains(&x);
            if y > snow {
                return if shade { GLACIER } else { IVORY };
            }
            let debris = (x + 0.63 * y).rem_euclid(8.);
            if !shade && y > 98. && debris < (y - 98.) * 0.085 {
                return GLACIER;
            }
            return if shade { NIGHT } else { [41, 96, 116] };
        }
        let sun = (x - self.sun) * (x - self.sun) + (y - 127.) * (y - 127.);
        if sun < 22. * 22. {
            return if y > 138. {
                GOLD
            } else if y > 132. {
                [255, 135, 53]
            } else {
                ORANGE
            };
        }
        if (24. * 24.0..25. * 25.).contains(&sun) {
            return GOLD;
        }
        for (dx, dy, size) in [
            (-34., 140., 4.),
            (-23., 149., 1.9),
            (-49., 131., 1.7),
            (40., 144., 3.),
            (55., 132., 2.3),
            (62., 150., 3.7),
            (-62., 153., 2.),
            (70., 133., 1.5),
        ] {
            if star(x - dx, y - dy, size) {
                return IVORY;
            }
        }
        self.field
    }

    fn barrel(&self, x: f32, y: f32) -> Ink {
        let a = x.abs();
        if (y - 31.).abs() < 1.55 || (y - 205.).abs() < 1.55 || star(x, y - 160., 6.) {
            return Ink(GOLD, 92, 55, 0.65);
        }
        if (y - 27.).abs() < 0.7
            || (y - 209.).abs() < 0.7
            || star(a - 23., y - 45., 3.4)
            || (8.0..35.).contains(&a) && (y - 160.).abs() < 1.3 - a * 0.025
            || (29.0..61.).contains(&a) && (y - 45.).abs() < 1.65 - a * 0.022
        {
            return Ink(IVORY, 105, 0, 0.35);
        }
        if kora(x, y) {
            return Ink(IVORY, 71, 0, 1.05);
        }
        if kora(x - 1.45, y + 1.6) {
            return Ink(ORANGE, 100, 0, 0.37);
        }
        if year(x, y) {
            return Ink(GOLD, 89, 55, 0.7);
        }
        if (55.0..155.).contains(&y) {
            let rgb = self.panorama(x, y);
            if rgb != self.field {
                return Ink(rgb, 111, 0, 0.23);
            }
        }
        Ink(self.field, 78, 0, 0.)
    }

    fn sample(&self, px: f32, py: f32) -> Ink {
        if py < 2. * DISC_ROW {
            let x = (px % (WIDTH / 2) as f32 - WIDTH as f32 * 0.25) / DISC;
            let y = (py - DISC_ROW) / DISC;
            let r = libm::sqrtf(x * x + y * y);
            if (r - 0.93).abs() < 0.022 || (r - 0.85).abs() < 0.016 {
                return STEEL;
            }
            if px < (WIDTH / 2) as f32 {
                return RUBBER;
            }
            if r > 0.80 {
                return STEEL;
            }
            if (r - 0.72).abs() < 0.028 || (r - 0.48).abs() < 0.011 || (r - 0.09).abs() < 0.021 {
                return BRASS;
            }
            if r > 0.11 && (star(x, y, 0.63) || star(x + y, x - y, 0.58)) {
                return if x * y * (x.abs() - y.abs()) > 0. {
                    BRASS
                } else {
                    Ink(GOLD, 92, 55, 0.65)
                };
            }
            return Ink(self.field, 95, 0, 0.);
        }
        let y = (BASE_ROW - py) / DENSITY;
        // One 160 mm impression on either side of the bottle.
        let x = (px / WIDTH as f32 * 2. + 0.5).fract() * 160. - 80.;
        if (24.0..227.).contains(&y) {
            return self.barrel(x, y);
        }
        if y < 3.
            || (y - 14.2).abs() < 1.5
            || (238.0..243.6).contains(&y)
            || (254.0..257.2).contains(&y)
        {
            return RUBBER;
        }
        if (y - 19.5).abs() < 1.3 || (y - 236.).abs() < 1.45 || (y - 310.).abs() < 1. {
            return BRASS;
        }
        if (257.0..309.).contains(&y) {
            if (y - 262.).abs() < 0.7 || (y - 304.).abs() < 0.7 {
                return BRASS;
            }
            // Vertical moulding flutes with rounded stops, one per sector.
            let pitch = WIDTH as f32 / SIDES as f32;
            let dx = ((px / pitch).fract() - 0.5).abs() * pitch;
            let dy = ((y - 283.).abs() - 15.).max(0.) * DENSITY;
            let depth = ((5.8 - libm::sqrtf(dx * dx + dy * dy)) * 0.4).clamp(0., 1.);
            let colour = ORANGE.map(|c| (c as f32 * (0.68 + 0.32 * depth)) as u8);
            return Ink(colour, 107, 0, 1.9 * depth);
        }
        STEEL
    }
}

// A repeatable fleck pattern, independent of raster traversal.
fn grain(seed: u64, x: usize, y: usize) -> u32 {
    let mut h = seed.wrapping_add((x as u64 | (y as u64) << 32).wrapping_mul(0x9e3779b97f4a7c15));
    h = (h ^ h >> 30).wrapping_mul(0xbf58476d1ce4e5b9);
    h = (h ^ h >> 27).wrapping_mul(0x94d049bb133111eb);
    (h ^ h >> 31) as u32
}

fn png(pixels: &[u8]) -> Result<Vec<u8>> {
    let mut bytes = vec![];
    let mut encoder = png::Encoder::new(&mut bytes, WIDTH as u32, ROWS as u32);
    encoder.set_color(png::ColorType::Rgb);
    encoder.set_compression(png::Compression::Fast);
    let mut writer = encoder.write_header()?;
    writer.write_image_data(pixels)?;
    writer.finish()?;
    Ok(bytes)
}

pub(super) fn maps(field: Rgb, seed: u64) -> Result<[Vec<u8>; 3]> {
    let print = Print {
        field,
        seed,
        sun: 10. + (seed % 9) as f32,
    };
    let mut colour = Vec::with_capacity(WIDTH * ROWS * 3);
    let mut finish = Vec::with_capacity(WIDTH * ROWS * 3);
    let mut relief = Vec::with_capacity(WIDTH * ROWS);
    for row in 0..ROWS {
        let y = (BASE_ROW - row as f32) / DENSITY;
        for col in 0..WIDTH {
            let mut rgb = [0u16; 3];
            let (mut rough, mut metal, mut h) = (0u16, 0u16, 0.);
            for (dx, dy) in [(0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)] {
                let ink = print.sample(col as f32 + dx, row as f32 + dy);
                for (sum, c) in rgb.iter_mut().zip(ink.0) {
                    *sum += u16::from(c);
                }
                rough += u16::from(ink.1);
                metal += u16::from(ink.2);
                h += ink.3;
            }
            let mut rgb = rgb.map(|c| (c / 4) as u8);
            let mut rough = (rough / 4) as u8;
            let mut metal = (metal / 4) as u8;
            h *= 0.25;
            let speck = grain(seed, col, row);
            if metal > 100 && row >= ROWS - WIDTH {
                let brush = (grain(seed, col / 64, row) % 19) as i8 - 9;
                rgb = rgb.map(|c| c.saturating_add_signed(brush));
                rough = rough.saturating_add_signed(brush * 2);
                h += brush as f32 * 0.012;
            } else if (23.0..227.).contains(&y) {
                let cell = grain(seed, col / 12, row / 12);
                let rim = (y - 26.).abs() < 4. || (y - 215.).abs() < 4.;
                let dx = (col % 12) as f32 - 5. - ((cell >> 15) % 3) as f32;
                let dy = (row % 12) as f32 - 4. - ((cell >> 18) % 5) as f32
                    + dx * ((cell >> 24) % 4) as f32 * 0.12;
                let d = dx * dx + 2.3 * dy * dy + (speck % 11) as f32;
                let chance = if rim { 165 } else { 10 };
                if cell % 1000 < chance && d < 11. + ((cell >> 20) % 13) as f32 {
                    rgb = if d < 10. { STEEL.0 } else { NIGHT };
                    rough = 142;
                    metal = 150;
                    h = -0.82;
                } else if speck.is_multiple_of(17) {
                    let delta = ((speck >> 12) % 19) as i8 - 9;
                    rgb = rgb.map(|c| c.saturating_add_signed(delta));
                    rough = rough.saturating_add_signed(delta);
                    h += delta as f32 * 0.014;
                }
            }
            colour.extend(rgb);
            finish.extend([0, rough, metal]);
            relief.push(h);
        }
    }

    // Central differences across the wrapped seam. Green is positive
    // towards the top of the image in an OpenGL tangent-space normal map.
    let mut normal = Vec::with_capacity(WIDTH * ROWS * 3);
    for row in 0..ROWS {
        for col in 0..WIDTH {
            let at = |x: usize, y: usize| relief[y * WIDTH + x];
            let dx = at((col + WIDTH - 1) % WIDTH, row) - at((col + 1) % WIDTH, row);
            let dy = at(col, (row + 1).min(ROWS - 1)) - at(col, row.saturating_sub(1));
            let k = 127.5 / libm::sqrtf(dx * dx + dy * dy + 4.);
            normal.extend([dx, dy, 2.].map(|n| (127.5 + n * k).round() as u8));
        }
    }
    Ok([png(&colour)?, png(&finish)?, png(&normal)?])
}
