//! Several takes of one unmodified game. Share only immutable assets and
//! compiled sources. Every take starts at zero in a fresh kernel and VM.
use super::{Journey, Manifest, enter, present};
use crate::{Args, Session};
use kernel::{InputLog, Result};
use script::CompiledRules;
use std::{fmt::Write as _, fs, io::Write as _, path::Path, sync::Arc, thread, time::Instant};

fn trace_options(args: &Args, folder: &Path) -> Result<Args> {
    let mut options = vec![(
        "trace".to_owned(),
        folder
            .join("trace")
            .into_os_string()
            .into_string()
            .map_err(|_| "invalid trial path")?,
    )];
    for key in ["details", "physics"] {
        if let Some(value) = args.opt(key) {
            options.push((key.to_owned(), value.to_owned()));
        }
    }
    let trial = Args {
        packaged: false,
        positional: Vec::new(),
        options,
    };
    present::validate_trace(&trial)?;
    Ok(trial)
}

fn replay(
    args: &Args,
    map: Arc<Manifest>,
    program: &CompiledRules,
    inputs: InputLog,
    folder: &Path,
) -> Result<f64> {
    let start = Instant::now();
    fs::create_dir(folder)?;
    let session = Session {
        kernel: enter(&map.levels[0], &[])?,
        inputs,
        rules: Some(program.instantiate()?),
        sounds: None,
    };
    let options = trace_options(args, folder)?;
    let (mut game, mut sounds) = Journey::start(&options, map, session, |_| {}, |_, _| {})?;
    let end = game.end(args.num("ticks")?)?;
    let mut events = String::new();
    let mut hashes = std::io::BufWriter::new(fs::File::create(folder.join("states"))?);
    for tick in 0..=end {
        if tick > 0 {
            sounds =
                game.advance_with(game.input(), |event| writeln!(events, "{event}").unwrap())?;
        }
        for sound in &sounds {
            writeln!(events, "{sound}")?;
        }
        writeln!(hashes, "{tick} {:016x}", game.hash)?;
    }
    hashes.flush()?;
    writeln!(events, "{}", game.status())?;
    fs::write(folder.join("events"), events)?;
    Ok(start.elapsed().as_secs_f64())
}

pub(crate) fn run(args: &Args) -> Result<()> {
    args.unique()?;
    args.allow(&[
        "levels", "rules", "ticks", "inputs", "count", "jobs", "out", "details", "physics",
    ])?;
    let count = args.num("count")?;
    let jobs = args.num("jobs")?;
    if !(1..=64).contains(&count) {
        return Err("use --count 1..64".into());
    }
    if !(1..=4).contains(&jobs) {
        return Err("use --jobs 1..4".into());
    }
    args.num("ticks")?;
    let source = Path::new(args.req("inputs")?);
    let out = Path::new(args.req("out")?);
    trace_options(args, out)?;
    if out.try_exists()? {
        return Err(format!("{} already exists", out.display()).into());
    }
    let mut takes = Vec::new();
    for i in 0..count {
        let path = source.join(format!("{i}.log"));
        let take = InputLog::load(&path).map_err(|e| format!("{}: {e}", path.display()))?;
        takes.push((i, take));
    }
    let map = Arc::new(Manifest::load(
        &args.file()?,
        Path::new(args.req("levels")?),
    )?);
    let program = CompiledRules::from_directory(Path::new(args.req("rules")?))?;
    fs::create_dir(out)?;
    // Bound the number of kernels in memory. Join and report in take
    // order even when a shorter replay finishes on another core first.
    let mut takes = takes.into_iter();
    let mut times = Vec::new();
    while takes.len() != 0 {
        thread::scope(|s| -> Result<()> {
            let mut workers = Vec::new();
            for (i, inputs) in takes.by_ref().take(jobs as usize) {
                let map = Arc::clone(&map);
                let program = &program;
                workers.push((
                    i,
                    s.spawn(move || replay(args, map, program, inputs, &out.join(i.to_string()))),
                ));
            }
            for (i, worker) in workers {
                let result = worker.join().map_err(|_| format!("trial {i} panicked"))?;
                times.push(result.map_err(|e| format!("trial {i}: {e}"))?);
            }
            Ok(())
        })?;
    }
    for (i, elapsed) in times.iter().enumerate() {
        println!("trial {i} {elapsed:.6}");
    }
    Ok(())
}
