use super::{Recipe, bake, field::Site, maps, recipe::Surface, scan, surface};
use rmcp::serde_json::{self, Value, json};
use std::{
    fs,
    path::{Path, PathBuf},
};

fn repo() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR")).join("../..")
}

fn example(kind: &str) -> Value {
    let path = repo().join("authoring/swatch").join(format!("{kind}.json"));
    serde_json::from_slice(&fs::read(path).unwrap()).unwrap()
}

fn parse(v: &Value) -> Recipe {
    Recipe::parse(&serde_json::to_vec(v).unwrap()).unwrap()
}

fn small(kind: &str) -> Value {
    let mut recipe = example(kind);
    recipe["pixels"] = json!(256);
    match kind {
        "leather" => recipe["tile_m"] = json!(0.08),
        "cloth" => recipe["surface"]["threads"] = json!(40),
        _ => {}
    }
    recipe
}

struct Folder(PathBuf);

impl Folder {
    fn new(name: &str) -> Self {
        let path = std::env::temp_dir().join(format!("swatch-{name}-{}", std::process::id()));
        fs::create_dir(&path).unwrap();
        Self(path)
    }
}

impl Drop for Folder {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.0).unwrap();
    }
}

#[test]
fn rejects_aliasing_typos_ambiguous_units_and_out_of_budget_tiles() {
    for (name, key, bad) in [
        ("stone", "/pixels", json!(5120)),
        ("stone", "/pixels", json!(129)),
        ("stone", "/tile_m", json!(0)),
        ("stone", "/relief_mm", json!(42)),
        ("stone", "/surface/porosity", json!(-0.2)),
        ("bronze", "/surface/hammer_mm", json!(0.3)),
        ("bronze", "/surface/base", json!("fffffg")),
        ("leather", "/surface/grain_mm", json!(0.04)),
        ("cloth", "/surface/threads", json!(162)),
        ("cloth", "/surface/threads", json!(256)),
        ("cloth", "/wear/width_mm", json!(0.1)),
        ("scan", "/surface/normal_scale", json!(6)),
    ] {
        let mut v = example(name);
        *v.pointer_mut(key).unwrap() = bad;
        assert!(
            Recipe::parse(&serde_json::to_vec(&v).unwrap()).is_err(),
            "{name} {key}"
        );
    }
    let mut v = example("scan");
    v["detail"] = json!(0.1);
    assert!(Recipe::parse(&serde_json::to_vec(&v).unwrap()).is_err());
    let mut v = example("cloth");
    v["surface"]["metalness"] = json!(1.);
    assert!(Recipe::parse(&serde_json::to_vec(&v).unwrap()).is_err());
    let duplicate =
        serde_json::to_string(&example("stone"))
            .unwrap()
            .replacen('{', "{\"seed\":32,", 1);
    assert!(Recipe::parse(duplicate.as_bytes()).is_err());
}

#[test]
fn material_samples_wrap_in_both_axes_through_contact_and_warp() {
    for kind in ["stone", "bronze", "leather", "cloth"] {
        let s = parse(&example(kind));
        for n in 0..127 {
            let at = n as f32 / 127.;
            let sample = |uv| {
                let p = Site {
                    uv,
                    ..Site::new(&s, 0)
                };
                let out = surface::sample(&s, p, p.pressure(s.wear.as_ref(), None));
                [
                    out.rgb[0],
                    out.rgb[1],
                    out.rgb[2],
                    out.height,
                    out.metal,
                    out.roughness,
                ]
            };
            for (lo, hi) in [([at, 0.], [at, 1.]), ([0., at], [1., at])] {
                for (a, b) in sample(lo).into_iter().zip(sample(hi)) {
                    assert!((a - b).abs() < 0.001, "{kind} {lo:?} {a} -> {b}");
                }
            }
        }
    }
}

