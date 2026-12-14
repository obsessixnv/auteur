//! Time one fully read back picture per simulation tick in the four-porter scene.
//! Supply the same world, --rules, --inputs, --timeline, --ticks, --size and
//! --render as eng film. Save stdout, then pipe the independent film's decoded
//! RGBA bytes (including tick zero) to yard --compare TIMINGS FILM_HASHES.
#[path = "yard/samples.rs"]
mod samples;

use kernel::{InputLog, Kernel, Result, TICKS_PER_SECOND};
use render::{Looks, RenderMode, Renderer, Size};
use script::{RuleDir, Sound};
use std::collections::{BTreeMap, BTreeSet};
use std::hash::{DefaultHasher, Hasher};
use std::io::Read;
use std::path::Path;
use std::time::{Duration, Instant};
use store::timeline::Timeline;

fn size(text: &str) -> Result<Size> {
    let (w, h) = text.split_once('x').ok_or("expected WIDTHxHEIGHT")?;
    let size = Size {
        width: w.parse()?,
        height: h.parse()?,
    };
    if size.width == 0 || size.height == 0 {
        return Err("empty picture".into());
    }
    Ok(size)
}

fn digest(rgba: &[u8]) -> u64 {
    let mut hash = DefaultHasher::new();
    hash.write(rgba);
    hash.finish()
}

fn compare(timings: &str, trace: &str) -> Result<()> {
    let timed = std::fs::read_to_string(timings)?;
    let states = std::fs::read_to_string(trace)?;
    let mut rows = timed.lines().filter(|s| !s.starts_with('#'));
    let info: Vec<_> = rows.next().ok_or("empty log")?.split_whitespace().collect();
    let ["yard", res, count, _mode] = info.as_slice() else {
        return Err("bad timing header".into());
    };
    let res = size(res)?;
    let ticks: u64 = count.parse()?;
    let mut replay = states.lines();
    let mut bytes = std::io::stdin().lock();
    let mut image = vec![0; res.width as usize * res.height as usize * 4];
    for tick in 0..=ticks {
        let row: Vec<_> = rows
            .next()
            .ok_or("short timing log")?
            .split_whitespace()
            .collect();
        let kind = if tick == 0 { "warmup" } else { "frame" };
        if row.len() < 4 || row[0] != kind || row[1] != tick.to_string() {
            return Err(format!("expected {kind} at tick {tick}").into());
        }
        if replay.next().ok_or("short state trace")? != format!("{tick} {}", row[2]) {
            return Err(format!("state mismatch at tick {tick}").into());
        }
        bytes.read_exact(&mut image)?;
        if row[3] != format!("{:016x}", digest(&image)) {
            return Err(format!("RGBA mismatch at tick {tick}").into());
        }
    }
    if rows.next().is_some() || replay.next().is_some() || bytes.read(&mut image)? != 0 {
        return Err("extra timing, state or image data".into());
    }
    println!("ticks 0..={ticks} match the independent film in state and RGBA");
    Ok(())
}

struct Frame {
    state: u64,
    colour: u64,
    simulation: Duration,
    draw: Duration,
    total: Duration,
}

impl Frame {
    fn checks(&self) -> Duration {
        self.total - self.simulation - self.draw
    }
}

fn ms(d: Duration) -> f64 {
    d.as_secs_f64() * 1000.
}

fn summary(label: &str, frames: &[Frame], cost: fn(&Frame) -> Duration) {
    let mut sample: Vec<_> = frames.iter().map(cost).collect();
    let worst = sample.iter().enumerate().max_by_key(|(_, d)| *d).unwrap().0 + 1;
    sample.sort_unstable();
    let mean = ms(sample.iter().sum()) / sample.len() as f64;
    let pct = |q: usize| ms(sample[(sample.len() * q).div_ceil(100) - 1]);
    println!(
        "# {label} ms mean {mean:.4} p50 {:.4} p95 {:.4} p99 {:.4} max {:.4} at tick {worst}",
        pct(50),
        pct(95),
        pct(99),
        pct(100)
    );
    if label == "total" {
        let budget = 1000. / f64::from(TICKS_PER_SECOND);
        let late = sample.iter().filter(|d| ms(**d) > budget).count();
        println!(
            "# {} warm frames {:.3} fps, {late} over 1/{TICKS_PER_SECOND} s",
            frames.len(),
            1000. / mean
        );
    }
}

