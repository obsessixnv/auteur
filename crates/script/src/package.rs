//! Rule compilation for a native game. The running executable is trusted
//! just like any other native program. The checksum detects damaged copies.
//! Only the executable itself can supply prechecked code. A normal project
//! always goes through TypeScript and the parser before V8 sees its code.

use crate::{RuleDir, Rules, check, compile};
use kernel::{Fnv64, Result};
use std::{
    fs::{File, OpenOptions},
    io::{Read, Seek, SeekFrom, Write},
    path::Path,
    sync::OnceLock,
};

#[cfg(test)]
mod tests;

/// Bump this when the layout or the contract between checker and player changes.
pub const ABI: &[u8] = b"AUTEUR|sealed-rules|v1|f43478c10c45";
const LIMIT: usize = 64 * 1024 * 1024;
const MAX_FILES: usize = 4096;
const START: &[u8; 16] = b"Auteur/Program/1";
const END: &[u8; 16] = b"Auteur/EndRules!";
const FOOTER: usize = START.len() + 16 + END.len();

/// Only the build gate can construct a program. Keep the same ordered
/// sources for both native targets, including helpers shared by rules.
pub struct Program {
    bytes: Vec<u8>,
    active: bool,
}

fn field(data: &mut Vec<u8>, value: &[u8]) -> Result<()> {
    if data.len() + 4 + value.len() > LIMIT {
        return Err("game manifest and rules exceed 64 MiB".into());
    }
    data.extend_from_slice(&(value.len() as u32).to_le_bytes());
    data.extend_from_slice(value);
    Ok(())
}

/// Compile and inspect the exact code that will run. Fail on the same
/// registration and sealing errors as a newly loaded authoring context.
pub fn freeze(dir: Option<&Path>, work: &Path) -> Result<Program> {
    let files = match dir {
        Some(dir) => compile(dir, work)?,
        None => Vec::new(),
    };
    if files.len() > MAX_FILES {
        return Err("a game can have at most 4096 rule files".into());
    }
    let bindings = check::bindings(&files)?;
    let rules = Rules::checked(&files, &bindings)?;
    let mut bytes = Vec::new();
    // Preserve this byte sequence verbatim for the native runner check,
    // even when a release build inlines and vectorises constant copies.
    bytes.extend_from_slice(std::hint::black_box(ABI));
    bytes.extend_from_slice(&(files.len() as u32).to_le_bytes());
    for (name, js) in files {
        field(&mut bytes, name.as_bytes())?;
        field(&mut bytes, js.as_bytes())?;
    }
    field(&mut bytes, bindings.as_bytes())?;
    Ok(Program {
        bytes,
        active: !rules.names().is_empty(),
    })
}

fn checksum(payload: &[u8]) -> u64 {
    let mut sum = Fnv64::new();
    sum.write(payload);
    sum.finish()
}

impl Program {
    /// True for a registered callback, independent of helper count.
    pub fn has_rules(&self) -> bool {
        self.active
    }

    /// Append to a private, already copied native runner. The caller
    /// installs this copy only after the whole build succeeds.
    pub fn append(&self, exe: &Path, manifest: &[u8]) -> Result<()> {
        let mut file = OpenOptions::new().read(true).append(true).open(exe)?;
        self.append_to(&mut file, manifest)
    }

    /// Seal the fresh copy on its original read/write handle. A scanner
    /// can take a sharing lock on a closed executable before we reopen it.
    pub fn append_to(&self, file: &mut File, manifest: &[u8]) -> Result<()> {
        if file.metadata()?.len() == 0 {
            return Err("game executable is empty".into());
        }
        if read(file)?.is_some() {
            return Err("this executable already contains a game".into());
        }
        let mut payload = self.bytes.clone();
        field(&mut payload, manifest)?;
        file.seek(SeekFrom::End(0))?;
        file.write_all(&payload)?;
        file.write_all(START)?;
        file.write_all(&(payload.len() as u64).to_le_bytes())?;
        file.write_all(&checksum(&payload).to_le_bytes())?;
        file.write_all(END)?;
        file.sync_all()?;
        Ok(())
    }
}

