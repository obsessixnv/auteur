//! Explicit local rebuilding. Importing a world never runs a generator.
//! All output is an embedded-buffer glTF. Validate in memory before a
//! same-directory rename, so a failed rebuild leaves the previous file.
use super::{Recipe, asset, gltf, recipe};
use kernel::{Fnv64, Result};
use rmcp::serde_json::{self, json};
use std::{
    fs::{self, OpenOptions},
    io::{ErrorKind, Write},
    path::{Path, PathBuf},
};

pub struct Built {
    pub file: PathBuf,
    pub triangles: usize,
    /// FNV-1a of the complete file, independent of its path.
    pub hash: u64,
}

pub fn rebuild(path: &Path) -> Result<Built> {
    if path.extension().and_then(|s| s.to_str()) != Some("recipe") {
        return Err("rebuild needs a .recipe file".into());
    }
    let dir = path.parent().unwrap_or(Path::new("."));
    let name = Path::new(path.file_name().ok_or("missing recipe name")?);
    let source = asset::bytes(dir, name, recipe::MAX_BYTES)?;
    let spec = Recipe::parse(std::str::from_utf8(&source)?)?;
    let mesh = match spec.provider.as_str() {
        "shapes" => shapes(&spec)?,
        other => return Err(format!("unknown local provider `{other}`, expected `shapes`").into()),
    };
    let bytes = encode(&mesh)?;
    let file = path.with_extension("gltf");
    let data = serde_json::from_slice(&bytes)?;
    let bin = gltf::buffer(&data, dir, &name.with_extension("gltf"))?;
    let model = gltf::mesh(&data, &bin, spec.scale, spec.triangles)?;
    let mut hash = Fnv64::new();
    hash.write(&bytes);
    let result = Built {
        file,
        triangles: model.indices.len() / 3,
        hash: hash.finish(),
    };
    match fs::symlink_metadata(&result.file) {
        Ok(meta) if !meta.file_type().is_file() => {
            return Err(format!(
                "refusing to replace non-regular file {}",
                result.file.display()
            )
            .into());
        }
        Ok(meta) if meta.len() == bytes.len() as u64 && fs::read(&result.file)? == bytes => {
            return Ok(result);
        }
        Err(e) if e.kind() != ErrorKind::NotFound => return Err(e.into()),
        _ => {}
    }
    let stage = result
        .file
        .with_extension(format!("gltf.{}.tmp", std::process::id()));
    let mut writer = OpenOptions::new()
        .create_new(true)
        .write(true)
        .open(&stage)?;
    let write = writer.write_all(&bytes).and_then(|_| writer.sync_all());
    drop(writer);
    if let Err(e) = write.and_then(|_| fs::rename(&stage, &result.file)) {
        let _ = fs::remove_file(stage);
        return Err(format!("cannot install {}: {e}", result.file.display()).into());
    }
    Ok(result)
}

type Point = [f32; 3];
type Face = [Point; 3];

// SplitMix64. Use fixed bits of each sample for shape proportions.
struct Seed(u64);
impl Seed {
    fn between(&mut self, a: f64, b: f64) -> f64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut x = self.0;
        x = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        x = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
        let unit = ((x ^ (x >> 31)) >> 11) as f64 / (1_u64 << 53) as f64;
        a + unit * (b - a)
    }
}

