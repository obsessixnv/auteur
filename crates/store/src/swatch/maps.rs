use super::{
    field::{Site, mix, smooth},
    recipe::{Recipe, Surface, Wear},
    scan, surface,
};
use kernel::Result;
use rmcp::serde_json::{self, Value, json};
use std::{fs::OpenOptions, io::Write, path::Path, sync::LazyLock};

pub(super) struct Maps {
    pub base: Vec<u8>,
    pub normal: Vec<u8>,
    pub height: Vec<u16>,
    pub roughness: Vec<u8>,
    pub metal: Vec<u8>,
    pub occlusion: Vec<u8>,
}

fn byte(x: f32) -> u8 {
    (255. * x).round() as u8
}

pub(super) fn linear(c: u8) -> f32 {
    static TABLE: LazyLock<[f32; 256]> = LazyLock::new(|| {
        std::array::from_fn(|i| {
            let v = i as f32 / 255.;
            if v <= 0.04045 {
                v / 12.92
            } else {
                libm::powf((v + 0.055) / 1.055, 2.4)
            }
        })
    });
    TABLE[c as usize]
}

fn srgb(c: f32) -> u8 {
    static TABLE: LazyLock<Vec<u8>> = LazyLock::new(|| {
        (0..=65535)
            .map(|i| {
                let v = i as f32 / 65535.;
                byte(if v <= 0.0031308 {
                    12.92 * v
                } else {
                    1.055 * libm::powf(v, 1. / 2.4) - 0.055
                })
            })
            .collect()
    });
    TABLE[(c * 65535.).round() as u16 as usize]
}

pub(super) fn bake(s: &Recipe, root: &Path) -> Result<Maps> {
    let n = s.pixels;
    let mask = if let Some(Wear::Mask { file, .. }) = &s.wear {
        Some(scan::scalar(root, file, n)?)
    } else {
        None
    };
    let pressure = |p: Site, i: usize| p.pressure(s.wear.as_ref(), mask.as_ref().map(|m| m[i]));
    let scale = if let Surface::Scan { normal_scale, .. } = s.surface {
        Some(normal_scale)
    } else {
        None
    };
    let mut m = if scale.is_some() {
        scan::load(s, root)?
    } else {
        let count = n * n;
        let mut m = Maps {
            base: Vec::with_capacity(count * 3),
            normal: Vec::with_capacity(count * 3),
            height: Vec::with_capacity(count),
            roughness: Vec::with_capacity(count),
            metal: Vec::with_capacity(count),
            occlusion: Vec::with_capacity(count),
        };
        for i in 0..count {
            let p = Site::new(s, i);
            let material = surface::sample(s, p, pressure(p, i));
            m.height.push((65535. * material.height).round() as u16);
            m.base.extend(material.rgb.map(srgb));
            m.roughness.push(byte(material.roughness));
            m.metal.push(byte(material.metal));
        }
        m
    };
    let cloth = matches!(s.surface, Surface::Cloth { .. });
    for i in 0..n * n {
        let h = m.height[i] as f32 / 65535.;
        let wet = s.dampness * (1. - 0.53 * h);
        let r = m.roughness[i] as f32 / 255.;
        let mut roughness = r;
        if let Some(scale) = scale {
            let rub =
                pressure(Site::new(s, i), i) * smooth(0.18, 0.77, h) * m.occlusion[i] as f32 / 255.;
            roughness *= 1. - 0.34 * rub;
            let xyz: &mut [u8; 3] = (&mut m.normal[3 * i..3 * i + 3]).try_into().unwrap();
            *xyz = scan::unit(*xyz, scale * f64::from(1. - 0.24 * rub - 0.25 * wet), i)?;
        } else {
            let (normal, ao, variance) = geometry(&m.height, s, i, 1. - 0.31 * wet);
            m.normal.extend(normal);
            m.occlusion.push(ao);
            // GGX alpha = perceptual roughness squared. Broaden the
            // lobe where subtexel curvature would otherwise disappear.
            let alpha = r * r;
            roughness = libm::sqrtf(libm::sqrtf(alpha * alpha + 0.0625 * variance)).min(0.98);
        }
        if wet > 0. {
            let absorb = if cloth { 0.62 } else { 0.49 };
            let gain = 1. - absorb * wet * (1. - m.metal[i] as f32 / 255.);
            for c in &mut m.base[3 * i..3 * i + 3] {
                *c = srgb(linear(*c) * gain);
            }
            let target: f32 = if cloth { 0.59 } else { 0.24 };
            roughness = mix(roughness, target.min(roughness), wet);
        }
        m.roughness[i] = byte(roughness);
    }
    Ok(m)
}