#[test]
fn detail_and_seed_change_measured_surfaces_at_the_same_resolution() {
    for kind in ["stone", "bronze", "leather", "cloth"] {
        let mut s = parse(&small(kind));
        let m = maps::bake(&s, Path::new(".")).unwrap();
        let pixels = s.pixels * s.pixels;
        assert_eq!(m.normal.len(), pixels * 3);
        assert!(m.normal.chunks_exact(3).all(|p| {
            let d2 = p
                .iter()
                .map(|&v| (v as f32 / 127.5 - 1.).powi(2))
                .sum::<f32>();
            (d2 - 1.).abs() <= 0.014 && p[2] >= 128
        }));
        assert!(m.roughness.iter().all(|&v| (60..=250).contains(&v)));
        assert!(m.occlusion.iter().any(|&v| v < 254));
        assert!(m.occlusion.iter().any(|&v| v == 255));
        assert!(m.height.iter().any(|v| v % 257 != 0));
        if kind == "bronze" {
            assert!(m.metal.iter().any(|&v| v > 224));
            assert!(m.metal.iter().any(|&v| v < 28));
        } else {
            assert!(m.metal.iter().all(|v| *v == 0));
        }
        let changed = |a: &[u8], b: &[u8]| a.iter().zip(b).filter(|(x, y)| x != y).count();
        s.detail = Some(0.);
        let control = maps::bake(&s, Path::new(".")).unwrap();
        assert!(changed(&m.normal, &control.normal) > pixels / 4, "{kind}");
        s.detail = None;
        s.seed += 1;
        let other = maps::bake(&s, Path::new(".")).unwrap();
        assert!(changed(&m.base, &other.base) > pixels, "{kind}");
    }
}

#[test]
fn scan_keeps_source_colour_height_ao_and_both_legacy_conversions() {
    let mut s = parse(&example("scan"));
    let root = repo().join("games/vesper/materials");
    let Surface::Scan {
        base, height, arm, ..
    } = &s.surface
    else {
        unreachable!()
    };
    let rgb = |name: &str| {
        let bytes = fs::read(root.join(name)).unwrap();
        let map = crate::model::image(&bytes, false).unwrap();
        map.rgba
            .chunks_exact(4)
            .flat_map(|p| [p[0], p[1], p[2]])
            .collect::<Vec<_>>()
    };
    let m = maps::bake(&s, &root).unwrap();
    assert!(m.base == rgb(base));
    assert!(m.normal == rgb("pave_unit.png"));
    assert!(m.height == scan::scalar(&root, height, s.pixels).unwrap());
    assert!(m.height.iter().filter(|v| *v % 257 != 0).count() > 900_000);
    let source = rgb(arm);
    let packed = rgb("pave_relief.png");
    for (i, p) in source.chunks_exact(3).enumerate() {
        assert_eq!(p, [m.occlusion[i], m.roughness[i], m.metal[i]]);
        assert_eq!(
            &packed[3 * i..3 * i + 3],
            [255 - (m.height[i] >> 8) as u8, p[1], p[2]]
        );
    }
    // A wet scan uses existing measurements. It should leave the
    // relief, metal and occlusion intact even inside the contact strip.
    let mut damp = example("scan");
    damp["dampness"] = json!(0.8);
    damp["wear"] = json!({"pattern":"band","across":"v","centre":0.0,"width_mm":430,"amount":0.63});
    let wet = maps::bake(&parse(&damp), &root).unwrap();
    assert!(m.height == wet.height && m.metal == wet.metal && m.occlusion == wet.occlusion);
    assert!(m.normal != wet.normal && m.base != wet.base && m.roughness != wet.roughness);
    assert!(
        m.roughness
            .iter()
            .zip(wet.roughness)
            .all(|(&dry, wet)| dry >= wet)
    );
    s.pixels *= 2;
    assert!(maps::bake(&s, &root).is_err());
    assert!(scan::scalar(&root, "../ART.md", 1024).is_err());
    assert!(scan::unit([128, 128, 127], 1., 0).is_err());
    assert!(scan::unit([128; 3], 1., 0).is_err());
}

