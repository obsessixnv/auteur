//! Small, local PCM samples for playback. Imported once per world revision,
//! so neither file I/O nor the audio device can affect simulation ticks.
use crate::asset;
use kernel::{Fnv64, Result};
use std::{
    collections::BTreeMap,
    num::{NonZeroU16, NonZeroU32},
    path::Path,
    sync::Arc,
};

/// Output sample rate of the stereo mixer shared by films and local devices.
pub const RATE: u32 = 48_000;

pub type Sounds = BTreeMap<String, Arc<Clip>>;
#[derive(Debug, PartialEq)]
pub struct Clip {
    pub file: String,
    pub revision: u64,
    pub channels: NonZeroU16,
    pub rate: NonZeroU32,
    pub samples: Vec<i16>,
}

pub fn load(dir: &Path, file: &str) -> Result<Clip> {
    let path = Path::new(file);
    if path.extension().and_then(|s| s.to_str()) != Some("wav") {
        return Err("sound needs a local .wav file".into());
    }
    let bytes = asset::bytes(dir, path, 16 * 1024 * 1024)?;
    decode(file, &bytes)
}

fn decode(file: &str, bytes: &[u8]) -> Result<Clip> {
    let word = |a: &[u8]| u16::from_le_bytes([a[0], a[1]]);
    let long = |a: &[u8]| u32::from_le_bytes([a[0], a[1], a[2], a[3]]);
    if bytes.len() < 12
        || &bytes[..4] != b"RIFF"
        || &bytes[8..12] != b"WAVE"
        || long(&bytes[4..]) as usize != bytes.len() - 8
    {
        return Err("invalid or truncated RIFF/WAVE sound".into());
    }
    let mut rest = &bytes[12..];
    let (mut format, mut data) = (None, None);
    while !rest.is_empty() {
        let header = rest.get(..8).ok_or("truncated WAV chunk header")?;
        let n = long(&header[4..]) as usize;
        let chunk = rest[8..].get(..n).ok_or("truncated WAV chunk")?;
        match &header[..4] {
            b"fmt " if format.replace(chunk).is_some() => return Err("duplicate WAV format".into()),
            b"data" if data.replace(chunk).is_some() => return Err("duplicate WAV data".into()),
            _ => {}
        }
        rest = rest.get(8 + n + (n % 2)..).ok_or("missing WAV padding")?;
    }
    let fmt = format
        .filter(|f| f.len() >= 16)
        .ok_or("missing WAV format")?;
    if word(fmt) != 1 || word(&fmt[14..]) != 16 {
        return Err("sound must be 16-bit PCM WAV".into());
    }
    let channels = NonZeroU16::new(word(&fmt[2..]))
        .filter(|c| c.get() <= 2)
        .ok_or("sound must be mono or stereo")?;
    let rate = NonZeroU32::new(long(&fmt[4..]))
        .filter(|r| (8000..=96000).contains(&r.get()))
        .ok_or("sound rate must be 8000..96000 Hz")?;
    let data = data.ok_or("missing WAV data")?;
    let frame = channels.get() * 2;
    if word(&fmt[12..]) != frame
        || long(&fmt[8..]) != rate.get() * (frame as u32)
        || data.is_empty()
        || !data.len().is_multiple_of(frame as usize)
    {
        return Err("incomplete or inconsistent WAV frames".into());
    }
    let mut revision = Fnv64::new();
    revision.write(bytes);
    Ok(Clip {
        file: file.to_owned(),
        revision: revision.finish(),
        channels,
        rate,
        samples: data
            .as_chunks::<2>()
            .0
            .iter()
            .copied()
            .map(i16::from_le_bytes)
            .collect(),
    })
}

#[test]
fn rejects_partial_invalid_and_empty_wave_files() {
    let good = include_bytes!("../../../scenes/sound/high.wav");
    let clip = decode("high.wav", good).unwrap();
    assert_eq!(clip.rate.get(), 24000);
    assert_eq!(clip.channels.get(), 1);
    assert_eq!(clip.samples.len(), 4320);
    for end in [0, 4, 11, 34, 41, good.len() - 1] {
        assert!(decode("cut.wav", &good[..end]).is_err());
    }
    for (i, want) in [(20, "PCM"), (22, "mono"), (32, "frames"), (34, "PCM")] {
        let mut bad = good.to_vec();
        bad[i] = 9;
        let problem = decode("bad.wav", &bad).unwrap_err();
        assert!(problem.to_string().contains(want), "{problem}");
    }
}
