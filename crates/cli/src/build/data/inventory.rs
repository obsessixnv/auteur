//! Check the bytes delivered before starting any game code, including
//! implicit assets such as the director. Only independent files overlap.
use super::{metadata, name};
use kernel::{Fnv64, Result};
use std::{
    collections::BTreeMap,
    fmt::Write,
    fs,
    io::Read,
    path::{Path, PathBuf},
    sync::Mutex,
    thread,
};

struct Entry {
    name: String,
    path: PathBuf,
    bytes: u64,
    sum: Option<Result<u64>>,
}

fn file_sum(path: &Path, buf: &mut [u8]) -> Result<u64> {
    // Recheck the file when its turn arrives, including jobs that sat
    // in the queue while we visited the remaining directories.
    if !metadata(path)?.is_file() {
        return Err(format!("expected a plain game file at {}", path.display()).into());
    }
    let mut input = fs::File::open(path)?;
    let mut sum = Fnv64::new();
    loop {
        let n = input.read(buf)?;
        if n == 0 {
            return Ok(sum.finish());
        }
        sum.write(&buf[..n]);
    }
}

fn read_files(files: &mut [Entry], workers: usize) {
    // Start the large files first. Each worker uses a single buffer.
    files.sort_unstable_by_key(|file| std::cmp::Reverse(file.bytes));
    let jobs = Mutex::new(files.iter_mut());
    let work = || {
        let mut buf = vec![0u8; 65536];
        loop {
            let Some(job) = jobs.lock().unwrap().next() else {
                return;
            };
            job.sum = Some(file_sum(&job.path, &mut buf));
        }
    };
    thread::scope(|scope| {
        for _ in 1..workers {
            if thread::Builder::new().spawn_scoped(scope, work).is_err() {
                break;
            }
        }
        work();
    });
}

fn collect(root: &Path) -> Result<Vec<Entry>> {
    if !metadata(root)?.is_dir() {
        return Err("missing data directory".into());
    }
    let mut stack = vec![root.to_path_buf()];
    let mut names = BTreeMap::new();
    let mut files = Vec::new();
    while let Some(dir) = stack.pop() {
        for file in fs::read_dir(dir)? {
            let path = file?.path();
            let key = name(path.strip_prefix(root)?)?;
            if let Some(other) = names.insert(key.to_lowercase(), key.clone()) {
                return Err(format!("game paths collide on Windows: {other} and {key}").into());
            }
            let info = metadata(&path)?;
            if info.is_dir() {
                stack.push(path);
                continue;
            }
            files.push(Entry {
                name: key,
                path,
                bytes: info.len(),
                sum: None,
            });
        }
    }
    Ok(files)
}

pub(super) fn scan(root: &Path) -> Result<String> {
    let files = collect(root)?;
    let total = files.iter().fold(0u64, |n, f| n.saturating_add(f.bytes));
    let workers = if files.len() >= 8 && total >= 16 * 1024 * 1024 {
        thread::available_parallelism().map_or(1, |n| n.get().min(8))
    } else {
        1
    };
    finish(files, workers)
}

fn finish(mut files: Vec<Entry>, workers: usize) -> Result<String> {
    read_files(&mut files, workers);
    // Match the existing manifest's path order, even on a read error.
    files.sort_unstable_by(|a, b| a.name.cmp(&b.name));
    let mut text = String::new();
    for file in files {
        let sum = file.sum.expect("caller participates in each inventory")?;
        writeln!(text, "{sum:016x} {}", file.name)?;
    }
    Ok(text)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::build::Stage;

    fn scratch(test: &str) -> Stage {
        let path =
            std::env::temp_dir().join(format!("auteur-inventory-{}-{test}", std::process::id()));
        fs::create_dir(&path).unwrap();
        Stage(path)
    }

    #[test]
    fn readers_agree_with_the_serial_game_manifest() -> Result<()> {
        let root = scratch("order");
        fs::create_dir(root.0.join("art"))?;
        let mut expected = BTreeMap::new();
        for (i, bytes) in [0, 1, 65_535, 65_536, 65_537, 2, 16_777_216, 57, 1]
            .into_iter()
            .enumerate()
        {
            let path = format!("art/Fête {}.bin", 99 - i);
            let pixels = vec![i as u8; bytes];
            fs::write(root.0.join(&path), &pixels)?;
            let mut checksum = Fnv64::new();
            checksum.write(&pixels);
            expected.insert(path, checksum.finish());
        }
        let expected = expected
            .into_iter()
            .map(|(key, value)| format!("{value:016x} {key}\n"))
            .collect::<String>();
        for n in [1, 2, 8] {
            assert_eq!(finish(collect(&root.0)?, n)?, expected);
        }
        assert_eq!(scan(&root.0)?, expected);
        let manifest = format!("auteur 1\nworld game.world\nfiles\n{expected}");
        let changed = || {
            super::super::verify(&root.0, &manifest)
                .err()
                .is_some_and(|err| {
                    err.to_string()
                        .contains("missing, changed or unexpected game data")
                })
        };
        let target = root.0.join("art/Fête 99.bin");
        fs::remove_file(&target)?;
        assert!(changed());
        fs::write(&target, b"extra")?;
        assert!(changed());
        fs::write(&target, b"")?;
        assert_eq!(scan(&root.0)?, expected);
        fs::write(root.0.join("unexpected.txt"), b"")?;
        assert!(changed());
        Ok(())
    }

    #[test]
    fn a_queued_file_cannot_become_a_directory_or_link() -> Result<()> {
        let root = scratch("deferred");
        let target = root.0.join("a");
        fs::write(&target, b"first")?;
        fs::write(root.0.join("b"), b"second")?;
        let files = collect(&root.0)?;
        fs::remove_file(&target)?;
        fs::create_dir(&target)?;
        assert!(
            finish(files, 2)
                .unwrap_err()
                .to_string()
                .contains("plain game file")
        );
        #[cfg(unix)]
        {
            fs::remove_dir(&target)?;
            fs::write(&target, b"first")?;
            let files = collect(&root.0)?;
            fs::remove_file(&target)?;
            std::os::unix::fs::symlink("b", &target)?;
            assert!(
                finish(files, 2)
                    .unwrap_err()
                    .to_string()
                    .contains("plain game file")
            );
            assert!(scan(&root.0).is_err());
        }
        Ok(())
    }
}
