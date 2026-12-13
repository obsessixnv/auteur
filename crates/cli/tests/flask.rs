//! A model must both pass the import checks and interact with a floor
//! as an independently declared box of the claimed size would.
#[path = "support/flask.rs"]
mod flask;
use flask::{COUNT, Case, EPS, FIRST, ORIGINAL};
use kernel::{Input, Kernel, Shape};
use std::{collections::BTreeSet, fs, path::Path, sync::Arc};

fn solid(model: &store::model::Model) -> (f64, f64) {
    // Count each directed welded edge once and require its reverse.
    let mut edges = BTreeSet::new();
    let (mut area, mut volume) = (0., 0.);
    for face in model.indices.as_chunks::<3>().0 {
        let points = face.map(|id| model.positions[id as usize].map(f64::from));
        let [a, b, c] = points;
        let sub = |u: [f64; 3], v: [f64; 3]| -> [f64; 3] { std::array::from_fn(|i| u[i] - v[i]) };
        let u = sub(b, a);
        let v = sub(c, a);
        let n: [f64; 3] = std::array::from_fn(|i| {
            u[(i + 1) % 3] * v[(i + 2) % 3] - u[(i + 2) % 3] * v[(i + 1) % 3]
        });
        area += n.iter().map(|x| x * x).sum::<f64>().sqrt() * 0.5;
        volume += n.iter().zip(a).map(|(x, y)| x * y).sum::<f64>() / 6.;
        let keys = points.map(|p| p.map(|x| if x == 0. { 0 } else { x.to_bits() }));
        for i in 0..3 {
            assert!(edges.insert((keys[i], keys[(i + 1) % 3])), "double face");
        }
    }
    assert!(
        edges.iter().all(|&(a, b)| edges.contains(&(b, a))),
        "torn seam"
    );
    assert!(volume > 0. && area > 0.);
    (area, volume)
}

// The flask has a non-overlapping atlas. Reconstruct the original
// surface at every texture coordinate, including details lost between
// retained vertices. A missing sample is a hole, even if volume agrees.
fn reconstruct(original: &store::model::Model, reduced: &store::model::Model) {
    fn signed_area(a: [f32; 2], b: [f32; 2], c: [f32; 2]) -> f64 {
        let [x, y] = a.map(f64::from);
        let [u, v] = b.map(f64::from);
        let [s, t] = c.map(f64::from);
        (u - x) * (t - y) - (s - x) * (v - y)
    }
    let (mut offset, mut angle) = (0_f64, 0_f64);
    for (i, &uv) in original.uvs.iter().enumerate() {
        let mut found = false;
        for &idx in reduced.indices.as_chunks::<3>().0 {
            let ids = idx.map(|j| j as usize);
            let [a, b, c] = ids.map(|j| reduced.uvs[j]);
            let weights = [
                signed_area(uv, b, c),
                signed_area(a, uv, c),
                signed_area(a, b, uv),
            ]
            .map(|w| w / signed_area(a, b, c));
            if weights.iter().any(|w| *w < -1e-8) {
                continue;
            }
            let interpolate = |v: &[[f32; 3]]| -> [f64; 3] {
                std::array::from_fn(|k| {
                    ids.iter()
                        .zip(weights)
                        .map(|(&j, w)| f64::from(v[j][k]) * w)
                        .sum()
                })
            };
            let pos = interpolate(&reduced.positions);
            let n = interpolate(&reduced.normals);
            let d = pos
                .iter()
                .zip(original.positions[i])
                .map(|(x, y)| (x - f64::from(y)).powi(2))
                .sum::<f64>()
                .sqrt()
                * 1000.;
            let dot = n
                .iter()
                .zip(original.normals[i])
                .map(|(x, y)| x * f64::from(y))
                .sum::<f64>();
            let length = n.iter().map(|x| x * x).sum::<f64>().sqrt();
            let degrees = (dot / length).clamp(-1., 1.).acos().to_degrees();
            assert!(d.is_finite() && degrees.is_finite());
            angle = angle.max(degrees);
            offset = offset.max(d);
            found = true;
            break;
        }
        assert!(found, "vertex {i} UV {uv:?}");
    }
    println!(
        "reconstructed {} vertices max_mm {offset:.5} max_angle {angle:.5}",
        original.uvs.len()
    );
    assert!(angle < 1. && offset < 1.5, "surface feature lost");
}