/// Differentiate in metres using wrapped neighbours. Positive normal
/// green points up the PNG, opposite to increasing row number.
fn geometry(height: &[u16], s: &Recipe, i: usize, coat: f32) -> ([u8; 3], u8, f32) {
    let n = s.pixels as i32;
    let (x, y) = (i as i32 % n, i as i32 / n);
    let scale = s.relief_mm / (s.pitch() * 65535.);
    let at = |a: i32, b: i32| {
        let index = ((y + b) & (n - 1)) * n + ((x + a) & (n - 1));
        (height[index as usize] as f32 - height[i] as f32) * scale
    };
    let (l, r, t, b) = (at(-1, 0), at(1, 0), at(0, -1), at(0, 1));
    let dx = 0.5 * (l - r) * coat;
    let dy = 0.5 * (b - t) * coat;
    let norm = libm::sqrtf(1. + dx * dx + dy * dy);
    let normal = [dx, dy, 1.].map(|v| byte(0.5 + 0.5 * v / norm));
    let variance = (0.25 * ((l + r) * (l + r) + (t + b) * (t + b))).min(1.);

    // Eight horizon angles, four distances per ray. Integrate the
    // blocked fraction of a cosine-weighted upper hemisphere.
    let mut shadow = 0.;
    for (a, b) in [
        (1, 0),
        (1, 1),
        (0, 1),
        (-1, 1),
        (-1, 0),
        (-1, -1),
        (0, -1),
        (1, -1),
    ] {
        let mut peak: f32 = 0.;
        for step in [1, 3, 7, 15] {
            peak = peak.max(at(a * step, b * step) / step as f32);
        }
        let tan2 = peak * peak / (a * a + b * b) as f32;
        shadow += tan2 / (1. + tan2);
    }
    (normal, byte(1. - shadow / 8.), variance)
}

impl Maps {
    fn finish(&self) -> Vec<u8> {
        self.height
            .iter()
            .enumerate()
            .flat_map(|(i, h)| [255 - (h >> 8) as u8, self.roughness[i], self.metal[i]])
            .collect()
    }

    /// Aligned square footprints from the actual quantised maps. Use
    /// direction means and RMS roughness like the renderer's mip filter.
    /// These are source statistics, before mip quantisation or sampling.
    fn footprints(&self, n: usize) -> Vec<Value> {
        let mut result = vec![];
        let mut width = 1;
        loop {
            let mut rms_xy = 0.;
            let mut rough_sum = 0.;
            let mut alpha_sum = 0.;
            let mut least: f64 = 1.;
            for y in (0..n).step_by(width) {
                for x in (0..n).step_by(width) {
                    let mut sum = [0.; 3];
                    let mut alpha = 0.;
                    for row in y..y + width {
                        for i in row * n + x..row * n + x + width {
                            let [a, b, c] =
                                std::array::from_fn(|j| f64::from(self.normal[3 * i + j]) - 127.5);
                            let scale = 1. / libm::sqrt(a * a + b * b + c * c);
                            sum[0] += a * scale;
                            sum[1] += b * scale;
                            sum[2] += c * scale;
                            let r = f64::from(self.roughness[i]) / 255.;
                            alpha += r * r;
                        }
                    }
                    let [x, y, z] = sum;
                    let xy2 = x * x + y * y;
                    rms_xy += xy2 / (xy2 + z * z);
                    let a = alpha / (width * width) as f64;
                    let r = libm::sqrt(a);
                    least = least.min(r);
                    rough_sum += r;
                    alpha_sum += a;
                }
            }
            let count = ((n / width) * (n / width)) as f64;
            let r = rough_sum / count;
            result.push(json!({
                "texels":width, "normal_xy_rms":libm::sqrt(rms_xy / count),
                "roughness_min":least, "roughness_mean":r,
                "roughness_sd":libm::sqrt((alpha_sum / count - r*r).max(0.)),
                "mean_alpha":alpha_sum / count,
            }));
            if width == n {
                break;
            }
            width = (width * 4).min(n);
        }
        result
    }

