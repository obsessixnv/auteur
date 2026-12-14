//! Standalone hardware check. Hold scene, lens and light fixed, then remove
//! one effect at a time. Refuse a missing GPU or any missing view.
use kernel::{Input, Kernel, Result};
use render::{PbrSettings, Picture, RenderMode, Renderer, Size, View};
use std::path::Path;

const SIZE: Size = Size {
    width: 512,
    height: 288,
};
const SEEDS: std::ops::Range<u32> = 71501..71521;

#[derive(Clone, Copy, Debug)]
enum Layer {
    All,
    Sky,
    Contact,
    Fog,
    Tone,
    Bloom,
    Edges,
}

impl Layer {
    fn mode(self) -> RenderMode {
        let mut p = PbrSettings::default();
        match self {
            Self::All => (),
            Self::Sky => p.sky_light = false,
            Self::Contact => p.occlusion = false,
            Self::Fog => p.fog = false,
            Self::Tone => p.tone_mapping = false,
            Self::Bloom => p.bloom = false,
            Self::Edges => p.antialias = false,
        }
        RenderMode::Pbr(p)
    }
}

/// A dark backdrop 85 m behind a small stage. In front of it are a pale
/// angled card on a black board, a matte column, two glossy balls and a
/// low ledge. Vary the camera, finish, card and moving ball independently.
fn still(seed: u32) -> Result<(store::World, View)> {
    let mut bits = seed;
    let mut draw = || {
        bits = bits.wrapping_mul(1664525).wrapping_add(1013904223);
        (bits >> 8) as f32 / 16777216.
    };
    let yaw = draw() * 0.32 - 0.16;
    let tilt = 0.32 + draw() * 0.16;
    let rotation = [
        tilt.sin() * yaw.cos(),
        tilt.sin() * yaw.sin(),
        tilt.cos() * yaw.sin(),
        tilt.cos() * yaw.cos(),
    ];
    let [a, b, c, d] = rotation;
    let rough = 0.11 + draw() * 0.16;
    let x = 1.86 + draw() * 0.64;
    let position = [
        draw() * 0.66 - 0.33,
        2. + draw() * 0.45,
        6.1 + draw() * 0.52,
    ];
    let view = View {
        id: 90,
        position,
        target: [0., 1.16, 0.],
        fov: 38. + draw() * 6.,
    };
    let world = store::parse(&format!(
        "world.gravity 0 -9.81 0
1.body static
1.shape box 14 0.24 13
1.position 0 -0.12 0
1.colour 0.53 0.58 0.62
1.roughness 0.88
2.body static
2.shape box 230 130 2
2.position 0 17 -80
2.colour 0.04 0.07 0.11
3.body static
3.shape box 2.45 2.84 0.28
3.position 0 1.42 -0.71
3.colour 0.035 0.05 0.07
4.body static
4.shape box 1.34 0.06 1.05
4.position 0 1.59 0.2
4.rotation {a} {b} {c} {d}
4.colour 1 1 1
4.roughness 0.58
5.body static
5.shape ball 0.92
5.position -2.37 0.92 0
5.roughness {rough}
5.colour 0.17 0.45 0.58
6.body static
6.shape box 2.1 2.42 1.02
6.position 2.58 1.21 -1.6
6.colour 0.93 0.60 0.19
6.roughness 0.73
7.body dynamic
7.shape ball 0.75
7.position {x} 0.754 0.55
7.mass 2
7.colour 0.55 0.08 0.15
7.roughness {rough}
8.body static
8.shape box 4.7 0.36 0.67
8.position -0.42 0.18 1.92
8.colour 0.8 0.8 0.8
world.complete
"
    ))?;
    Ok((world, view))
}

fn render(r: &mut Renderer, seed: u32) -> Result<(Picture, u64)> {
    let (w, view) = still(seed)?;
    let mut k = Kernel::new(&w.scene);
    for _ in 0..4 + seed % 13 {
        k.step(Input::default());
    }
    let before = k.state_hash();
    let picture = r.frame(&w.scene, &k.bodies(), &view, &[], &w)?;
    assert_eq!(
        before,
        k.state_hash(),
        "seed {seed} drawing changed the state"
    );
    Ok((picture, before))
}

fn luma(p: &Picture, x: u32, y: u32) -> i32 {
    let [r, g, b, _] = p.pixel(x, y);
    (i32::from(r) + 2 * i32::from(g) + i32::from(b)) / 4
}

fn nearby(p: &Picture, x: u32, y: u32, r: u32) -> [i32; 4] {
    [
        luma(p, x - r, y),
        luma(p, x + r, y),
        luma(p, x, y - r),
        luma(p, x, y + r),
    ]
}