fn trial(c: Case) {
    let Case {
        seed,
        metres,
        budget,
        folder,
        world,
        source,
        bytes,
        text,
    } = c;
    let [a, b, d] = world.models[&2].fitted.unwrap();
    let shape = [a, b, d];
    for (got, want) in shape
        .into_iter()
        .zip([metres * 0.3375, metres, metres * 0.3375])
    {
        assert!((got - want).abs() <= EPS, "{got} != {want} on {seed}");
    }
    assert_eq!(world.scene.bodies[1].shape, Shape::Box(shape));
    let m = &world.models[&2];
    let full = &source.models[&2];
    let reduced = m.indices.len() / 3;
    assert_eq!(m.source_triangles, ORIGINAL);
    assert!(reduced > 0 && reduced <= budget && reduced < ORIGINAL);
    assert_eq!(m.material, full.material);
    assert_eq!(m.tangents.len(), m.positions.len());
    assert_eq!(m.uvs.len(), m.positions.len());
    for positions in [&m.positions, &full.positions] {
        for p in positions {
            assert!(
                p.iter()
                    .zip(shape)
                    .all(|(value, size)| value.abs() <= size / 2. + EPS)
            );
        }
    }
    reconstruct(full, m);
    let (a0, v0) = solid(full);
    let (a1, v1) = solid(m);
    let (area, volume) = ((a1 / a0 - 1.).abs(), (v1 / v0 - 1.).abs());
    assert!(
        area <= 0.01 && volume <= 0.01,
        "{seed} area {area} volume {volume}"
    );
    let declared = text
        .replace("fit", &format!("box {a} {b} {d}"))
        .replace("2.model cup.gltf\n", "");
    let plain = store::parse(&declared).unwrap();
    let mut k = Kernel::new(&world.scene);
    let mut reference = Kernel::new(&plain.scene);
    let mut touches = 0;
    for tick in 0..=180 {
        assert_eq!(
            k.state_hash(),
            reference.state_hash(),
            "seed {seed} tick {tick}"
        );
        let touching = k.touching().contains(&(1, 2));
        if tick == 0 {
            assert!(!touching);
        }
        if tick >= 120 {
            assert!(touching, "seed {seed} lost floor at {tick}");
        }
        touches += usize::from(touching);
        if tick != 180 {
            k.step(Input::default());
            reference.step(Input::default());
        }
    }
    let height = k.bodies()[1].position[1];
    let error = (height - metres * 0.5).abs();
    assert!(error < 0.003, "{seed} resting base error {error} m");
    let stored = store::to_text(&world);
    assert!(stored.contains("2.shape fit\n"));
    let roundtrip = store::parse_in(&folder, &stored, "").unwrap();
    assert_eq!(world, roundtrip);
    let pair = store::parse_in(
        &folder,
        &text.replace(
            "world.complete",
            "3.body static\n3.model cup.gltf\n3.shape fit\nworld.complete",
        ),
        "",
    )
    .unwrap();
    assert!(Arc::ptr_eq(&pair.models[&2], &pair.models[&3]));

    // A renderer or publication tool can need to rebuild lost output.
    let recipe = folder.join("cup.recipe");
    let file = recipe.with_extension("gltf");
    let original = fs::read(&file).unwrap();
    fs::remove_file(&file).unwrap();
    assert!(store::parse_in(&folder, &text, "").is_err());
    assert!(!file.exists());
    let rebuilt = store::model::rebuild(&recipe).unwrap();
    assert_eq!(bytes, rebuilt.hash);
    assert_eq!(original, fs::read(file).unwrap());
    println!(
        "seed {seed} hash {bytes:016x} m {metres:.3} triangles {ORIGINAL} reduced {reduced} budget {budget} area_err {area:.7} volume_err {volume:.7} ground {touches} base_err_m {error:.7} states 181"
    );
}

#[test]
fn the_accepted_look_and_the_contact_box_agree_at_twenty_sizes_and_poses() {
    let root = Path::new(env!("CARGO_TARGET_TMPDIR")).join("flasks");
    let mut bad = Vec::new();
    for seed in FIRST..FIRST + COUNT {
        if std::panic::catch_unwind(|| trial(Case::new(&root, seed))).is_err() {
            bad.push(seed);
        }
    }
    println!(
        "fitted {} of {COUNT}, failed seeds {bad:?}",
        COUNT - bad.len() as u64
    );
    assert!(bad.is_empty());
}
