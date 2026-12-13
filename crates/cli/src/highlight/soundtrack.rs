//! Mix the actual rule cues into the same span as the selected frames.
//! One frame of video per simulation tick. No audio device or wall clock.
use kernel::{Result, TICKS_PER_SECOND};
use script::Sound;
use std::io::{BufWriter, Write};
use std::path::{Path, PathBuf};
use store::sound::{Clip, Sounds};

const RATE: u32 = 48_000;
const BLOCK: usize = (RATE / TICKS_PER_SECOND) as usize;
const _: () = assert!(RATE.is_multiple_of(TICKS_PER_SECOND));
type Frame = [i64; 2];

fn header(frames: u64) -> Result<Vec<u8>> {
    let n = frames
        .checked_mul(4)
        .and_then(|b| u32::try_from(b).ok())
        .filter(|b| *b <= u32::MAX - 36)
        .ok_or("highlight soundtrack exceeds the WAV size limit")?;
    let mut bytes = Vec::from(&b"RIFF"[..]);
    bytes.extend((n + 36).to_le_bytes());
    bytes.extend(b"WAVEfmt ");
    bytes.extend(16_u32.to_le_bytes());
    bytes.extend(1_u16.to_le_bytes());
    bytes.extend(2_u16.to_le_bytes());
    bytes.extend(RATE.to_le_bytes());
    bytes.extend((4 * RATE).to_le_bytes());
    bytes.extend(4_u16.to_le_bytes());
    bytes.extend(16_u16.to_le_bytes());
    bytes.extend(b"data");
    bytes.extend(n.to_le_bytes());
    Ok(bytes)
}

/// Interpolate at integer sample times. A mono cue feeds both speakers.
/// Mix before limiting so that cancellation is independent of cue order.
fn mix(clip: &Clip, age: u64, block: &mut [Frame; BLOCK]) -> bool {
    let channels = usize::from(clip.channels.get());
    let rate = u64::from(clip.rate.get());
    let frames = clip.samples.len() / channels;
    // Once past the end, avoid multiplying arbitrary source tick numbers.
    if u128::from(age) * BLOCK as u128 * u128::from(rate) >= frames as u128 * u128::from(RATE) {
        return false;
    }
    let mut at = age * BLOCK as u64 * rate;
    for dst in block {
        let i = (at / u64::from(RATE)) as usize;
        if i >= frames {
            return false;
        }
        let frac = (at % u64::from(RATE)) as i64;
        for (c, out) in dst.iter_mut().enumerate() {
            let at = i * channels + c % channels;
            let a = i64::from(clip.samples[at]);
            let b = i64::from(clip.samples.get(at + channels).copied().unwrap_or(0));
            *out += a + (b - a) * frac / i64::from(RATE);
        }
        at += rate;
    }
    true
}

/// A reused output directory may contain the previous cut's audio.
/// Only unlink a regular WAV matching both the prior manifest and our
/// exact PCM header. A foreign file at the reserved path is an error.
fn silent(dir: &Path) -> Result<Option<PathBuf>> {
    use std::io::{ErrorKind, Read};
    let path = dir.join("soundtrack.wav");
    let metadata = match path.symlink_metadata() {
        Ok(meta) => meta,
        Err(e) if e.kind() == ErrorKind::NotFound => return Ok(None),
        Err(e) => return Err(e.into()),
    };
    let manifest = std::fs::read_to_string(dir.join("highlight.txt")).unwrap_or_default();
    let frames = manifest
        .lines()
        .nth(1)
        .and_then(|line| line.strip_prefix("highlight ticks "))
        .and_then(|s| s.split(", ").nth(1))
        .and_then(|n| n.strip_suffix(" frames"))
        .and_then(|s| s.parse::<u32>().ok())
        .map(|n| u64::from(n) * BLOCK as u64);
    if metadata.is_file()
        && let Some(n) = frames
        && metadata.len() == 44 + 4 * n
    {
        let mut bytes = [0; 44];
        std::fs::File::open(&path)?.read_exact(&mut bytes)?;
        if header(n)? == bytes {
            std::fs::remove_file(path)?;
            return Ok(None);
        }
    }
    Err(format!(
        "cannot identify {} as the previous highlight's audio",
        path.display()
    )
    .into())
}

