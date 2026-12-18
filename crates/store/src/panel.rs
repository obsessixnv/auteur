//! Read-only screen artwork. No focus, input routing or physics.
use crate::{
    asset,
    format::{Fields, nums},
    model,
};
use kernel::{
    Fnv64, Result,
    interface::{HEIGHT, WIDTH},
};
use std::{collections::BTreeMap, path::Path};

pub(crate) const FIELDS: &[&str] = &[
    "panel", "crop", "show", "opacity", "frame", "digits", "fill",
];

#[derive(Clone, Debug, PartialEq)]
pub struct Atlas {
    pub file: String,
    pub texture: model::Texture,
    pub revision: u64,
}

impl Atlas {
    pub(crate) fn load(dir: &Path, file: &str, kind: model::ImageUse) -> Result<Self> {
        if !file.ends_with(".png") {
            return Err("expected a PNG file ending in .png".into());
        }
        let bytes = asset::bytes(dir, Path::new(file), model::ASSET_BYTES)?;
        let mut revision = Fnv64::new();
        revision.write(&bytes);
        Ok(Self {
            file: file.into(),
            texture: model::sprite_sheet(&bytes, kind)?,
            revision: revision.finish(),
        })
    }
}

#[derive(Clone, Debug, PartialEq)]
enum Source {
    Still,
    Frame(String, u32),
    Digits(String, u32),
    Fill(String, usize),
}

type Values = BTreeMap<String, f64>;

#[derive(Clone, Debug, PartialEq)]
pub struct Panel {
    rect: [f32; 4],
    crop: [u32; 4],
    show: Option<(String, Option<f64>)>,
    opacity: Option<String>,
    source: Source,
}

/// Source pixels and destination logical pixels, both from the top left.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Quad {
    pub rect: [f32; 4],
    pub crop: [f32; 4],
    pub opacity: f32,
}

fn four<T: std::str::FromStr>(field: &str) -> Option<[T; 4]> {
    let mut args = field.split_whitespace();
    let mut next = || args.next()?.parse().ok();
    let out = [next()?, next()?, next()?, next()?];
    args.next().is_none().then_some(out)
}

impl Panel {
    pub(crate) fn parse(
        id: u64,
        rect: (&str, usize),
        mut fields: Fields,
        atlas: &Atlas,
        values: &Values,
    ) -> Result<Self> {
        let (text, n) = rect;
        let rect = four::<f32>(text)
            .filter(|[x, y, w, h]| {
                *x >= 0.
                    && *y >= 0.
                    && *w > 0.
                    && *h > 0.
                    && x + w <= f32::from(WIDTH)
                    && y + h <= f32::from(HEIGHT)
            })
            .ok_or_else(|| {
                format!("line {n}: {id}.panel needs x y width height inside {WIDTH}x{HEIGHT}")
            })?;
        let (text, line) = fields
            .remove("crop")
            .ok_or_else(|| format!("line {n}: {id}.panel needs {id}.crop"))?;
        let crop = four::<u32>(text)
            .filter(|[_, _, w, h]| *w > 0 && *h > 0)
            .ok_or_else(|| format!("line {line}: {id}.crop needs x y width height in pixels"))?;
        let name = |s: &str, n: usize| -> Result<String> {
            if !values.contains_key(s) {
                return Err(format!("line {n}: panel {id} needs value.{s}").into());
            }
            Ok(s.into())
        };
        let show = if let Some((text, n)) = fields.remove("show") {
            let mut args = text.split_whitespace();
            let usage =
                || format!("line {n}: {id}.show needs a value name with an optional exact number");
            let key = name(args.next().ok_or_else(usage)?, n)?;
            let expected = args
                .next()
                .map(|s| {
                    s.parse::<f64>()
                        .ok()
                        .filter(|v| v.is_finite())
                        .ok_or_else(usage)
                })
                .transpose()?;
            if args.next().is_some() {
                return Err(usage().into());
            }
            Some((key, expected))
        } else {
            None
        };
        let opacity = fields
            .remove("opacity")
            .map(|(key, n)| name(key, n))
            .transpose()?;
        let mut source = Source::Still;
        let mut frames = 1;
        for key in ["frame", "digits", "fill"] {
            let Some((text, n)) = fields.remove(key) else {
                continue;
            };
            if source != Source::Still {
                return Err(format!(
                    "line {n}: panel {id} can have only one of frame, digits or fill"
                )
                .into());
            }
            let mut args = text.split_whitespace();
            let usage = || {
                format!(
                    "line {n}: {id}.{key} needs a value name followed by {}",
                    match key {
                        "frame" => "a positive frame count",
                        "digits" => "a digit count from 1 to 9",
                        _ => "x or y",
                    }
                )
            };
            let binding = name(args.next().ok_or_else(usage)?, n)?;
            let arg = args.next().ok_or_else(usage)?;
            if args.next().is_some() {
                return Err(usage().into());
            }
            source = match key {
                "frame" => {
                    frames = arg
                        .parse::<u32>()
                        .ok()
                        .filter(|v| *v > 0)
                        .ok_or_else(usage)?;
                    Source::Frame(binding, frames)
                }
                "digits" => {
                    frames = 10;
                    Source::Digits(
                        binding,
                        arg.parse()
                            .ok()
                            .filter(|v| (1..=9).contains(v))
                            .ok_or_else(usage)?,
                    )
                }
                _ => Source::Fill(
                    binding,
                    match arg {
                        "x" => 0,
                        "y" => 1,
                        _ => return Err(usage().into()),
                    },
                ),
            };
        }
        let [x, y, w, h] = crop.map(u64::from);
        if x + w * u64::from(frames) > u64::from(atlas.texture.width)
            || y + h > u64::from(atlas.texture.height)
        {
            return Err(
                format!("line {line}: {id}.crop with {frames} frames exceeds world.atlas").into(),
            );
        }
        if let Some((key, (_, n))) = fields.first_key_value() {
            return Err(format!("line {n}: {id}.{key} is not a value of a panel").into());
        }
        Ok(Self {
            rect,
            crop,
            show,
            opacity,
            source,
        })
    }

