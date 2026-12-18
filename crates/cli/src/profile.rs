//! Measure outside the simulation. Three clean runs for throughput, then
//! separate passes for system diagnostics and synchronous picture readback.
use super::{Args, Session};
use kernel::{InputLog, Kernel, Result, Scene, View};
use render::Renderer;
use script::CompiledRules;
use std::{
    collections::BTreeMap,
    time::{Duration, Instant},
};

// Keep the measurements on the same revision even if an author edits a
// source file between passes. Only immutable inputs are shared. Each pass
// has a new physics world, rule context and input cursor at tick zero.
struct Fixture {
    world: store::World,
    has_sound_table: bool,
    inputs: InputLog,
    program: Option<CompiledRules>,
}

impl Fixture {
    fn load(args: &Args) -> Result<Self> {
        let file = args.file()?;
        let has_sound_table = file.extension().is_some_and(|ext| ext == "world");
        let world = if has_sound_table {
            store::load(&file)?
        } else {
            store::World::of(Scene::load(&file)?)
        };
        Ok(Self {
            world,
            has_sound_table,
            inputs: args.inputs()?,
            program: args
                .opt("rules")
                .map(|dir| CompiledRules::from_directory(dir.as_ref()))
                .transpose()?,
        })
    }

    fn fresh(&self) -> Result<Session> {
        Ok(Session {
            kernel: Kernel::new(&self.world.scene),
            inputs: self.inputs.clone(),
            rules: self
                .program
                .as_ref()
                .map(CompiledRules::instantiate)
                .transpose()?,
            sounds: self.has_sound_table.then(|| self.world.sounds.clone()),
        })
    }
}

fn same(run: &mut Session, expected: u64) -> Result<()> {
    let actual = run.kernel.state_hash();
    if actual != expected {
        return Err(format!(
            "profile replay diverged at {}: {actual:016x} vs {expected:016x}",
            run.kernel.tick()
        )
        .into());
    }
    Ok(())
}

pub fn run(args: &Args) -> Result<()> {
    args.allow(&[
        "ticks", "frames", "inputs", "rules", "size", "render", "blood",
    ])?;
    let size = crate::size_of(args)?;
    let mode = args.render_mode()?;
    let blood = args.blood()?;
    let ticks = args.num("ticks")?;
    let frames = match args.opt("frames") {
        Some(_) => args.num("frames")?,
        None => ticks.min(60),
    };
    if ticks == 0 || frames > ticks {
        return Err("profile needs a positive tick count and 0 to that many frames".into());
    }
    let before = Instant::now();
    let fixture = Fixture::load(args)?;
    let import = before.elapsed();
    let mut throughputs = [0.0; 3];
    let mut expected = None;
    for rate in &mut throughputs {
        let mut game = fixture.fresh()?;
        let start = Instant::now();
        for t in 0..ticks {
            let input = game.inputs.at(t);
            game.step_with(input)?;
        }
        let seconds = start.elapsed().as_secs_f64();
        *rate = ticks as f64 / seconds;
        match expected {
            Some(hash) => same(&mut game, hash)?,
            None => expected = Some(game.kernel.state_hash()),
        }
    }
    let hash = expected.unwrap();
    throughputs.sort_by(f64::total_cmp);
    println!(
        "simulation {ticks} ticks low {:.1} median {:.1} high {:.1} ticks/s hash {hash:016x}",
        throughputs[0], throughputs[1], throughputs[2]
    );

    let mut times = BTreeMap::<&str, Duration>::new();
    let mut game = fixture.fresh()?;
    for t in 0..ticks {
        let input = game.inputs.at(t);
        if game.rules.is_some() {
            let at = Instant::now();
            let sounds = game.run_rules(&input)?;
            *times.entry("script/rules").or_default() += at.elapsed();
            for cue in sounds {
                println!("{cue}");
            }
        }
        game.kernel.step(input);
        for (name, duration) in game.kernel.system_times() {
            *times.entry(name).or_default() += duration;
        }
    }
    same(&mut game, hash)?;
    if times.len() < 3 {
        return Err("fewer than three system timers available".into());
    }
    let mut systems: Vec<_> = times.into_iter().collect();
    systems.sort_by_key(|(_, spent)| std::cmp::Reverse(*spent));
    println!(
        "bodies {} measured systems {}",
        game.kernel.structure().bodies.len(),
        systems.len()
    );
    for (name, spent) in systems {
        println!(
            "system {name} {:.4} us/tick",
            spent.as_secs_f64() * 1e6 / ticks as f64
        );
    }
    drop(game);
    println!("setup import_ms {:.3}", import.as_secs_f64() * 1000.);
    if frames > 0 {
        draw(&fixture, ticks, frames, hash, size, mode, blood)?;
    }
    println!("profile replays agree at tick {ticks}");
    Ok(())
}

