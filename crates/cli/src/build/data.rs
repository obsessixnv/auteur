//! A closed set of local game files. No directory copy of the project.
use super::{Args, Manifest};
use kernel::{Fnv64, Result};
use std::{
    collections::BTreeMap,
    fmt::Write,
    fs,
    io::Read,
    path::{Component, Path, PathBuf},
};

fn name(path: &Path) -> Result<String> {
    let bad = || format!("not a portable game path: {}", path.display());
    let mut result = Vec::new();
    for component in path.components() {
        let Component::Normal(value) = component else {
            return Err(bad().into());
        };
        let part = value.to_str().ok_or_else(bad)?;
        let stem = part
            .split('.')
            .next()
            .unwrap_or("")
            .trim_end()
            .to_ascii_uppercase();
        let device = matches!(
            stem.as_str(),
            "CON" | "PRN" | "AUX" | "NUL" | "CONIN$" | "CONOUT$"
        ) || ["COM", "LPT"]
            .iter()
            .filter_map(|s| stem.strip_prefix(s))
            .any(|s| {
                matches!(
                    s,
                    "1" | "2" | "3" | "4" | "5" | "6" | "7" | "8" | "9" | "¹" | "²" | "³"
                )
            });
        if device
            || part.ends_with(['.', ' '])
            || part.contains(['\\', '<', '>', ':', '"', '|', '?', '*'])
            || part.chars().any(char::is_control)
        {
            return Err(bad().into());
        }
        result.push(part);
    }
    if result.is_empty() {
        return Err(bad().into());
    }
    Ok(result.join("/"))
}

fn metadata(path: &Path) -> Result<fs::Metadata> {
    let info = path
        .symlink_metadata()
        .map_err(|e| format!("{}: {e}", path.display()))?;
    #[cfg(windows)]
    let link = {
        use std::os::windows::fs::MetadataExt;
        info.file_attributes() & 0x400 != 0
    };
    #[cfg(not(windows))]
    let link = info.is_symlink();
    if link || (!info.is_file() && !info.is_dir()) {
        return Err(format!("expected a plain game file or folder at {}", path.display()).into());
    }
    Ok(info)
}

fn copy(src: &Path, root: &Path, local: &str) -> Result<()> {
    let dest = root.join(local);
    if !metadata(src)?.is_file() {
        return Err(format!("{} is not a file", src.display()).into());
    }
    fs::create_dir_all(dest.parent().ok_or("missing data directory")?)?;
    let mut output = fs::File::create_new(&dest).map_err(|e| format!("{}: {e}", dest.display()))?;
    std::io::copy(&mut fs::File::open(src)?, &mut output)?;
    Ok(())
}

// The manifest lists the actual bytes delivered. Recheck before any
// game code starts, including implicit assets such as the director.
fn inventory(root: &Path) -> Result<String> {
    if !metadata(root)?.is_dir() {
        return Err("missing data directory".into());
    }
    let mut stack = vec![root.to_path_buf()];
    let mut names = BTreeMap::new();
    let mut files = BTreeMap::new();
    let mut buf = vec![0u8; 65536];
    while let Some(dir) = stack.pop() {
        for file in fs::read_dir(dir)? {
            let path = file?.path();
            let key = name(path.strip_prefix(root)?)?;
            if let Some(other) = names.insert(key.to_lowercase(), key.clone()) {
                return Err(format!("game paths collide on Windows: {other} and {key}").into());
            }
            if metadata(&path)?.is_dir() {
                stack.push(path);
                continue;
            }
            let mut input = fs::File::open(&path)?;
            let mut sum = Fnv64::new();
            loop {
                let n = input.read(&mut buf)?;
                if n == 0 {
                    break;
                }
                sum.write(&buf[..n]);
            }
            files.insert(key, sum.finish());
        }
    }
    let mut text = String::new();
    for (key, sum) in files {
        writeln!(text, "{sum:016x} {key}")?;
    }
    Ok(text)
}

pub(super) fn string(path: &Path) -> Result<String> {
    Ok(path
        .to_str()
        .ok_or("game folder needs a Unicode path")?
        .to_owned())
}

