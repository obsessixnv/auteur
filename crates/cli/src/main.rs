//! `eng`: command-line front end of the kernel.

use kernel::{InputLog, Kernel, Result, Scene, Snapshot};
use script::{Engine, RuleDir};
use std::{
    fmt::Write as _,
    io::Write as _,
    path::{Path, PathBuf},
    process::ExitCode,
};
use store::Store;

const USAGE: &str = "\
usage:
  eng run <scene> --ticks N [--inputs <log>] --hashes <out>
  eng snapshot <scene> --at-tick T [--inputs <log>] --out <file>
  eng resume <snapshot> --ticks N [--inputs <log>] --hashes <out>
  eng bench <scene> --ticks N
  eng live <world> [--inputs <log>] [--rules <dir>]
  eng diff <old world> <new world>
  eng convert <scene> --out <world>

A <scene> is a world file if its name ends in `.world`, else an M1 scene.

run, snapshot, bench and live also take --epoch E: rebuild the world every E
ticks (default 0 = never). See docs/decisions/0002.

run, snapshot, resume, bench and live also take --rules <dir>: run the rules in
the TypeScript files of that directory, and --runtime v8|quickjs (default v8).

live keeps one world running and reads commands from standard input:
  step N           apply what changed in the files, then run N ticks
  sync             apply what changed in the world file and the rule files
  body ID          print position, rotation and velocities of a body
  snapshot FILE    write a snapshot
  quit