struct Game {
    files: Vec<(String, String)>,
    bindings: String,
    manifest: Vec<u8>,
}

fn number(input: &mut &[u8]) -> Result<usize> {
    let (n, rest) = input.split_first_chunk().ok_or("short game field")?;
    *input = rest;
    Ok(u32::from_le_bytes(*n) as usize)
}

fn take<'a>(input: &mut &'a [u8]) -> Result<&'a [u8]> {
    let n = number(input)?;
    Ok(input.split_off(..n).ok_or("truncated game field")?)
}

fn text(input: &mut &[u8]) -> Result<String> {
    Ok(std::str::from_utf8(take(input)?)?.to_owned())
}

fn decode(data: &[u8]) -> Result<Game> {
    let mut input = data.strip_prefix(ABI).ok_or("incompatible game program")?;
    let n = number(&mut input)?;
    if n > MAX_FILES {
        return Err("invalid game rule count".into());
    }
    let mut files = Vec::with_capacity(n);
    for _ in 0..n {
        files.push((text(&mut input)?, text(&mut input)?));
    }
    let bindings = text(&mut input)?;
    let manifest = take(&mut input)?.to_vec();
    if !input.is_empty() {
        return Err("unexpected bytes after game manifest".into());
    }
    Ok(Game {
        files,
        bindings,
        manifest,
    })
}

// [runner][ABI, count, (name, js)*, bindings, manifest][START, length, sum, END]
// Both length and checksum are little-endian u64. Variable fields use u32
// lengths. The ordinary eng command need only inspect its last 48 bytes.
fn read(file: &mut (impl Read + Seek)) -> Result<Option<Game>> {
    let total = file.seek(SeekFrom::End(0))?;
    if total < FOOTER as u64 {
        return Ok(None);
    }
    file.seek(SeekFrom::End(-(FOOTER as i64)))?;
    let mut footer = [0; FOOTER];
    file.read_exact(&mut footer)?;
    if !footer.starts_with(START) && !footer.ends_with(END) {
        if footer.windows(START.len()).any(|w| w == START || w == END) {
            return Err("displaced game footer".into());
        }
        return Ok(None);
    }
    if !footer.starts_with(START) || !footer.ends_with(END) {
        return Err("damaged game footer".into());
    }
    let len = u64::from_le_bytes(footer[16..24].try_into().unwrap());
    let expected = u64::from_le_bytes(footer[24..32].try_into().unwrap());
    if len > LIMIT as u64 || len >= total - FOOTER as u64 {
        return Err("invalid game program length".into());
    }
    file.seek(SeekFrom::Start(total - FOOTER as u64 - len))?;
    let mut payload = vec![0; len as usize];
    file.read_exact(&mut payload)?;
    if checksum(&payload) != expected {
        return Err("damaged game program or manifest".into());
    }
    decode(&payload).map(Some)
}

// Keep the manifest and program paired across sessions and lookups,
// even if the install directory is moved while the game is open.
fn game() -> Result<Option<&'static Game>> {
    static IMAGE: OnceLock<std::result::Result<Option<Game>, String>> = OnceLock::new();
    IMAGE
        .get_or_init(|| {
            let open = || -> Result<Option<Game>> {
                let path = std::env::current_exe()?;
                read(&mut File::open(path)?)
            };
            open().map_err(|e| e.to_string())
        })
        .as_ref()
        .map(Option::as_ref)
        .map_err(|e| e.clone().into())
}

/// A plain authoring executable has no manifest.
pub fn manifest() -> Result<Option<Vec<u8>>> {
    Ok(game()?.map(|g| g.manifest.clone()))
}

/// Start an independent, sealed V8 context with the original watchdog.
/// No entry point accepts a path or buffer of unchecked JavaScript.
pub fn embedded_rules() -> Result<RuleDir> {
    let g = game()?.ok_or("this executable has no embedded game")?;
    Ok(RuleDir::embedded(Rules::checked(&g.files, &g.bindings)?))
}