    pub fn write(&self, s: &Recipe, output: &Path) -> Result<usize> {
        let n = s.pixels as u32;
        let mut png_bytes = 0;
        let open = |name| {
            OpenOptions::new()
                .create_new(true)
                .write(true)
                .open(output.join(name))
        };
        let height: Vec<u8> = self.height.iter().flat_map(|h| h.to_be_bytes()).collect();
        let finish = self.finish();
        use png::{
            BitDepth::{Eight, Sixteen},
            ColorType::{Grayscale, Rgb},
        };
        for (name, data, colour, depth) in [
            ("base.png", &self.base, Rgb, Eight),
            ("normal.png", &self.normal, Rgb, Eight),
            ("finish.png", &finish, Rgb, Eight),
            ("occlusion.png", &self.occlusion, Grayscale, Eight),
            ("height.png", &height, Grayscale, Sixteen),
            ("roughness.png", &self.roughness, Grayscale, Eight),
            ("metallic.png", &self.metal, Grayscale, Eight),
        ] {
            let file = open(name)?;
            let mut encoder = png::Encoder::new(&file, n, n);
            encoder.set_color(colour);
            encoder.set_depth(depth);
            if name == "base.png" {
                encoder.set_source_srgb(png::SrgbRenderingIntent::Perceptual);
            }
            let mut writer = encoder.write_header()?;
            writer.write_image_data(data)?;
            writer.finish()?;
            png_bytes += file.metadata()?.len() as usize;
        }
        let manifest = json!({
            "tile_m":s.tile_m, "pixels":s.pixels, "texel_mm":s.pitch(), "relief":s.relief(),
            "footprints":self.footprints(s.pixels),
            "gltf":{
                "images":[{"uri":"base.png"},{"uri":"normal.png"},{"uri":"finish.png"},{"uri":"occlusion.png"}],
                "textures":[{"source":0},{"source":1},{"source":2},{"source":3}],
                "materials":[{
                    "pbrMetallicRoughness":{"baseColorTexture":{"index":0},"metallicRoughnessTexture":{"index":2}},
                    "normalTexture":{"index":1},"occlusionTexture":{"index":3}
                }]
            }
        });
        let mut file = open("material.json")?;
        serde_json::to_writer_pretty(&mut file, &manifest)?;
        writeln!(file)?;
        Ok(png_bytes)
    }
}

#[test]
fn wrapped_metric_derivative_has_gl_orientation_and_a_smooth_plane_stays_glossy() {
    let source = br#"{
        "pixels":128,"tile_m":0.128,"relief_mm":1.0,
        "surface":{"kind":"leather","base":"604428","rub":"a06341","grain_mm":4}
    }"#;
    let spec = Recipe::parse(source).unwrap();
    let mut height = vec![32768; spec.pixels * spec.pixels];
    let (flat, open, variance) = geometry(&height, &spec, 0, 1.);
    assert_eq!((flat, open, variance), ([128, 128, 255], 255, 0.));
    // A 0.5 mm rise to the right and a 0.5 mm drop down the image.
    height[1] = 65535;
    height[spec.pixels - 1] = 0;
    height[spec.pixels] = 0;
    height[(spec.pixels - 1) * spec.pixels] = 65535;
    let (slope, _, variance) = geometry(&height, &spec, 0, 1.);
    assert_eq!(slope, [75, 75, 232]);
    assert!(variance < 1e-8);
    height[0] = 0;
    let (_, ao, cut) = geometry(&height, &spec, 0, 1.);
    assert!(ao < 210 && cut > 0.45);
}
