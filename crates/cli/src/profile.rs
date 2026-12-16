//! Measure outside the simulation. Three clean runs for throughput, then
//! separate passes for system diagnostics and synchronous picture readback.
use super::{Args, Session};
use kernel::{Result, Scene, View};
use render::Renderer;
use std::{
    collections::BTreeMap,
    time::{Duration, Instant},
};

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
    args.allow(&["ticks", "frames", "inputs", "rules", "size", "render"])?;
    let size = crate::size_of(args)?;
    let mode = args.render_mode()?;
    let ticks = args.num("ticks")?;
    let frames = match args.opt("frames") {
        Some(_) => args.num("frames")?,
        None => ticks.min(60),
    };
    if ticks == 0 || frames > ticks {
        return Err("profile needs a positive tick count and 0 to that many frames".into());
    }
    let mut throughputs = [0.0; 3];
    let mut expected = None;
    for rate in &mut throughputs {
        let mut game = args.session()?;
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
    let mut game = args.session()?;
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
    if frames > 0 {
        draw(args, ticks, frames, hash, size, mode)?;
    }
    println!("profile replays agree at tick {ticks}");
    Ok(())
}

fn draw(
    args: &Args,
    ticks: u64,
    frames: u64,
    hash: u64,
    size: render::Size,
    mode: render::RenderMode,
) -> Result<()> {
    let file = args.file()?;
    let world = if file.extension().is_some_and(|ext| ext == "world") {
        store::load(&file)?
    } else {
        store::World::of(Scene::load(&file)?)
    };
    let mut game = args.session()?;
    let mut renderer = Renderer::with_mode(size, mode)?.ok_or("no graphics adapter for profile")?;
    // The two old .scene benchmarks predate views. The fallback is drawing
    // metadata only, never inserted into the running scene.
    let fallback = View {
        id: u64::MAX,
        position: [0., 12., 22.],
        target: [0., 2., 0.],
        fov: 45.,
    };
    let bodies = game.kernel.bodies();
    let scene = game.kernel.structure();
    let warmup = renderer.frame(
        scene,
        &bodies,
        scene.views.first().unwrap_or(&fallback),
        &world.labels,
        render::Looks::from(&world).at_tick(game.kernel.tick()),
    )?;
    renderer.recycle(warmup);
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
            render::Looks::from(&world).at_tick(game.kernel.tick()),
        )?;
        renderer.recycle(picture);
        sample.push(start.elapsed());
    }
    same(&mut game, hash)?;
    assert_eq!(sample.len() as u64, frames);
    sample.sort_unstable();
    let ms = |t: Duration| t.as_secs_f64() * 1000.0;
    let mean = ms(sample.iter().sum()) / frames as f64;
    let p95 = ms(sample[(sample.len() * 95).div_ceil(100) - 1]);
    println!(
        "render {frames} frames mean {mean:.3} p95 {p95:.3} ms {}x{} {}",
        size.width,
        size.height,
        renderer.adapter()
    );
    Ok(())
}
