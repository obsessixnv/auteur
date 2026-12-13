//! Decode through the same local FFmpeg installation that assembles films.
//! Do not let an extension select a playlist or network protocol.
use judges::look::{self, BYTES, Frame};
use kernel::{Fnv64, Result};
use std::{
    fs::{self, File},
    io::Read,
    path::{Path, PathBuf},
    process::{Command, Stdio},
};

pub(super) fn image(p: &Path) -> bool {
    p.extension().and_then(|e| e.to_str()).is_some_and(|s| {
        ["png", "jpeg", "jpg"]
            .iter()
            .any(|e| s.eq_ignore_ascii_case(e))
    })
}

fn regular(p: &Path) -> Result<()> {
    if !fs::symlink_metadata(p).is_ok_and(|m| m.file_type().is_file()) {
        return Err(format!("expected a local regular file at {}", p.display()).into());
    }
    Ok(())
}

pub(super) fn photos(p: &Path) -> Result<Vec<PathBuf>> {
    let mut list = Vec::new();
    for f in fs::read_dir(p)? {
        let path = f?.path();
        if image(&path) {
            regular(&path)?;
            list.push(path);
        }
    }
    list.sort();
    Ok(list)
}

fn ticks(dir: &Path) -> Result<Vec<(usize, PathBuf)>> {
    let mut frames = Vec::new();
    for entry in fs::read_dir(dir)? {
        let path = entry?.path();
        let name = path.file_name().unwrap_or_default().to_string_lossy();
        if !name.starts_with("tick_") || !name.ends_with(".png") {
            continue;
        }
        regular(&path)?;
        let n = name[5..name.len() - 4]
            .parse::<usize>()
            .map_err(|_| format!("bad frame name {name}"))?;
        if format!("tick_{n:06}.png") != name {
            return Err(format!("bad frame name {name}").into());
        }
        frames.push((n, path));
    }
    frames.sort_by_key(|r| r.0);
    if frames.is_empty() {
        return Err(format!("no numbered PNG frames in {}", dir.display()).into());
    }
    for pair in frames.windows(2) {
        if pair[1].0 != pair[0].0.saturating_add(1) {
            return Err(
                format!("missing film frame between {} and {}", pair[0].0, pair[1].0).into(),
            );
        }
    }
    Ok(frames)
}

fn hash_file(p: &Path, hash: &mut Fnv64) -> Result<()> {
    let mut f = File::open(p)?;
    hash.write_u64(f.metadata()?.len());
    let mut buf = vec![0; 65536];
    loop {
        let n = f.read(&mut buf)?;
        if n == 0 {
            break;
        }
        hash.write(&buf[..n]);
    }
    Ok(())
}

pub(super) struct Frames {
    pub first: usize,
    pub step: &'static str,
    pub all: Vec<Frame>,
}

pub(super) fn decode(path: &Path, hash: &mut Fnv64) -> Result<Frames> {
    let mut decoder = Command::new("ffmpeg");
    decoder
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::inherit())
        .args([
            "-v",
            "error",
            "-xerror",
            "-nostdin",
            "-threads",
            "2",
            "-filter_threads",
            "1",
            "-protocol_whitelist",
            "file",
        ]);
    let (first, expected, step) = if path.is_dir() {
        let list = ticks(path)?;
        let first = list[0].0;
        hash.write(b"ticks");
        hash.write_u64(first as u64);
        for (_, file) in &list {
            hash_file(file, hash)?;
        }
        decoder.current_dir(path).args([
            "-f",
            "image2",
            "-c:v",
            "png",
            "-start_number",
            &first.to_string(),
            "-start_number_range",
            "1",
            "-i",
            "tick_%06d.png",
        ]);
        (first, Some(list.len()), "tick")
    } else {
        regular(path)?;
        let full = path.canonicalize()?;
        hash_file(&full, hash)?;
        if image(path) {
            let png = full
                .extension()
                .is_some_and(|s| s.eq_ignore_ascii_case("png"));
            decoder
                .args([
                    "-f",
                    "image2",
                    "-c:v",
                    if png { "png" } else { "mjpeg" },
                    "-pattern_type",
                    "none",
                    "-i",
                ])
                .arg(&full)
                .args(["-frames:v", "1"]);
            (0, Some(1), "frame")
        } else if full
            .extension()
            .is_some_and(|s| s.eq_ignore_ascii_case("mp4"))
        {
            decoder
                .args(["-f", "mov", "-enable_drefs", "0", "-i"])
                .arg(&full);
            (0, None, "frame")
        } else {
            return Err(
                "give an MP4, a local PNG or JPEG, or a directory of numbered film PNGs".into(),
            );
        }
    };
    let scale = format!("scale={}:{}:flags=area", look::WIDTH, look::HEIGHT);
    let mut child = decoder
        .args([
            "-map",
            "0:v:0",
            "-an",
            "-sn",
            "-dn",
            "-vf",
            &scale,
            "-fps_mode",
            "passthrough",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "pipe:1",
        ])
        .spawn()
        .map_err(|e| format!("cannot run ffmpeg to read {}: {e}", path.display()))?;
    let result = (|| -> Result<_> {
        let mut reader = child.stdout.take().ok_or("ffmpeg gave no output")?;
        let mut all = vec![];
        let mut pixels = vec![0; BYTES];
        while reader.read(&mut pixels[..1])? != 0 {
            reader
                .read_exact(&mut pixels[1..])
                .map_err(|e| format!("incomplete decoded frame {}: {e}", first + all.len()))?;
            hash.write(&pixels);
            all.push(look::measure(&pixels)?);
        }
        Ok(all)
    })();
    if result.is_err() {
        let _ = child.kill();
    }
    let status = child.wait()?;
    let all = result?;
    if !status.success() || all.is_empty() || expected.is_some_and(|e| e != all.len()) {
        return Err(format!(
            "could not decode all frames of {} ({status}, read {}, expected {expected:?})",
            path.display(),
            all.len()
        )
        .into());
    }
    hash.write_u64(all.len() as u64);
    Ok(Frames { first, step, all })
}
