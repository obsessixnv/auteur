//! `eng`: command-line front end of the kernel.

mod bounce;
mod build;
mod clearance;
mod framing;
mod geometry;
mod highlight;
mod levels;
mod look;
#[path = "../native.rs"]
mod native;
mod profile;
mod raycast;
mod recess;
mod story;
mod survey;

use kernel::{InputLog, Kernel, Result, Scene, Snapshot};
use script::RuleDir;
use std::{
    fmt::Write as _,
    io::Write as _,
    path::{Path, PathBuf},
    process::ExitCode,
};

const USAGE: &str = "\
usage:
  eng --version [--source <checkout>]
  eng build <game.world> --out <new-folder> [--rules <dir>] [--linux <eng>] [--windows <eng.exe>]
      [--levels <file>] [--target both|native] [--keys <file>] [--cover <file.png>] [--title <name>] [--timeline <file>] [--dialogue <file>] [--strings <file>]
      [--view ID] [--size WxH] [--render judge|pbr|balanced|rays]
  eng run <scene> --ticks N [--inputs <log>] --hashes <out>
      [--levels <file> --rules <dir> [--requests <picture>]
       [--pictures <list> --out <new-dir> [--size WxH] [--render judge|pbr|balanced|rays] [--relight <plan>]]]
  eng run <scene> --levels <file> --rules <dir> --ticks N [--inputs <log>] --hashes <out>
      --cuts START:END,... --mix <new-dir> [--stream rgba [--size WxH] [--render judge|pbr|balanced|rays]]
  eng run <scene> --levels <file> --rules <dir> --ticks N [--inputs <log>] --hashes <out>
      --soundtrack <new-dir>
  eng trials <world> --levels <file> --rules <dir> --ticks N --inputs <directory>
      --count 1..64 --jobs 1..4 --out <new-directory> [--details <mode>] [--physics peaks]
  eng snapshot <scene> --at-tick T [--inputs <log>] --out <file>
  eng fork <scene> --at-tick T [--inputs <log>] --out <file>
  eng resume <snapshot> --ticks N [--inputs <log>] --hashes <out>
  eng film <world> --ticks N [--inputs <log>] --out <dir> [--view ID] [--size WxH] [--hashes <out>]
  eng highlight <world> --inputs <log> --out <dir> [--ticks N] [--rules <dir>] [--view ID] [--seconds N] [--include result]
  eng look <film> --out <dir> [--against <folder>] [--review <assessment>]
  eng rebuild <file.recipe>
  eng geometry <game.world> --out <new-file> [--meshes on|off]
  eng recess <assembly> --radius M [--samples 32] [--jobs 4] --out <new-file>
  eng bounce <game.world> [--include 10:99,120 --min X,Y,Z --max X,Y,Z --grid X,Y,Z
      [--samples 256] [--jobs 4] --out <new-file.irr>]
  eng clearance <game.world> --include 10:99,120 --min X,Y,Z --max X,Y,Z --cell M
      (--out <new-file.ts> | --check <existing-file.ts>)
  eng survey <game.world> --pictures T,... --out <new-dir> [--subjects 10:19,40/50]
      [--step 3] [--faces on|off] [--size WxH] [--render geometry|pbr|balanced|judge|rays]
      [--levels <file> | --view ID | --views ID,...] [--rules <dir>] [--inputs <log>]
  eng raycast <scene> --origin P --target P [--from T] [--ignore ID,ID]
      [--inputs <log>] [--rules <dir>] [--levels <file>]
      P is camera, look, x,y,z, body:ID or body:ID@x,y,z for a local offset in metres.
  eng framing <world> --ticks N --out <new.tsv> [--target look|body:ID@x,y,z]
      [--reach M] [--margin M] [--only LOW:HIGH] [--when-zero VALUE] [--stride S]
      [--lens-height PIXELS] [--window FIRST:LAST] [--also \"TARGET ...\"]
      [--from T] [--levels <file>] [--inputs <log>] [--rules <dir>]
  eng bench <scene> --ticks N
  eng profile <scene> --ticks N [--frames N] [--inputs <log>] [--rules <dir>]
  eng play <world> [--cover <file.png>] [--title <name>] [--rules <dir>] [--keys <file>] [--record <log> [--hashes <new-file>]] [--inputs <log>] [--for N] [--pacing summary]
      [--levels <file> --inputs <log> --from N --takeover all|1..4 [--wait-for 1:action,2:action] [--live-ticks N]]
  eng player <world> --levels <file> --rules <dir> [--keys <file>] [--inputs <log> --handoff N [--takeover 1..4]]
      (--size WxH --render pbr | --render state) --out <empty-dir> --ticks N
      [--audio on|off|stream] [--pause exit]
  eng host <world> [--players N] [--port N] [--rules <dir>] [--inputs <log>] [--record <log>] [--for N]
  eng join [--port N] [--inputs <log>] [--keys <file>]
  eng live <world> [--inputs <log>] [--rules <dir>] [--timings <file>]
  eng mcp <world> [--inputs <log>] [--rules <dir>]
  eng diff <old world> <new world>
  eng review <old world> <new world> --ticks N --out <page.html> [--every K]
  eng decide <review-id> approve|reject
  eng choose <queue-id> <option-number>
  eng convert <scene> --out <world>

review runs both world files for N ticks and writes one HTML page that plays
the two runs side by side, with the changed values and the judges' numbers. It
keeps a frame of film every K ticks (default 2). With --judge-from T the judges
measure only the ticks after T, for a world that needs time to settle. It also
takes --inputs and --rules.

film draws the world off-screen from a view of the world file (the first, or
--view ID) and writes one picture per tick to <dir>: tick_000000.png is the
world as the file gives it, tick_00000N.png the world after N ticks. If ffmpeg
is on the machine it also writes film.mp4. Pictures are 640x360 unless --size
says otherwise. It prints the paths, and the cost per picture to standard error.

Use --render judge, pbr, balanced or rays with film, highlight, profile, review,
play, host, join, live and mcp.
Judge is the original fixed light and the default. PBR adds sky reflections,
ambient occlusion, fog, bloom, tone mapping and edge smoothing. Balanced
reduces PBR shadow resolution and screen-space sample counts. Rays uses
hardware ray queries for sky occlusion and one diffuse bounce. Different
views of a local game may choose different settings. Both films check each
picture for stability before saving it.

For a set of levels, use run, play, film or build with the first world,
--rules <dir> and --levels <file>. Declare the cameras and story sheets
inside the level list. With --progress <save> play, run and film resume
a checkpoint and write each new one. An input log then starts at the
restored picture. In a standalone game the default play save is next to
the executable. Without --progress, --from T replays from the start.
For film with --levels, --movie off keeps PNGs and WAV without invoking ffmpeg.
For run with --levels, --pictures 0,48,93 writes only the selected PNGs to a
new --out directory. Choose 1–6 increasing absolute picture numbers from
the replay, including the initial and final pictures if wanted.
With --render balanced, pbr or rays add --relight <plan> for up to 16 lighting
takes on the same pictures. Start with level NAME and put replacement lighting
records under each take NAME. All selected pictures must be in that level.
For run with --levels, --mix <new-dir> writes the film's timeline.wav
without drawing. --without <sound> also writes without/timeline.wav with
that sound silenced. Each mix spans at most 36000 pictures including the first.
Use --soundtrack <new-dir> alone for a continuous timeline.wav from picture
zero through tick N, up to 216000 ticks. With player, --audio stream enables
the same long duration for picture replies with one WAV clip per move.

trials reads 0.log, 1.log and so on from the input directory. Every take
starts with new simulation and rule state. The numbered output folders
contain states, trace and events as in separate runs. Use only a complete
set after a successful exit. The last column of each trial line gives
seconds for that replay, excluding shared loading and compilation.

run, film and play accept --timeline <file> [--from T] [--trace <out>].
Start at picture T by replaying the recorded prefix without drawing it.
--ticks and --for count steps from there. Keep absolute ticks on pictures,
traces and recordings. Story films include the corresponding timeline.wav.
Record camera cuts and moves, character directions, named sounds and
subtitle keys in the timeline and subtitle text in its .strings file.
Use --dialogue <file> [--strings <translation>] for branching choices,
alone or with a timeline. Up and Down select, Enter answers, or click a
reply. By default <name>.dialogue reads <name>.strings. Use --dialogue
again when replaying a recording. --from and --trace work here too.
For run with levels and a trace, --physics peaks appends speed (m/s),
spin (rad/s) and joint error (m) as count:subject:value for each picture.
For a smaller campaign trace use --watch health,state or --watch - for
inputs alone. Keep the clock, hash, level, local clock, raw controls and
up to 24 named values or body:ID selectors. Body selectors append a
poses column with each present body's ID, position and rotation.
Add --details events for level events and sound cues. For campaign
checks use --watch with --details checks to select up to 64 values
without bodies. This also records subtitles, contacts, outcomes, control
names and clipped captions. Omit other detail modes and --physics with --watch.
review, live and mcp also accept --dialogue and --strings with --inputs.
Each session keeps the conversation and translation it opened. Restart
to change either. Reviews use one conversation for both sides.

In play, F8 pauses the game for a director note. Type, then Enter to
save the text, game picture, exact snapshot and input so far under
review/notes in this project. Escape or F8 cancels. See notes in a
new review page or call notes and note ID over live or MCP.
For a labelled test use --rehearse-notes <file> with one line per pause
(TICK save TEXT or TICK cancel TEXT). --note-frames <new folder> also
records the editor pictures during a rehearsal.

look compares all numbered PNGs of a film, an MP4 or a still with the images
and look.md in docs/look (or --against). It uses the local ffmpeg program.
Review the pictures before supplying a scored written comparison with --review.

rebuild runs the local shapes or enamel provider and validates a sibling .gltf
before replacing it. Use star N, crystal N or prism N with shapes. For
enamel use flask juniper, flask ember or flask lagoon.

highlight selects the five seconds with the most new contacts and fastest
motion. --ticks N can trim a play recording and is required for other logs.
Change the duration with --seconds N. Add --include result to require the
first won or lost outcome and a full second with the same result and score.
The cut keeps source ticks, view, labels and sound. It accepts --size and
--hashes as for film.
The selection is saved in highlight.txt and audible cues in soundtrack.wav.

host waits for 2 to 4 players including the host (default 2) on 127.0.0.1
(default port 43179). Each window takes its own player-1 inputs. Guests take
seats in connection order. Only the host needs the world and rules. Use
--pad 0..3 or --pad off. Defaults are 0 in play, off for host, 0 to 2 by
guest seat in join. Play, host and join each mix the sound by default.
Use --audio off to mute a window on shared speakers.
Use --blood full|reduced|off to adjust pigment spray and stains in this
window. Default full. This also applies to films, highlights, pictures,
streamed cuts and player images. Sound cues and replay hashes stay the same.
play opens a window and runs the world in it at 60 ticks a second, drawn from
a view of the world file (the first, or --view ID; --size as for film). The
keyboard gives named actions to player 1: arrows or WASD give left, right, up
and forward, down and back (and the actions x and z, which a `driven` body
reads); space gives jump and fire; enter gives ok; e gives on; q gives off.
Use `play.keys` beside the world file or --keys <file> for other keys.
Each line gives `key action` or `key action=value`. For a shared play window
you can add a player number from 1 to 4, as in `up forward 2` and
`pad_south grab 2`. When several players share a window, bind pad controls
explicitly. Escape or closing the window ends it. --record <log> writes the input of every tick as an input log: run
the world again with --inputs <log> and it is the same world, tick for tick.
With --record, --hashes writes every state from tick zero through the final
tick, including the replayed prefix after a seek or resume. Use new paths
for --record, --hashes and any --trace when recording hashes.
Use --pacing summary for the latest 3600 window update intervals and opening
time after the first pose. Across all gameplay it reports the worst interval
and totals for submissions, over-budget intervals, repeats and skipped poses.
--inputs plays a log together with the keys. --for N ends after N ticks.
With --takeover, --live-ticks L gives you the first L ticks after --from.
All players then follow the recording at the current tick. This requires
--for N with 1 <= L <= N. Waiting for the starting keys consumes no ticks.

A <scene> is a world file if its name ends in `.world`, else an M1 scene.

run, snapshot, bench, live and mcp also take --epoch E: rebuild the world every
E ticks (default 0 = never). See docs/decisions/0002.

run, snapshot, resume, bench, live and mcp also take --rules <dir>: run the
rules in the TypeScript files of that directory.

live --timings <file> records the time inside each command in nanoseconds,
including sync and ticks, excluding the input and output pipes.

live and mcp keep one world running and take the same commands. live reads
them from standard input, one per line, and every answer ends with a line that
starts with `ok` or `error`; `quit` ends it. mcp is an MCP server on standard
input and output, with one tool per command. The commands:
";

mod play;
use mcp::{mix, review};

fn usage() -> String {
    format!("{USAGE}{}", mcp::help())
}

/// Positional arguments and `--name value` options of one command.
#[derive(Clone)]
struct Args {
    // Set only by the embedded game entry point.
    packaged: bool,
    positional: Vec<String>,
    options: Vec<(String, String)>,
}

impl Args {
    pub(crate) fn unique(&self) -> Result<()> {
        for (n, (key, _)) in self.options.iter().enumerate() {
            if self.options[..n].iter().any(|(earlier, _)| earlier == key) {
                return Err(format!("give --{key} only once").into());
            }
        }
        Ok(())
    }

    fn parse(raw: &[String]) -> Result<Self> {
        let mut a = Args {
            packaged: false,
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
    fn session(&self) -> Result<Session> {
        let path = self.file()?;
        let (scene, sounds) = if path.extension().is_some_and(|e| e == "world") {
            let world = store::load(&path)?;
            (world.scene, Some(world.sounds))
        } else {
            (Scene::load(&path)?, None)
        };
        Session::new(
            Kernel::with_epoch_ticks(&scene, self.epoch()?),
            self,
            sounds,
        )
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

    fn dialogue(&self) -> Result<Option<mcp::playback::DialogueFiles>> {
        let strings = self.opt("strings").map(PathBuf::from);
        match self.opt("dialogue") {
            Some(graph) => Ok(Some(mcp::playback::DialogueFiles {
                graph: graph.into(),
                strings,
            })),
            None if strings.is_some() => Err("--strings needs --dialogue".into()),
            None => Ok(None),
        }
    }

    fn choice(&self, key: &str) -> Result<Option<&str>> {
        let mut choices = self.options.iter().filter(|(k, _)| k == key);
        let value = choices.next().map(|(_, v)| v.as_str());
        if choices.next().is_some() {
            return Err(format!("give --{key} only once").into());
        }
        Ok(value)
    }

    fn blood(&self) -> Result<render::Blood> {
        match self.choice("blood")? {
            None | Some("full") => Ok(render::Blood::Full),
            Some("reduced") => Ok(render::Blood::Reduced),
            Some("off") => Ok(render::Blood::Off),
            Some(v) => Err(format!("--blood expects full, reduced or off, found '{v}'").into()),
        }
    }

    fn window_title(&self) -> Result<Option<&str>> {
        match self.opt("title") {
            Some(s) if s.trim().is_empty() || s.chars().any(char::is_control) => {
                Err("expected a single line of text for --title".into())
            }
            title => Ok(title),
        }
    }

    fn render_mode(&self) -> Result<render::RenderMode> {
        match self.choice("render")? {
            None | Some("judge") => Ok(render::RenderMode::Judge),
            Some("pbr") => Ok(render::RenderMode::Pbr(Default::default())),
            Some("balanced") => Ok(render::RenderMode::Balanced),
            Some("rays") => Ok(render::RenderMode::Rays),
            Some(v) => {
                Err(format!("--render expects judge, pbr, balanced or rays, found '{v}'").into())
            }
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
    sounds: Option<store::sound::Sounds>,
}

impl Session {
    fn new(kernel: Kernel, args: &Args, sounds: Option<store::sound::Sounds>) -> Result<Self> {
        Self::with_inputs(kernel, args, sounds, args.inputs()?)
    }

    fn with_inputs(
        kernel: Kernel,
        args: &Args,
        sounds: Option<store::sound::Sounds>,
        inputs: InputLog,
    ) -> Result<Self> {
        let rules = match args.opt("rules") {
            _ if args.packaged => Some(script::package::embedded_rules()?),
            Some(dir) => Some(RuleDir::temporary(dir.as_ref())?),
            None => None,
        };
        Ok(Session {
            kernel,
            inputs,
            rules,
            sounds,
        })
    }

    /// Runs the rules, then one tick, with the input of the log.
    fn step(&mut self) -> Result<()> {
        for event in self.step_with(self.inputs.at(self.kernel.tick()))? {
            println!("{event}");
        }
        Ok(())
    }

    /// Runs the rules, then one tick, with this input.
    fn step_with(&mut self, input: kernel::Input) -> Result<Vec<script::Sound>> {
        let cues = self.run_rules(&input)?;
        self.kernel.step(input);
        Ok(cues)
    }

    fn run_rules(&mut self, input: &kernel::Input) -> Result<Vec<script::Sound>> {
        mcp::playback::run_rules(
            &mut self.kernel,
            self.rules.as_mut(),
            self.sounds.as_ref(),
            input,
        )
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

/// The view a command draws from: `--view ID`, or the first of the world
/// file.
fn view_of(world: &store::World, args: &Args) -> Result<u64> {
    let views = &world.scene.views;
    let view = match args.opt("view") {
        Some(_) => {
            let id = args.num("view")?;
            (views.iter().find(|v| v.id == id))
                .ok_or_else(|| format!("the world file has no view {id}"))?
        }
        None => views.first().ok_or(
            "the world file has no view: add `N.view <degrees>`, `N.position x y z` and `N.target x y z`",
        )?,
    };
    Ok(view.id)
}

/// The size of pictures and of the window: `--size WxH`, or 640x360.
fn size_of(args: &Args) -> Result<render::Size> {
    let Some(text) = args.opt("size") else {
        return Ok(render::Size::default());
    };
    let parsed = text.split_once('x').and_then(|(w, h)| {
        Some(render::Size {
            width: w.parse().ok().filter(|w| *w > 0)?,
            height: h.parse().ok().filter(|h| *h > 0)?,
        })
    });
    parsed.ok_or_else(|| format!("--size: expected WIDTHxHEIGHT, found `{text}`").into())
}

fn load_scene(path: &Path) -> Result<Scene> {
    if path.extension().is_some_and(|e| e == "world") {
        Ok(store::load(path)?.scene)
    } else {
        Scene::load(path)
    }
}

/// What `eng live` and `eng mcp` run: a world file, kept in step.
fn session_options(args: &Args) -> Result<mcp::Options> {
    Ok(mcp::Options {
        world: args.file()?,
        inputs: args.inputs()?,
        rules: args.opt("rules").map(PathBuf::from),
        dialogue: args.dialogue()?,
        epoch: args.epoch()?,
        mode: args.render_mode()?,
    })
}

/// One world kept running. Commands come from standard input, answers go to
/// standard output.
fn live(args: &Args) -> Result<()> {
    let mut session = mcp::Session::new(session_options(args)?)?;
    let mut timings = args.opt("timings").map(std::fs::File::create).transpose()?;
    let stdout = std::io::stdout();
    for line in std::io::stdin().lines() {
        let line = line?;
        match line.trim() {
            "" => continue,
            "quit" => break,
            command => {
                let started = std::time::Instant::now();
                let answer = session.execute(command);
                let elapsed = started.elapsed();
                if let Some(file) = &mut timings {
                    writeln!(file, "{} {command}", elapsed.as_nanos())?;
                    file.flush()?;
                }
                let mut stdout = stdout.lock();
                writeln!(stdout, "{}", answer.text())?;
                stdout.flush()?;
            }
        }
    }
    Ok(())
}

fn write_file(path: &str, text: &str) -> Result<()> {
    std::fs::write(path, text).map_err(|e| format!("cannot write {path}: {e}").into())
}

fn finish_film(film: &render::Film, track: Option<&Path>, kernel: &mut Kernel) -> Result<()> {
    write_movie(film, track)?;
    println!(
        "ok tick {} hash {:016x}",
        kernel.tick(),
        kernel.state_hash()
    );
    Ok(())
}

fn write_movie(film: &render::Film, track: Option<&Path>) -> Result<()> {
    for picture in film.pictures() {
        println!("{}", picture.display());
    }
    if let Some(path) = track {
        println!("{}", path.display());
    }
    match film.video_with_soundtrack(track)? {
        Some(video) => println!("{}", video.display()),
        None => eprintln!("ffmpeg is not on this machine: no film.mp4 was made"),
    }
    eprintln!("{}", film.cost());
    Ok(())
}

fn main_inner() -> Result<()> {
    let started = std::time::Instant::now();
    let raw: Vec<String> = std::env::args().skip(1).collect();
    if let Some(manifest) = script::package::manifest()? {
        return build::launch(&manifest, &raw, started);
    }
    let Some((cmd, rest)) = raw.split_first() else {
        return Err(usage().into());
    };
    let args = Args::parse(rest)?;
    match cmd.as_str() {
        "--version" => {
            args.unique()?;
            args.allow(&["source"])?;
            if !args.positional.is_empty() {
                return Err("use eng --version [--source <checkout>]".into());
            }
            let checkout = args
                .opt("source")
                .map(|root| native::source(Path::new(root)))
                .transpose()?;
            println!(
                "eng {} {} {}-{} {}",
                env!("CARGO_PKG_VERSION"),
                env!("AUTEUR_SOURCE"),
                std::env::consts::OS,
                std::env::consts::ARCH,
                env!("AUTEUR_PROFILE"),
            );
            if let Some(id) = checkout {
                println!("checkout {id}");
            }
            Ok(())
        }
        "build" => build::game(&args),
        "geometry" => geometry::export(&args),
        "recess" => recess::run(&args),
        "bounce" => bounce::run(&args),
        "clearance" => clearance::run(&args),
        "survey" => survey::run(&args),
        "raycast" => raycast::run(&args),
        "framing" => framing::run(&args),
        "trials" => levels::trials::run(&args),
        "film" | "run"
            if args.opt("timeline").is_some()
                || args.opt("dialogue").is_some()
                || args.opt("levels").is_some() =>
        {
            story::present(&args, cmd == "film")
        }
        "run" => {
            args.allow(&["ticks", "inputs", "hashes", "epoch", "rules"])?;
            let mut session = args.session()?;
            let hashes = session.hashes(args.num("ticks")?)?;
            write_file(args.req("hashes")?, &hashes)
        }
        "snapshot" => {
            args.allow(&["at-tick", "inputs", "out", "epoch", "rules"])?;
            let mut session = args.session()?;
            session.steps(args.num("at-tick")?)?;
            write_file(args.req("out")?, &session.kernel.snapshot().to_text())
        }
        "fork" => {
            args.allow(&["at-tick", "inputs", "out", "epoch", "rules"])?;
            let mut session = args.session()?;
            session.steps(args.num("at-tick")?)?;
            let fork = session.kernel.cold_fork();
            write_file(args.req("out")?, &fork.snapshot().to_text())
        }
        "look" => look::judge(&args),
        "film" | "highlight" => {
            let mut options = vec![
                "ticks", "inputs", "out", "rules", "view", "size", "hashes", "render", "blood",
            ];
            if cmd == "highlight" {
                options.extend(["seconds", "include"]);
            }
            args.allow(&options)?;
            let blood = args.blood()?;
            let world = store::load(&args.file()?)?;
            let view = view_of(&world, &args)?;
            let size = size_of(&args)?;
            let mode = args.render_mode()?;
            let out_dir = Path::new(args.req("out")?);
            let (inputs, span) = if cmd == "highlight" {
                let (inputs, span) = highlight::recording(&args)?;
                (inputs, Some(span))
            } else {
                (args.inputs()?, None)
            };
            let mut session = Session::with_inputs(
                Kernel::new(&world.scene),
                &args,
                Some(world.sounds.clone()),
                inputs,
            )?;
            let cut = if let Some(span) = span {
                let found = highlight::find(&args, &mut session, view, span)?;
                session.kernel = Kernel::new(&world.scene);
                Some(found)
            } else {
                None
            };
            let (start, ticks) = match &cut {
                Some(c) => (c.first, c.last),
                None => (0, args.num("ticks")?),
            };
            let mut film = render::Film::with_mode(out_dir, size, mode)?
                .ok_or("this machine cannot draw: no film was made")?
                .with_blood(blood);
            let mut hashes = String::new();
            let mut track_cues = Vec::new();
            let mut cameras = mix::Cameras::default();
            for tick in 0..=ticks {
                if tick > 0 {
                    let cues = session.step_with(session.inputs.at(tick - 1))?;
                    if let Some(c) = &cut {
                        c.check_cues(tick - 1, &cues)?;
                    }
                    if tick >= start {
                        for cue in &cues {
                            println!("{cue}");
                        }
                    }
                    if cut.is_none() {
                        track_cues.extend(cues.into_iter().map(|mut cue| {
                            cue.tick = tick;
                            cue
                        }));
                    }
                }
                let hash = session.kernel.state_hash();
                if let Some(c) = &cut
                    && c.hashes[tick as usize] != hash
                {
                    return Err(format!("highlight replay diverged at tick {tick}").into());
                }
                if tick < start {
                    continue;
                }
                writeln!(hashes, "{tick} {hash:016x}")?;
                let bodies = session.kernel.bodies();
                // A rule may have moved the view.
                let scene = session.kernel.structure();
                let seen = (scene.views.iter().find(|v| v.id == view))
                    .ok_or_else(|| format!("view {view} is no longer in the world"))?;
                // A highlight checks original input times. Ordinary films
                // include picture zero and use presentation times directly.
                cameras.see(if cut.is_some() { tick - 1 } else { tick }, seen);
                film.shot(tick, scene, &bodies, seen, &world.labels, &world)?;
            }
            if let Some(out) = args.opt("hashes") {
                write_file(out, &hashes)?;
            }
            let mut track = None;
            if let Some(c) = &cut {
                track = c.soundtrack(out_dir, &world.sounds, &cameras)?;
                std::fs::write(out_dir.join("highlight.txt"), &c.description)?;
                print!("{}", c.description);
            } else if !track_cues.is_empty() {
                track = highlight::soundtrack::timeline(
                    out_dir,
                    &track_cues,
                    &world.sounds,
                    start,
                    ticks,
                    &cameras,
                )?;
            }
            finish_film(&film, track.as_deref(), &mut session.kernel)
        }
        "rebuild" => {
            args.allow(&[])?;
            let built = store::model::rebuild(&args.file()?)?;
            if built.source_triangles != built.triangles {
                let [x, y, z] = built.size;
                println!(
                    "simplified {} to {} triangles, bounds {x} {y} {z} m",
                    built.source_triangles, built.triangles
                );
            }
            println!(
                "rebuilt {} triangles {} hash {:016x}",
                built.file.display(),
                built.triangles,
                built.hash
            );
            Ok(())
        }
        "play" => play::play(&args, started),
        "player" => levels::player(&args),
        "host" => play::host(&args),
        "join" => play::join(&args),
        "resume" => {
            args.allow(&["ticks", "inputs", "hashes", "rules"])?;
            let kernel = Kernel::restore(&Snapshot::load(&args.file()?)?)?;
            let mut session = Session::new(kernel, &args, None)?;
            let hashes = session.hashes(args.num("ticks")?)?;
            write_file(args.req("hashes")?, &hashes)
        }
        "profile" => profile::run(&args),
        "bench" => {
            args.allow(&["ticks", "epoch", "inputs", "rules"])?;
            let ticks = args.num("ticks")?;
            let mut session = args.session()?;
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
            args.allow(&[
                "inputs", "epoch", "rules", "timings", "render", "dialogue", "strings",
            ])?;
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
        "review" => {
            args.allow(&[
                "ticks",
                "every",
                "judge-from",
                "inputs",
                "rules",
                "out",
                "form",
                "render",
                "dialogue",
                "strings",
            ])?;
            let [old, new] = args.positional.as_slice() else {
                return Err("expected two world files: the old one and the new one".into());
            };
            let before = store::load(old.as_ref())?;
            let after = store::load(new.as_ref())?;
            let dialogue = args
                .dialogue()?
                .map(|files| files.load(&before.scene))
                .transpose()?;
            let options = review::Options {
                old: old.as_ref(),
                new: new.as_ref(),
                mode: args.render_mode()?,
                ticks: args.num("ticks")?,
                every: match args.opt("every") {
                    Some(_) => args.num("every")?,
                    None => 2,
                },
                judge_from: match args.opt("judge-from") {
                    Some(_) => args.num("judge-from")?,
                    None => 0,
                },
                inputs: args.inputs()?,
                rules: args.opt("rules").map(Path::new),
                dialogue: dialogue.as_ref(),
            };
            let page = review::page(&options, &before, &after)?;
            let html = match args.opt("form").unwrap_or("file") {
                "file" => page.file(),
                "fragment" => page.fragment.clone(),
                other => {
                    return Err(format!("--form: `{other}` is not `file` or `fragment`").into());
                }
            };
            write_file(args.req("out")?, &html)?;
            page.remember()?;
            for sound in page.sound_lines() {
                println!("{sound}");
            }
            println!("review {}", page.id);
            Ok(())
        }
        "choose" => {
            args.allow(&[])?;
            let [id, number] = args.positional.as_slice() else {
                return Err("expected eng choose <queue-id> <option-number>".into());
            };
            println!("{}", review::choose(id, number.parse()?)?.display());
            Ok(())
        }
        "decide" => {
            args.allow(&[])?;
            let [id, decision] = args.positional.as_slice() else {
                return Err("expected eng decide <review-id> approve|reject".into());
            };
            println!("{}", review::decide(id, decision)?.display());
            Ok(())
        }
        "mcp" => {
            args.allow(&["inputs", "epoch", "rules", "render", "dialogue", "strings"])?;
            mcp::serve(session_options(&args)?)
        }
        _ => Err(usage().into()),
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
