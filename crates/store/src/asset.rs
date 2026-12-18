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
    let invalid = || {
        format!(
            "asset {} must be a file inside {}",
            name.display(),
            dir.display()
        )
    };
    if !at.starts_with(dir.canonicalize()?) {
        return Err(invalid().into());
    }
    let meta = at
        .metadata()
        .ok()
        .filter(|m| m.is_file())
        .ok_or_else(invalid)?;
    // Reserve room for the EOF probe when reading large maps in parallel.
    // Metadata is only a hint. Keep the byte limit on the read itself.
    let mut bytes = Vec::with_capacity((meta.len().min(limit) + 1) as usize);
    std::fs::File::open(at)?
        .take(limit + 1)
        .read_to_end(&mut bytes)?;
    if bytes.len() as u64 > limit {
        return Err(format!("{} exceeds {limit} bytes", name.display()).into());
    }
    Ok(bytes)
}