/// Use the same values for staging and for a relocated executable.
pub(super) fn write(args: &Args, root: &Path) -> Result<String> {
    let path = args.file()?;
    if path.extension().is_none_or(|s| s != "world") {
        return Err("build needs a .world file".into());
    }
    let source = path.parent().ok_or("missing world directory")?;
    let mut settings = String::from("auteur 1\n");
    let filename = |p: &Path| name(Path::new(p.file_name().ok_or("missing game file name")?));
    writeln!(settings, "world world/{}", filename(&path)?)?;
    let files = if let Some(levels) = args.opt("levels").map(Path::new) {
        let manifest = Manifest::load(&path, levels)?;
        writeln!(settings, "levels world/{}", filename(levels)?)?;
        manifest.files()?
    } else {
        store::package::files(&path)?
    };
    for relative in files {
        let local = name(&relative)?;
        copy(&source.join(&relative), root, &format!("world/{local}"))?;
    }
    if let Some(file) = args.opt("cover") {
        if !file.ends_with(".png") {
            return Err("expected a cover file ending in .png".into());
        }
        copy(Path::new(file), root, "cover.png")?;
        settings.push_str("cover cover.png\n");
    }
    let default_keys = source.join("play.keys");
    if let Some(keys) = args
        .opt("keys")
        .map(Path::new)
        .or_else(|| default_keys.is_file().then_some(default_keys.as_path()))
    {
        copy(keys, root, "play.keys")?;
        settings.push_str("keys play.keys\n");
    }
    if let Some(file) = args.opt("timeline").map(Path::new) {
        copy(file, root, "story/show.timeline")?;
        settings.push_str("timeline story/show.timeline\n");
        let strings = file.with_extension("strings");
        if fs::read_to_string(file)?
            .lines()
            .any(|line| line.split_whitespace().next() == Some("subtitle"))
        {
            copy(&strings, root, "story/show.strings")?;
        }
    }
    if let Some(dialogue) = args.dialogue()? {
        copy(&dialogue.graph, root, "story/talk.dialogue")?;
        let text = dialogue
            .strings
            .unwrap_or_else(|| dialogue.graph.with_extension("strings"));
        copy(&text, root, "story/talk.strings")?;
        settings.push_str("dialogue story/talk.dialogue\n");
    }
    for option in ["view", "size", "render", "title"] {
        if let Some(value) = args.opt(option) {
            if value.chars().any(char::is_control) {
                return Err("invalid build option".into());
            }
            writeln!(settings, "{option} {value}")?;
        }
    }
    writeln!(settings, "files")?;
    settings.push_str(&inventory(root)?);
    Ok(settings)
}

pub(super) fn verify(root: &Path, manifest: &str) -> Result<Args> {
    let (settings, expected) = manifest
        .strip_prefix("auteur 1\n")
        .and_then(|s| s.split_once("files\n"))
        .ok_or("incompatible game manifest")?;
    let found = inventory(root)?;
    if found != expected {
        let first = found
            .lines()
            .zip(expected.lines())
            .take_while(|(a, b)| a == b)
            .count();
        let at = |s: &str| {
            s.lines()
                .nth(first)
                .and_then(|s| s.split_once(' '))
                .map(|(_, v)| v.to_owned())
                .unwrap_or_else(|| "(end)".to_owned())
        };
        return Err(format!(
            "missing, changed or unexpected game data: expected {}, found {}",
            at(expected),
            at(&found)
        )
        .into());
    }
    let mut args = Args::parse(&[])?;
    for line in settings.lines() {
        let (key, value) = line.split_once(' ').ok_or("malformed game setting")?;
        let resolve = || -> Result<String> {
            let path = PathBuf::from(value);
            if name(&path)? != value {
                return Err("invalid path in game manifest".into());
            }
            string(&root.join(path))
        };
        match key {
            "world" => args.positional.push(resolve()?),
            "keys" | "timeline" | "dialogue" | "levels" | "cover" => {
                args.options.push((key.into(), resolve()?))
            }
            "size" | "render" | "view" | "title" => args.options.push((key.into(), value.into())),
            _ => return Err(format!("unknown game setting {key}").into()),
        }
    }
    args.file()?;
    args.packaged = true;
    Ok(args)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn both_build_hosts_refuse_windows_device_and_parent_paths() {
        for bad in [
            "../other",
            "assets/../../escape",
            "/absolute",
            "Lpt3.jpg",
            "Con",
            "aux.recipe",
            "NUL.ts",
            "file.",
            "a/b:part",
            "a/final ",
            "dir/game?",
            "x|y",
            "x*y",
            "a>b",
            "a<b",
            "a\tb",
            "COM¹.gltf",
            "nul .tmp",
            "x/COM9",
            "PRN",
            "Clock/CONOUT$",
        ] {
            assert!(name(Path::new(bad)).is_err(), "{bad}");
        }
        assert_eq!(
            name(Path::new("démo/one two.glTF")).unwrap(),
            "démo/one two.glTF"
        );
    }
}
