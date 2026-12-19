//! Native input identity for the build script and the installed command.
//! The binary digest in a project's lock file remains the authority for replay.
use std::{fs, io, path::Path};

const FIXED: &[&str] = &[
    "Cargo.toml",
    "Cargo.lock",
    "rust-toolchain.toml",
    "review/page.html",
    "crates/cli/build.rs",
    "crates/cli/native.rs",
    "crates/script/api/engine.d.ts",
];

fn collect(dir: &Path, paths: &mut Vec<std::path::PathBuf>) -> io::Result<()> {
    for entry in fs::read_dir(dir)? {
        let entry = entry?;
        let kind = entry.file_type()?;
        let path = entry.path();
        if kind.is_dir() {
            collect(&path, paths)?;
        } else if kind.is_file()
            && matches!(
                path.extension().and_then(|s| s.to_str()),
                Some("rs" | "wgsl" | "js" | "mjs" | "strings" | "timeline")
            )
        {
            paths.push(path);
        }
    }
    Ok(())
}

/// Use repository-relative names, fixed ordering and LF endings on every host.
pub fn source(root: &Path) -> io::Result<String> {
    let mut files: Vec<_> = FIXED.iter().map(|name| root.join(name)).collect();
    for entry in fs::read_dir(root.join("crates"))? {
        let entry = entry?;
        if entry.file_type()?.is_dir() && entry.path().join("Cargo.toml").is_file() {
            files.push(entry.path().join("Cargo.toml"));
            collect(&entry.path().join("src"), &mut files)?;
        }
    }
    let mut inputs = files
        .iter()
        .map(|p| {
            let name = p
                .strip_prefix(root)
                .unwrap()
                .to_string_lossy()
                .replace('\\', "/");
            (name, p)
        })
        .collect::<Vec<_>>();
    inputs.sort_unstable_by(|a, b| a.0.cmp(&b.0));
    // FNV-1a is a change detector. Keep the two variable fields distinct.
    let mut id = 0xcbf29ce484222325_u64;
    for (name, path) in inputs {
        let text = fs::read_to_string(path)
            .map_err(|e| io::Error::new(e.kind(), format!("{name}: {e}")))?;
        for b in name
            .bytes()
            .chain([0])
            .chain(text.replace("\r\n", "\n").bytes())
            .chain([0])
        {
            id = (id ^ u64::from(b)).wrapping_mul(0x100000001b3);
        }
    }
    Ok(format!("{id:016x}"))
}
