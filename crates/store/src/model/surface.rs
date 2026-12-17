//! Opaque textured glTF. Resolve, decode and validate all three data sources
//! before changing a world. Neither the kernel nor the renderer reads paths.
use super::{
    ASSET_BYTES, Surface, Texture, asset,
    gltf::{embedded, fields, number, optional},
};
use kernel::{Fnv64, Result};
use rmcp::serde_json::Value;
use std::{
    cell::RefCell,
    collections::BTreeMap,
    io::Cursor,
    path::Path,
    sync::{Arc, Mutex, OnceLock},
};

const MAX_SIDE: u32 = 4096;
const MAX_PIXELS: u64 = 4 * 1024 * 1024;
const MAX_RGBA: usize = 4 * MAX_PIXELS as usize;

// A campaign may use the same few images in hundreds of different meshes.
// Check paths, lengths, revisions and sampler for each use. Share decoded
// pixels and their normal validation only for an exact match. Bound retained
// PNG keys independently of the world's own assets.
type Slot = Arc<Mutex<Option<Decoded>>>;

#[derive(Default)]
struct Images {
    sources: BTreeMap<Vec<u8>, Slot>,
    transparent: BTreeMap<Vec<u8>, Slot>,
    bytes: usize,
}

#[derive(Clone)]
struct Decoded {
    texture: Texture,
    // Loading a colour or finish map says nothing about normal validity.
    // The first normal use must still check every pixel.
    valid_normal: Arc<OnceLock<bool>>,
}

// Only workers in this import share the bounded decode table. Release
// its lock before decoding or waiting on the slot for one image.
#[derive(Clone, Default)]
pub(crate) struct Decodes(Arc<Mutex<Images>>);

thread_local! {
    static IMAGES: RefCell<Option<Decodes>> = const { RefCell::new(None) };
}

impl Decodes {
    pub(crate) fn current() -> Option<Self> {
        IMAGES.with_borrow(Clone::clone)
    }

    pub(crate) fn enter<T>(&self, load: impl FnOnce() -> T) -> T {
        struct Scope;
        impl Drop for Scope {
            fn drop(&mut self) {
                IMAGES.take();
            }
        }
        debug_assert!(IMAGES.with_borrow(Option::is_none));
        IMAGES.set(Some(self.clone()));
        let _scope = Scope;
        load()
    }
}

/// Share exact PNG decodes across worlds loaded in the same import.
pub fn sharing_textures<T>(load: impl FnOnce() -> T) -> T {
    if IMAGES.with_borrow(Option::is_some) {
        return load();
    }
    Decodes::default().enter(load)
}

pub(crate) fn image(source: &[u8], base_level_only: bool) -> Result<Texture> {
    load_image(source, base_level_only, false).map(|d| d.texture)
}

/// Keep authored alpha for screen artwork. Opaque material maps ignore it.
pub(crate) fn sprite_sheet(source: &[u8]) -> Result<Texture> {
    load_image(source, true, true).map(|d| d.texture)
}

fn load_image(source: &[u8], base_level_only: bool, keep_alpha: bool) -> Result<Decoded> {
    let read = || -> Result<Decoded> {
        Ok(Decoded {
            texture: decode(source, base_level_only, keep_alpha)?,
            valid_normal: Arc::default(),
        })
    };
    IMAGES.with_borrow(|current| {
        let Some(images) = current else {
            return read();
        };
        let slot = {
            let images = &mut *images.0.lock().unwrap();
            let count = images.sources.len() + images.transparent.len();
            let cache = if keep_alpha {
                &mut images.transparent
            } else {
                &mut images.sources
            };
            if let Some(cached) = cache.get(source) {
                Some(cached.clone())
            } else if images.bytes + source.len() <= 64 * 1024 * 1024 && count < 4096 {
                images.bytes += source.len();
                let slot = Slot::default();
                cache.insert(source.to_vec(), slot.clone());
                Some(slot)
            } else {
                None
            }
        };
        let Some(slot) = slot else {
            return read();
        };
        // One independent decoder per compressed source. A failed
        // validation never publishes an image.
        let mut cached = slot.lock().unwrap();
        if let Some(decoded) = &*cached {
            let mut decoded = decoded.clone();
            decoded.texture.base_level_only = base_level_only;
            return Ok(decoded);
        }
        let texture = read()?;
        *cached = Some(texture.clone());
        Ok(texture)
    })
}

