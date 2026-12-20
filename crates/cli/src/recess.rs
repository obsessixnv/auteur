//! Offline exchange for the architecture compiler. No world, texture,
//! physics or graphics device is needed to measure a local assembly.
use crate::Args;
use kernel::Result;
use render::bounce::recess;
use std::{
    fs::File,
    io::{BufReader, BufWriter, Read, Write},
    path::Path,
};

fn word(bytes: &[u8]) -> u32 {
    u32::from_le_bytes(bytes[..4].try_into().unwrap())
}

fn bake(input: impl Read, radius: f32, samples: usize, jobs: usize) -> Result<Vec<f32>> {
    let mut source = BufReader::new(input);
    let mut header = [0; 20];
    source.read_exact(&mut header)?;
    if &header[..8] != b"AUTRC001" {
        return Err("not an AUTRC001 assembly".into());
    }
    let vertices = word(&header[8..]) as usize;
    let faces = word(&header[12..]) as usize;
    let receivers = word(&header[16..]) as usize;
    if !(1..=recess::MAX_VERTICES).contains(&vertices)
        || !(1..=recess::MAX_TRIANGLES).contains(&faces)
        || !(1..=vertices).contains(&receivers)
    {
        return Err("invalid assembly counts".into());
    }
    let mut points = Vec::with_capacity(vertices);
    for _ in 0..vertices {
        let mut bytes = [0; 24];
        source.read_exact(&mut bytes)?;
        points.push(std::array::from_fn(|i| {
            f32::from_bits(word(&bytes[4 * i..]))
        }));
    }
    let mut triangles = Vec::with_capacity(faces);
    for _ in 0..faces {
        let mut bytes = [0; 12];
        source.read_exact(&mut bytes)?;
        triangles.push(std::array::from_fn(|i| word(&bytes[4 * i..])));
    }
    if source.read(&mut [0])? != 0 {
        return Err("trailing bytes in assembly".into());
    }
    recess::measure(&points, &triangles, receivers, radius, samples, jobs)
}

pub(super) fn run(args: &Args) -> Result<()> {
    args.unique()?;
    args.allow(&["out", "radius", "samples", "jobs"])?;
    let path = args.file()?;
    let out = Path::new(args.req("out")?);
    if out.try_exists()? {
        return Err("recess needs a new file for --out".into());
    }
    let radius = args.req("radius")?.parse()?;
    let samples = args.opt("samples").unwrap_or("32").parse()?;
    let jobs = args.opt("jobs").unwrap_or("4").parse()?;
    let values = bake(File::open(path)?, radius, samples, jobs)?;
    let mut writer = BufWriter::new(File::create_new(out)?);
    writer.write_all(b"AUTRV001")?;
    writer.write_all(&(values.len() as u32).to_le_bytes())?;
    for v in &values {
        writer.write_all(&v.to_le_bytes())?;
    }
    writer.flush()?;
    println!(
        "{} vertices, {} rays within {radius} m",
        values.len(),
        values.len() * samples
    );
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_packet_length_and_version_are_required() {
        let mut bytes = b"AUTRC001".to_vec();
        for n in [3u32, 1, 3] {
            bytes.extend(n.to_le_bytes());
        }
        for (x, z) in [(0f32, 0f32), (1., 0.), (0., 1.)] {
            for n in [x, 0., z, 0., 1., 0.] {
                bytes.extend(n.to_le_bytes());
            }
        }
        for id in 0u32..3 {
            bytes.extend(id.to_le_bytes());
        }
        let read = |data: &[u8]| bake(data, 0.2, 32, 1);
        assert_eq!(read(&bytes).unwrap(), [0.; 3]);
        for n in [0, 19, 20, 45, 94, bytes.len() - 1] {
            assert!(read(&bytes[..n]).is_err());
        }
        bytes.push(0);
        assert!(read(&bytes).is_err());
        bytes.pop();
        for (i, v) in [(7, b'2'), (11, 255), (12, 0), (16, 4)] {
            let mut bad = bytes.clone();
            bad[i] = v;
            assert!(read(&bad).is_err());
        }
    }
}
