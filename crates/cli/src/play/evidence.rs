//! Hash simulation pictures, including the reconstructed seek or save prefix.
//! A displayed frame can span several ticks or none at all.
use crate::Args;
use kernel::Result;
use std::{
    fs::File,
    io::{BufWriter, Write},
    path::PathBuf,
};

pub(super) struct Hashes(Option<Vec<u64>>);

fn destination(name: &str) -> Result<PathBuf> {
    let path = std::path::absolute(name)?;
    let parent = path.parent().ok_or("expected an output file")?;
    Ok(parent
        .canonicalize()?
        .join(path.file_name().ok_or("expected an output file")?))
}

impl Hashes {
    pub fn new(args: &Args) -> Result<Self> {
        if args.opt("hashes").is_none() {
            return Ok(Self(None));
        }
        args.unique()?;
        args.req("record")?;
        let mut paths: Vec<(&str, PathBuf)> = Vec::new();
        for key in ["record", "hashes", "trace", "note-frames"] {
            let Some(name) = args.opt(key) else { continue };
            let path = destination(name)?;
            if name.ends_with(['/', '\\', '.']) || path.symlink_metadata().is_ok() {
                return Err(format!("give --{key} a new path, got {name}").into());
            }
            for (other, output) in &paths {
                if output == &path
                    || (cfg!(windows)
                        && output
                            .to_string_lossy()
                            .eq_ignore_ascii_case(&path.to_string_lossy()))
                {
                    return Err(format!("--{key} overlaps --{other}").into());
                }
            }
            paths.push((key, path));
        }
        Ok(Self(Some(Vec::new())))
    }

    pub fn push(&mut self, hash: impl FnOnce() -> u64) {
        if let Some(hashes) = &mut self.0 {
            hashes.push(hash());
        }
    }

    pub fn record(&self, path: &str, text: &str) -> Result<()> {
        if self.0.is_none() {
            return crate::write_file(path, text);
        }
        File::create_new(path)
            .and_then(|mut file| file.write_all(text.as_bytes()))
            .map_err(|e| format!("cannot write {path}: {e}").into())
    }

    // Only publish hashes after a successful window and input recording.
    pub fn write(&self, args: &Args, tick: u64, last: u64) -> Result<()> {
        if let Some(hashes) = &self.0 {
            if (hashes.len() as u64).checked_sub(1) != Some(tick) || hashes.last() != Some(&last) {
                return Err("incomplete play hashes".into());
            }
            let path = args.req("hashes")?;
            let file = File::create_new(path).map_err(|e| format!("cannot write {path}: {e}"))?;
            let mut out = BufWriter::new(file);
            for (picture, hash) in hashes.iter().enumerate() {
                writeln!(out, "{picture} {hash:016x}")?;
            }
            out.flush()?;
        }
        Ok(())
    }
}
