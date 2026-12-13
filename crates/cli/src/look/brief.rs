use super::{decode, orientation::Layout};
use judges::look::{Band, Target};
use kernel::{Fnv64, Result};
use std::{fs, path::Path};

pub(super) struct Reference {
    pub name: String,
    pub target: Target,
    pub layout: Option<Layout>,
}
pub(super) struct Brief {
    pub description: String,
    pub references: Vec<Reference>,
    pub written: bool,
}

fn colour(text: &str) -> Result<[u8; 3]> {
    let id = text
        .strip_prefix('#')
        .filter(|s| s.len() == 6 && s.as_bytes().iter().all(u8::is_ascii_hexdigit))
        .ok_or_else(|| format!("bad palette colour {text}, expected #RRGGBB"))?;
    Ok(std::array::from_fn(|i| {
        u8::from_str_radix(&id[2 * i..2 * i + 2], 16).unwrap()
    }))
}

fn proposed(text: &str) -> Result<(String, Target)> {
    let mut description = String::new();
    let mut palette = None;
    let (mut exposure, mut contrast, mut detail) = (None, None, None);
    let mut inside = false;
    let mut found = false;
    for line in text.lines() {
        let trimmed = line.trim();
        if trimmed == "```look" {
            if found {
                return Err("expected one look block".into());
            }
            found = true;
            inside = true;
        } else if !inside {
            description.push_str(line);
            description.push('\n');
        } else if trimmed == "```" {
            inside = false;
        } else {
            let parts = trimmed.split_whitespace().collect::<Vec<_>>();
            match parts.as_slice() {
                [] => {}
                ["palette", colours @ ..] if palette.is_none() => {
                    let list = colours
                        .iter()
                        .map(|s| colour(s))
                        .collect::<Result<Vec<_>>>()?;
                    if list.iter().collect::<std::collections::BTreeSet<_>>().len() != list.len() {
                        return Err("duplicate palette colour".into());
                    }
                    palette = Some(list);
                }
                [field, a, b] if matches!(*field, "exposure" | "contrast" | "detail") => {
                    let slot = match *field {
                        "exposure" => &mut exposure,
                        "contrast" => &mut contrast,
                        _ => &mut detail,
                    };
                    let value = |s: &str| {
                        s.parse::<f64>()
                            .map_err(|_| format!("bad {field} value {s}"))
                    };
                    if slot.replace(Band(value(a)?, value(b)?)).is_some() {
                        return Err(format!("duplicate {field} range").into());
                    }
                }
                _ => return Err(format!("unexpected or repeated look setting {trimmed}").into()),
            }
        }
    }
    if !found {
        return Err("no reference images and no written look block, provide a PNG or JPEG with look.md or use --against for a proposal".into());
    }
    if inside {
        return Err("unclosed look block".into());
    }
    if description.trim().is_empty() {
        return Err("a written look needs a description".into());
    }
    let target = Target::written(
        palette.ok_or("missing palette")?,
        exposure.ok_or("missing exposure")?,
        contrast.ok_or("missing contrast")?,
        detail.ok_or("missing detail")?,
    )?;
    Ok((description, target))
}

pub(super) fn load(dir: &Path, hash: &mut Fnv64) -> Result<Brief> {
    let file = dir.join("look.md");
    if !fs::symlink_metadata(&file).is_ok_and(|m| m.is_file() && m.len() <= 1024 * 1024) {
        return Err(format!("expected a local look.md up to 1 MiB at {}", file.display()).into());
    }
    let text = fs::read_to_string(&file)?;
    if text.trim().is_empty() {
        return Err("empty look.md, describe the intended image".into());
    }
    hash.write_u64(text.len() as u64);
    hash.write(text.as_bytes());
    let pictures = decode::photos(dir)?;
    if pictures.is_empty() {
        let (description, target) = proposed(&text)?;
        return Ok(Brief {
            description,
            references: vec![Reference {
                name: "written proposal".into(),
                layout: None,
                target,
            }],
            written: true,
        });
    }
    let mut references = vec![];
    for p in pictures {
        let name = p.file_name().unwrap().to_string_lossy().to_string();
        hash.write_u64(name.len() as u64);
        hash.write(name.as_bytes());
        let mut f = decode::decode(&p, hash)?;
        references.push(Reference {
            name,
            target: Target::from(f.all.pop().unwrap()),
            layout: f.layouts.pop(),
        });
    }
    Ok(Brief {
        description: text,
        references,
        written: false,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn proposals_are_complete_or_refused() {
        let valid = "The scene resembles a printed map.\n```look\npalette #ffffff #001122\nexposure -3 1\ncontrast 0.1 0.9\ndetail 1 7\n```";
        let (text, target) = proposed(valid).unwrap();
        assert_eq!(text.trim(), "The scene resembles a printed map.");
        assert_eq!(target.colours[1].rgb, [0, 17, 34]);
        for bad in [
            valid.replace("#ffffff", "#001122"),
            valid.replace("#001122", "red"),
            valid.replace("1 7", "NaN 7"),
            valid.replace("1 7", "12 7"),
            valid.replace("-3 1", "-3 1\nexposure 0 1"),
            valid.replace("contrast 0.1 0.9", ""),
            valid.trim_end_matches('`').into(),
        ] {
            assert!(proposed(&bad).is_err(), "{bad}");
        }
    }
}
