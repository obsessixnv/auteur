//! Check uploaded bytes against direct area integration over original texels.
//! The reference uses independent sRGB transfer functions, scalar arithmetic
//! and floating-point rectangles rather than scanline prefixes.
use super::super::{Maps, Surface, Texture, style::RenderMode};
use super::Map;
use bevy::{
    image::{ImageAddressMode, ImageFilterMode, ImageSampler},
    prelude::{Assets, Image, Srgba, World},
    render::render_resource::TextureFormat,
};

#[test]
fn srgb_table_matches_direct_rounding_at_edges_and_between_them() {
    let check = |x: f32| {
        let expected = (f64::from(Srgba::gamma_function_inverse(x)) * 255.).round() as u8;
        assert_eq!(super::encoded(x), expected, "{x:?}");
    };
    for i in 0..=65536 {
        let x = i as f32 / 65536.;
        check(x.next_down());
        check(x);
        check(x.next_up());
    }
    // Test the floats on both sides of every mathematical half-byte
    // boundary, including the linear toe of the curve.
    for byte in 0..255 {
        let threshold = linear((f64::from(byte) + 0.5) / 255.) as f32;
        for bits in threshold.to_bits() - 8..=threshold.to_bits() + 8 {
            check(f32::from_bits(bits));
        }
    }
}

fn unit(v: [f64; 3]) -> [f64; 3] {
    let len = v.iter().map(|x| x * x).sum::<f64>().sqrt();
    v.map(|x| x / len)
}

fn linear(c: f64) -> f64 {
    if c < 0.04045 {
        c / 12.92
    } else {
        ((c + 0.055) / 1.055).powf(2.4)
    }
}

fn srgb(c: f64) -> f64 {
    if c < 0.0031308 {
        c * 12.92
    } else {
        1.055 * c.powf(1. / 2.4) - 0.055
    }
}

fn reference(map: &Texture, kind: Map, w: u32, h: u32, x: u32, y: u32) -> [u8; 4] {
    let u = |i| f64::from(i * map.width) / f64::from(w);
    let v = |i| f64::from(i * map.height) / f64::from(h);
    let (left, right, top, bottom) = (u(x), u(x + 1), v(y), v(y + 1));
    let mut total = [0.; 3];
    for j in top.floor() as u32..bottom.ceil() as u32 {
        let dy = bottom.min(f64::from(j + 1)) - top.max(f64::from(j));
        for i in left.floor() as u32..right.ceil() as u32 {
            let dx = right.min(f64::from(i + 1)) - left.max(f64::from(i));
            let offset = 4 * (j * map.width + i) as usize;
            let p = [0, 1, 2].map(|c| f64::from(map.rgba[offset + c]) / 255.);
            let values = match kind {
                Map::Colour => p.map(linear),
                Map::Normal => unit(p.map(|x| x * 2. - 1.)),
                Map::Finish => [p[0], p[1] * p[1], p[2]],
            };
            for c in 0..3 {
                total[c] += values[c] * dx * dy;
            }
        }
    }
    let mean = total.map(|sum| sum / ((right - left) * (bottom - top)));
    let rgb = match kind {
        Map::Colour => mean.map(srgb),
        Map::Normal => unit(mean).map(|v| v * 0.5 + 0.5),
        Map::Finish => [mean[0], mean[1].sqrt(), mean[2]],
    };
    let [r, g, b] = rgb.map(|c| (c * 255.).round() as u8);
    [r, g, b, 255]
}

fn texture(width: u32, height: u32, mut seed: u32, normal: bool) -> Texture {
    let mut rgba = Vec::new();
    for _ in 0..width * height {
        seed ^= seed << 13;
        seed ^= seed >> 17;
        seed ^= seed << 5;
        let [r, g, b, _] = seed.to_le_bytes();
        let rgb = if normal {
            // Different legal lengths expose an average of unnormalised bytes.
            let [x, y] = [r, g].map(|c| (f64::from(c) - 127.5) / 192.);
            let gain = 0.76 + f64::from(b) / 620.;
            [x, y, (1. - x * x - y * y).sqrt()].map(|v| (127.5 + 127.5 * gain * v).round() as u8)
        } else {
            [r, g, b]
        };
        rgba.extend(rgb);
        rgba.push(255);
    }
    Texture {
        width,
        height,
        rgba: rgba.into(),
        base_level_only: false,
    }
}

fn sample(width: u32, height: u32, seed: u32) -> Surface {
    Surface {
        colour: texture(width, height, seed, false),
        normal: texture(width, height, seed + 100, true),
        roughness: texture(width, height, seed + 200, false),
        ..Default::default()
    }
}

