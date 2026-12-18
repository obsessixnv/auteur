//! Check the bytes handed to Bevy against a separate whole-sphere integral.
use super::*;

fn rgb(c: Color) -> Vec3 {
    let c = c.to_linear();
    Vec3::new(c.red, c.green, c.blue)
}

fn sky_colour(n: Vec3) -> Vec3 {
    let [r, g, b] = sky::paint(n);
    rgb(Color::srgb_u8(r, g, b))
}

fn read_mips(image: &Image) -> Vec<Image> {
    let desc = &image.texture_descriptor;
    assert_eq!(desc.size.depth_or_array_layers, 6);
    assert_eq!(desc.size.width, desc.size.height);
    assert_eq!(desc.format, TextureFormat::Rgba16Float);
    assert_eq!(image.data_order, TextureDataOrder::MipMajor);
    assert_eq!(image.sampler, ImageSampler::linear());
    assert_eq!(
        image.texture_view_descriptor.as_ref().unwrap().dimension,
        Some(TextureViewDimension::Cube)
    );
    let mut bytes = image.data.as_ref().unwrap().as_slice();
    let mut levels = Vec::new();
    for mip in 0..desc.mip_level_count {
        let side = desc.size.width >> mip;
        let (part, rest) = bytes.split_at((6 * side * side * 8) as usize);
        bytes = rest;
        levels.push(Image::new(
            Extent3d {
                width: side,
                height: side,
                depth_or_array_layers: 6,
            },
            TextureDimension::D2,
            part.to_vec(),
            desc.format,
            RenderAssetUsages::RENDER_WORLD,
        ));
    }
    assert!(bytes.is_empty());
    levels
}

fn maps() -> (Image, Vec<Image>) {
    let mut world = World::new();
    world.init_resource::<Assets<Image>>();
    let light = environment(&mut world, false);
    let assets = world.resource::<Assets<Image>>();
    assert_eq!(light.rotation, Quat::IDENTITY);
    assert!(light.intensity > 0.);
    assert_eq!(light.intensity, sky::brightness());
    let diffuse = read_mips(assets.get(&light.diffuse_map).unwrap());
    let specular = read_mips(assets.get(&light.specular_map).unwrap());
    assert_eq!(diffuse.len(), 1);
    assert_eq!(specular.len(), 8);
    (diffuse.into_iter().next().unwrap(), specular)
}

/// Sample world space uniformly using a Fibonacci sphere. No local
/// sampling frame or importance distribution from the production code.
fn sphere() -> Vec<(Vec3, Vec3)> {
    let count = 65_536;
    (0..count)
        .map(|i| {
            let y = (2 * i + 1) as f32 / count as f32 - 1.;
            let r = (1. - y * y).sqrt();
            let (s, c) = (2.399963229728653_f64 * f64::from(i)).sin_cos();
            let ray = Vec3::new(c as f32 * r, y, s as f32 * r);
            (ray, sky_colour(ray))
        })
        .collect()
}

fn reference(points: &[(Vec3, Vec3)], n: Vec3, roughness: Option<f32>) -> Vec3 {
    let mut sum = Vec3::ZERO;
    let mut weights = 0.;
    for &(ray, colour) in points {
        let z = n.dot(ray);
        if z <= 0. {
            continue;
        }
        let mut weight = z;
        if let Some(r) = roughness {
            // Integrate the GGX density over *incident* directions directly.
            // Constants independent of direction cancel on normalisation.
            let d = 1. + (r.powi(4) - 1.) * (1. + z) / 2.;
            weight *= z / (z + (1. - z) * r * r * 0.5) / (d * d);
        }
        sum += colour * weight;
        weights += weight;
    }
    sum / weights
}

#[test]
fn the_sky_and_three_roughnesses_match_independent_integrals_in_twenty_four_views() {
    let (diffuse, specular) = maps();
    let sphere = sphere();
    for (name, image, roughness, limit) in [
        ("mirror", &specular[0], Some(0.), 0.0005),
        ("diffuse", &diffuse, None, 0.02),
        ("gloss", &specular[3], Some(3. / 7.), 0.035),
        ("satin", &specular[4], Some(4. / 7.), 0.035),
        ("matte", &specular[5], Some(5. / 7.), 0.025),
    ] {
        let mut worst = 0_f32;
        let mut directions = std::collections::BTreeSet::new();
        let size = image.width();
        let uv = |p| (p as f32 + 0.5) / size as f32 * 2. - 1.;
        for seed in 73002u32..73026 {
            let face = seed % 6;
            let bits = seed.wrapping_mul(0x9e37_79b9);
            let x = (bits >> 16) % size;
            let y = bits % size;
            assert!(
                directions.insert((face, x, y)),
                "repeated {name} sample at {seed}"
            );
            let n = sky::direction(face, uv(x), uv(y));
            let expected = if roughness == Some(0.) {
                sky_colour(n)
            } else {
                reference(&sphere, n, roughness)
            };
            let actual = rgb(image.get_color_at_3d(x, y, face).unwrap());
            let error = (actual - expected).abs().max_element();
            assert!(error < limit, "{name} {seed} {actual:?} vs {expected:?}");
            worst = worst.max(error);
        }
        assert_eq!(directions.len(), 24);
        println!("{name} 24/24 directions, max linear error {worst:.6} under {limit}");
    }
}

#[test]
fn mip_chain_spreads_the_sun_and_preserves_energy() {
    let (_, specular) = maps();
    let sun = super::super::SUN;
    let mut means = Vec::new();
    let mut peaks = Vec::new();
    for image in &specular {
        let size = image.width();
        let mut energy = Vec3::ZERO;
        let mut weight = 0.;
        let mut peak = 0_f32;
        for face in 0..6 {
            for y in 0..size {
                for x in 0..size {
                    // The solid angle per cube texel shrinks near corners.
                    let uv = |p| (2 * p + 1) as f32 / size as f32 - 1.;
                    let area = (1. + uv(x).powi(2) + uv(y).powi(2)).powf(-1.5);
                    let c = rgb(image.get_color_at_3d(x, y, face).unwrap());
                    assert!(c.is_finite() && c.min_element() >= 0. && c.max_element() <= 1.);
                    energy += area * c;
                    weight += area;
                    peak = peak.max(c.x);
                }
            }
        }
        means.push(energy / weight);
        peaks.push(peak);
    }
    // Bevy flips Z before a cubemap lookup. On the +Y face this puts
    // the sun at (x / y, -z / y), independent of sky::direction.
    let top = &specular[0];
    let pixel = |p: f32| ((1. + p) * 0.5 * top.width() as f32) as u32;
    let at = |v| {
        rgb(top
            .get_color_at_3d(pixel(sun.x / sun.y), pixel(v), 2)
            .unwrap())
    };
    let gold = at(-sun.z / sun.y);
    assert!(gold.x > 0.99 && gold.y > 0.90 && gold.z < 0.5);
    assert!(at(sun.z / sun.y).x < 0.25);
    for mean in &means {
        assert!((*mean - means[0]).abs().max_element() < 0.035, "{means:?}");
    }
    assert!(
        peaks[0] - peaks[3] > 0.1 && peaks[3] - peaks[7] > 0.1,
        "{peaks:?}"
    );
    println!("red peak by mip {peaks:?}, mean radiance {means:?}");
}
