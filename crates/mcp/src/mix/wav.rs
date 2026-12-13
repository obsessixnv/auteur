//! Exact PCM output shared by live clips, complete films and highlights.
use kernel::Result;
use std::io::{BufWriter, Write};
use std::path::Path;
use store::sound::RATE;

pub fn header(frames: u64) -> Result<Vec<u8>> {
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

pub fn create(path: &Path, frames: u64) -> Result<BufWriter<std::fs::File>> {
    let bytes = header(frames)?;
    let mut out = BufWriter::new(std::fs::File::create(path)?);
    out.write_all(&bytes)?;
    Ok(out)
}

pub fn samples(out: &mut impl Write, pcm: &[i16]) -> Result<()> {
    for sample in pcm {
        out.write_all(&sample.to_le_bytes())?;
    }
    Ok(())
}
