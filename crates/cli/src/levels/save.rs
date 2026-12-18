//! Checkpoints are earned by replay. A save contains no world edits,
//! trusted score or caller-supplied snapshot. FNV detects file damage.
//! The replay, including the last checkpoint event, checks its meaning.
use super::Manifest;
use crate::Args;
use kernel::{Fnv64, InputLog, Result};
use std::{
    fs::{self, File, OpenOptions},
    io::{ErrorKind, Read, Write},
    path::{Path, PathBuf},
    thread::{self, JoinHandle},
};

pub(super) struct Slot {
    path: PathBuf,
    previous: Option<String>,
    game: u64,
}

/// During window play the only copy of a slot belongs either to the game
/// or to its writer. Never let a second checkpoint overtake the first one.
#[derive(Default)]
pub(crate) struct Progress {
    idle: Option<Slot>,
    pending: Option<JoinHandle<Result<Slot>>>,
    window: bool,
}

impl Progress {
    pub(super) fn new(slot: Option<Slot>) -> Self {
        Self {
            idle: slot,
            pending: None,
            window: false,
        }
    }

    pub(crate) fn play(&mut self) {
        self.window = true;
    }

    pub(crate) fn poll(&mut self) -> Result<()> {
        if self.pending.as_ref().is_some_and(JoinHandle::is_finished) {
            self.finish()?;
        }
        Ok(())
    }

    pub(crate) fn finish(&mut self) -> Result<()> {
        if let Some(task) = self.pending.take() {
            self.idle = Some(task.join().map_err(|_| "progress writer panicked")??);
        }
        Ok(())
    }

    pub(super) fn commit(&mut self, r: Record<'_>) -> Result<()> {
        self.finish()?;
        if !self.window {
            if let Some(slot) = &mut self.idle {
                slot.commit(r)?;
            }
        } else if let Some(mut slot) = self.idle.take() {
            // Freeze the exact bytes while this tick's inputs are still
            // borrowed. Only filesystem work crosses the thread boundary.
            let data = slot.encode(r);
            let tick = r.tick;
            self.pending = Some(thread::Builder::new().name("checkpoint".into()).spawn(
                move || {
                    slot.publish(tick, data)?;
                    Ok(slot)
                },
            )?);
        }
        Ok(())
    }
}

impl Drop for Progress {
    fn drop(&mut self) {
        // Also join on exceptional paths, including a panic during drawing.
        let _ = self.finish();
    }
}

pub(super) struct Resume {
    pub tick: u64,
    pub inputs: InputLog,
    pub proof: Vec<u64>,
}

#[derive(Clone, Copy)]
pub(super) struct Record<'a> {
    pub tick: u64,
    pub level: &'a str,
    pub local: u64,
    pub state: u64,
    pub event: &'a str,
    pub evidence: &'a str,
    pub inputs: &'a str,
}

fn checksum(bytes: &[u8]) -> u64 {
    let mut h = Fnv64::new();
    h.write(bytes);
    h.finish()
}

fn directory(path: &Path) -> Result<PathBuf> {
    let parent = path.parent().ok_or("progress needs a file name")?;
    let folder = if parent.as_os_str().is_empty() {
        Path::new(".")
    } else {
        parent
    };
    folder
        .canonicalize()
        .map_err(|e| format!("progress directory {}: {e}", folder.display()).into())
}

fn output(path: &Path) -> Result<PathBuf> {
    Ok(directory(path)?.join(path.file_name().ok_or("progress needs a file name")?))
}

fn plain(path: &Path) -> Result<bool> {
    let meta = match path.symlink_metadata() {
        Ok(meta) => meta,
        Err(e) if e.kind() == ErrorKind::NotFound => return Ok(false),
        Err(e) => return Err(e.into()),
    };
    #[cfg(windows)]
    let link = {
        use std::os::windows::fs::MetadataExt;
        meta.file_attributes() & 0x400 != 0
    };
    #[cfg(not(windows))]
    let link = meta.is_symlink();
    if link || !meta.is_file() {
        return Err(format!("progress must be a regular file: {}", path.display()).into());
    }
    Ok(true)
}

