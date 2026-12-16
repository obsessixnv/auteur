use super::{MAX_TRIANGLES, check_scale};
use kernel::Result;
use std::collections::BTreeMap;

pub(super) const MAX_BYTES: u64 = 16 * 1024;

#[derive(Clone, Debug, PartialEq)]
pub struct Recipe {
    pub provider: String,
    pub prompt: String,
    pub seed: u64,
    pub scale: f32,
    pub longest: Option<f32>,
    pub simplify: bool,
    pub cost: Option<String>,
    pub triangles: usize,
    /// Exact number of connected pieces in one rigid triangle primitive.
    pub parts: usize,
    /// Optional distant mesh triangle budget and switch size in pixels.
    pub lod: Option<(usize, u32)>,
}

impl Recipe {
    pub fn parse(text: &str) -> Result<Self> {
        let mut entries = BTreeMap::new();
        for (i, line) in text.lines().enumerate() {
            let line = line.trim();
            if line.is_empty() || line.starts_with('#') {
                continue;
            }
            let (k, v) = line
                .split_once(char::is_whitespace)
                .ok_or_else(|| format!("recipe line {} needs a value", i + 1))?;
            if !matches!(
                k,
                "provider"
                    | "prompt"
                    | "seed"
                    | "scale"
                    | "longest"
                    | "triangles"
                    | "parts"
                    | "simplify"
                    | "lod"
                    | "cost"
            ) || entries.insert(k, v.trim()).is_some()
            {
                return Err(
                    format!("recipe line {}: unknown or duplicate key `{k}`", i + 1).into(),
                );
            }
        }
        let need = |key: &str| {
            entries
                .get(key)
                .copied()
                .ok_or_else(|| format!("recipe needs `{key}`"))
        };
        let provider = need("provider")?;
        if !kernel::is_name(provider) {
            return Err("recipe provider needs a name".into());
        }
        let seed = need("seed")?
            .parse()
            .map_err(|_| "recipe seed must be an unsigned integer")?;
        let scale = check_scale(
            entries
                .get("scale")
                .map_or(Ok(1.0), |s| s.parse())
                .map_err(|_| "bad recipe scale")?,
        )?;
        let longest = entries
            .get("longest")
            .map(|s| -> Result<_> {
                if entries.contains_key("scale") {
                    return Err("recipe must choose longest in metres or scale, not both".into());
                }
                check_scale(
                    s.parse()
                        .map_err(|_| "bad recipe longest dimension in metres")?,
                )
            })
            .transpose()?;
        let simplify = match entries.get("simplify").copied() {
            None | Some("no") => false,
            Some("yes") => true,
            _ => return Err("recipe simplify expects yes or no".into()),
        };
        let triangles = entries
            .get("triangles")
            .map_or(Ok(MAX_TRIANGLES), |s| s.parse())
            .map_err(|_| "invalid triangle budget")?;
        if !(1..=MAX_TRIANGLES).contains(&triangles) {
            return Err(format!("recipe triangle budget must be 1..{MAX_TRIANGLES}").into());
        }
        let parts = entries
            .get("parts")
            .map_or(Ok(1), |s| s.parse::<usize>())
            .map_err(|_| "invalid rigid part count")?;
        if !(1..=triangles).contains(&parts) {
            return Err(format!("recipe parts must be in 1..={triangles}").into());
        }
        let lod = entries
            .get("lod")
            .map(|s| -> Result<_> {
                let mut fields = s.split_whitespace();
                let bad = "recipe lod expects a positive triangle budget and 1..4096 pixels";
                let target: usize = fields.next().ok_or(bad)?.parse().map_err(|_| bad)?;
                let pixels: u32 = fields.next().ok_or(bad)?.parse().map_err(|_| bad)?;
                if target == 0 || !(1..=4096).contains(&pixels) || fields.next().is_some() {
                    return Err(bad.into());
                }
                if target >= triangles {
                    return Err(format!(
                        "recipe lod must be below the triangle budget {triangles}"
                    )
                    .into());
                }
                Ok((target, pixels))
            })
            .transpose()?;
        Ok(Self {
            provider: provider.into(),
            prompt: need("prompt")?.into(),
            seed,
            scale,
            triangles,
            parts,
            longest,
            simplify,
            lod,
            cost: entries.get("cost").map(|s| (*s).into()),
        })
    }
}
