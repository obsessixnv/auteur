//! Box-filter each PBR level directly from the source. A scanline integral
//! and one pending row per level avoid a full-size floating-point texture.
use bevy::{
    math::DVec3,
    prelude::{AssetId, Assets, Handle, Image, Srgba},
    render::render_resource::{Extent3d, TextureDimension},
};
use std::{
    sync::{LazyLock, Mutex},
    thread,
};

pub(super) fn large(map: &store::model::Texture) -> bool {
    map.width * map.height >= 128 * 128
}

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub(super) enum Map {
    Colour,
    Normal,
    Finish,
}

// Reserve IDs in spawn order. Workers only touch their own CPU pixels,
// and every image is committed in order before the stage can be drawn.
#[derive(Default)]
pub(super) struct Pending(Vec<(AssetId<Image>, Map, Image)>);

impl Pending {
    pub(super) fn reserve(
        &mut self,
        images: &Assets<Image>,
        kind: Map,
        image: Image,
    ) -> Handle<Image> {
        let handle = images.reserve_handle();
        self.0.push((handle.id(), kind, image));
        handle
    }

    pub(super) fn finish(mut self, images: &mut Assets<Image>) {
        let mut queue: Vec<_> = self
            .0
            .iter_mut()
            .filter(|(_, _, image)| image.texture_descriptor.mip_level_count == 1)
            .collect();
        if queue.len() > 1 {
            let cap = if queue.len() >= 48 { 8 } else { 4 };
            let workers =
                thread::available_parallelism().map_or(1, |n| n.get().min(cap).min(queue.len()));
            queue.sort_unstable_by_key(|(_, _, image)| image.data.as_ref().unwrap().len());
            // Start the biggest images first. Always work on the calling
            // thread too, including when the OS cannot create another.
            let queue = Mutex::new(queue);
            let work = || loop {
                let Some((_, kind, image)) = queue.lock().unwrap().pop() else {
                    break;
                };
                kind.add_mips(image);
            };
            thread::scope(|scope| {
                for _ in 1..workers {
                    if thread::Builder::new().spawn_scoped(scope, work).is_err() {
                        break;
                    }
                }
                work();
            });
        } else if let Some((_, kind, image)) = queue.pop() {
            kind.add_mips(image);
        }
        for (id, _, image) in self.0 {
            images
                .insert(id, image)
                .expect("a reserved image ID is live");
        }
    }
}

// The rounded sRGB byte is constant on most short intervals in
// linear space. A bin that straddles a rounding boundary takes the
// ordinary transfer function. Binary fractions keep bin edges exact.
fn encoded(c: f32) -> u8 {
    const N: usize = 8192;
    fn transfer(v: f32) -> u8 {
        (f64::from(Srgba::gamma_function_inverse(v)) * 255.).round() as u8
    }
    static TABLE: LazyLock<[u8; N + 1]> =
        LazyLock::new(|| std::array::from_fn(|i| transfer(i as f32 / N as f32)));
    let bin = (c * N as f32) as usize;
    if bin < N && TABLE[bin] == TABLE[bin + 1] {
        TABLE[bin]
    } else {
        transfer(c)
    }
}

impl Map {
    fn decode(self, [r, g, b, _]: [u8; 4]) -> DVec3 {
        match self {
            Self::Colour => {
                static LINEAR: LazyLock<[f64; 256]> = LazyLock::new(|| {
                    std::array::from_fn(|i| f64::from(Srgba::gamma_function(i as f32 / 255.)))
                });
                DVec3::from_array([r, g, b].map(|c| LINEAR[c as usize]))
            }
            Self::Normal => {
                // Bevy unpacks all three components into [-1, 1]. Give each
                // direction equal weight even if lengths differ after packing.
                DVec3::from_array([r, g, b].map(|c| f64::from(c) - 127.5)).normalize_or(DVec3::Z)
            }
            Self::Finish => {
                // Average the GGX roughness parameter before Bevy's clamp.
                // The shader multiplies perceptual G by the authored factor,
                // then squares it. B (metalness) remains linear.
                DVec3::new(f64::from(r), f64::from(g).powi(2), f64::from(b))
            }
        }
    }

    fn encode(self, mean: DVec3) -> [u8; 4] {
        let rgb = match self {
            Self::Colour => {
                let [r, g, b] = mean.to_array().map(|c| encoded(c as f32));
                return [r, g, b, 255];
            }
            Self::Normal => mean
                .normalize_or(DVec3::Z)
                .to_array()
                .map(|c| (c + 1.) * 127.5),
            Self::Finish => [mean.x, mean.y.sqrt(), mean.z],
        };
        let [r, g, b] = rgb.map(|c| c.round() as u8);
        // The glTF importer supplies opaque RGBA8 for all three maps.
        [r, g, b, 255]
    }

