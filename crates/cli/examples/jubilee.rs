//! C5. From a seat's next input to a finished, readable 1080p picture.
//! Run from the repository root. See decision 0067 for the replay check.
use kernel::{BodyKind, BodyState, Edit, InputLog, Kernel, Result, View};
use render::{Looks, Picture, Renderer, Size};
use std::collections::BTreeSet;
use std::hash::{DefaultHasher, Hasher};
use std::io::Read;
use std::path::Path;
use std::time::{Duration, Instant};

const SIZE: Size = Size {
    width: 1920,
    height: 1080,
};
const BYTES: usize = 1920 * 1080 * 4;
const TICKS: usize = 600;
const FIRST: u64 = 10000;
const COUNT: usize = 500;

fn digest(rgba: &[u8]) -> u64 {
    assert_eq!(rgba.len(), BYTES);
    let mut hasher = DefaultHasher::new();
    hasher.write(rgba);
    hasher.finish()
}

// Feed decoded, uncompressed RGBA for ticks 1..=600 from an independent
// film. Comparing hashes here also catches a one-frame pipeline delay.
fn compare(timings: &str, trace: &str) -> Result<()> {
    let mut raw = std::io::stdin().lock();
    let mut buf = vec![0; BYTES];
    let times = std::fs::read_to_string(timings)?;
    let hashes = std::fs::read_to_string(trace)?;
    let mut rows = times
        .lines()
        .filter(|l| l.as_bytes().first().is_some_and(u8::is_ascii_digit));
    let mut states = hashes.lines().skip(1);
    for tick in 1..=TICKS {
        raw.read_exact(&mut buf)?;
        let row: Vec<_> = rows
            .next()
            .ok_or("short timing log")?
            .split_whitespace()
            .collect();
        assert_eq!(row[0], tick.to_string());
        assert_eq!(states.next().unwrap(), format!("{tick} {}", row[1]));
        assert_eq!(
            row[2],
            format!("{:016x}", digest(&buf)),
            "picture at tick {tick}"
        );
    }
    assert!(rows.next().is_none() && states.next().is_none());
    assert_eq!(raw.read(&mut buf)?, 0);
    println!("all {TICKS} timed states and RGBA frames match the independent film");
    Ok(())
}

struct Projection {
    eye: [f32; 3],
    sin: f32,
    cos: f32,
    focal: f32,
}
impl Projection {
    fn new(v: &View) -> Self {
        let [x, y, z] = v.position;
        assert_eq!(x, v.target[0]);
        let (sin, cos) = (y - v.target[1]).atan2(z - v.target[2]).sin_cos();
        Self {
            eye: v.position,
            sin,
            cos,
            focal: 540. / (v.fov.to_radians() / 2.).tan(),
        }
    }

    fn centre(&self, b: &BodyState) -> (u32, u32) {
        let [x, y, z] = b.position;
        let [dx, dy, dz] = [x - self.eye[0], y - self.eye[1], self.eye[2] - z];
        let depth = dz * self.cos - dy * self.sin;
        assert!(depth > 0.);
        let scale = self.focal / depth;
        let x = 960. + scale * dx;
        let y = 540. - scale * (dy * self.cos + dz * self.sin);
        // Space for at least 11 cm in every direction around the centre.
        let margin = 0.11 * scale;
        assert!(
            x > margin && x < 1920. - margin && y > margin && y < 1080. - margin,
            "{} outside",
            b.id
        );
        (x as u32, y as u32)
    }
}