/// A small grammar deliberately fails on a typo. No path, program or
/// provider name in the prompt is ever interpreted as a command.
fn shapes(spec: &Recipe) -> Result<Vec<Face>> {
    let bad = "shapes prompt must be `star N`, `crystal N` or `prism N` with 3..64 points or sides";
    let mut words = spec.prompt.split_whitespace();
    let kind = words.next().ok_or(bad)?;
    let sides: usize = words.next().ok_or(bad)?.parse().map_err(|_| bad)?;
    if !(3..=64).contains(&sides)
        || !matches!(kind, "star" | "crystal" | "prism")
        || words.next().is_some()
    {
        return Err(bad.into());
    }
    let mut random = Seed(spec.seed);
    let count = if kind == "star" { 2 * sides } else { sides };
    let inset = random.between(0.35, 0.64);
    let depth = random.between(0.28, 0.64) as f32;
    let mut rim = Vec::with_capacity(count);
    for i in 0..count {
        let angle = std::f64::consts::TAU * (i as f64 / count as f64 + 0.25);
        let radius = match kind {
            "star" if i % 2 == 1 => inset,
            "crystal" => random.between(0.67, 0.82),
            _ => 1.,
        };
        rim.push([
            (radius * libm::cos(angle)) as f32,
            (radius * libm::sin(angle)) as f32,
        ]);
    }
    let top = [0., random.between(1.0, 1.42) as f32, 0.];
    let bottom = [0., -random.between(0.8, 1.24) as f32, 0.];
    let mut faces = Vec::new();
    for i in 0..count {
        let [x, y] = rim[i];
        let [u, v] = rim[(i + 1) % count];
        if kind == "crystal" {
            let (a, b) = ([x, 0., -y], [u, 0., -v]);
            faces.extend([[top, a, b], [bottom, b, a]]);
        } else {
            let z = if kind == "prism" { depth } else { 0. };
            let (a, b, c, d) = ([x, y, z], [u, v, z], [u, v, -z], [x, y, -z]);
            faces.extend([[[0., 0., depth], a, b], [[0., 0., -depth], c, d]]);
            if kind == "prism" {
                faces.extend([[d, c, b], [d, b, a]]);
            }
        }
    }
    Ok(faces)
}

fn normal([a, b, c]: Face) -> Point {
    let [x, y, z] = std::array::from_fn(|i| b[i] - a[i]);
    let [u, v, w] = std::array::from_fn(|i| c[i] - a[i]);
    let n = [y * w - z * v, z * u - x * w, x * v - y * u];
    let length = libm::sqrtf(n.iter().map(|x| x * x).sum());
    n.map(|v| v / length)
}

fn encode(faces: &[Face]) -> Result<Vec<u8>> {
    let count = faces.len() * 3;
    let mut bin = Vec::with_capacity(count * 24);
    let mut min = [f32::INFINITY; 3];
    let mut max = [f32::NEG_INFINITY; 3];
    for &face in faces {
        let n = normal(face);
        for p in face {
            for i in 0..3 {
                min[i] = min[i].min(p[i]);
                max[i] = max[i].max(p[i]);
            }
            for f in p.into_iter().chain(n) {
                bin.extend(f.to_le_bytes());
            }
        }
    }
    // Six floats per vertex. 24-byte records never need base64 padding.
    const ALPHABET: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut uri = String::from("data:application/octet-stream;base64,");
    for &[a, b, c] in bin.as_chunks::<3>().0 {
        let word = u32::from_be_bytes([0, a, b, c]);
        for shift in [18, 12, 6, 0] {
            uri.push(ALPHABET[((word >> shift) & 63) as usize] as char);
        }
    }
    let gltf = json!({
        "asset":{"version":"2.0","generator":"eng shapes 1"},
        "scene":0, "scenes":[{"nodes":[0]}], "nodes":[{"mesh":0}],
        "meshes":[{"primitives":[{"attributes":{"POSITION":0,"NORMAL":1},"mode":4}]}],
        "buffers":[{"uri":uri,"byteLength":bin.len()}],
        "bufferViews":[{"buffer":0,"byteLength":bin.len(),"byteStride":24,"target":34962}],
        "accessors":[
            {"bufferView":0,"componentType":5126,"count":count,"type":"VEC3","min":min,"max":max},
            {"bufferView":0,"componentType":5126,"count":count,"type":"VEC3","byteOffset":12}
        ]
    });
    let mut text = serde_json::to_vec_pretty(&gltf)?;
    text.push(b'\n');
    Ok(text)
}