    pub(super) fn add_mips(self, image: &mut Image) {
        let desc = &mut image.texture_descriptor;
        desc.mip_level_count = desc.size.max_mips(desc.dimension);
        if desc.mip_level_count <= 1 {
            return;
        }
        let extra = Self::tail_size(desc.size);
        let data = image.data.as_mut().unwrap();
        let base = data.len();
        data.reserve_exact(extra);
        data.resize(base + extra, 0);
        let (source, output) = data.split_at_mut(base);
        self.filter::<4>(desc.size, source, output);
    }

    pub(super) fn tail_size(size: Extent3d) -> usize {
        (1..size.max_mips(TextureDimension::D2))
            .map(|i| {
                let mip = size.mip_level_size(i, TextureDimension::D2);
                4 * (mip.width * mip.height) as usize
            })
            .sum()
    }

    pub(super) fn filter<const CHANNELS: usize>(
        self,
        size: Extent3d,
        source: &[u8],
        output: &mut [u8],
    ) {
        debug_assert!(matches!(CHANNELS, 3 | 4));
        let width = size.width as usize;
        let height = size.height as usize;
        let mut levels = Vec::new();
        let mut extra = 0;
        for i in 1..size.max_mips(TextureDimension::D2) {
            let size = size.mip_level_size(i, TextureDimension::D2);
            levels.push(Level {
                offset: extra,
                height: size.height as usize,
                row: vec![DVec3::ZERO; size.width as usize],
            });
            extra += CHANNELS * (size.width * size.height) as usize;
        }
        debug_assert_eq!(output.len(), extra);
        let mut prefix = vec![DVec3::ZERO; width + 1];
        for (y, line) in source.chunks_exact(4 * width).enumerate() {
            for (x, pixel) in line.as_chunks::<4>().0.iter().enumerate() {
                prefix[x + 1] = prefix[x] + self.decode(*pixel);
            }
            for level in &mut levels {
                level.integrate::<CHANNELS>(self, &prefix, y, height, output);
            }
        }
    }
}

struct Level {
    offset: usize,
    height: usize,
    row: Vec<DVec3>,
}

impl Level {
    fn integrate<const CHANNELS: usize>(
        &mut self,
        map: Map,
        prefix: &[DVec3],
        y: usize,
        height: usize,
        out: &mut [u8],
    ) {
        let width = prefix.len() - 1;
        let (w, h) = (self.row.len(), self.height);
        // With power-of-two dimensions every boundary is integral,
        // and the weights are exact binary scalings. Keep the order
        // of both the prefix differences and the vertical additions.
        if width.is_power_of_two() && height.is_power_of_two() {
            let stride = width / w;
            let rows = height / h;
            let mut left = DVec3::ZERO;
            for (j, sum) in self.row.iter_mut().enumerate() {
                let right = prefix[(j + 1) * stride];
                *sum += right - left;
                left = right;
            }
            if (y + 1).is_multiple_of(rows) {
                let scale = 1. / (stride * rows) as f64;
                let dst = &mut out[self.offset..self.offset + w * CHANNELS];
                self.offset += dst.len();
                for (sum, dst) in self.row.iter_mut().zip(dst.chunks_exact_mut(CHANNELS)) {
                    dst.copy_from_slice(&map.encode(*sum * scale)[..CHANNELS]);
                    *sum = DVec3::ZERO;
                }
            }
        } else {
            self.fractional::<CHANNELS>(map, prefix, y, height, out);
        }
    }

    fn fractional<const CHANNELS: usize>(
        &mut self,
        map: Map,
        prefix: &[DVec3],
        y: usize,
        height: usize,
        out: &mut [u8],
    ) {
        // Count horizontal distances in 1/w of a source texel and vertical
        // distances in 1/h. Every footprint then has area width * height,
        // including the fractional edges of odd and rectangular maps.
        let width = prefix.len() - 1;
        let (w, h) = (self.row.len(), self.height);
        let bottom = (y + 1) * h;
        // A source row can straddle at most one output boundary.
        let carry = bottom % height;
        let complete = carry < h;
        let full = width.is_multiple_of(w);
        let step = width / w;
        let mut left = DVec3::ZERO;
        for (x, sum) in self.row.iter_mut().enumerate() {
            let edge = (x + 1) * width;
            let (i, part) = if full {
                ((x + 1) * step, 0)
            } else {
                (edge / w, edge % w)
            };
            let mut right = prefix[i] * w as f64;
            if part != 0 {
                right += (prefix[i + 1] - prefix[i]) * part as f64;
            }
            let strip = right - left;
            left = right;
            if complete {
                *sum += strip * (h - carry) as f64;
                let rgba = map.encode(*sum / (width * height) as f64);
                debug_assert!(CHANNELS == 4 || rgba[3] == 255);
                out[self.offset..self.offset + CHANNELS].copy_from_slice(&rgba[..CHANNELS]);
                self.offset += CHANNELS;
                *sum = strip * carry as f64;
            } else {
                *sum += strip * h as f64;
            }
        }
    }
}

#[cfg(test)]
mod tests;
