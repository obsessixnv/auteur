//! Scan inputs retain the supplied texel grid. A measured GL normal
//! remains independent of the lower-frequency displacement field.
use super::{
    maps::Maps,
    recipe::{Recipe, Surface},
};
use crate::asset;
use kernel::Result;
use std::{io::Cursor, path::Path};

struct Raster {
    pixels: Vec<u8>,
    channels: usize,
    bytes: usize,
}

fn read(root: &Path, file: &str, n: usize) -> Result<Raster> {
    let source = asset::bytes(root, Path::new(file), 16 * 1024 * 1024)?;
    let mut decoder = png::Decoder::new_with_limits(
        Cursor::new(source),
        png::Limits {
            bytes: 32 * 1024 * 1024,
        },
    );
    decoder.set_ignore_text_chunk(true);
    decoder.set_ignore_iccp_chunk(true);
    decoder.set_transformations(png::Transformations::EXPAND);
    let dimensions = (n as u32, n as u32);
    if decoder.read_header_info()?.size() != dimensions {
        return Err(format!("{file} must match {n} × {n} exactly").into());
    }
    let mut reader = decoder.read_info()?;
    if reader.info().is_animated() {
        return Err(format!("expected a still PNG for {file}").into());
    }
    let len = reader
        .output_buffer_size()
        .filter(|v| *v <= n * n * 8)
        .ok_or("PNG overflow")?;
    let mut pixels = vec![0; len];
    let frame = reader.next_frame(&mut pixels)?;
    reader.finish()?;
    let bytes = match frame.bit_depth {
        png::BitDepth::Eight => 1,
        png::BitDepth::Sixteen => 2,
        _ => return Err(format!("unsupported bit depth for {file}").into()),
    };
    let channels = frame.color_type.samples();
    if (frame.width, frame.height) != dimensions || frame.buffer_size() != n * n * channels * bytes
    {
        return Err(format!("unexpected PNG layout in {file}").into());
    }
    Ok(Raster {
        pixels,
        channels,
        bytes,
    })
}

fn rgb(root: &Path, file: &str, n: usize) -> Result<Vec<u8>> {
    let image = read(root, file, n)?;
    if image.channels < 3 || image.bytes != 1 {
        return Err(format!("expected 8-bit RGB in {file}").into());
    }
    if image.channels == 3 {
        return Ok(image.pixels);
    }
    Ok(image
        .pixels
        .chunks_exact(4)
        .flat_map(|p| [p[0], p[1], p[2]])
        .collect())
}

/// Match the opaque importer and ignore any alpha, including that of
/// grey + alpha displacement scans. Eight bits expand by replication.
pub(super) fn scalar(root: &Path, file: &str, n: usize) -> Result<Vec<u16>> {
    let image = read(root, file, n)?;
    let stride = image.channels * image.bytes;
    let mut values = Vec::with_capacity(n * n);
    for p in image.pixels.chunks_exact(stride) {
        let sample = |i: usize| {
            if image.bytes == 1 {
                u16::from(p[i]) * 257
            } else {
                u16::from_be_bytes([p[2 * i], p[2 * i + 1]])
            }
        };
        let v = sample(0);
        if image.channels >= 3 && (sample(1) != v || sample(2) != v) {
            return Err(format!("expected grayscale samples in {file}").into());
        }
        values.push(v);
    }
    Ok(values)
}

pub(super) fn load(s: &Recipe, root: &Path) -> Result<Maps> {
    let Surface::Scan {
        base,
        normal_gl,
        height,
        arm,
        ..
    } = &s.surface
    else {
        unreachable!()
    };
    let n = s.pixels;
    let arm = rgb(root, arm, n)?;
    let plane = |c: usize| arm.chunks_exact(3).map(|p| p[c]).collect();
    Ok(Maps {
        base: rgb(root, base, n)?,
        normal: rgb(root, normal_gl, n)?,
        height: scalar(root, height, n)?,
        occlusion: plane(0),
        roughness: plane(1),
        metal: plane(2),
    })
}

pub(super) fn unit(rgb: [u8; 3], scale: f64, i: usize) -> Result<[u8; 3]> {
    let [x, y, z] = rgb.map(|c| f64::from(c) * 2. - 255.);
    if z <= 0. || x * x + y * y + z * z < (0.25 * 255.) * (0.25 * 255.) {
        return Err(format!("unreliable or inverted normal at texel {i}").into());
    }
    let v = [x * scale, y * scale, z];
    let len = libm::sqrt(v.iter().map(|u| u * u).sum());
    Ok(v.map(|u| (127.5 + 127.5 * u / len).round() as u8))
}