fn check(surface: &Surface, mode: RenderMode) -> (usize, u8) {
    let mut world = World::new();
    world.insert_resource(mode);
    world.init_resource::<Assets<Image>>();
    let handles = Maps::new(&mut world, surface);
    let images = world.resource::<Assets<Image>>();
    let mut worst = 0;
    let mut samples = 0;
    for (handle, map, kind) in [
        (handles.colour, &surface.colour, Map::Colour),
        (handles.normal, &surface.normal, Map::Normal),
        (handles.roughness, &surface.roughness, Map::Finish),
    ] {
        let image = images.get(&handle).unwrap();
        let desc = &image.texture_descriptor;
        let (mut w, mut h) = (map.width, map.height);
        assert_eq!((desc.size.width, desc.size.height), (w, h));
        assert_eq!(desc.size.depth_or_array_layers, 1);
        assert_eq!(
            desc.format,
            match kind {
                Map::Colour => TextureFormat::Rgba8UnormSrgb,
                _ => TextureFormat::Rgba8Unorm,
            }
        );
        let ImageSampler::Descriptor(sampler) = &image.sampler else {
            panic!("expected an explicit repeat sampler");
        };
        assert_eq!(sampler.address_mode_u, ImageAddressMode::Repeat);
        assert_eq!(sampler.address_mode_v, ImageAddressMode::Repeat);
        assert_eq!(sampler.min_filter, ImageFilterMode::Linear);
        assert_eq!(sampler.mag_filter, ImageFilterMode::Linear);
        assert_eq!(sampler.mipmap_filter, ImageFilterMode::Linear);
        assert_eq!(sampler.lod_min_clamp, 0.);
        assert!(sampler.lod_max_clamp >= (desc.mip_level_count - 1) as f32);
        let bytes = image.data.as_ref().unwrap();
        let (base, mut mips) = bytes.split_at(map.rgba.len());
        assert_eq!(base, map.rgba.as_ref());
        let mut count = 1;
        if mode != RenderMode::Judge && !map.base_level_only {
            while w > 1 || h > 1 {
                count += 1;
                w = (w / 2).max(1);
                h = (h / 2).max(1);
                for y in 0..h {
                    for x in 0..w {
                        let expected = reference(map, kind, w, h, x, y);
                        let (pixel, tail) = mips.split_at(4);
                        mips = tail;
                        for c in 0..4 {
                            let error = expected[c].abs_diff(pixel[c]);
                            assert!(error <= 1, "{w}x{h} ({x},{y}) {pixel:?} vs {expected:?}");
                            worst = worst.max(error);
                        }
                        assert_eq!(pixel[3], 255);
                        if matches!(kind, Map::Normal) {
                            let length = pixel[..3]
                                .iter()
                                .map(|&v| (f64::from(v) / 127.5 - 1.).powi(2))
                                .sum::<f64>()
                                .sqrt();
                            assert!(pixel[2] >= 128 && (length - 1.).abs() < 0.007);
                        }
                        samples += 1;
                    }
                }
            }
        }
        assert_eq!(desc.mip_level_count, count);
        assert!(mips.is_empty());
    }
    (samples, worst)
}

macro_rules! reference_cases {
    ($($name:ident: $seed:literal, $w:literal, $h:literal;)*) => {
        $(
            #[test]
            fn $name() {
                let surface = sample($w, $h, $seed);
                let (samples, worst) = check(&surface, RenderMode::Pbr(Default::default()));
                assert!(samples >= 3);
                println!("seed {} {}x{} {samples} mip texels, max byte error {worst}", $seed, $w, $h);
                assert_eq!(check(&surface, RenderMode::Judge), (0, 0));
            }
        )*
    }
}

reference_cases! {
    two_by_two: 86501, 2, 2;
    single_odd_row: 86502, 7, 1;
    single_odd_column: 86503, 1, 9;
    smallest_odd_square: 86504, 3, 3;
    short_row: 86505, 2, 1;
    short_column: 86506, 1, 2;
    odd_width: 86507, 17, 8;
    odd_height: 86508, 16, 9;
    two_primes: 86509, 11, 13;
    odd_wide: 86510, 101, 3;
    odd_tall: 86511, 5, 107;
    even_then_odd: 86512, 38, 42;
    odd_then_even: 86513, 65, 33;
    square_power_of_two: 86514, 32, 32;
    wide_power_of_two: 86515, 64, 4;
    tall_power_of_two: 86516, 8, 128;
    largest_row: 86517, 4096, 1;
    largest_column: 86518, 1, 4096;
    long_prime_row: 86519, 4093, 3;
    long_prime_column: 86520, 3, 4093;
    several_odd_reductions: 86521, 127, 63;
    near_square: 86522, 111, 108;
    sign_aspect: 86523, 768, 216;
    landscape_aspect: 86524, 288, 384;
}

#[test]
fn unequal_map_sizes_and_linear_overrides_are_independent() {
    for seed in 0..24 {
        let mut surface = sample(10 + seed, 7, 86601 + seed);
        surface.normal = texture(3, 5 + seed, 86701 + seed, true);
        surface.roughness = texture(2, 1, 86801 + seed, false);
        surface.colour.base_level_only = seed & 1 != 0;
        surface.normal.base_level_only = seed & 2 != 0;
        surface.roughness.base_level_only = seed & 4 != 0;
        let (samples, _) = check(&surface, RenderMode::Pbr(Default::default()));
        assert_eq!(samples == 0, seed & 7 == 7);
    }
    assert_eq!(
        check(&sample(1, 1, 86901), RenderMode::Pbr(Default::default())),
        (0, 0)
    );
}