    pub(crate) fn records(&self, id: u64, put: &mut impl FnMut(u64, &str, String)) {
        put(id, "panel", nums(&self.rect));
        let [x, y, w, h] = self.crop;
        put(id, "crop", format!("{x} {y} {w} {h}"));
        if let Some((key, expected)) = &self.show {
            put(
                id,
                "show",
                expected.map_or_else(|| key.clone(), |v| format!("{key} {v}")),
            );
        }
        if let Some(key) = &self.opacity {
            put(id, "opacity", key.clone())
        }
        match &self.source {
            Source::Still => {}
            Source::Frame(key, n) => put(id, "frame", format!("{key} {n}")),
            Source::Digits(key, n) => put(id, "digits", format!("{key} {n}")),
            Source::Fill(key, axis) => put(id, "fill", format!("{key} {}", ["x", "y"][*axis])),
        }
    }

    /// Resolve directly from one picture. Missing values hide a panel.
    pub fn draw(&self, values: &Values, mut push: impl FnMut(Quad)) {
        self.draw_tiles(values, |quad, _| push(quad));
    }

    /// Also supply the full source tile for filtering. A fill clips the
    /// visible quad but leaves the texels on both sides of the cut available.
    pub fn draw_tiles(&self, values: &Values, mut push: impl FnMut(Quad, [f32; 4])) {
        if let Some((key, expected)) = &self.show {
            let Some(&v) = values.get(key) else { return };
            if expected.map_or(v == 0., |n| n != v) {
                return;
            }
        }
        let opacity = match &self.opacity {
            Some(key) => values.get(key).copied().unwrap_or(0.).clamp(0., 1.) as f32,
            None => 1.,
        };
        if opacity <= 0. {
            return;
        }
        let mut q = Quad {
            rect: self.rect,
            crop: self.crop.map(|n| n as f32),
            opacity,
        };
        match &self.source {
            Source::Still => {}
            Source::Frame(key, count) => {
                let Some(v) = values.get(key) else { return };
                let index = v.floor().clamp(0., f64::from(count - 1));
                q.crop[0] += index as f32 * q.crop[2];
            }
            Source::Digits(key, count) => {
                let Some(v) = values.get(key) else { return };
                let number = v.round().clamp(0., f64::from(10_u32.pow(*count) - 1)) as u32;
                q.rect[2] /= *count as f32;
                for i in 0..*count {
                    let digit = (number / 10_u32.pow(count - 1 - i)) % 10;
                    q.rect[0] = self.rect[0] + i as f32 * q.rect[2];
                    q.crop[0] = self.crop[0] as f32 + digit as f32 * q.crop[2];
                    push(q, q.crop);
                }
                return;
            }
            Source::Fill(key, axis) => {
                let Some(v) = values.get(key) else { return };
                let fill = v.clamp(0., 1.) as f32;
                if fill <= 0. {
                    return;
                }
                let tile = q.crop;
                for rect in [&mut q.rect, &mut q.crop] {
                    if *axis == 1 {
                        rect[1] += (1. - fill) * rect[3]
                    }
                    rect[axis + 2] *= fill;
                }
                push(q, tile);
                return;
            }
        }
        push(q, q.crop)
    }
}
