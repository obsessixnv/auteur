//! Regatta. One interval from the next simulation step to a completed image.
//! Use the actual selected index buffers, then verify every frame against a film.
use kernel::{BodyState, Input, Kernel, Result, View};
use render::{Looks, RenderMode, Renderer, Size};
use std::collections::{BTreeMap, BTreeSet};
use std::hash::{DefaultHasher, Hasher};
use std::io::Read;
use std::path::Path;
use std::time::{Duration, Instant};
use store::timeline::Timeline;

const RES: Size = Size {
    width: 1920,
    height: 1080,
};
const BYTES: usize = 1920 * 1080 * 4;
const TICKS: u64 = 600;
const FIRST_SCENERY: u64 = 10001;

fn digest(rgba: &[u8]) -> u64 {
    assert_eq!(rgba.len(), BYTES);
    let mut hash = DefaultHasher::new();
    hash.write(rgba);
    hash.finish()
}

fn compare(timings: &str, trace: &str) -> Result<()> {
    let timed = std::fs::read_to_string(timings)?;
    let states = std::fs::read_to_string(trace)?;
    let mut timing = timed.lines().filter(|l| l.starts_with("frame "));
    let mut replay = states.lines().skip(1);
    let mut bytes = std::io::stdin().lock();
    let mut frame = vec![0u8; BYTES];
    for tick in 1..=TICKS {
        bytes.read_exact(&mut frame)?;
        let line: Vec<_> = timing
            .next()
            .ok_or("short timing file")?
            .split_whitespace()
            .collect();
        let state: Vec<_> = replay
            .next()
            .ok_or("short replay")?
            .split_whitespace()
            .collect();
        assert_eq!(line[1], tick.to_string());
        assert_eq!(line[1..3], state[..2]);
        assert_eq!(
            line[3],
            format!("{:016x}", digest(&frame)),
            "picture at tick {tick}"
        );
    }
    assert!(replay.next().is_none() && timing.next().is_none());
    assert_eq!(bytes.read(&mut frame)?, 0);
    println!("all {TICKS} timed states and RGBA frames match the independent film");
    Ok(())
}

#[derive(Clone, Copy)]
struct Camera {
    eye: [f32; 3],
    sin: f32,
    cos: f32,
    focal: f32,
}
impl Camera {
    fn new(v: &View) -> Self {
        let eye = v.position;
        assert_eq!(eye[0], v.target[0]);
        let (sin, cos) = (eye[1] - v.target[1]).atan2(eye[2] - v.target[2]).sin_cos();
        Self {
            eye,
            sin,
            cos,
            focal: 540. / (v.fov.to_radians() * 0.5).tan(),
        }
    }
    fn project(&self, point: [f32; 3]) -> (f32, f32) {
        let [x, y, z] = point;
        let up = y - self.eye[1];
        let back = self.eye[2] - z;
        let depth = back * self.cos - up * self.sin;
        assert!(depth > 0.1);
        let scale = self.focal / depth;
        (
            960. + scale * (x - self.eye[0]),
            540. - scale * (up * self.cos + back * self.sin),
        )
    }
    fn locate(&self, b: &BodyState) -> (u32, u32) {
        let [x, y, z] = b.position;
        // A 2 m wide pear and its basket fit in this yaw-invariant box.
        // Width and depth cover the full square during yaw. The camera
        // changes, so testing only the original poses would be insufficient.
        assert!(
            b.rotation[0].abs() < 1e-4 && b.rotation[2].abs() < 1e-4,
            "unexpected tilt {} {:?}",
            b.id,
            b.rotation
        );
        for dx in [-1.415, 1.415] {
            for dy in [-1.461, 1.461] {
                for dz in [-1.415, 1.415] {
                    let (u, v) = self.project([x + dx, y + dy, z + dz]);
                    assert!(
                        (0.0..1920.).contains(&u) && (0.0..1080.).contains(&v),
                        "outside body {} at {u},{v}",
                        b.id
                    );
                }
            }
        }
        let (u, v) = self.project([x, y + 0.56, z]);
        (u.round() as u32, v.round() as u32)
    }
}

fn ms(d: Duration) -> f64 {
    d.as_secs_f64() * 1000.
}

