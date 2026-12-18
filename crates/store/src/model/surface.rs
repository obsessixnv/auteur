//! Opaque textured glTF. Resolve, decode and validate all material sources
//! before changing a world. Neither the kernel nor the renderer reads paths.
use super::{
    ASSET_BYTES, Occlusion, Surface, Texture, asset,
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

#[derive(Clone, Copy)]
pub(crate) enum ImageUse {
    Opaque,
    Projected,
    Panel,
}

impl ImageUse {
    fn pixels(self) -> u64 {
        match self {
            Self::Panel => 2 * MAX_PIXELS,
            Self::Opaque | Self::Projected => MAX_PIXELS,
        }
    }

    fn check(self, width: u32, height: u32) -> Result<()> {
        let limit = self.pixels();
        if width > MAX_SIDE || height > MAX_SIDE || u64::from(width) * u64::from(height) > limit {
            return Err(format!(
                "PNG {width}x{height} exceeds {MAX_SIDE} per side or {limit} pixels"
            )
            .into());
        }
        Ok(())
    }

    fn alpha(self) -> bool {
        !matches!(self, Self::Opaque)
    }
}

// A campaign may use the same few images in hundreds of different meshes.
// Check paths, lengths, revisions and sampler for each use. Share decoded
// pixels and their normal validation only for an exact match. Bound retained
// PNG keys independently of the world's own assets.
type Slot = Arc<Mutex<Option<Decoded>>>;

const MAX_KEYS: usize = 4096;
const MAX_ENCODED: usize = 64 * 1024 * 1024;

struct Cached {
    slot: Slot,
    touched: u64,
}

#[derive(Default)]
struct Images {
    // Opaque maps and sprites keep distinct alpha semantics.
    tables: [BTreeMap<Arc<[u8]>, Cached>; 2],
    bytes: usize,
    clock: u64,
}

impl Images {
    fn slot(&mut self, source: &[u8], keep_alpha: bool, budget: usize) -> Option<Slot> {
        let table = usize::from(keep_alpha);
        self.clock += 1;
        if let Some(entry) = self.tables[table].get_mut(source) {
            entry.touched = self.clock;
            return Some(entry.slot.clone());
        }
        let remaining = budget.checked_sub(source.len())?;
        while self.bytes > remaining
            || self.tables.iter().map(BTreeMap::len).sum::<usize>() >= MAX_KEYS
        {
            self.evict()?;
        }
        self.bytes += source.len();
        let slot = Slot::default();
        self.tables[table].insert(
            source.into(),
            Cached {
                slot: slot.clone(),
                touched: self.clock,
            },
        );
        Some(slot)
    }

    // Later levels bring their own sets of shared maps. Keep hot sources
    // and never displace a decoder or a waiting reader. If every slot is
    // busy, the caller decodes independently under the usual image limits.
    fn evict(&mut self) -> Option<()> {
        let (table, key, _) = self
            .tables
            .iter()
            .enumerate()
            .flat_map(|(i, table)| table.iter().map(move |(key, entry)| (i, key, entry)))
            .filter(|(_, _, entry)| Arc::strong_count(&entry.slot) == 1)
            .min_by_key(|(_, _, entry)| entry.touched)?;
        let key = key.clone();
        self.tables[table].remove(&key);
        self.bytes -= key.len();
        Some(())
    }
}

#[derive(Clone)]
struct Decoded {
    texture: Texture,
    // Loading a colour or finish map says nothing about normal validity.
    // The first normal use must still check every pixel.
    valid_normal: Arc<OnceLock<bool>>,
    // Share the last fractional-strength conversion of this exact image
    // within an import. Never retain extra maps after the last user drops.
    adjusted: Arc<Mutex<Option<Adjusted>>>,
}

struct Adjusted {
    strength: f32,
    pixels: std::sync::Weak<[u8]>,
}

impl Decoded {
    fn with_strength(mut self, strength: f32) -> Texture {
        // glTF specifies 1 + strength * (red - 1). Do it once in linear
        // space, before mip filtering. Preserve G/B and the source cache.
        if strength != 1. {
            let mut last = self.adjusted.lock().unwrap();
            if let Some(item) = &*last
                && item.strength == strength
                && let Some(pixels) = item.pixels.upgrade()
            {
                self.texture.rgba = pixels;
            } else {
                let table: [u8; 256] =
                    std::array::from_fn(|r| (255. - strength * (255 - r) as f32).round() as u8);
                for red in Arc::make_mut(&mut self.texture.rgba).iter_mut().step_by(4) {
                    *red = table[*red as usize];
                }
                *last = Some(Adjusted {
                    strength,
                    pixels: Arc::downgrade(&self.texture.rgba),
                });
            }
        }
        self.texture
    }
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
    load_image(source, base_level_only, ImageUse::Opaque).map(|d| d.texture)
}

/// Keep authored alpha for both screen and projected artwork.
pub(crate) fn sprite_sheet(source: &[u8], kind: ImageUse) -> Result<Texture> {
    load_image(source, true, kind).map(|d| d.texture)
}

fn load_image(source: &[u8], base_level_only: bool, kind: ImageUse) -> Result<Decoded> {
    let read = || -> Result<Decoded> {
        Ok(Decoded {
            texture: decode(source, base_level_only, kind)?,
            valid_normal: Arc::default(),
            adjusted: Arc::default(),
        })
    };
    IMAGES.with_borrow(|current| {
        let Some(images) = current else {
            return read();
        };
        let slot = images
            .0
            .lock()
            .unwrap()
            .slot(source, kind.alpha(), MAX_ENCODED);
        let Some(slot) = slot else {
            return read();
        };
        // One independent decoder per compressed source. A failed
        // validation never publishes an image.
        let mut cached = slot.lock().unwrap();
        if let Some(decoded) = &*cached {
            // Transparent sources can be shared across uses, but a panel
            // loaded first cannot raise the limit for a projection or decal.
            kind.check(decoded.texture.width, decoded.texture.height)?;
            let mut decoded = decoded.clone();
            decoded.texture.base_level_only = base_level_only;
            return Ok(decoded);
        }
        let texture = read()?;
        *cached = Some(texture.clone());
        Ok(texture)
    })
}

fn decode(source: &[u8], base_level_only: bool, kind: ImageUse) -> Result<Texture> {
    let max_rgba = 4 * kind.pixels() as usize;
    let mut decoder = png::Decoder::new_with_limits(
        Cursor::new(source),
        png::Limits {
            bytes: 2 * max_rgba,
        },
    );
    decoder.set_ignore_text_chunk(true);
    decoder.set_ignore_iccp_chunk(true);
    decoder.ignore_checksums(false);
    decoder.set_transformations(png::Transformations::normalize_to_color8());
    let info = decoder.read_header_info()?;
    let (width, height) = (info.width, info.height);
    kind.check(width, height)?;
    let mut reader = decoder.read_info()?;
    if reader.info().animation_control.is_some() {
        return Err("material requires a still PNG".into());
    }
    let size = reader
        .output_buffer_size()
        .filter(|n| *n <= max_rgba)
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
        let alpha = if kind.alpha() && matches!(channels, 2 | 4) {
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
#[derive(Clone, Copy)]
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
            } else if name != "occlusion" {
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
        let image = load_image(&bytes, base_level_only, ImageUse::Opaque)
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
                "occlusionTexture",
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
        let finish = &pbr["metallicRoughnessTexture"];
        let finish_map = self.map(finish, "roughness")?;
        let (roughness, occlusion) = if let Some(ao) = mat.get("occlusionTexture") {
            fields(ao, "occlusionTexture", &["index", "texCoord", "strength"])?;
            if optional(ao, "texCoord", 0)? != 0 {
                return Err("occlusionTexture requires TEXCOORD_0".into());
            }
            let strength = ao
                .get("strength")
                .map_or(Ok(1.), factor)
                .map_err(|e| format!("occlusionTexture strength: {e}"))?;
            let i = number(&ao["index"], "occlusionTexture index")?;
            let j = number(&finish["index"], "finish index")?;
            if i == j {
                (finish_map.with_strength(strength), Some(Occlusion::Packed))
            } else {
                let map = self.map(ao, "occlusion")?;
                if self.root["textures"][i]["source"] == self.root["textures"][j]["source"] {
                    return Err(
                        "occlusionTexture sharing the finish image must share its texture index"
                            .into(),
                    );
                }
                (
                    finish_map.texture,
                    Some(Occlusion::Separate(map.with_strength(strength))),
                )
            }
        } else {
            (finish_map.texture, None)
        };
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
            occlusion,
            tint,
            roughness_factor: pbr.get("roughnessFactor").map_or(Ok(1.), factor)?,
            metallic_factor: pbr.get("metallicFactor").map_or(Ok(1.), factor)?,
        }))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn new_maps_displace_the_least_recent_idle_sources_across_both_tables() {
        let mut images = Images::default();
        let hot = Arc::downgrade(&images.slot(b"aa", false, 6).unwrap());
        let cold = Arc::downgrade(&images.slot(b"bb", true, 6).unwrap());
        let busy = images.slot(b"cc", false, 6).unwrap();
        assert!(Arc::ptr_eq(
            &hot.upgrade().unwrap(),
            &images.slot(b"aa", false, 6).unwrap()
        ));

        let incoming = images.slot(b"dd", false, 6).unwrap();
        assert!(cold.upgrade().is_none());
        assert!(hot.upgrade().is_some());
        assert!(images.slot(b"oversize", true, 6).is_none());
        assert!(hot.upgrade().is_some());

        // The oldest slot still has a reader, so it must survive eviction.
        let alpha = images.slot(b"dd", true, 6).unwrap();
        assert!(!Arc::ptr_eq(&incoming, &alpha));
        assert!(hot.upgrade().is_none());
        assert!(images.slot(b"ee", false, 6).is_none());
        assert!(Arc::ptr_eq(&busy, &images.slot(b"cc", false, 6).unwrap()));
        assert_eq!(images.bytes, 6);

        drop((busy, incoming, alpha));
        let next = images.slot(b"large", false, 6).unwrap();
        assert_eq!(images.bytes, 5);
        assert!(Arc::ptr_eq(
            &next,
            &images.slot(b"large", false, 6).unwrap()
        ));
    }

    #[test]
    fn a_full_table_admits_new_images_and_keeps_real_pixels_alive() {
        let mut bytes = vec![];
        let mut encoder = png::Encoder::new(&mut bytes, 1, 1);
        encoder.set_color(png::ColorType::Rgba);
        let mut writer = encoder.write_header().unwrap();
        writer.write_image_data(&[7, 42, 91, 64]).unwrap();
        writer.finish().unwrap();

        sharing_textures(|| {
            let first = image(&bytes, false).unwrap();
            let cache = Decodes::current().unwrap();
            {
                let mut images = cache.0.lock().unwrap();
                for i in 0..MAX_KEYS {
                    images
                        .slot(&i.to_le_bytes(), i % 2 == 0, MAX_ENCODED)
                        .unwrap();
                }
                assert_eq!(images.bytes, MAX_KEYS * size_of::<usize>());
            }
            let again = image(&bytes, true).unwrap();
            assert!(again.base_level_only);
            assert_eq!(first.rgba, again.rgba);
            assert!(!Arc::ptr_eq(&first.rgba, &again.rgba));
            assert!(Arc::ptr_eq(
                &again.rgba,
                &image(&bytes, false).unwrap().rgba
            ));
            assert_eq!(&*first.rgba, &[7, 42, 91, 255]);
            let sheet = sprite_sheet(&bytes, ImageUse::Panel).unwrap();
            assert_eq!(&*sheet.rgba, &[7, 42, 91, 64]);
            assert!(Arc::ptr_eq(
                &sheet.rgba,
                &sprite_sheet(&bytes, ImageUse::Projected).unwrap().rgba
            ));
            assert!(image(&bytes[..bytes.len() - 3], false).is_err());
            let images = cache.0.lock().unwrap();
            assert_eq!(
                images.tables.iter().map(BTreeMap::len).sum::<usize>(),
                MAX_KEYS
            );
            assert!(images.bytes <= MAX_ENCODED);
        });
    }
}