#[test]
fn black_white_opposed_normals_and_mixed_polish_have_different_midpoints() {
    let mut surface = sample(2, 1, 86902);
    surface.colour.rgba = [0, 0, 0, 255, 255, 255, 255, 255].into();
    surface.normal.rgba = [255, 128, 128, 255, 0, 127, 128, 255].into();
    surface.roughness.rgba = surface.colour.rgba.clone();
    let mut world = World::new();
    world.insert_resource(RenderMode::Pbr(Default::default()));
    world.init_resource::<Assets<Image>>();
    let maps = Maps::new(&mut world, &surface);
    let images = world.resource::<Assets<Image>>();
    for (map, expected) in [
        (maps.colour, [188, 188, 188, 255]),
        (maps.normal, [128, 128, 255, 255]),
        (maps.roughness, [128, 180, 128, 255]),
    ] {
        assert_eq!(
            &images.get(&map).unwrap().data.as_ref().unwrap()[8..],
            expected
        );
    }
}

#[test]
fn batched_maps_match_the_sequential_upload_byte_for_byte_before_draw() {
    use super::super::LiveImages;
    let mut world = World::new();
    world.insert_resource(RenderMode::Pbr(Default::default()));
    world.init_resource::<Assets<Image>>();
    let mut stage = LiveImages::default();
    let mut batch = stage.batch();
    let mut pairs = Vec::new();
    for (width, height) in [(321, 235), (512, 128), (407, 133)] {
        let surface = sample(width, height, 86903 + width);
        let reference = Maps::new(&mut world, &surface);
        // Load directly to isolate the upload table from mesh and paint.
        if let Some(previous) = batch.previous.take() {
            previous.seed(&mut batch.uploads, &mut batch.emissive);
        }
        let test = Maps::load(&mut world, &surface, None, None, &mut batch.uploads);
        pairs.extend([
            (test.colour, reference.colour),
            (test.normal, reference.normal),
            (test.roughness, reference.roughness),
        ]);
    }
    assert_eq!(world.resource::<Assets<Image>>().len(), 9);
    batch.finish(&mut world);
    let images = world.resource::<Assets<Image>>();
    assert_eq!(images.len(), 18);
    for (test, reference) in pairs {
        assert_ne!(test, reference);
        let a = images.get(&test).unwrap();
        let b = images.get(&reference).unwrap();
        assert_eq!(
            a.texture_descriptor.mip_level_count,
            b.texture_descriptor.mip_level_count
        );
        assert_eq!(a.texture_descriptor.format, b.texture_descriptor.format);
        assert_eq!(a.texture_descriptor.size, b.texture_descriptor.size);
        assert_eq!(a.data, b.data);
    }
}

// Preserve uploaded and cached bytes across the two paths, including
// averages of opposing normals and rows or columns that collapse to one.
#[test]
fn binary_grid_matches_fractional_filter_byte_for_byte() {
    fn check<const CHANNELS: usize>(w: usize, h: usize, source: &[u8], kind: Map) {
        use super::{DVec3, Extent3d, Level};
        let size = Extent3d {
            width: w as u32,
            height: h as u32,
            depth_or_array_layers: 1,
        };
        let mut actual = vec![0; Map::tail_size(size) / 4 * CHANNELS];
        kind.filter::<CHANNELS>(size, source, &mut actual);
        let mut expected = vec![0; actual.len()];
        let (mut width, mut height, mut offset) = (w, h, 0);
        let mut prefix = vec![DVec3::ZERO; w + 1];
        while width > 1 || height > 1 {
            width = (width / 2).max(1);
            height = (height / 2).max(1);
            let mut level = Level {
                offset,
                height,
                row: vec![DVec3::ZERO; width],
            };
            for (y, line) in source.chunks_exact(4 * w).enumerate() {
                for (x, pixel) in line.as_chunks::<4>().0.iter().enumerate() {
                    prefix[x + 1] = prefix[x] + kind.decode(*pixel);
                }
                level.fractional::<CHANNELS>(kind, &prefix, y, h, &mut expected);
            }
            offset = level.offset;
        }
        assert_eq!(offset, actual.len());
        assert_eq!(actual, expected, "{w}x{h} with {CHANNELS} channels");
    }
    for (w, h) in [(1, 1), (64, 1), (1, 64), (64, 4), (8, 128), (32, 32)] {
        let map = texture(w, h, 0x0c07_d123, false);
        for kind in [Map::Colour, Map::Normal, Map::Finish] {
            check::<3>(w as usize, h as usize, &map.rgba, kind);
            check::<4>(w as usize, h as usize, &map.rgba, kind);
        }
    }
    let opposed = [26, 135, 127, 255, 229, 120, 128, 255].repeat(128);
    check::<3>(16, 16, &opposed, Map::Normal);
    check::<4>(16, 16, &opposed, Map::Normal);
}