fn decode(source: &[u8], base_level_only: bool, keep_alpha: bool) -> Result<Texture> {
    let mut decoder = png::Decoder::new_with_limits(
        Cursor::new(source),
        png::Limits {
            bytes: 2 * MAX_RGBA,
        },
    );
    decoder.set_ignore_text_chunk(true);
    decoder.set_ignore_iccp_chunk(true);
    decoder.ignore_checksums(false);
    decoder.set_transformations(png::Transformations::normalize_to_color8());
    let info = decoder.read_header_info()?;
    let (width, height) = (info.width, info.height);
    if width > MAX_SIDE || height > MAX_SIDE || u64::from(width) * u64::from(height) > MAX_PIXELS {
        return Err(format!(
            "PNG {width}x{height} exceeds {MAX_SIDE} per side or {MAX_PIXELS} pixels"
        )
        .into());
    }
    let mut reader = decoder.read_info()?;
    if reader.info().animation_control.is_some() {
        return Err("material requires a still PNG".into());
    }
    let size = reader
        .output_buffer_size()
        .filter(|n| *n <= MAX_RGBA)
        .ok_or("PNG allocation limit exceeded")?;
    let mut src = vec![0; size];
    let frame = reader.next_frame(&mut src)?;
    reader.finish()?;
    if (frame.width, frame.height) != (width, height) || frame.bit_depth != png::BitDepth::Eight {
        return Err("unsupported PNG layout".into());
    }
    let mut rgba = Vec::with_capacity((4 * width * height) as usize);
    let channels = frame.color_type.samples();
    for p in src[..frame.buffer_size()].chunks_exact(channels) {
        let [r, g, b] = if channels < 3 {
            [p[0]; 3]
        } else {
            [p[0], p[1], p[2]]
        };
        let alpha = if keep_alpha && matches!(channels, 2 | 4) {
            p[channels - 1]
        } else {
            255
        };
        rgba.extend_from_slice(&[r, g, b, alpha]);
    }
    if rgba.len() != (4 * width * height) as usize {
        return Err("incomplete PNG rows".into());
    }
    Ok(Texture {
        width,
        height,
        rgba: rgba.into(),
        base_level_only,
    })
}

/// Bundled assets never resolve a URI against the process working directory.
pub(super) enum Files<'a> {
    Disk(&'a Path, &'a Path),
    Bundle(&'a [(&'a str, &'a [u8])]),
}

pub(super) struct Sources<'a> {
    pub root: &'a Value,
    pub bin: &'a [u8],
    pub files: Files<'a>,
    pub revision: &'a mut Fnv64,
}

fn factor(v: &Value) -> Result<f32> {
    v.as_f64()
        .filter(|f| (0.0..=1.0).contains(f))
        .map(|f| f as f32)
        .ok_or_else(|| "material factor outside 0..1".into())
}

