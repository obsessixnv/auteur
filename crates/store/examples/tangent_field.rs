//! Bake a measured, upper-hemisphere tangent vector field to unit vectors.
//! This is an offline conversion for scanned glTF materials. It does not
//! change import validation or overwrite the input. RGB is linear data.
use std::{
    env,
    error::Error,
    fs::{File, OpenOptions},
    io::BufReader,
    path::Path,
};

fn unit(xyz: [u8; 3], relief: f64) -> Result<[u8; 3], &'static str> {
    let [x, y, z] = xyz.map(|v| f64::from(v) * 2.0 - 255.0);
    if z <= 0. {
        return Err("normal points out of the upper hemisphere");
    }
    let raw = x * x + y * y + z * z;
    if raw < (0.25 * 255.0_f64).powi(2) {
        return Err("unreliable near-zero direction");
    }
    let v = [x * relief, y * relief, z];
    let norm = libm::sqrt(v.iter().map(|u| u * u).sum());
    Ok(v.map(|u| (127.5 + 127.5 * u / norm).round() as u8))
}

fn bake(src: &Path, dst: &Path, scale: f64) -> Result<(), Box<dyn Error>> {
    if !scale.is_finite() || !(0.01..=4.).contains(&scale) {
        return Err("relief multiplier must be in 0.01..=4".into());
    }
    let mut decoder = png::Decoder::new_with_limits(
        BufReader::new(File::open(src)?),
        png::Limits {
            bytes: 32 * 1024 * 1024,
        },
    );
    decoder.set_transformations(png::Transformations::normalize_to_color8());
    decoder.set_ignore_text_chunk(true);
    decoder.set_ignore_iccp_chunk(true);
    let mut reader = decoder.read_info()?;
    let (width, height) = reader.info().size();
    if width > 4096 || height > 4096 || width * height > 4194304 || reader.info().is_animated() {
        return Err("expected one field within the glTF import limits".into());
    }
    let mut data = vec![0; reader.output_buffer_size().ok_or("size overflow")?];
    let info = reader.next_frame(&mut data)?;
    reader.finish()?;
    let channels = match info.color_type {
        png::ColorType::Rgb => 3,
        png::ColorType::Rgba => 4,
        _ => return Err("expected three linear vector components".into()),
    };
    let mut unit_vectors = Vec::with_capacity((width * height * 3) as usize);
    for (i, p) in data[..info.buffer_size()]
        .chunks_exact(channels)
        .enumerate()
    {
        unit_vectors
            .extend(unit([p[0], p[1], p[2]], scale).map_err(|why| format!("normal {i}: {why}"))?);
    }
    let out = OpenOptions::new().write(true).create_new(true).open(dst)?;
    let mut encoder = png::Encoder::new(out, width, height);
    encoder.set_color(png::ColorType::Rgb);
    encoder.set_depth(png::BitDepth::Eight);
    let mut writer = encoder.write_header()?;
    writer.write_image_data(&unit_vectors)?;
    writer.finish()?;
    println!("baked {} tangent vectors", width * height);
    Ok(())
}

fn main() -> Result<(), Box<dyn Error>> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    let [src, dst, strength] = args.as_slice() else {
        return Err("usage: tangent_field INPUT.png NEW.png STRENGTH".into());
    };
    bake(
        Path::new(src),
        Path::new(dst),
        strength.to_str().ok_or("invalid strength")?.parse()?,
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn preserve_direction_or_reject() {
        for p in [
            [128, 128, 255],
            [10, 230, 195],
            [177, 57, 195],
            [231, 226, 250],
        ] {
            let v = unit(p, 1.).unwrap().map(|n| 2. * f64::from(n) - 255.);
            let source = p.map(|n| 2. * f64::from(n) - 255.);
            let length = |v: [f64; 3]| libm::sqrt(v.iter().map(|n| n * n).sum());
            assert!((length(v) - 255.).abs() < 1.74);
            let dot = v.iter().zip(source).map(|(a, b)| a * b).sum::<f64>();
            assert!(dot / (length(source) * length(v)) > 0.99996);
        }
        assert!(unit([128; 3], 1.).is_err());
        assert!(unit([127, 124, 3], 1.).is_err());
    }
}