Every answer ends with a line that starts with `ok` or `error`.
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
        Ok(Kernel::with_epoch_ticks(
            &load_scene(&self.file()?)?,
            self.epoch()?,
        ))
    }

    fn epoch(&self) -> Result<u64> {
        match self.opt("epoch") {
            Some(_) => self.num("epoch"),
            None => Ok(0),
        }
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

/// A world, the input log that drives it, and the rules that run in it.
struct Session {
    kernel: Kernel,
    inputs: InputLog,
    rules: Option<RuleDir>,
}

impl Session {
    fn new(kernel: Kernel, args: &Args) -> Result<Self> {
        let rules = match args.opt("rules") {
            Some(dir) => {
                let engine = Engine::parse(args.opt("runtime").unwrap_or("v8"))?;
                // The compiler's output goes to a directory of this process.
                let work = std::env::temp_dir().join(format!("eng-rules-{}", std::process::id()));
                Some(RuleDir::open(dir.as_ref(), &work, engine)?)
            }
            None => None,
        };
        Ok(Session {
            kernel,
            inputs: args.inputs()?,
            rules,
        })
    }

    /// Runs the rules, then one tick.
    fn step(&mut self) -> Result<()> {
        let input = self.inputs.at(self.kernel.tick());
        if let Some(rules) = &mut self.rules {
            rules
                .rules()
                .run(&mut self.kernel, input)
                .map_err(|e| format!("at tick {}: {e}", self.kernel.tick()))?;
        }
        self.kernel.step(input);
        Ok(())
    }

    fn steps(&mut self, ticks: u64) -> Result<()> {
        for _ in 0..ticks {
            self.step()?;
        }
        Ok(())
    }

    /// Steps `ticks` times and returns one `tick hash` line per tick, the
    /// starting tick included.
    fn hashes(&mut self, ticks: u64) -> Result<String> {
        let mut out = String::new();
        let mut line =
            |k: &mut Kernel| writeln!(out, "{} {:016x}", k.tick(), k.state_hash()).unwrap();
        line(&mut self.kernel);
        for _ in 0..ticks {
            self.step()?;
            line(&mut self.kernel);
        }
        Ok(out)
    }
}

fn load_scene(path: &Path) -> Result<Scene> {
    if path.extension().is_some_and(|e| e == "world") {
        Ok(store::load(path)?.scene)
    } else {
        Scene::load(path)
    }
}

/// One world kept running. Commands come from standard input, answers go to
/// standard output.
fn live(args: &Args) -> Result<()> {
    let mut store = Store::open(&args.file()?)?;
    let kernel = Kernel::with_epoch_ticks(&store.world().scene, args.epoch()?);
    let mut session = Session::new(kernel, args)?;
    let stdout = std::io::stdout();
    for line in std::io::stdin().lines() {
        let line = line?;
        let mut words = line.split_whitespace();
        let Some(cmd) = words.next() else { continue };
        let arg = words.next();
        let mut out = String::new();
        let answer = match (cmd, arg, words.next()) {
            ("quit", None, None) => break,
            ("step", Some(n), None) => n
                .parse::<u64>()
                .map_err(|_| format!("bad number `{n}`").into())
                .and_then(|n| {
                    sync(&mut store, &mut session, &mut out)?;
                    session.steps(n)
                }),
            ("sync", None, None) => sync(&mut store, &mut session, &mut out),
            ("body", Some(id), None) => {
                match session
                    .kernel
                    .bodies()
                    .iter()
                    .find(|b| id.parse() == Ok(b.id))
                {
                    Some(b) => {
                        writeln!(out, "position {:?}", b.position).unwrap();
                        writeln!(out, "rotation {:?}", b.rotation).unwrap();
                        writeln!(out, "velocity {:?}", b.linear_velocity).unwrap();
                        writeln!(out, "angular_velocity {:?}", b.angular_velocity).unwrap();
                        Ok(())
                    }
                    None => Err(format!("there is no body {id}").into()),
                }
            }
            ("snapshot", Some(file), None) => {
                write_file(file, &session.kernel.snapshot().to_text())
            }
            _ => Err(format!("unknown command `{line}`").into()),
        };
        let end = match answer {
            Ok(()) => format!(
                "ok tick {} hash {:016x}",
                session.kernel.tick(),
                session.kernel.state_hash()
            ),
            Err(e) => format!("error {}", e.to_string().replace('\n', " ")),
        };
        let mut stdout = stdout.lock();
        writeln!(stdout, "{out}{end}")?;
        stdout.flush()?;
    }
    Ok(())
}

/// Applies the changes in the world file and in the rule files, and lists
/// them. If either has an error, neither is applied.
fn sync(store: &mut Store, session: &mut Session, out: &mut String) -> Result<()> {
    // The rules first: loading them does not touch the world, so if the world
    // file is then rejected, nothing has happened to the world.
    let mut listed = String::new();
    if let Some(rules) = &mut session.rules {
        for file in rules.sync()? {
            writeln!(listed, "rules {file}").unwrap();
        }
    }
    for change in store.sync(&mut session.kernel)? {
        writeln!(out, "{change}").unwrap();
    }
    out.push_str(&listed);
    Ok(())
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
            args.allow(&["ticks", "inputs", "hashes", "epoch", "rules", "runtime"])?;
            let mut session = Session::new(args.kernel()?, &args)?;
            let hashes = session.hashes(args.num("ticks")?)?;
            write_file(args.req("hashes")?, &hashes)
        }
        "snapshot" => {
            args.allow(&["at-tick", "inputs", "out", "epoch", "rules", "runtime"])?;
            let mut session = Session::new(args.kernel()?, &args)?;
            session.steps(args.num("at-tick")?)?;
            write_file(args.req("out")?, &session.kernel.snapshot().to_text())
        }
        "resume" => {
            args.allow(&["ticks", "inputs", "hashes", "rules", "runtime"])?;
            let kernel = Kernel::restore(&Snapshot::load(&args.file()?)?)?;
            let mut session = Session::new(kernel, &args)?;
            let hashes = session.hashes(args.num("ticks")?)?;
            write_file(args.req("hashes")?, &hashes)
        }
        "bench" => {
            args.allow(&["ticks", "epoch", "inputs", "rules", "runtime"])?;
            let ticks = args.num("ticks")?;
            let mut session = Session::new(args.kernel()?, &args)?;
            // Wall-clock time is read here, outside the simulation, to measure it.
            let start = std::time::Instant::now();
            session.steps(ticks)?;
            let secs = start.elapsed().as_secs_f64();
            println!(
                "{ticks} ticks in {secs:.3} s = {:.0} ticks per second",
                ticks as f64 / secs
            );
            Ok(())
        }
        "live" => {
            args.allow(&["inputs", "epoch", "rules", "runtime"])?;
            live(&args)
        }
        "diff" => {
            args.allow(&[])?;
            let [old, new] = args.positional.as_slice() else {
                return Err("expected two world files".into());
            };
            let (old, new) = (store::load(old.as_ref())?, store::load(new.as_ref())?);
            for change in store::changes(&old, &new) {
                println!("{change}");
            }
            Ok(())
        }
        "convert" => {
            args.allow(&["out"])?;
            let scene = load_scene(&args.file()?)?;
            write_file(args.req("out")?, &store::to_text(&store::World::of(scene)))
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
