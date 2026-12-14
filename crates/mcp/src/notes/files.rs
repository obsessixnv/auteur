//! All filenames come from the capture format. The manifest contains
//! fingerprints, never instructions about which files to open.

use super::MANIFEST;
use kernel::{Fnv64, Result};
use rmcp::serde_json::{self, Value};
use std::{
    fs::{self, File},
    io::{ErrorKind, Read, Write},
    path::{Path, PathBuf},
    sync::atomic::{AtomicU64, Ordering},
};

pub(super) fn digest(bytes: &[u8]) -> String {
    let mut hash = Fnv64::new();
    hash.write(bytes);
    format!("{:016x}", hash.finish())
}

fn directory(path: &Path) -> Result<bool> {
    match path.symlink_metadata() {
        Ok(meta) if meta.is_dir() && !meta.is_symlink() => Ok(true),
        Ok(_) => Err("expected a note directory, not a file or symbolic link".into()),
        Err(e) if e.kind() == ErrorKind::NotFound => Ok(false),
        Err(e) => Err(e.into()),
    }
}

pub(super) fn folder(root: &Path, create: bool) -> Result<Option<PathBuf>> {
    subfolder(root, "notes", create)
}

fn subfolder(root: &Path, name: &str, create: bool) -> Result<Option<PathBuf>> {
    let mut dir = root.to_path_buf();
    for name in ["review", name] {
        dir.push(name);
        if create {
            match fs::create_dir(&dir) {
                Ok(()) => (),
                Err(e) if e.kind() == ErrorKind::AlreadyExists => (),
                Err(e) => return Err(e.into()),
            }
        }
        if !directory(&dir)? {
            return Ok(None);
        }
    }
    Ok(Some(dir))
}

fn open(path: &Path) -> Result<File> {
    if !path.symlink_metadata()?.is_file() {
        return Err("expected a regular note file".into());
    }
    Ok(File::open(path)?)
}

// A capture's manifest contains only one short text, one world path and
// fixed-size fields. Snapshots can be far larger and are always streamed.
const MAX_MANIFEST: u64 = 65536;

pub(super) fn manifest(dir: &Path, id: &str) -> Result<Value> {
    if !directory(dir)? {
        return Err("missing note directory".into());
    }
    let mut bytes = Vec::new();
    open(&dir.join(MANIFEST))?
        .take(MAX_MANIFEST + 1)
        .read_to_end(&mut bytes)?;
    if bytes.len() as u64 > MAX_MANIFEST || digest(&bytes) != id {
        return Err("the note metadata has changed".into());
    }
    Ok(serde_json::from_slice(&bytes)?)
}

// Keep the manifest and its ID unchanged. The hint is disposable and only
// identifies the scope of a failed read. Bind it to this ID so a swap with
// another note cannot make a damaged capture disappear from its own world.
const HINTS: &str = "note-worlds";

fn hint_text(id: &str, fingerprint: &str) -> String {
    let check = digest(format!("{id} {fingerprint}").as_bytes());
    format!("{fingerprint} {check}\n")
}

pub(super) fn world_hint(root: &Path, id: &str) -> Result<String> {
    let folder = subfolder(root, HINTS, false)?.ok_or("missing note world fingerprints")?;
    let mut hint = String::new();
    // Two 16-digit hashes, a space and a newline, plus one byte to catch a suffix.
    open(&folder.join(id))?.take(35).read_to_string(&mut hint)?;
    let invalid = "invalid note world fingerprint";
    let (fingerprint, _) = hint.split_once(' ').ok_or(invalid)?;
    if !super::is_id(fingerprint) || hint_text(id, fingerprint) != hint {
        return Err(invalid.into());
    }
    Ok(fingerprint.into())
}

fn chunks(path: &Path, mut consume: impl FnMut(&[u8]) -> Result<()>) -> Result<()> {
    let mut file = open(path)?;
    let mut buf = [0; 65536];
    loop {
        let n = file.read(&mut buf)?;
        if n == 0 {
            return Ok(());
        }
        consume(&buf[..n])?;
    }
}

pub(super) fn verify(dir: &Path, name: &str, expected: &Value, keep: bool) -> Result<Vec<u8>> {
    let mut bytes = Vec::new();
    let mut hash = Fnv64::new();
    chunks(&dir.join(name), |chunk| {
        hash.write(chunk);
        if keep {
            bytes.extend_from_slice(chunk);
        }
        Ok(())
    })?;
    if *expected != format!("{:016x}", hash.finish()) {
        return Err(format!("the note evidence in {name} has changed").into());
    }
    Ok(bytes)
}

// Compare actual contents before deduplicating. A collision, a partial
// directory or changed evidence must never be treated as a successful save.
fn check_existing(dir: &Path, files: &[(&str, &[u8])]) -> Result<()> {
    for &(name, mut expected) in files {
        let conflict = "a note with this ID already exists with different evidence";
        chunks(&dir.join(name), |chunk| {
            expected = expected.strip_prefix(chunk).ok_or(conflict)?;
            Ok(())
        })?;
        if !expected.is_empty() {
            return Err(conflict.into());
        }
    }
    Ok(())
}

pub(super) fn publish(
    root: &Path,
    id: &str,
    world: &str,
    metadata: &[u8],
    evidence: [(&str, &[u8]); 3],
) -> Result<()> {
    if metadata.len() as u64 > MAX_MANIFEST {
        return Err("note metadata exceeds 64 KiB".into());
    }
    let folder = folder(root, true)?.ok_or("missing notes directory")?;
    let target = folder.join(id);
    let [picture, snapshot, inputs] = evidence;
    let files = [(MANIFEST, metadata), picture, snapshot, inputs];
    if directory(&target)? {
        return check_existing(&target, &files);
    }

    let hints = subfolder(root, HINTS, true)?.ok_or("missing note world directory")?;
    let hint = hints.join(id);
    let scope = hint_text(id, &digest(world.as_bytes()));
    let write_hint = match hint.symlink_metadata() {
        Ok(_) => {
            check_existing(&hints, &[(id, scope.as_bytes())])?;
            false
        }
        Err(e) if e.kind() == ErrorKind::NotFound => true,
        Err(e) => return Err(e.into()),
    };

    // Only the final directory name is visible to readers. A second writer
    // can publish the same pause first. Its nonempty directory wins.
    static NEXT: AtomicU64 = AtomicU64::new(0);
    let stage = loop {
        let n = NEXT.fetch_add(1, Ordering::Relaxed);
        let path = folder.join(format!(".pending-{}-{n}", std::process::id()));
        match fs::create_dir(&path) {
            Ok(()) => break path,
            Err(e) if e.kind() == ErrorKind::AlreadyExists => continue,
            Err(e) => return Err(e.into()),
        }
    };
    let result = (|| {
        let write = |name: &str, bytes: &[u8]| {
            let mut file = File::create_new(stage.join(name))?;
            file.write_all(bytes)?;
            file.sync_all()
        };
        for (name, bytes) in files {
            write(name, bytes)?;
        }
        // Make the complete hint visible first. An interrupted writer can
        // leave an orphan hint, which readers never enumerate.
        if write_hint {
            write("world", scope.as_bytes())?;
            fs::rename(stage.join("world"), hint)?;
        }
        fs::rename(&stage, &target)
    })();
    if let Err(e) = result {
        let _ = fs::remove_dir_all(&stage);
        if directory(&target)? {
            return check_existing(&target, &files);
        }
        return Err(e.into());
    }
    Ok(())
}
