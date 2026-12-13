//! Palette, luminance and frequency survive a reflection. Surface conspicuous
//! reversals for inspection independently of these four measurements.
use super::{Match, brief::Brief, decode::Frames};
use judges::look::{HEIGHT, WIDTH};

const TILE: usize = 16;
const COLS: usize = WIDTH / TILE;
const ROWS: usize = HEIGHT / TILE;

pub(super) struct Layout([[u8; 3]; COLS * ROWS]);

impl Layout {
    pub fn from_rgb(raw: &[u8]) -> Self {
        let mut sums = [[0u32; 3]; COLS * ROWS];
        for (i, pixel) in raw.as_chunks::<3>().0.iter().enumerate() {
            let index = i / WIDTH / TILE * COLS + i % WIDTH / TILE;
            for (dst, src) in sums[index].iter_mut().zip(pixel) {
                *dst += u32::from(*src);
            }
        }
        Self(sums.map(|rgb| rgb.map(|c| (c / (TILE * TILE) as u32) as u8)))
    }

    fn against(&self, other: &Self) -> Option<&'static str> {
        let mut errors = [0u32; 4];
        for (i, a) in self.0.iter().enumerate() {
            let (x, y) = (i % COLS, i / COLS);
            let across = COLS - 1 - x;
            let down = ROWS - 1 - y;
            let variants = [i, down * COLS + x, y * COLS + across, down * COLS + across];
            for (error, j) in errors.iter_mut().zip(variants) {
                *error += a
                    .iter()
                    .zip(other.0[j])
                    .map(|(x, y)| u32::from(x.abs_diff(y)))
                    .sum::<u32>();
            }
        }
        let samples = (COLS * ROWS * 3) as u32;
        let (variant, &error) = errors.iter().enumerate().min_by_key(|(_, v)| *v)?;
        if errors[0] > 5 * samples && error * 3 < errors[0] && error * 2 < 5 * samples {
            return Some(["upright", "vertical flip", "horizontal flip", "half turn"][variant]);
        }
        None
    }
}

pub(super) fn warnings(film: &Frames, brief: &Brief, matches: &[Match]) -> Vec<String> {
    let pictures = &film.layouts;
    pictures
        .iter()
        .enumerate()
        .map(|(i, picture)| {
            let closest = matches[i].reference;
            if let Some(reference) = &brief.references[closest].layout
                && let Some(kind) = picture.against(reference)
            {
                return format!("possible {kind} against reference {}", closest + 1);
            }
            if i > 0
                && i + 1 < pictures.len()
                && let Some(kind) = picture.against(&pictures[i - 1])
                && picture.against(&pictures[i + 1]) == Some(kind)
            {
                return format!("possible {kind} against both neighbours");
            }
            String::new()
        })
        .collect()
}

#[test]
fn identify_reflections_without_accusing_a_symmetric_image() {
    for seed in 0..20 {
        let rgb = |x: usize, y: usize| {
            let d = 13 * x / TILE + 47 * y / TILE + seed * 17;
            [(d % 256) as u8, (d % 129) as u8, (d % 197) as u8]
        };
        let build = |mirror: bool, flip: bool| {
            let raw = (0..WIDTH * HEIGHT)
                .flat_map(|i| {
                    let (x, y) = (i % WIDTH, i / WIDTH);
                    rgb(
                        if mirror { WIDTH - 1 - x } else { x },
                        if flip { HEIGHT - 1 - y } else { y },
                    )
                })
                .collect::<Vec<_>>();
            Layout::from_rgb(&raw)
        };
        let original = build(false, false);
        assert!(original.against(&original).is_none());
        assert_eq!(
            original.against(&build(true, false)),
            Some("horizontal flip")
        );
        assert_eq!(original.against(&build(false, true)), Some("vertical flip"));
        assert_eq!(original.against(&build(true, true)), Some("half turn"));
        let symmetric = Layout([[seed as u8; 3]; COLS * ROWS]);
        assert!(symmetric.against(&symmetric).is_none());
    }
}