fn run(path: &Path, mode: RenderMode, full: bool) -> Result<()> {
    let setup = Instant::now();
    let world = store::load(&path.join(if full { "full.world" } else { "fleet.world" }))?;
    let tour = Timeline::for_world(&path.join("tour.timeline"), &world)?;
    let mut k = Kernel::new(&world.scene);
    let expected: BTreeMap<u64, usize> = world
        .models
        .iter()
        .filter(|(id, _)| **id < FIRST_SCENERY)
        .map(|(&id, m)| {
            let (lo, hi) = m.bounds();
            assert!(lo[0] >= -1.00001 && lo[2] >= -1.00001 && lo[1] >= -1.461);
            assert!(hi[0] <= 1.00001 && hi[2] <= 1.00001 && hi[1] <= 1.461);
            assert_eq!(m.detail.is_none(), full);
            (id, m.indices.len() / 3)
        })
        .collect();
    let total: usize = expected.values().sum();
    assert!(total >= 1_000_000);
    let mut renderer = Renderer::with_mode(RES, mode)?.ok_or("no graphics device")?;
    let initial = k.bodies();
    let view = tour.view(0, k.structure())?.unwrap();
    let first = renderer.frame(
        k.structure(),
        &initial,
        &view,
        &world.labels,
        Looks::from(&world).at_tick(0),
    )?;
    renderer.recycle(first);
    println!(
        "{} fleet {} original {} setup {:.3} s",
        renderer.adapter(),
        expected.len(),
        total,
        setup.elapsed().as_secs_f64()
    );
    let mut sample = Vec::with_capacity(TICKS as usize);
    let mut rows = Vec::with_capacity(TICKS as usize);
    let mut seen = BTreeSet::new();
    let mut positions = BTreeSet::new();
    let mut changed = BTreeSet::new();
    let mut previous = BTreeSet::new();
    let mut points = Vec::with_capacity(20 * expected.len());
    let mut last = initial;
    let mut fewest = usize::MAX;
    let mut most = 0;
    let start = Instant::now();
    let mut at = start;
    for tick in 1..=TICKS {
        k.step(Input::default());
        let bodies = k.bodies();
        let scene = k.structure();
        let view = tour.view(tick, scene)?.unwrap();
        let picture = renderer.single_frame(
            scene,
            &bodies,
            &view,
            &world.labels,
            Looks::from(&world).at_tick(tick),
        )?;
        let camera = Camera::new(&view);
        positions.insert(view.position.map(f32::to_bits));
        let state = scene.frame_hash_at(&bodies, tick);
        let mut count = 0;
        for (now, old) in bodies
            .iter()
            .zip(&last)
            .take_while(|(b, _)| b.id < FIRST_SCENERY)
        {
            assert_eq!(now.id, old.id);
            assert_ne!(now.position, old.position);
            let (x, y) = camera.locate(now);
            if tick % 30 == 15 {
                points.push((tick, now.id, x, y));
            }
            count += 1;
        }
        assert_eq!(count, expected.len());
        last = bodies;
        let levels = renderer.model_levels();
        let mut tris = 0;
        let mut lower = BTreeSet::new();
        if full {
            assert!(levels.is_empty());
            tris = total;
        } else {
            assert_eq!(levels.len(), expected.len());
            for l in levels {
                assert_eq!(expected[&l.body], l.original);
                assert!(l.selected > 0 && l.selected <= l.original);
                assert_eq!(l.reduced, l.selected < l.original);
                if l.reduced {
                    lower.insert(l.body);
                }
                tris += l.selected;
            }
            assert!(!lower.is_empty() && lower.len() < count);
            if tick > 1 {
                changed.extend(previous.symmetric_difference(&lower).copied());
            }
            previous = lower;
        }
        fewest = fewest.min(tris);
        most = most.max(tris);
        assert_eq!(picture.size, RES);
        let colour = digest(&picture.rgba);
        assert!(seen.insert(colour), "duplicate image at {tick}");
        renderer.recycle(picture);
        let finished = Instant::now();
        sample.push(finished - at);
        at = finished;
        rows.push((tick, state, colour, tris, previous.len()));
    }
    let elapsed = start.elapsed();
    for (&(t, h, c, n, l), d) in rows.iter().zip(&sample) {
        println!("frame {t} {h:016x} {c:016x} {n} {l} {:.5}", ms(*d));
    }
    for (tick, id, x, y) in points {
        println!("spot {tick} {id} {x} {y}");
    }
    sample.sort_unstable();
    let mean = ms(elapsed) / TICKS as f64;
    let p = |q: usize| ms(sample[(sample.len() * q).div_ceil(100) - 1]);
    let misses = sample.iter().filter(|d| ms(**d) > 1000. / 60.).count();
    println!(
        "{} frames 1920x1080 {:.3} fps, mean {:.3} p50 {:.3} p95 {:.3} p99 {:.3} max {:.3} ms, {} over 1/60 s",
        TICKS,
        1000. / mean,
        mean,
        p(50),
        p(95),
        p(99),
        p(100),
        misses
    );
    println!(
        "{} moving, {} views, {} images, {} to {} selected triangles, {} bodies switched",
        expected.len(),
        positions.len(),
        seen.len(),
        fewest,
        most,
        changed.len()
    );
    assert!(positions.len() >= 20);
    assert!(fewest >= 1_000_000);
    if !full {
        assert!(!changed.is_empty());
        assert!(mean <= 1000. / 60. && p(95) <= 1000. / 60.);
    }
    Ok(())
}

fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if let [op, timings, trace] = args.as_slice()
        && op == "--compare"
    {
        return compare(timings, trace);
    }
    let path = Path::new(args.first().ok_or("supply the path to the regatta")?);
    let mode = if args.iter().any(|a| a == "--pbr") {
        RenderMode::Pbr(Default::default())
    } else {
        RenderMode::Judge
    };
    run(path, mode, args.iter().any(|a| a == "--full"))
}