fn draw(
    fixture: &Fixture,
    ticks: u64,
    frames: u64,
    hash: u64,
    size: render::Size,
    mode: render::RenderMode,
    blood: render::Blood,
) -> Result<()> {
    let world = &fixture.world;
    let mut game = fixture.fresh()?;
    let start = Instant::now();
    let mut renderer = Renderer::with_mode(size, mode)?.ok_or("no graphics adapter for profile")?;
    renderer.set_blood(blood);
    let device = start.elapsed();
    // The two old .scene benchmarks predate views. The fallback is drawing
    // metadata only, never inserted into the running scene.
    let fallback = View {
        id: u64::MAX,
        position: [0., 12., 22.],
        target: [0., 2., 0.],
        fov: 45.,
    };
    let start = Instant::now();
    let bodies = game.kernel.bodies();
    let scene = game.kernel.structure();
    let warmup = renderer.frame(
        scene,
        &bodies,
        scene.views.first().unwrap_or(&fallback),
        &world.labels,
        render::Looks::from(world).at_tick(game.kernel.tick()),
    )?;
    renderer.recycle(warmup);
    let warmup = start.elapsed();
    let mut sample = Vec::new();
    for t in 0..ticks {
        let input = game.inputs.at(t);
        game.step_with(input)?;
        // ceil(k * ticks / frames) for k = 1..=frames.
        if (t + 1) as u128 * (frames as u128) < (sample.len() + 1) as u128 * ticks as u128 {
            continue;
        }
        let start = Instant::now();
        let bodies = game.kernel.bodies();
        let scene = game.kernel.structure();
        let picture = renderer.single_frame(
            scene,
            &bodies,
            scene.views.first().unwrap_or(&fallback),
            &world.labels,
            render::Looks::from(world).at_tick(game.kernel.tick()),
        )?;
        renderer.recycle(picture);
        sample.push((start.elapsed(), game.kernel.tick()));
    }
    same(&mut game, hash)?;
    assert_eq!(sample.len() as u64, frames);
    let tail = Distribution::from_samples(sample).expect("a draw requires frames");
    let ms = |t: Duration| t.as_secs_f64() * 1000.0;
    println!(
        "setup renderer_ms {:.3} warmup_ms {:.3}",
        ms(device),
        ms(warmup)
    );
    let mean = tail.mean;
    let p95 = tail.p95;
    println!(
        "render {frames} frames mean {mean:.3} p95 {p95:.3} ms {}x{} {}",
        size.width,
        size.height,
        renderer.adapter()
    );
    println!("readback {}", tail.line());
    Ok(())
}

/// Report the distribution and the earliest slowest tick without retaining
/// an unbounded history during play. The caller defines the measured interval.
pub(crate) struct Distribution {
    count: usize,
    mean: f64,
    p50: f64,
    p95: f64,
    p99: f64,
    worst: f64,
    tick: u64,
}

impl Distribution {
    pub(crate) fn from_samples(mut samples: Vec<(Duration, u64)>) -> Option<Self> {
        let count = samples.len();
        let mut worst = *samples.first()?;
        let mut total = 0.;
        for &(elapsed, tick) in &samples {
            total += elapsed.as_secs_f64();
            if elapsed > worst.0 {
                worst = (elapsed, tick);
            }
        }
        samples.sort_unstable_by_key(|s| s.0);
        let rank = |p: usize| samples[(count * p).div_ceil(100) - 1].0.as_secs_f64() * 1000.;
        Some(Self {
            count,
            mean: total * 1000. / count as f64,
            p50: rank(50),
            p95: rank(95),
            p99: rank(99),
            worst: worst.0.as_secs_f64() * 1000.,
            tick: worst.1,
        })
    }

    pub(crate) fn line(&self) -> String {
        format!(
            "samples {} mean_ms {:.3} p50_ms {:.3} p95_ms {:.3} p99_ms {:.3} worst_ms {:.3} slow_tick {}",
            self.count, self.mean, self.p50, self.p95, self.p99, self.worst, self.tick
        )
    }
}

#[test]
fn timing_percentiles_use_nearest_rank_on_actual_draws_and_preserve_the_first_peak() {
    assert!(Distribution::from_samples(vec![]).is_none());
    let samples = (1..=100)
        .rev()
        .map(|n| (Duration::from_millis(n), n * 4))
        .collect();
    assert_eq!(
        Distribution::from_samples(samples).unwrap().line(),
        "samples 100 mean_ms 50.500 p50_ms 50.000 p95_ms 95.000 p99_ms 99.000 worst_ms 100.000 slow_tick 400"
    );
    let gap = Duration::from_micros(11026);
    for samples in [vec![(gap, 75)], vec![(gap, 75), (gap, 2)]] {
        let stats = Distribution::from_samples(samples).unwrap();
        assert_eq!(stats.tick, 75);
        assert_eq!((stats.p50, stats.p99), (stats.worst, stats.worst));
    }
}
