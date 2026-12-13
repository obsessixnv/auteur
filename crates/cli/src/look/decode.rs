//! Decode through the same local FFmpeg installation that assembles films.
//! Do not let an extension select a playlist or network protocol.
use super::orientation::Layout;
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
    pub layouts: Vec<Layout>,
}

/// A container may put cover art or an alternate edit before the default
/// video. Require a single moving-picture track and map its absolute index.
/// Selection and decoding both forbid nonlocal input and external data.
fn movie_stream(path: &Path) -> Result<(String, bool)> {
    let output = Command::new("ffprobe")
        .stdin(Stdio::null())
        .args([
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-f",
            "mov",
            "-enable_drefs",
            "0",
            "-select_streams",
            "V",
            "-show_entries",
            "stream=index,pix_fmt",
            "-of",
            "compact=nk=1:p=0",
            "-i",
        ])
        .arg(path)
        .output()
        .map_err(|e| format!("cannot run ffprobe to inspect {}: {e}", path.display()))?;
    if !output.status.success() {
        return Err(format!(
            "cannot inspect video tracks of {}: {}",
            path.display(),
            String::from_utf8_lossy(&output.stderr).trim()
        )
        .into());
    }
    let indices = std::str::from_utf8(&output.stdout)?;
    let tracks: Vec<_> = indices.lines().filter(|l| !l.is_empty()).collect();
    let [track] = tracks.as_slice() else {
        return Err(format!(
            "expected exactly one video track in {} after excluding cover art, found {}",
            path.display(),
            tracks.len()
        )
        .into());
    };
    let mut fields = track.split('|');
    let index = fields
        .next()
        .ok_or("missing video track index")?
        .parse::<u32>()?;
    let format = fields
        .next()
        .filter(|s| !s.is_empty() && *s != "unknown")
        .ok_or("unknown video pixel format")?;
    let alpha = format.contains('a');
    Ok((format!("0:{index}"), alpha))
}

pub(super) fn decode(path: &Path, hash: &mut Fnv64) -> Result<Frames> {
    let mut decoder = Command::new("ffmpeg");
    let mut stream = String::from("0:v:0");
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
    let (first, expected, step, alpha) = if path.is_dir() {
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
        (first, Some(list.len()), "tick", true)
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
            (0, Some(1), "frame", png)
        } else if full
            .extension()
            .is_some_and(|s| s.eq_ignore_ascii_case("mp4"))
        {
            let (index, alpha) = movie_stream(&full)?;
            stream = index;
            decoder
                .args(["-f", "mov", "-enable_drefs", "0", "-i"])
                .arg(&full);
            (0, None, "frame", alpha)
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
            &stream,
            "-an",
            "-sn",
            "-dn",
            "-vf",
            &scale,
            "-fps_mode",
            "passthrough",
            "-pix_fmt",
            if alpha { "rgba" } else { "rgb24" },
            "-f",
            "rawvideo",
            "pipe:1",
        ])
        .spawn()
        .map_err(|e| format!("cannot run ffmpeg to read {}: {e}", path.display()))?;
    let result = (|| -> Result<_> {
        let mut reader = child.stdout.take().ok_or("ffmpeg gave no output")?;
        let mut all = vec![];
        let mut layouts = vec![];
        let mut raw = vec![0; if alpha { BYTES / 3 * 4 } else { BYTES }];
        let mut opaque = vec![0; BYTES];
        while reader.read(&mut raw[..1])? != 0 {
            reader
                .read_exact(&mut raw[1..])
                .map_err(|e| format!("incomplete decoded frame {}: {e}", first + all.len()))?;
            let pixels = if alpha {
                for (src, dst) in raw
                    .as_chunks::<4>()
                    .0
                    .iter()
                    .zip(opaque.as_chunks_mut::<3>().0)
                {
                    if src[3] != 255 {
                        return Err(format!("transparent pixels in {} {step} {}, composite onto the intended background before judging", path.display(), first + all.len()).into());
                    }
                    dst.copy_from_slice(&src[..3]);
                }
                &opaque
            } else {
                &raw
            };
            hash.write(pixels);
            all.push(look::measure(pixels)?);
            layouts.push(Layout::from_rgb(pixels));
        }
        Ok((all, layouts))
    })();
    if result.is_err() {
        let _ = child.kill();
    }
    let status = child.wait()?;
    let (all, layouts) = result?;
    if !status.success() || all.is_empty() || expected.is_some_and(|e| e != all.len()) {
        return Err(format!(
            "could not decode all frames of {} ({status}, read {}, expected {expected:?})",
            path.display(),
            all.len()
        )
        .into());
    }
    hash.write_u64(all.len() as u64);
    Ok(Frames {
        first,
        step,
        all,
        layouts,
    })
}