fn run(path: &str, options: &[String]) -> Result<()> {
    let setup = Instant::now();
    let mut args = BTreeMap::new();
    for pair in options.chunks(2) {
        if pair.len() != 2 || args.insert(pair[0].as_str(), pair[1].as_str()).is_some() {
            return Err(format!("bad or repeated option {}", pair[0]).into());
        }
    }
    let mut take = |key: &str| args.remove(key).ok_or_else(|| format!("missing {key}"));
    let ticks: u64 = take("--ticks")?.parse()?;
    let res = take("--size")?;
    let size = size(res)?;
    let render = take("--render")?;
    let mode = match render {
        "judge" => RenderMode::Judge,
        "pbr" => RenderMode::Pbr(Default::default()),
        "rays" => RenderMode::Rays,
        _ => return Err("expected --render judge, pbr or rays".into()),
    };
    let rules = Path::new(take("--rules")?);
    let inputs = Path::new(take("--inputs")?);
    let timeline = Path::new(take("--timeline")?);
    if ticks == 0 || !args.is_empty() {
        return Err("expected a positive tick count and only the yard options".into());
    }
    let world = store::load(Path::new(path))?;
    let track = Timeline::for_world(timeline, &world)?;
    let inputs = InputLog::load(inputs)?;
    let work = Path::new("target").join(format!("yard-rules-{}", std::process::id()));
    let mut rules = RuleDir::open(rules, &work)?;
    if world.skins.len() != 4 || rules.rules().names().is_empty() {
        return Err("expected four skinned actors and live rules".into());
    }
    let mut kernel = Kernel::new(&world.scene);
    let mut renderer = Renderer::with_mode(size, mode)?.ok_or("no graphics device")?;
    let mut rows = Vec::with_capacity(ticks as usize + 1);
    let mut cues = Vec::new();
    let mut start = setup;
    for tick in 0..=ticks {
        // Match story::Playback. Inputs belong to the step before this picture.
        if tick > 0 {
            let mut input = inputs.at(tick - 1);
            track.apply(tick - 1, &mut input);
            let mut sounds = mcp::playback::step(
                &mut kernel,
                Some(&mut rules),
                Some(&world.sounds),
                input,
                None,
                |_, _| {},
            )?;
            for cue in &mut sounds {
                cue.tick = tick;
            }
            cues.extend(sounds);
        }
        cues.extend(track.sounds(tick).map(|name| Sound {
            output: Default::default(),
            tick,
            name: name.into(),
        }));
        let bodies = kernel.bodies();
        let scene = kernel.structure();
        let simulated = Instant::now();
        let view = track.view(tick, scene)?.ok_or("missing yard camera move")?;
        let looks = Looks::from(&world)
            .with_subtitle(track.subtitle(tick))
            .at_tick(tick);
        let picture = if tick == 0 {
            renderer.frame(scene, &bodies, &view, &world.labels, looks)?
        } else {
            renderer.single_frame(scene, &bodies, &view, &world.labels, looks)?
        };
        let drawn = Instant::now();
        assert_eq!(picture.size, size);
        assert_eq!(
            picture.rgba.len(),
            size.width as usize * size.height as usize * 4
        );
        let state = scene.frame_hash_at(&bodies, tick);
        let colour = digest(&picture.rgba);
        renderer.recycle(picture);
        // Consecutive intervals include both digests and recycling. No I/O.
        let end = Instant::now();
        rows.push(Frame {
            state,
            colour,
            simulation: simulated - start,
            draw: drawn - simulated,
            total: end - start,
        });
        start = end;
    }
    println!("yard {res} {ticks} {render}");
    println!("# {} {}", renderer.adapter(), path);
    println!(
        "# {} bodies, {} joints, {} skins, {} models, {} sound cues, {} distinct images",
        world.scene.bodies.len(),
        world.scene.joints.len(),
        world.skins.len(),
        world.models.len(),
        cues.len(),
        rows.iter().map(|f| f.colour).collect::<BTreeSet<_>>().len()
    );
    let warmup = &rows[0];
    println!(
        "# setup including settled tick 0 {:.3} ms",
        ms(warmup.total)
    );
    println!("warmup 0 {:016x} {:016x}", warmup.state, warmup.colour);
    println!("# frame tick state rgba simulation_ms draw_ms checks_ms total_ms");
    for (tick, f) in rows.iter().enumerate().skip(1) {
        println!(
            "frame {tick} {:016x} {:016x} {:.6} {:.6} {:.6} {:.6}",
            f.state,
            f.colour,
            ms(f.simulation),
            ms(f.draw),
            ms(f.checks()),
            ms(f.total)
        );
    }
    let frames = &rows[1..];
    summary("input+rules+physics", frames, |f| f.simulation);
    summary("view+draw+readback", frames, |f| f.draw);
    summary("checks", frames, Frame::checks);
    summary("total", frames, |f| f.total);
    Ok(())
}

fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    match args.as_slice() {
        [op, game, list, out, mode] if op == "--samples" => samples::samples(game, list, out, mode),
        [op, timings, trace] if op == "--compare" => compare(timings, trace),
        [path, options @ ..] => run(path, options),
        _ => Err("expected a world and film options, or --compare TIMINGS FILM_HASHES".into()),
    }
}
