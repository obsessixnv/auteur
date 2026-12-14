//! A GPU is required. Compare the same physical flask before and after the
//! gate, then flatten each map separately. An absent prop cannot earn a pass.
#[path = "../tests/support/flask.rs"]
mod flask;
use flask::{COUNT, Case, EPS, FIRST};
use kernel::{Input, Kernel, Result};
use render::{Renderer, Size, View};
use std::{path::Path, sync::Arc};

fn changed(a: &[u8], b: &[u8], threshold: u8) -> bool {
    (0..3).any(|i| a[i].abs_diff(b[i]) >= threshold)
}

fn trial(r: &mut Renderer, c: Case) -> Result<bool> {
    let Case {
        seed,
        world,
        source,
        metres: h,
        budget,
        folder,
        bytes,
        text,
    } = c;
    assert!(text.contains("shape fit"));
    assert!((world.models[&2].size()[1] - h).abs() < EPS);
    let mut k = Kernel::new(&world.scene);
    let mut twin = Kernel::new(&source.scene);
    for _ in 0..120 {
        k.step(Input::default());
        twin.step(Input::default());
        assert_eq!(k.state_hash(), twin.state_hash());
    }
    let bodies = k.bodies();
    let [x, y, z] = bodies[1].position;
    let rise = 0.1 + 0.19 * (seed % 5) as f32 / 4.;
    let view = View {
        id: 90,
        position: [
            x + h * ((seed % 7) as f32 - 3.) / 12.,
            y + rise * h,
            z + 2.05 * h,
        ],
        target: [x, y, z],
        fov: 35.,
    };
    let frame = |r: &mut Renderer, w: &store::World| r.frame(&world.scene, &bodies, &view, &[], w);
    let mut empty = world.clone();
    empty.scene.bodies.retain(|b| b.id != 2);
    empty.models.clear();
    let blank = r.frame(&empty.scene, &bodies[..1], &view, &[], &empty)?;
    let normal = frame(r, &world)?;
    let high = frame(r, &source)?;
    let mut impact = [0; 3];
    for (i, key) in ["paint", "relief", "polish"].into_iter().enumerate() {
        let mut alternate = world.clone();
        let m = Arc::make_mut(alternate.models.get_mut(&2).unwrap());
        // Exactly one input changes. Keep metalness in B during the
        // roughness comparison and both glTF multipliers untouched.
        let maps = m.material.as_mut().unwrap();
        match i {
            0 => {
                for p in std::sync::Arc::make_mut(&mut maps.colour.rgba)
                    .as_chunks_mut::<4>()
                    .0
                {
                    p[..3].fill(200)
                }
            }
            1 => {
                for p in std::sync::Arc::make_mut(&mut maps.normal.rgba)
                    .as_chunks_mut::<4>()
                    .0
                {
                    p[..3].copy_from_slice(&[128, 128, 255]);
                }
            }
            _ => {
                for p in std::sync::Arc::make_mut(&mut maps.roughness.rgba)
                    .as_chunks_mut::<4>()
                    .0
                {
                    p[1] = 255
                }
            }
        }
        m.revision ^= (i + 1) as u64;
        let other = frame(r, &alternate)?;
        impact[i] = normal
            .rgba
            .as_chunks::<4>()
            .0
            .iter()
            .zip(other.rgba.as_chunks::<4>().0)
            .filter(|&(a, b)| changed(a, b, 2))
            .count();
        other.save(&folder.join(format!("flat-{key}.png")))?;
        assert_eq!(k.state_hash(), twin.state_hash());
    }
    let repeated = frame(r, &world)?;
    if normal != repeated {
        return Err(format!("{seed} picture changed after restoring all three maps").into());
    }
    normal.save(&folder.join("accepted.png"))?;
    high.save(&folder.join("source.png"))?;
    let (mut union, mut intersection, mut total) = (0, 0, 0_u64);
    for ((a, b), c) in normal
        .rgba
        .as_chunks::<4>()
        .0
        .iter()
        .zip(high.rgba.as_chunks::<4>().0)
        .zip(blank.rgba.as_chunks::<4>().0)
    {
        let (p, q) = (changed(a, c, 8), changed(b, c, 8));
        if p || q {
            union += 1;
            intersection += usize::from(p && q);
            total += (0..3).map(|i| u64::from(a[i].abs_diff(b[i]))).sum::<u64>();
        }
    }
    let mean = total as f64 / (3 * union) as f64;
    let overlap = intersection as f64 / union as f64;
    let [colour, normal, roughness] = impact;
    let pass = union >= 16000
        && overlap >= 0.96
        && mean <= 7.
        && colour * 2 >= union
        && normal * 200 >= union
        && roughness * 100 >= union;
    println!(
        "seed {seed} hash {bytes:016x} budget {budget} pixels {union} overlap {overlap:.5} rgb_mae {mean:.5} colour {colour} normal {normal} roughness {roughness} pass {pass}"
    );
    Ok(pass)
}

fn main() -> Result<()> {
    let mode = match std::env::args().nth(1).as_deref() {
        None | Some("judge") => render::RenderMode::Judge,
        Some("pbr") => render::RenderMode::Pbr(Default::default()),
        Some(other) => return Err(format!("unknown mode {other}").into()),
    };
    let mut r = Renderer::with_mode(
        Size {
            width: 480,
            height: 440,
        },
        mode,
    )?
    .ok_or("GPU required to measure maps")?;
    println!("adapter {}", r.adapter());
    let mut failed = vec![];
    for seed in FIRST..FIRST + COUNT {
        let case = Case::new(Path::new("target/material-comparison"), seed);
        if !trial(&mut r, case)? {
            failed.push(seed);
        }
    }
    println!(
        "accepted {} of {COUNT}, failed seeds {failed:?}",
        COUNT - failed.len() as u64
    );
    if !failed.is_empty() {
        return Err("material or reduction was not visible within tolerance".into());
    }
    Ok(())
}