// Fingerprint file names relative to the project root and the exact
// bytes loaded by the package importer. Absolute installation paths
// and the native runner do not belong to a game.
fn identity(root: &Path, map: &Manifest, revision: u64) -> Result<u64> {
    let mut hash = Fnv64::new();
    hash.write_u64(revision);
    let mut paths = Vec::new();
    for file in map.files()? {
        let local = file
            .to_str()
            .ok_or("level assets need Unicode paths")?
            .replace('\\', "/");
        paths.push((local, root.join(file)));
    }
    paths.sort_unstable_by(|a, b| a.0.cmp(&b.0));
    let mut chunk = vec![0u8; 65536];
    for (name, file) in paths {
        hash.write_u64(name.len() as u64);
        hash.write(name.as_bytes());
        let mut f = File::open(&file)?;
        hash.write_u64(f.metadata()?.len());
        loop {
            let n = f.read(&mut chunk)?;
            if n == 0 {
                break;
            }
            hash.write(&chunk[..n]);
        }
    }
    Ok(hash.finish())
}

fn field<'a>(rows: &mut std::str::Lines<'a>, key: &str) -> Result<&'a str> {
    rows.next()
        .and_then(|line| line.strip_prefix(key))
        .ok_or_else(|| format!("progress missing {key}").into())
}

fn parse(text: &str, game: u64) -> Result<Resume> {
    let damaged = "progress is incomplete or damaged";
    let tail = text.strip_suffix("progress.complete\n").ok_or(damaged)?;
    let (body, digest) = tail.rsplit_once("checksum ").ok_or(damaged)?;
    if digest != format!("{:016x}\n", checksum(body.as_bytes())) {
        return Err(damaged.into());
    }
    let (header, inputs) = body.split_once("\ninputs\n").ok_or(damaged)?;
    let mut lines = header.lines();
    if lines.next() != Some("auteur-progress 1") {
        return Err("unknown progress format".into());
    }
    if field(&mut lines, "game ")? != format!("{game:016x}") {
        return Err("progress belongs to a different game or revision".into());
    }
    let tick: u64 = field(&mut lines, "tick ")?.parse()?;
    // The remaining fields describe what the player reached. Replay
    // will require an exact canonical record, including each one.
    for key in ["level ", "local ", "state ", "event "] {
        field(&mut lines, key)?;
    }
    let proof = field(&mut lines, "proof")?
        .split_whitespace()
        .map(|w| u64::from_str_radix(w, 16))
        .collect::<std::result::Result<Vec<_>, _>>()?;
    if tick == 0
        || proof.len() as u64 != tick / u64::from(kernel::TICKS_PER_SECOND)
        || lines.next().is_some()
    {
        return Err(damaged.into());
    }
    Ok(Resume {
        tick,
        proof,
        inputs: InputLog::parse(inputs)?,
    })
}

impl Slot {
    pub fn open(
        args: &Args,
        map: &Manifest,
        revision: u64,
    ) -> Result<(Option<Self>, Option<Resume>)> {
        let Some(value) = args.opt("progress") else {
            return Ok((None, None));
        };
        if args.opt("from").is_some() {
            return Err("choose --progress to resume or --from to seek the original run".into());
        }
        let argument = Path::new(value);
        super::require_file_argument(argument)?;
        let path = output(argument)?;
        let root = args.file()?;
        let root = root.parent().ok_or("missing game directory")?;
        let game = identity(root, map, revision)?;
        let previous = if plain(&path)? {
            // An output using another name for the same inode could
            // truncate this save before the first checkpoint.
            #[cfg(unix)]
            {
                use std::os::unix::fs::MetadataExt;
                if fs::metadata(&path)?.nlink() != 1 {
                    return Err("progress must not have hard links".into());
                }
            }
            Some(fs::read_to_string(&path)?)
        } else {
            None
        };
        let resume = previous
            .as_deref()
            .map(|text| parse(text, game))
            .transpose()?;
        // Never truncate the save by opening a second output at its path.
        for key in [
            "inputs",
            "hashes",
            "record",
            "trace",
            "out",
            "note-frames",
            "rehearse-notes",
            "keys",
        ] {
            if let Some(other) = args.opt(key) {
                let other = Path::new(other);
                let resolved = match other.canonicalize() {
                    Ok(found) => found,
                    // A dangling symlink can become a valid alias as soon
                    // as the first checkpoint creates the target.
                    Err(e) if other.symlink_metadata().is_ok() => {
                        return Err(format!("cannot resolve --{key} beside --progress: {e}").into());
                    }
                    Err(_) => output(other)?,
                };
                let same = resolved == path
                    || (cfg!(windows)
                        && resolved
                            .to_string_lossy()
                            .eq_ignore_ascii_case(&path.to_string_lossy()));
                if same || (matches!(key, "out" | "note-frames") && path.starts_with(resolved)) {
                    return Err(format!("--{key} overlaps --progress").into());
                }
            }
        }
        Ok((
            Some(Self {
                path,
                previous,
                game,
            }),
            resume,
        ))
    }

