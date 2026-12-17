//! A finite shaft parallel to local -Z. A single level texture can contain
//! several slides, with separate physical and pixel sizes.
use super::{nums, read};
use crate::panel::Atlas;
use kernel::Result;

pub const MAX_PROJECTORS: usize = 16;
// The atlas and draw are shared. 160 oriented boxes take 12,800 bytes of
// the portable 16 KiB uniform limit, leaving room for the camera.
pub const MAX_DECALS: usize = 160;

/// A coloured mark centred on the body's XZ plane and facing local +Y.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Decal {
    pub width: f32,
    pub length: f32,
    pub thickness: f32,
    pub intensity: f32,
    pub opacity: f32,
    pub crop: Option<[u32; 4]>,
}

fn rectangle(
    words: &[&str],
    n: usize,
    sheet: &Atlas,
    kind: &str,
    name: &str,
) -> Result<Option<[u32; 4]>> {
    if words.is_empty() {
        return Ok(None);
    }
    let mut rect = [0; 4];
    for (slot, word) in rect.iter_mut().zip(words) {
        *slot = word
            .parse::<u32>()
            .map_err(|_| format!("line {n}: {kind} needs a pixel rectangle"))?;
    }
    let [x, y, w, h] = rect;
    let image = &sheet.texture;
    if w == 0
        || h == 0
        || x.checked_add(w).is_none_or(|r| r > image.width)
        || y.checked_add(h).is_none_or(|b| b > image.height)
    {
        return Err(format!("line {n}: {kind} crop outside world.{name}").into());
    }
    Ok(Some(rect))
}

impl Decal {
    pub(super) fn parse(text: &str, n: usize, sheet: &Atlas) -> Result<Self> {
        let words: Vec<_> = text.split_whitespace().collect();
        if !matches!(words.len(), 5 | 9) {
            return Err(format!(
                "line {n}: decal width length thickness intensity opacity [x y w h]"
            )
            .into());
        }
        let edge = (0.01, 128.);
        let [width, length, thickness, intensity, opacity] = read(
            &words[..5].join(" "),
            n,
            "decal",
            [edge, edge, (0.002, 8.), (0., 32.), (0., 1.)],
        )?;
        let crop = rectangle(&words[5..], n, sheet, "decal", "decals")?;
        Ok(Self {
            width,
            length,
            thickness,
            intensity,
            opacity,
            crop,
        })
    }

    pub(crate) fn record(self) -> String {
        let mut line = nums(&[
            self.width,
            self.length,
            self.thickness,
            self.intensity,
            self.opacity,
        ]);
        if let Some([x, y, w, h]) = self.crop {
            line.push_str(&format!(" {x} {y} {w} {h}"));
        }
        line
    }
}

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
        let crop = rectangle(&words[5..], n, sheet, "projector", "projections")?;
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
