//! Local assets are resolved relative to their owner. Only descendants of
//! that directory are readable, including when a path crosses a symlink.
use kernel::Result;
use std::{
    io::Read,
    path::{Component, Path},
};

pub fn bytes(base: &Path, name: &Path, limit: u64) -> Result<Vec<u8>> {
    if name
        .components()
        .any(|c| !matches!(c, Component::Normal(_) | Component::CurDir))
        || name.to_string_lossy().contains(':')
    {
        return Err(format!(
            "expected a local relative asset path, got {}",
            name.display()
        )
        .into());
    }
    crate::package::asset(base, name)?;
    let dir = if base.as_os_str().is_empty() {
        Path::new(".")
    } else {
        base
    };
    let file = dir.join(name);
    let at = file
        .canonicalize()
        .map_err(|e| format!("cannot open {}: {e}", file.display()))?;
    if !at.starts_with(dir.canonicalize()?) || !at.is_file() {
        return Err(format!(
            "asset {} must be a file inside {}",
            name.display(),
            dir.display()
        )
        .into());
    }
    let mut bytes = Vec::new();
    std::fs::File::open(at)?
        .take(limit + 1)
        .read_to_end(&mut bytes)?;
    if bytes.len() as u64 > limit {
        return Err(format!("{} exceeds {limit} bytes", name.display()).into());
    }
    Ok(bytes)
}