impl Sources<'_> {
    fn bytes(&self, image: &Value) -> Result<Vec<u8>> {
        fields(image, "image", &["mimeType", "uri", "bufferView"])?;
        if image.get("mimeType").is_some_and(|v| v != "image/png") {
            return Err("expected an image/png texture".into());
        }
        match (image.get("uri"), image.get("bufferView")) {
            (Some(uri), None) => {
                let uri = uri.as_str().ok_or("invalid PNG uri")?;
                if let Some(data) = uri.strip_prefix("data:image/png;base64,") {
                    return embedded(data);
                }
                if !uri.ends_with(".png") || uri.contains(['/', '\\', ':', '%', '?', '#']) {
                    return Err("texture needs a sibling .png file or embedded PNG".into());
                }
                match self.files {
                    Files::Disk(dir, path) => {
                        asset::bytes(dir, &path.with_file_name(uri), ASSET_BYTES)
                    }
                    Files::Bundle(images) => images
                        .iter()
                        .find(|(name, _)| *name == uri)
                        .map(|(_, data)| data.to_vec())
                        .ok_or_else(|| format!("unknown bundled texture {uri}").into()),
                }
            }
            (None, Some(idx)) if image["mimeType"] == "image/png" => {
                let view = &self.root["bufferViews"][number(idx, "image bufferView")?];
                if view["buffer"] != 0 || view.get("byteStride").is_some() {
                    return Err("invalid PNG buffer view".into());
                }
                fields(
                    view,
                    "PNG buffer view",
                    &["buffer", "byteOffset", "byteLength"],
                )?;
                let offset = optional(view, "byteOffset", 0)?;
                let len = number(&view["byteLength"], "PNG byteLength")?;
                self.bin
                    .get(offset..)
                    .and_then(|b| b.get(..len))
                    .map(|s| s.to_vec())
                    .ok_or_else(|| "PNG buffer view outside glTF buffer".into())
            }
            _ => Err("texture needs one local PNG source".into()),
        }
    }

    fn map(&mut self, reference: &Value, name: &str) -> Result<Decoded> {
        let get = || -> Result<(Vec<u8>, bool)> {
            if reference.is_null() {
                return Err("missing texture".into());
            }
            if optional(reference, "texCoord", 0)? != 0 || reference.get("extensions").is_some() {
                return Err("only untransformed TEXCOORD_0 is supported".into());
            }
            if name == "normal" {
                fields(reference, "normal texture", &["index", "texCoord", "scale"])?;
                if reference
                    .get("scale")
                    .is_some_and(|v| v.as_f64() != Some(1.0))
                {
                    return Err("expected normal map scale 1".into());
                }
            } else {
                fields(reference, "texture reference", &["index", "texCoord"])?;
            }
            let tex = &self.root["textures"][number(&reference["index"], "texture index")?];
            fields(tex, "texture", &["source", "sampler"])?;
            let base_level_only = if let Some(i) = tex.get("sampler") {
                let sampler = &self.root["samplers"][number(i, "sampler index")?];
                fields(
                    sampler,
                    "sampler",
                    &["wrapS", "wrapT", "minFilter", "magFilter"],
                )?;
                if !sampler.is_object()
                    || optional(sampler, "wrapS", 10497)? != 10497
                    || optional(sampler, "wrapT", 10497)? != 10497
                {
                    return Err("expected a repeat sampler".into());
                }
                if optional(sampler, "magFilter", 9729)? != 9729
                    || optional(sampler, "minFilter", 9729)? != 9729
                {
                    return Err("expected linear texture filters without mipmaps".into());
                }
                sampler.get("minFilter").is_some()
            } else {
                false
            };
            let image = &self.root["images"][number(&tex["source"], "texture source")?];
            Ok((self.bytes(image)?, base_level_only))
        };
        let (bytes, base_level_only) = get().map_err(|e| format!("{name} map: {e}"))?;
        let image = load_image(&bytes, base_level_only, false)
            .map_err(|e| format!("{name} map: invalid PNG: {e}"))?;
        self.revision.write_u64(bytes.len() as u64);
        self.revision.write(&bytes);
        Ok(image)
    }

    pub fn material(&mut self, primitive: &Value) -> Result<Option<Surface>> {
        let Some(id) = primitive.get("material") else {
            if ["textures", "images", "materials", "samplers"]
                .iter()
                .any(|k| self.root.get(*k).is_some())
            {
                return Err("glTF triangle primitive needs its material index".into());
            }
            return Ok(None);
        };
        let mat = &self.root["materials"][number(id, "material index")?];
        if !mat.is_object()
            || mat.get("alphaMode").is_some_and(|v| v != "OPAQUE")
            || mat.get("doubleSided").is_some_and(|v| v != false)
        {
            return Err("expected an opaque single-sided glTF material without extra maps".into());
        }
        fields(
            mat,
            "material",
            &[
                "alphaMode",
                "doubleSided",
                "pbrMetallicRoughness",
                "normalTexture",
                "emissiveFactor",
            ],
        )?;
        // Exporters sometimes serialize the non-emitting glTF default.
        if let Some(emission) = mat.get("emissiveFactor")
            && !emission
                .as_array()
                .is_some_and(|rgb| rgb.len() == 3 && rgb.iter().all(|v| v.as_f64() == Some(0.)))
        {
            return Err("unsupported glTF emissiveFactor, expected [0, 0, 0]".into());
        }
        let pbr = &mat["pbrMetallicRoughness"];
        fields(
            pbr,
            "pbrMetallicRoughness",
            &[
                "baseColorTexture",
                "baseColorFactor",
                "metallicRoughnessTexture",
                "roughnessFactor",
                "metallicFactor",
            ],
        )?;
        let tint = if let Some(v) = pbr.get("baseColorFactor") {
            if v.as_array().map(Vec::len) != Some(4) || factor(&v[3])? != 1. {
                return Err("expected four baseColorFactor channels and opaque alpha".into());
            }
            [factor(&v[0])?, factor(&v[1])?, factor(&v[2])?]
        } else {
            [1.; 3]
        };
        let colour = self.map(&pbr["baseColorTexture"], "colour")?.texture;
        let normal = self.map(&mat["normalTexture"], "normal")?;
        let roughness = self
            .map(&pbr["metallicRoughnessTexture"], "roughness")?
            .texture;
        let valid = normal.valid_normal.get_or_init(|| {
            normal.texture.rgba.as_chunks::<4>().0.iter().all(|p| {
                let squared = p[..3]
                    .iter()
                    .map(|&x| {
                        let v = f32::from(x) / 127.5 - 1.;
                        v * v
                    })
                    .sum::<f32>();
                (0.5..=1.5).contains(&squared) && p[2] >= 128
            })
        });
        if !valid {
            return Err("normal map has a zero, inverted or invalid tangent-space normal".into());
        }
        let normal = normal.texture;
        Ok(Some(Surface {
            colour,
            normal,
            roughness,
            tint,
            roughness_factor: pbr.get("roughnessFactor").map_or(Ok(1.), factor)?,
            metallic_factor: pbr.get("metallicFactor").map_or(Ok(1.), factor)?,
        }))
    }
}
