//! Pack the inverse of a scanned height field into the red channel
//! of an opaque glTF metallic-roughness map. Offline, linear data only.
use std::{
    env,
    error::Error,
    fs::{File, OpenOptions},
    io::BufReader,
    path::Path,
};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

struct Field {
    width: u32,
    height: u32,
    stride: usize,
    bytes: Vec<u8>,
}

fn read(src: &Path) -> Result<Field> {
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
    if width > 4096 || height > 4096 || width * height > 4_194_304 || reader.info().is_animated() {
        return Err("expected one still field within the glTF import limits".into());
    }
    let mut bytes = vec![0; reader.output_buffer_size().ok_or("size overflow")?];
    let frame = reader.next_frame(&mut bytes)?;
    reader.finish()?;
    bytes.truncate(frame.buffer_size());
    let stride = frame.color_type.samples();
    if frame.bit_depth != png::BitDepth::Eight || bytes.len() != (width * height) as usize * stride
    {
        return Err("unexpected PNG layout".into());
    }
    Ok(Field {
        width,
        height,
        stride,
        bytes,
    })
}

fn pack(height: &Field, finish: &Field) -> Result<Vec<u8>> {
    if (height.width, height.height) != (finish.width, finish.height) {
        return Err("height and finish must have the same dimensions".into());
    }
    if finish.stride < 3 {
        return Err("finish needs a green roughness channel and a blue metallic channel".into());
    }
    let mut rgb = Vec::with_capacity((height.width * height.height * 3) as usize);
    for (h, f) in height
        .bytes
        .chunks_exact(height.stride)
        .zip(finish.bytes.chunks_exact(finish.stride))
    {
        if height.stride >= 3 && (h[1] != h[0] || h[2] != h[0]) {
            return Err("expected a greyscale height map".into());
        }
        rgb.extend_from_slice(&[255 - h[0], f[1], f[2]]);
    }
    Ok(rgb)
}

fn main() -> Result<()> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    let [height, finish, dst] = args.as_slice() else {
        return Err("usage: pack_relief HEIGHT.png FINISH.png NEW.png".into());
    };
    let height = read(Path::new(height))?;
    let finish = read(Path::new(finish))?;
    let rgb = pack(&height, &finish)?;
    let file = OpenOptions::new().write(true).create_new(true).open(dst)?;
    let mut encoder = png::Encoder::new(file, height.width, height.height);
    encoder.set_color(png::ColorType::Rgb);
    let mut writer = encoder.write_header()?;
    writer.write_image_data(&rgb)?;
    writer.finish()?;
    println!("packed {} depth samples", height.width * height.height);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn only_red_changes_and_a_white_top_is_zero_depth() {
        let field = |width, height, bytes: Vec<u8>| Field {
            width,
            height,
            stride: bytes.len() / (width * height) as usize,
            bytes,
        };
        let height = field(2, 1, vec![255, 255, 32, 255]);
        let finish = field(2, 1, vec![91, 37, 248, 255, 0, 234, 51, 255]);
        assert_eq!(pack(&height, &finish).unwrap(), [0, 37, 248, 223, 234, 51]);
        assert!(pack(&finish, &finish).is_err());
        assert!(pack(&height, &height).is_err());
        assert!(pack(&field(1, 2, height.bytes), &finish).is_err());
    }
}
