//! `eng`: command-line front end of the kernel.

use kernel::{InputLog, Kernel, Result, Scene, Snapshot};
use std::{fmt::Write as _, path::PathBuf, process::ExitCode};

const USAGE: &str = "\
usage:
  eng run <scene> --ticks N [--inputs <log>] --hashes <out>
  eng snapshot <scene> --at-tick T [--inputs <log>] --out <file>
  eng resume <snapshot> --ticks N [--inputs <log>] --hashes <out>
  eng bench <scene> --ticks N

run, snapshot and bench also take --epoch E: rebuild the world every E ticks
(default 0 = never). See docs/decisions/0002.
";

/// Positional arguments and `--name value` options of one command.
struct Args {
    positional: Vec<String>,
    options: Vec<(String, String)>,
}

impl Args {
    fn parse(raw: &[String]) -> Result<Self> {
        let mut a = Args {
            positional: Vec::new(),
            options: Vec::new(),
        };
        let mut it = raw.iter();
        while let Some(s) = it.next() {
            if let Some(name) = s.strip_prefix("--") {
                let v = it.next().ok_or(format!("--{name} needs a value"))?;
                a.options.push((name.to_string(), v.clone()));
            } else {
                a.positional.push(s.clone());
            }
        }
        Ok(a)
    }

    fn opt(&self, name: &str) -> Option<&str> {
        self.options
            .iter()
            .find(|(n, _)| n == name)
            .map(|(_, v)| v.as_str())
    }

    fn req(&self, name: &str) -> Result<&str> {
        self.opt(name)
            .ok_or_else(|| format!("missing --{name}").into())
    }

    fn num(&self, name: &str) -> Result<u64> {
        let v = self.req(name)?;
        v.parse()
            .map_err(|_| format!("--{name}: bad number `{v}`").into())
    }

    /// A new world at tick 0 from the scene file argument.
    fn kernel(&self) -> Result<Kernel> {
        let epoch = match self.opt("epoch") {
            Some(_) => self.num("epoch")?,
            None => 0,
        };
        Ok(Kernel::with_epoch_ticks(
            &Scene::load(&self.file()?)?,
            epoch,
        ))
    }

    fn file(&self) -> Result<PathBuf> {
        match self.positional.as_slice() {
            [f] => Ok(PathBuf::from(f)),
            _ => Err("expected exactly one file argument".into()),
        }
    }

    fn inputs(&self) -> Result<InputLog> {
        match self.opt("inputs") {
            Some(p) => InputLog::load(p.as_ref()),
            None => Ok(InputLog::default()),
        }
    }

    fn allow(&self, names: &[&str]) -> Result<()> {
        match self
            .options
            .iter()
            .find(|(n, _)| !names.contains(&n.as_str()))
        {
            Some((n, _)) => Err(format!("unknown option --{n}").into()),
            None => Ok(()),
        }
    }
}

/// Steps `ticks` times and returns one `tick hash` line per tick, the starting
/// tick included.
fn run_hashes(kernel: &mut Kernel, inputs: &InputLog, ticks: u64) -> String {
    let mut out = String::new();
    let mut line = |k: &mut Kernel| writeln!(out, "{} {:016x}", k.tick(), k.state_hash()).unwrap();
    line(kernel);
    for _ in 0..ticks {
        kernel.step(inputs.at(kernel.tick()));
        line(kernel);
    }
    out
}

fn write_file(path: &str, text: &str) -> Result<()> {
    std::fs::write(path, text).map_err(|e| format!("cannot write {path}: {e}").into())
}

fn main_inner() -> Result<()> {
    let raw: Vec<String> = std::env::args().skip(1).collect();
    let Some((cmd, rest)) = raw.split_first() else {
        return Err(USAGE.into());
    };
    let args = Args::parse(rest)?;
    match cmd.as_str() {
        "run" => {
            args.allow(&["ticks", "inputs", "hashes", "epoch"])?;
            let mut kernel = args.kernel()?;
            let hashes = run_hashes(&mut kernel, &args.inputs()?, args.num("ticks")?);
            write_file(args.req("hashes")?, &hashes)
        }
        "snapshot" => {
            args.allow(&["at-tick", "inputs", "out", "epoch"])?;
            let (mut kernel, inputs) = (args.kernel()?, args.inputs()?);
            for _ in 0..args.num("at-tick")? {
                kernel.step(inputs.at(kernel.tick()));
            }
            write_file(args.req("out")?, &kernel.snapshot().to_text())
        }
        "resume" => {
            args.allow(&["ticks", "inputs", "hashes"])?;
            let mut kernel = Kernel::restore(&Snapshot::load(&args.file()?)?)?;
            let hashes = run_hashes(&mut kernel, &args.inputs()?, args.num("ticks")?);
            write_file(args.req("hashes")?, &hashes)
        }
        "bench" => {
            args.allow(&["ticks", "epoch"])?;
            let ticks = args.num("ticks")?;
            let mut kernel = args.kernel()?;
            // Wall-clock time is read here, outside the simulation, to measure it.
            let start = std::time::Instant::now();
            for _ in 0..ticks {
                kernel.step(Default::default());
            }
            let secs = start.elapsed().as_secs_f64();
            println!(
                "{ticks} ticks in {secs:.3} s = {:.0} ticks per second",
                ticks as f64 / secs
            );
            Ok(())
        }
        _ => Err(USAGE.into()),
    }
}

fn main() -> ExitCode {
    match main_inner() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("eng: {e}");
            ExitCode::FAILURE
        }
    }
}
