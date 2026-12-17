//! A finite shaft parallel to local -Z. A single level texture can contain
//! several slides, with separate physical and pixel sizes.
use super::{nums, read};
use crate::panel::Atlas;
use kernel::Result;

pub const MAX_PROJECTORS: usize = 16;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Projector {
    pub width: f32,
    pub height: f32,
    pub reach: f32,
    pub gain: f32,
    pub scatter: f32,
    /// Top-left pixel, width and height in the source PNG.
    pub crop: Option<[u32; 4]>,
}

impl Projector {
    pub(super) fn parse(text: &str, n: usize, sheet: &Atlas) -> Result<Self> {
        let words: Vec<_> = text.split_whitespace().collect();
        if !matches!(words.len(), 5 | 9) {
            return Err(
                format!("line {n}: projector width height reach gain scatter [x y w h]").into(),
            );
        }
        let edge = (0.02, 128.);
        let [width, height, reach, gain, scatter] = read(
            &words[..5].join(" "),
            n,
            "projector",
            [edge, edge, (0.02, 500.), (0., 32.), (0., 1.)],
        )?;
        if gain == 0. && scatter == 0. {
            return Err(format!("line {n}: projector needs surface gain or scattering").into());
        }
        let crop = if words.len() == 9 {
            let mut rect = [0; 4];
            for (slot, word) in rect.iter_mut().zip(&words[5..]) {
                *slot = word
                    .parse::<u32>()
                    .map_err(|_| format!("line {n}: projector needs a pixel rectangle"))?;
            }
            let [x, y, w, h] = rect;
            let image = &sheet.texture;
            if w == 0
                || h == 0
                || x.checked_add(w).is_none_or(|r| r > image.width)
                || y.checked_add(h).is_none_or(|b| b > image.height)
            {
                return Err(format!("line {n}: projector crop outside world.projections").into());
            }
            Some(rect)
        } else {
            None
        };
        Ok(Self {
            width,
            height,
            reach,
            gain,
            scatter,
            crop,
        })
    }

    pub(crate) fn record(self) -> String {
        let mut line = nums(&[self.width, self.height, self.reach, self.gain, self.scatter]);
        if let Some([x, y, w, h]) = self.crop {
            line.push_str(&format!(" {x} {y} {w} {h}"));
        }
        line
    }
}