pub(super) fn write(
    dir: &Path,
    cues: &[Sound],
    bank: &Sounds,
    first: u64,
    last: u64,
) -> Result<Option<PathBuf>> {
    // The effect of sound t first appears alongside the picture at t+1.
    // Carry tails from before the cut and trim the final note to the frame.
    if cues.is_empty() {
        return silent(dir);
    }
    let mut source = cues.iter().peekable();
    let mut playing = vec![];
    let path = dir.join("soundtrack.wav");
    let mut writer = None;
    let mut before = 0_u64;
    for t in (first - 1)..last {
        while let Some(cue) = source.next_if(|s| s.tick <= t) {
            let clip = bank
                .get(&cue.name)
                .ok_or_else(|| format!("unknown sound {}", cue.name))?;
            playing.push((cue.tick, clip));
        }
        let mut block = [[0_i64; 2]; BLOCK];
        playing.retain(|(start, clip)| mix(clip, t - start, &mut block));
        if writer.is_none() {
            if block.iter().flatten().all(|v| *v == 0) {
                before += 1;
                continue;
            }
            let bytes = header((last - first + 1) * BLOCK as u64)?;
            let mut out = BufWriter::new(std::fs::File::create(&path)?);
            out.write_all(&bytes)?;
            for _ in 0..before {
                out.write_all(&[0; BLOCK * 4])?;
            }
            writer = Some(out);
        }
        let out = writer.as_mut().unwrap();
        for v in block.into_iter().flatten() {
            let sample = v.clamp(i16::MIN.into(), i16::MAX.into()) as i16;
            out.write_all(&sample.to_le_bytes())?;
        }
    }
    if let Some(mut out) = writer {
        out.flush()?;
        Ok(Some(path))
    } else {
        silent(dir)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::Arc;

    fn clip(channels: u16, rate: u32, samples: Vec<i16>) -> Clip {
        Clip {
            channels: channels.try_into().unwrap(),
            rate: rate.try_into().unwrap(),
            samples,
            file: "x.wav".into(),
            revision: 0,
        }
    }

    #[test]
    fn reusing_a_directory_for_silence_retires_only_the_previous_track() {
        let dir = Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../../target")
            .join(format!("silent-highlight-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let mut bank = Sounds::new();
        bank.insert("chime".into(), Arc::new(clip(1, RATE, vec![4, 2])));
        let cues = [Sound {
            tick: 0,
            name: "chime".into(),
        }];
        std::fs::write(
            dir.join("highlight.txt"),
            "recording 4 ticks hash 0000\nhighlight ticks 1 to 3 inclusive, 3 frames, view 1\n",
        )
        .unwrap();
        for empty in [true, false] {
            let path = write(&dir, &cues, &bank, 1, 3).unwrap().unwrap();
            assert!(path.exists());
            let next = if empty { &[][..] } else { &cues[..] };
            assert!(write(&dir, next, &bank, 2, 4).unwrap().is_none());
            assert!(!path.exists(), "silent cut still has the first track");
        }
        let other = dir.join("soundtrack.wav");
        std::fs::write(&other, "mine").unwrap();
        assert!(write(&dir, &[], &bank, 2, 4).is_err());
        assert_eq!(std::fs::read(&other).unwrap(), b"mine");
        std::fs::remove_dir_all(&dir).unwrap();
    }

    #[test]
    fn downsample_stereo_and_interpolate_mono() {
        let mut block = [[0; 2]; BLOCK];
        let stereo = clip(2, 96000, vec![10, 20, 30, 40, 50, 60]);
        assert!(!mix(&stereo, 0, &mut block));
        assert_eq!(block[..3], [[10, 20], [50, 60], [0, 0]]);
        let mono = clip(1, 24000, vec![2, -6]);
        assert!(!mix(&mono, 0, &mut block));
        assert_eq!(block[..5], [[12, 22], [48, 58], [-6, -6], [-3, -3], [0, 0]]);
    }

    #[test]
    fn carry_in_a_tail_clip_at_the_end_and_sum_before_limiting() {
        let dir = Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../../target")
            .join(format!("highlight-audio-{}", std::process::id()));
        std::fs::create_dir_all(&dir).unwrap();
        let mut bank = Sounds::new();
        let mut old = vec![42; BLOCK];
        old.extend([100, 101]);
        for (name, data) in [
            ("old", old),
            ("loud", vec![30_000; BLOCK + 1]),
            ("cancel", vec![-30_000]),
            ("end", vec![-123; BLOCK + 1]),
        ] {
            bank.insert(name.into(), Arc::new(clip(1, 48000, data)));
        }
        let cue = |tick, name: &str| Sound {
            tick,
            name: name.into(),
        };
        let cues = [
            cue(6, "old"),
            cue(8, "loud"),
            cue(8, "loud"),
            cue(8, "cancel"),
            cue(9, "end"),
            cue(10, "loud"),
        ];
        assert!(write(&dir, &cues, &bank, 14, 18).unwrap().is_none());
        let file = write(&dir, &cues, &bank, 8, 10).unwrap().unwrap();
        let out = store::sound::load(&dir, "soundtrack.wav").unwrap();
        assert_eq!(
            (out.channels.get(), out.rate.get(), out.samples.len()),
            (2, 48_000, 6 * BLOCK)
        );
        let at = |i: usize| out.samples[2 * i];
        assert_eq!([at(0), at(1), at(2), at(BLOCK - 1)], [100, 101, 0, 0]);
        assert_eq!(
            [at(BLOCK), at(BLOCK + 1), at(2 * BLOCK)],
            [30_000, 32767, 32767]
        );
        assert_eq!(at(3 * BLOCK - 1), -123);
        assert!(out.samples.chunks_exact(2).all(|s| s[0] == s[1]));
        std::fs::remove_file(file).unwrap();
        write(&dir, &[cue(9, "end")], &bank, 8, 10).unwrap();
        let out = store::sound::load(&dir, "soundtrack.wav").unwrap();
        assert!(out.samples[..4 * BLOCK].iter().all(|n| *n == 0));
        assert_eq!(out.samples[4 * BLOCK], -123);
    }
}