#[test]
fn a_rub_mask_preserves_the_unhandled_half_and_water_leaves_the_relief_intact() {
    let temp = Folder::new("contact");
    let mut v = small("leather");
    v["wear"] = Value::Null;
    let original = maps::bake(&parse(&v), &temp.0).unwrap();
    let n = parse(&v).pixels;
    let mut mask = vec![0; n * n];
    mask[n * n / 2..].fill(255);
    let file = fs::File::create(temp.0.join("mask.png")).unwrap();
    let mut encoder = png::Encoder::new(file, n as u32, n as u32);
    encoder.set_color(png::ColorType::Grayscale);
    let mut writer = encoder.write_header().unwrap();
    writer.write_image_data(&mask).unwrap();
    writer.finish().unwrap();
    v["wear"] = json!({"pattern":"mask","file":"mask.png","amount":1.});
    let handled = maps::bake(&parse(&v), &temp.0).unwrap();
    assert!(original.base[..3 * n * n / 2] == handled.base[..3 * n * n / 2]);
    assert!(
        original.normal[3 * n..3 * (n * n / 2 - n)] == handled.normal[3 * n..3 * (n * n / 2 - n)]
    );
    let mean = |bytes: &[u8]| bytes.iter().map(|v| *v as usize).sum::<usize>() / bytes.len();
    assert!(mean(&handled.roughness[n * n / 2..]) + 20 < mean(&original.roughness[n * n / 2..]));
    v["dampness"] = json!(1.);
    let wet = maps::bake(&parse(&v), &temp.0).unwrap();
    assert_eq!(wet.height, handled.height);
    assert_eq!(wet.occlusion, handled.occlusion);
    assert!(mean(&wet.base) + 6 < mean(&handled.base));
    assert!(mean(&wet.roughness) + 18 < mean(&handled.roughness));
    assert!(wet.normal != handled.normal);
}

#[test]
fn repeated_bakes_match_every_byte_and_refuse_overwrite() {
    let temp = Folder::new("repeat");
    let input = temp.0.join("recipe.json");
    let a = temp.0.join("a");
    let b = temp.0.join("b");
    fs::write(&input, serde_json::to_vec(&small("stone")).unwrap()).unwrap();
    let built = bake(&input, &a, None).unwrap();
    assert!(bake(&input, &a, None).is_err());
    let again = bake(&input, &b, None).unwrap();
    assert_eq!(built.png_bytes, again.png_bytes);
    let files = fs::read_dir(&a).unwrap().collect::<Vec<_>>();
    assert_eq!(files.len(), 8);
    for entry in files {
        let name = entry.unwrap().file_name();
        assert!(fs::read(a.join(&name)).unwrap() == fs::read(b.join(name)).unwrap());
    }
    let h = scan::scalar(&a, "height.png", built.pixels).unwrap();
    let finish = crate::model::image(&fs::read(a.join("finish.png")).unwrap(), false).unwrap();
    let rug = scan::scalar(&a, "roughness.png", built.pixels).unwrap();
    let metal = scan::scalar(&a, "metallic.png", built.pixels).unwrap();
    for (i, p) in finish.rgba.chunks_exact(4).enumerate() {
        assert_eq!(
            p,
            [
                255 - (h[i] >> 8) as u8,
                (rug[i] / 257) as u8,
                (metal[i] / 257) as u8,
                255
            ]
        );
    }
    let doc: Value = serde_json::from_slice(&fs::read(a.join("material.json")).unwrap()).unwrap();
    let levels = doc["footprints"].as_array().unwrap();
    let value = |row: &Value, k: &str| row[k].as_f64().unwrap();
    let first = &levels[0];
    let last = levels.last().unwrap();
    assert!(value(first, "normal_xy_rms") > 0.02);
    assert!(value(last, "normal_xy_rms") < 0.005);
    assert!(value(first, "roughness_sd") > 0.015);
    assert!(value(last, "roughness_sd") < 0.00001);
    for row in levels {
        assert!((value(first, "mean_alpha") - value(row, "mean_alpha")).abs() < 1e-10);
    }
}
