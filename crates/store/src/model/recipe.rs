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
                    | "simplify"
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
        Ok(Self {
            provider: provider.into(),
            prompt: need("prompt")?.into(),
            seed,
            scale,
            triangles,
            longest,
            simplify,
            cost: entries.get("cost").map(|s| (*s).into()),
        })
    }
}