    fn encode(&self, r: Record<'_>) -> String {
        let mut body = format!(
            "auteur-progress 1\ngame {:016x}\ntick {}\nlevel {}\nlocal {}\nstate {:016x}\nevent {}\nproof{}\ninputs\n{}",
            self.game, r.tick, r.level, r.local, r.state, r.event, r.evidence, r.inputs
        );
        body += &format!(
            "checksum {:016x}\nprogress.complete\n",
            checksum(body.as_bytes())
        );
        body
    }

    pub fn verify(&self, r: Record<'_>) -> Result<()> {
        if r.event.is_empty() || self.previous.as_deref() != Some(&self.encode(r)) {
            return Err("progress does not replay to the recorded checkpoint".into());
        }
        Ok(())
    }

    pub fn commit(&mut self, r: Record<'_>) -> Result<()> {
        self.publish(r.tick, self.encode(r))
    }

    fn staging(&self, tick: u64) -> PathBuf {
        // Two windows can reach the same tick in the same directory.
        // Keep a bounded staging name even for a long or non-UTF8 slot.
        let name = self.path.file_name().unwrap_or_default();
        let slot = checksum(name.as_encoded_bytes());
        self.path.with_file_name(format!(
            ".auteur-{}-{tick}-{slot:016x}.saving",
            std::process::id()
        ))
    }

    fn publish(&mut self, tick: u64, data: String) -> Result<()> {
        // Keep the staging file on the same volume. Only an existing
        // checkpoint we successfully replayed may be replaced.
        let scratch = self.staging(tick);
        if scratch == self.path {
            return Err("invalid progress staging name".into());
        }
        let mut tmp = File::create_new(&scratch)?;
        let result = (|| -> Result<()> {
            tmp.write_all(data.as_bytes())?;
            tmp.sync_all()?;
            drop(tmp);
            if let Some(expected) = &self.previous {
                if !plain(&self.path)? {
                    return Err("progress file disappeared".into());
                }
                let mut current = OpenOptions::new().read(true).write(true).open(&self.path)?;
                current
                    .try_lock()
                    .map_err(|e| format!("progress is in use: {e}"))?;
                let mut existing = String::new();
                current.read_to_string(&mut existing)?;
                #[cfg(unix)]
                {
                    use std::os::unix::fs::MetadataExt;
                    let named = fs::symlink_metadata(&self.path)?;
                    let locked = current.metadata()?;
                    if named.ino() != locked.ino() || named.dev() != locked.dev() {
                        return Err("progress changed in another session".into());
                    }
                }
                if &existing != expected
                    || !plain(&self.path)?
                    || fs::metadata(&self.path)?.len() != existing.len() as u64
                {
                    return Err("progress changed in another session".into());
                }
                fs::rename(&scratch, &self.path)?;
            } else {
                // Atomic creation without clobbering a new file.
                fs::hard_link(&scratch, &self.path)?;
            }
            Ok(())
        })();
        let _ = fs::remove_file(&scratch);
        result.map_err(|e| format!("cannot save progress {}: {e}", self.path.display()))?;
        self.previous = Some(data);
        Ok(())
    }
}

#[cfg(test)]
mod tests;