/// Measure changes in display values on the same rays. For the edge
/// test also measure the remaining high frequency energy. A uniform
/// colour shift cannot supply the needed reduction in stair steps.
fn score(layer: Layer, a: &Picture, without: &Picture) -> (bool, String) {
    let mut visible = 0u32;
    let mut near = 0u64;
    let mut far = 0u64;
    let mut edge_power = [0i64; 2];
    let mut flat_damage = 0;
    let mut feet = [0u32; 2];
    let mut blank = 0u32;
    for y in 12..SIZE.height - 12 {
        for x in 12..SIZE.width - 12 {
            let on = luma(a, x, y);
            let off = luma(without, x, y);
            let change = on - off;
            let central = (120..392).contains(&x);
            // The flat distant wall above every prop should never grow a
            // contact shadow or a broad halo from a global exposure shift.
            if y < 28 && change.abs() >= 3 {
                blank += 1;
            }
            let test = match layer {
                Layer::Sky => !central && (116..214).contains(&y) && change >= 12,
                Layer::Contact => {
                    // Bands covering each sphere's lower edge on the floor.
                    if (167..237).contains(&y) && change <= -11 {
                        feet[0] += u32::from((36..178).contains(&x));
                        feet[1] += u32::from((321..470).contains(&x));
                    }
                    (150..248).contains(&y) && change <= -3
                }
                Layer::Tone => off >= 244 && change <= -6,
                Layer::Fog => {
                    if y < 40 {
                        far += u64::from(change.unsigned_abs());
                    }
                    if y >= SIZE.height - 40 {
                        near += u64::from(change.unsigned_abs());
                    }
                    y < 40 && change > 20
                }
                Layer::Bloom => {
                    // Only dark samples separated by several pixels from
                    // the white card or glint count. A change of exposure
                    // without an image-space halo cannot meet this test.
                    central
                        && off < 112
                        && change >= 2
                        && nearby(without, x, y, 2).iter().all(|n| *n < 125)
                        && [6, 9, 12]
                            .into_iter()
                            .any(|r| nearby(without, x, y, r).iter().any(|n| *n > 202))
                }
                Layer::Edges => {
                    let neighbours = nearby(without, x, y, 1);
                    let step = neighbours.iter().map(|n| (off - n).abs()).max().unwrap();
                    if step > 36 {
                        for (sum, p) in edge_power.iter_mut().zip([a, without]) {
                            let n = nearby(p, x, y, 1);
                            let delta = 4 * luma(p, x, y) - n.iter().sum::<i32>();
                            *sum += i64::from(delta).pow(2);
                        }
                    }
                    if step < 2 && change.abs() > 2 {
                        flat_damage += 1;
                    }
                    change.abs() >= 4 && step > 36
                }
                Layer::All => unreachable!(),
            };
            visible += u32::from(test);
        }
    }
    let (specific, extra) = match layer {
        Layer::Edges => (
            edge_power[0] * 100 < edge_power[1] * 94 && flat_damage == 0,
            format!(" energy {:?} flat_damage {flat_damage}", edge_power),
        ),
        Layer::Contact => (
            feet.iter().all(|n| *n >= 16) && blank == 0,
            format!(" feet {feet:?} blank {blank}"),
        ),
        Layer::Bloom => (blank == 0, format!(" blank {blank}")),
        Layer::Fog => (far > near * 8, format!(" far {far} near {near}")),
        _ => (true, String::new()),
    };
    (
        visible >= 16 && specific,
        format!("pixels {visible}{extra}"),
    )
}

fn main() -> Result<()> {
    let path = std::env::args()
        .nth(1)
        .unwrap_or_else(|| "target/lighting".to_string());
    let path = Path::new(&path);
    std::fs::create_dir_all(path)?;
    let mut reference = Vec::new();
    let mut failed = Vec::new();
    for layer in [
        Layer::All,
        Layer::Sky,
        Layer::Contact,
        Layer::Fog,
        Layer::Tone,
        Layer::Bloom,
        Layer::Edges,
    ] {
        let mut r = Renderer::with_mode(SIZE, layer.mode())?.ok_or("lighting needs a GPU")?;
        println!("{layer:?} {}", r.adapter());
        let mut held = 0;
        for (i, seed) in SEEDS.enumerate() {
            let (picture, hash) = render(&mut r, seed)?;
            if i == 0 {
                picture.save(&path.join(format!("{layer:?}.png")))?;
            }
            if matches!(layer, Layer::All) {
                println!("{seed} reference {hash:016x}");
                reference.push((picture, hash));
                continue;
            }
            let (all, before) = &reference[i];
            assert_eq!(hash, *before);
            let (pass, message) = score(layer, all, &picture);
            println!("{seed} {layer:?} {message} pass {pass}");
            if pass {
                held += 1
            } else {
                failed.push((layer, seed));
            }
        }
        if !matches!(layer, Layer::All) {
            println!("{layer:?} held {held} of {}", SEEDS.len());
        }
    }
    if !failed.is_empty() {
        return Err(format!("misses {failed:?}").into());
    }
    Ok(())
}