fn ms(d: Duration) -> f64 {
    d.as_secs_f64() * 1000.
}
fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if let [switch, timings, trace] = args.as_slice()
        && switch == "--compare"
    {
        return compare(timings, trace);
    }
    assert!(args.is_empty());
    let setup = Instant::now();
    let dir = Path::new("scenes/body");
    let world = store::load(&dir.join("jubilee.world"))?;
    let inputs = InputLog::load(&dir.join("jubilee.log"))?;
    let code = script::compile(&dir.join("cheer"), Path::new("target/jubilee/rules"))?;
    let mut rules = script::Rules::load(&code)?;
    let mut k = Kernel::new(&world.scene);
    k.keep_edits();
    let view = &world.scene.views[0];
    let camera = Projection::new(view);
    let scene = k.structure();
    assert_eq!(world.skins.len(), 4);
    assert_eq!(scene.joints.len(), 48);
    assert!(scene.joints.iter().all(|j| j.motor.is_some()));
    assert_eq!(
        scene
            .bodies
            .iter()
            .filter(|b| b.kind == BodyKind::Dynamic)
            .count(),
        COUNT + 4 * 13
    );
    for p in 1..=4 {
        assert!(world.skins.contains_key(&(p * 1000 + 10)));
    }
    let mut renderer = Renderer::new(SIZE)?.ok_or("C5 needs a graphics adapter")?;
    let mut previous = k.bodies();
    // Same camera, geometry and lighting, without the 500 moving pieces.
    // A bright opaque panel would pass a test against the sky alone.
    let mut stage = k.structure().clone();
    stage.bodies.retain(|b| b.id < FIRST);
    assert_eq!(stage.bodies.len() + COUNT, previous.len());
    let blank = renderer.frame(
        &stage,
        &previous[..stage.bodies.len()],
        view,
        &world.labels,
        Looks::from(&world).at_tick(0),
    )?;
    let still = renderer.frame(
        k.structure(),
        &previous,
        view,
        &world.labels,
        Looks::from(&world).at_tick(0),
    )?;
    let initial = digest(&still.rgba);
    // Background over the top of the installation. Every coloured object
    // must supply a brighter channel near its own projected centre.
    let backdrop = *still.pixel(960, 12)[..3].iter().max().unwrap();
    println!(
        "# {} {}x{}, setup including tick 0 {:.3} ms, backdrop {}",
        renderer.adapter(),
        SIZE.width,
        SIZE.height,
        ms(setup.elapsed()),
        backdrop
    );
    renderer.recycle(still);
    let mut slowest = f32::MAX;
    let mut dullest = u8::MAX;
    let mut least_contrast = u8::MAX;
    let mut pairs = BTreeSet::new();
    let mut raised = [0_f32; 8];
    let mut states = Vec::with_capacity(TICKS);
    let mut draws = Vec::with_capacity(TICKS);
    // Hash entire completed frames on a worker. There is only one slot
    // in the queue. Include joining the worker in the elapsed time.
    let (send, recv) = std::sync::mpsc::sync_channel::<Picture>(1);
    let (release, free) = std::sync::mpsc::channel();
    let worker = std::thread::spawn(move || {
        recv.into_iter()
            .map(|p| {
                let hash = digest(&p.rgba);
                release.send(p).unwrap();
                hash
            })
            .collect::<Vec<_>>()
    });
    let start = Instant::now();
    let mut at = start;
    for tick in 1..=TICKS as u64 {
        let input = inputs.at(tick - 1);
        rules.run(&mut k, &input)?;
        assert!(k.take_edits().iter().all(|e| matches!(e, Edit::Motor(..))));
        k.step(input);
        let bodies = k.bodies();
        let simulated = at.elapsed();
        while let Ok(previous) = free.try_recv() {
            renderer.recycle(previous);
        }
        let picture = renderer.single_frame(
            k.structure(),
            &bodies,
            view,
            &world.labels,
            Looks::from(&world).at_tick(tick),
        )?;
        let drawn = at.elapsed();
        assert_eq!(picture.size, SIZE);
        let first = bodies.len() - COUNT;
        for i in first..bodies.len() {
            let b = &bodies[i];
            assert_eq!(b.id, FIRST + (i - first) as u64);
            let d2 = b
                .position
                .iter()
                .zip(previous[i].position)
                .map(|(x, y)| (x - y) * (x - y))
                .sum::<f32>();
            assert!(d2 > 1e-6, "{} moved at most 1 mm at tick {tick}", b.id);
            slowest = slowest.min(d2.sqrt());
            let (x, y) = camera.centre(b);
            let rgb = picture.pixel(x, y);
            let bright = *rgb[..3].iter().max().unwrap();
            assert!(
                bright > backdrop + 8,
                "{} missing at tick {tick} ({x},{y}) {rgb:?}",
                b.id
            );
            dullest = dullest.min(bright);
            let behind = blank.pixel(x, y);
            let contrast = (0..3)
                .map(|c| rgb[c].saturating_sub(behind[c]))
                .max()
                .unwrap();
            assert!(
                contrast > 8,
                "body {} hidden at tick {tick} ({x},{y}), foreground {rgb:?}, without movers {behind:?}",
                b.id
            );
            least_contrast = least_contrast.min(contrast);
        }
        for (seat, hiker) in world.skins.values().enumerate() {
            let parts = hiker.parts.map(|id| {
                let b = &bodies[bodies.binary_search_by_key(&id, |b| b.id).unwrap()];
                camera.centre(b);
                b.position
            });
            assert!(parts[0][1] > 1.13 && parts[1][1] > 1.5 && parts[2][1] > 0.85);
            for (arm, hand) in [7, 12].into_iter().enumerate() {
                let j = seat * 2 + arm;
                raised[j] = raised[j].max(parts[hand][1] - parts[0][1]);
            }
        }
        pairs.extend(
            k.touching()
                .into_iter()
                .filter(|(a, b)| *a >= FIRST && *b >= FIRST),
        );
        states.push(k.structure().frame_hash_at(&bodies, tick));
        previous = bodies;
        send.send(picture).unwrap();
        let end = Instant::now();
        draws.push((simulated, drawn - simulated, end - at));
        at = end;
    }
    drop(send);
    let pics = worker.join().unwrap();
    let elapsed = start.elapsed();
    draws.last_mut().unwrap().2 += elapsed - at.duration_since(start);
    assert!(raised.iter().all(|y| *y > 0.), "hands {raised:?}");
    assert_eq!(pairs.len(), 75);
    assert_eq!(
        pics.iter()
            .copied()
            .chain([initial])
            .collect::<BTreeSet<_>>()
            .len(),
        TICKS + 1
    );
    println!("# tick state rgba simulation_us render_us total_us");
    for (i, (sim, render, frame)) in draws.iter().enumerate() {
        println!(
            "{} {:016x} {:016x} {} {} {}",
            i + 1,
            states[i],
            pics[i],
            sim.as_micros(),
            render.as_micros(),
            frame.as_micros()
        );
    }
    println!(
        "# {} centres compared to the same stage without movers, minimum channel gain {least_contrast}",
        COUNT * TICKS
    );
    let mut times: Vec<_> = draws.iter().map(|d| d.2).collect();
    times.sort_unstable();
    let pct = |p: usize| ms(times[(TICKS * p).div_ceil(100) - 1]);
    let budget = 1000. / 60.;
    let late = times.iter().filter(|t| ms(**t) > budget).count();
    let mean = ms(elapsed) / TICKS as f64;
    println!(
        "# {COUNT} moving every tick, minimum {:.3} mm, dimmest peak channel {dullest}, {} pairs, 4 upright hikers, 8 hands reached above chest",
        slowest * 1000.,
        pairs.len()
    );
    println!(
        "# {TICKS} frames {:.3} s {:.3} fps, mean {:.3} p50 {:.3} p95 {:.3} p99 {:.3} max {:.3} ms, {late} over {:.3} ms",
        elapsed.as_secs_f64(),
        1000. / mean,
        mean,
        pct(50),
        pct(95),
        pct(99),
        pct(100),
        budget
    );
    if mean > budget || pct(95) > budget {
        return Err("C5 exceeded the 60 Hz frame budget".into());
    }
    Ok(())
}
