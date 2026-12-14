//! The agent interface: one set of commands on one running world, offered
//! both as lines of text (`eng live`) and as MCP tools (`eng mcp`).
//!
//! The commands are defined once, in [`COMMANDS`]. The text interface and the
//! MCP server both go through [`Session::execute`], so they cannot differ.
//!
//! An agent changes a world by editing its text files with its own tools, and
//! uses these commands to run the world and to measure it.

pub mod mix;
pub mod notes;
pub mod playback;
mod queue;
pub mod review;
mod server;

pub use server::serve;

use judges::Watch;
use kernel::{InputLog, Kernel, Result};
use script::RuleDir;
use std::{fmt::Write as _, io::Write as _, path::PathBuf};
use store::{Store, dialogue::Dialogue};

/// What a session runs.
pub struct Options {
    pub world: PathBuf,
    pub inputs: InputLog,
    /// A directory of rule files in TypeScript.
    pub rules: Option<PathBuf>,
    /// Like the input log, load the conversation once on opening.
    pub dialogue: Option<playback::DialogueFiles>,
    /// Rebuild the world every so many ticks; 0 for never (decision 0002).
    pub epoch: u64,
    /// Use the same lighting in films and reviews.
    pub mode: render::RenderMode,
}

/// One command of the agent interface.
pub struct Command {
    pub name: &'static str,
    /// The one argument, if the command takes one: its name and whether it is
    /// a whole number.
    pub argument: Option<(&'static str, bool)>,
    pub about: &'static str,
}

/// The command set. `eng live` reads these as `name argument`; the MCP server
/// offers each as a tool of the same name.
pub const COMMANDS: &[Command] = &[
    Command {
        name: "status",
        argument: None,
        about: "Show live body and joint counts and, if different, their counts in the loaded world, controls, clipped captions, active effects, files, tick, the names of the rules that run, where the director's file is, the values it marks as fixed, every named value as it is now (`value name number`), and the outcome if the rules have reported one (`outcome word score`).",
    },
    Command {
        name: "step",
        argument: Some(("ticks", true)),
        about: "Apply what changed in the world file and the rule files, then run this many ticks (60 ticks are one second). Lists each value that changed in the files, and the outcome if the rules have reported one.",
    },
    Command {
        name: "sync",
        argument: None,
        about: "Apply what changed in the world file and the rule files without running a tick. Lists each value that changed. A file with an error is rejected whole and the world stays as it was.",
    },
    Command {
        name: "judge",
        argument: Some(("ticks", true)),
        about: "Apply what changed in the files, then run this many ticks while every judge measures the world after each tick. Gives one line per measured thing: pass or FAIL, the worst number, its unit, the tick it happened at, and the tolerance from the director's file. If the director's file no longer says what it said when this session started, each such line is listed as a FAIL and the run fails. With 0 ticks, measures the world now. Sliding needs two consecutive touching ticks, so every plant has no evidence at 0. A changed value jolts the world, so for 30 ticks after a change to the world file or a `fork` the judges take no numbers: those ticks show as not measured, and a judge with no measured tick fails with `no evidence`.",
    },
    Command {
        name: "fork",
        argument: None,
        about: "Replace the running world with a cold fork of itself: a new world built from the position, rotation and velocities of every body at this tick. This starts a new timeline: a snapshot taken after it starts here and holds no earlier history. It is not exact, since what the physics solver keeps between ticks is lost, so the judges take no numbers for the next 30 ticks.",
    },
    Command {
        name: "film",
        argument: Some(("ticks", true)),
        about: "Apply what changed in the files, then run this many ticks and draw the world after each one, seen from the first view of the world file. Gives the path of one PNG picture per tick, 640 by 360, and of `film.mp4` if ffmpeg is on the machine. Worlds with sounds also give a stereo `timeline.wav`. Earlier notes and loops continue at their current phase until a fork or a successful rule or sound change. Read a picture to look at the world. Drawing only reads the world: the ticks and hashes are those `step` would give. At most 600 ticks in one call.",
    },
    Command {
        name: "queue",
        argument: Some(("proposal", false)),
        about: "File two to eight distinct passing fixes in the director's queue without applying any. Supply ticks (1 to 600) and options, each with a name and a set of world keys and their proposed text values (null removes a key). Use a synced session. Each fix runs on a separate copy with the normal judge and settle rules. The review page shows the queue.",
    },
    Command {
        name: "review",
        argument: Some(("ticks", true)),
        about: "Draw a side-by-side review of the world file at session start and on disk now. Both films start at tick 0 with the same current rules and inputs, for 1 to 600 ticks. Returns a page, a local URL for the director and a review ID. The director alone decides. The running world stays as it was.",
    },
    Command {
        name: "notes",
        argument: None,
        about: "List this world's saved director notes. Each JSON line gives the captured tick, hash, text and project-relative evidence paths. Reading notes leaves the session unchanged.",
    },
    Command {
        name: "note",
        argument: Some(("id", false)),
        about: "Read a saved director note by its 16-digit hexadecimal ID from `notes`. Returns its metadata and evidence paths, plus the captured PNG over MCP. The final tick and hash are those of the running session.",
    },
    Command {
        name: "body",
        argument: Some(("id", true)),
        about: "Show position, rotation (quaternion x y z w), velocity and angular velocity of the body with this stable ID, as they are now.",
    },
    Command {
        name: "snapshot",
        argument: Some(("file", false)),
        about: "Write a snapshot of the world to this file. `eng resume` restores it in a new process.",
    },
];

/// The answer to one command: lines of text, the last of which starts with
/// `ok` or `error`.
pub struct Answer {
    pub lines: Vec<String>,
    pub ok: bool,
    /// Optional PNG accompanying the text over MCP.
    picture: Option<Vec<u8>>,
}

impl Answer {
    pub fn text(&self) -> String {
        self.lines.join("\n")
    }
}

/// One world kept running, the files it is made of, and the rules in it.
pub struct Session {
    options: Options,
    store: Store,
    kernel: Kernel,
    rules: Option<RuleDir>,
    dialogue: Option<Dialogue>,
    /// Presentation only. Advance on each committed tick, even without drawing.
    mixer: mix::Mixer,
    /// How many films this session has made: each has its own directory.
    films: u32,
    /// Historical baseline for reviews, even after sync.
    opening: store::World,
    page: Option<review::Listener>,
}

impl Session {
    pub fn new(options: Options) -> Result<Self> {
        let store = Store::open(&options.world)?;
        let scene = &store.world().scene;
        let dialogue = options
            .dialogue
            .as_ref()
            .map(|files| files.load(scene))
            .transpose()?;
        let mut kernel = Kernel::with_epoch_ticks(scene, options.epoch);
        if let Some(script) = &dialogue {
            script.install(&mut kernel)?;
        }
        let rules = match &options.rules {
            Some(dir) => {
                // The compiler's output goes to a directory of this process.
                let work = std::env::temp_dir().join(format!("eng-rules-{}", std::process::id()));
                Some(RuleDir::open(dir, &work)?)
            }
            None => None,
        };
        Ok(Self {
            options,
            opening: store.world().clone(),
            page: None,
            store,
            kernel,
            rules,
            dialogue,
            films: 0,
            mixer: mix::Mixer::default(),
        })
    }

    /// Runs one command given as a line of text: the name, then the argument
    /// if the command takes one.
    pub fn execute(&mut self, line: &str) -> Answer {
        let mut out = String::new();
        let mut picture = None;
        let result = self.run(line, &mut out, &mut picture);
        let mut lines: Vec<String> = out.lines().map(str::to_string).collect();
        let ok = result.is_ok();
        lines.push(match result {
            Ok(()) => format!(
                "ok tick {} hash {:016x}",
                self.kernel.tick(),
                self.kernel.state_hash()
            ),
            Err(e) => format!("error {}", e.to_string().replace('\n', " ")),
        });
        Answer { lines, ok, picture }
    }

    fn run(&mut self, line: &str, out: &mut String, picture: &mut Option<Vec<u8>>) -> Result<()> {
        let mut words = line.split_whitespace();
        let name = words.next().unwrap_or("");
        let command = COMMANDS
            .iter()
            .find(|c| c.name == name)
            .ok_or_else(|| format!("unknown command `{name}`"))?;
        if name == "queue" {
            return queue::file(self, line.trim_start()[name.len()..].trim(), out);
        }
        let argument = words.next();
        if words.next().is_some() || argument.is_some() != command.argument.is_some() {
            return Err(match command.argument {
                Some((arg, _)) => format!("`{name}` takes one argument: {arg}"),
                None => format!("`{name}` takes no argument"),
            }
            .into());
        }
        let argument = argument.unwrap_or("");
        let number = || {
            argument
                .parse::<u64>()
                .map_err(|_| format!("bad number `{argument}`"))
        };
        match name {
            "status" => {
                writeln!(out, "world file {}", self.options.world.display())?;
                if let Some(files) = &self.options.dialogue {
                    writeln!(out, "dialogue file {}", files.graph.display())?;
                    if let Some(strings) = &files.strings {
                        writeln!(out, "strings file {}", strings.display())?;
                    }
                }
                match &self.options.rules {
                    Some(dir) => writeln!(out, "rule files {}", dir.display())?,
                    None => writeln!(out, "rule files none")?,
                }
                if let Some(rules) = &mut self.rules {
                    writeln!(out, "rules {}", rules.rules().names().join(" "))?;
                }
                let world = self.store.world();
                writeln!(
                    out,
                    "bodies {} joints {} intents {}",
                    self.kernel.structure().bodies.len(),
                    self.kernel.structure().joints.len(),
                    world.intents.len()
                )?;
                // The live population can change without changing the source file.
                let loaded = &world.scene;
                let live = self.kernel.structure();
                if live.bodies.len() != loaded.bodies.len()
                    || live.joints.len() != loaded.joints.len()
                {
                    writeln!(
                        out,
                        "loaded bodies {} joints {}",
                        loaded.bodies.len(),
                        loaded.joints.len()
                    )?;
                }
                // What the director keeps. The session took these values
                // when it started and takes no others.
                let director = store::director_path(&self.options.world);
                writeln!(out, "director's file {}", director.display())?;
                for f in &world.fixed {
                    writeln!(out, "fixed by {}: {}", f.id, f.keys.join(" "))?;
                }
                // State that is not a body, as it is now.
                for (name, value) in &self.kernel.structure().values {
                    writeln!(out, "value {name} {value}")?;
                }
                for event in &self.kernel.structure().effects {
                    if event.age(self.kernel.tick()).is_some() {
                        writeln!(out, "{}", event.line())?;
                    }
                }
                for (name, c) in &self.kernel.structure().controls {
                    if let Some(text) = &c.text {
                        writeln!(out, "field {name} {:?} focused {}", text, c.active)?;
                    } else {
                        writeln!(out, "button {name} {:?} hovered {}", c.label, c.hovered)?;
                    }
                    if let Some((length, fits)) = render::clipped_caption(c) {
                        writeln!(out, "clipped {name} length {length} fits {fits}")?;
                    }
                }
                self.outcome(out)?;
            }
            "step" | "judge" | "film" => {
                let ticks = number()?;
                if name == "film" && !(1..=600).contains(&ticks) {
                    return Err("a film is 1 to 600 ticks long".into());
                }
                self.advance(name, ticks, out)?;
            }
            "sync" => {
                self.sync(out)?;
            }
            "review" => {
                let ticks = number()?;
                if !(1..=600).contains(&ticks) {
                    return Err("a review is 1 to 600 ticks long".into());
                }
                let drift = self.store.drift();
                if !drift.is_empty() {
                    return Err(format!("refused review: director {}", drift.join(", ")).into());
                }
                let (candidate, _) = self.store.candidate()?;
                let options = review::Options {
                    mode: self.options.mode,
                    old: &self.options.world,
                    new: &self.options.world,
                    ticks,
                    every: 1,
                    judge_from: 0,
                    inputs: self.options.inputs.clone(),
                    rules: self.options.rules.as_deref(),
                    dialogue: self.dialogue.as_ref(),
                };
                let page = review::page(&options, &self.opening, &candidate)?;
                let (file, listener) = page.serve()?;
                for cue in page.sound_lines() {
                    writeln!(out, "{cue}")?;
                }
                writeln!(out, "review {}", page.id)?;
                writeln!(out, "page {}", file.display())?;
                writeln!(out, "director {}", listener.url)?;
                self.page = Some(listener);
            }
            "fork" => {
                self.kernel = self.kernel.cold_fork();
                self.mixer = mix::Mixer::default();
            }
            "notes" | "note" => {
                let id = (name == "note").then_some(argument);
                *picture = notes::command(&self.options.world, id, out)?;
            }
            "body" => {
                let id = number()?;
                let bodies = self.kernel.bodies();
                let b = (bodies.iter().find(|b| b.id == id))
                    .ok_or_else(|| format!("there is no body {id}"))?;
                writeln!(out, "position {:?}", b.position)?;
                writeln!(out, "rotation {:?}", b.rotation)?;
                writeln!(out, "velocity {:?}", b.linear_velocity)?;
                writeln!(out, "angular_velocity {:?}", b.angular_velocity)?;
            }
            "snapshot" => {
                std::fs::write(argument, self.kernel.snapshot().to_text())
                    .map_err(|e| format!("cannot write {argument}: {e}"))?;
            }
            _ => unreachable!("every command in COMMANDS is handled"),
        }
        Ok(())
    }

    /// Routing an answer edits the world before rules run. A failed
    /// command must not consume the reply, leak rule edits or lose the
    /// previous mix. Save one checkpoint per command using dialogue,
    /// replaying it only on failure. A rejected sync is already atomic.
    fn advance(&mut self, name: &str, ticks: u64, out: &mut String) -> Result<()> {
        let checkpoint = self.dialogue.as_ref().map(|_| {
            (
                self.kernel.checkpoint(),
                self.store.clone(),
                self.mixer.clone(),
            )
        });
        let previous = self.sync(out)?;
        let result = self.advance_synced(name, ticks, out);
        if result.is_err()
            && let Some((game, store, mixer)) = checkpoint
        {
            self.kernel = game.restore()?;
            self.store = store;
            self.mixer = mixer;
            if previous.is_some() {
                self.rules = previous;
            }
            out.clear();
        }
        result
    }

    fn advance_synced(&mut self, name: &str, ticks: u64, out: &mut String) -> Result<()> {
        match name {
            "step" => {
                for _ in 0..ticks {
                    self.step(out)?;
                }
                self.outcome(out)?;
            }
            "judge" => {
                let mut watch = Watch::new();
                if ticks == 0 {
                    watch.observe(&mut self.kernel, self.store.world());
                }
                for _ in 0..ticks {
                    self.step(out)?;
                    watch.observe(&mut self.kernel, self.store.world());
                }
                let verdicts = watch.verdicts();
                for v in &verdicts {
                    writeln!(out, "{v}")?;
                }
                // A tolerance that is not the approved one is a fail of the
                // run, whatever the numbers are. The judges above used the
                // approved values.
                let drift = self.store.drift();
                for line in &drift {
                    writeln!(out, "FAIL director {line}")?;
                }
                let passed = verdicts.iter().filter(|v| v.pass).count();
                let failed = verdicts.len() - passed + drift.len();
                writeln!(out, "judges: {passed} pass, {failed} fail")?;
            }
            "film" => {
                let view = (self.kernel.structure().views.first()).map(|v| v.id).ok_or(
                    "the world file has no view: add `N.view <degrees>`, `N.position x y z` and `N.target x y z`",
                )?;
                self.films += 1;
                let dir = std::env::temp_dir().join(format!(
                    "eng-film-{}-{}",
                    std::process::id(),
                    self.films
                ));
                let mut film =
                    render::Film::with_mode(&dir, render::Size::default(), self.options.mode)?
                        .ok_or("this machine cannot draw: no film was made")?;
                let mut pcm = Vec::new();
                for _ in 0..ticks {
                    self.step(out)?;
                    let bodies = self.kernel.bodies();
                    let tick = self.kernel.tick();
                    // A rule may have moved the view.
                    let scene = self.kernel.structure();
                    let seen = (scene.views.iter().find(|v| v.id == view))
                        .ok_or_else(|| format!("view {view} is no longer in the world"))?;
                    let world = self.store.world();
                    let panel = self
                        .dialogue
                        .as_ref()
                        .and_then(|script| script.panel(scene));
                    let looks = render::Looks::from(world).with_dialogue(panel.as_ref());
                    film.shot(tick, scene, &bodies, seen, &world.labels, looks)?;
                    if !world.sounds.is_empty() {
                        // This picture shows the result of the previous input tick.
                        self.mixer.render(tick - 1, seen.into(), &mut pcm);
                    }
                }
                for picture in film.pictures() {
                    writeln!(out, "{}", picture.display())?;
                }
                let track = if pcm.is_empty() {
                    None
                } else {
                    let path = dir.join("timeline.wav");
                    let mut wav = mix::wav::create(&path, ticks * mix::BLOCK as u64)?;
                    mix::wav::samples(&mut wav, &pcm)?;
                    wav.flush()?;
                    writeln!(out, "{}", path.display())?;
                    Some(path)
                };
                if let Some(video) = film.video_with_soundtrack(track.as_deref())? {
                    writeln!(out, "{}", video.display())?;
                }
                writeln!(out, "{}", film.cost())?;
            }
            _ => unreachable!("only step, judge and film advance time"),
        }
        Ok(())
    }

    /// Says the outcome, if the rules have reported one.
    fn outcome(&self, out: &mut String) -> Result<()> {
        if let Some(o) = &self.kernel.structure().outcome {
            writeln!(out, "outcome {} {}", o.result, o.score)?;
        }
        Ok(())
    }

    /// Runs the rules, then one tick.
    fn step(&mut self, out: &mut String) -> Result<()> {
        let tick = self.kernel.tick();
        let bank = &self.store.world().sounds;
        let cues = playback::step(
            &mut self.kernel,
            self.rules.as_mut(),
            Some(bank),
            self.options.inputs.at(tick),
            self.dialogue.as_ref(),
            |_, _| {},
        )?;
        if self.rules.is_some() {
            self.mixer.observe(tick, &cues, bank)?;
            for cue in cues {
                writeln!(out, "{cue}")?;
            }
        }
        Ok(())
    }

    /// Applies the changes in the world file and in the rule files, and lists
    /// them. If either has an error, neither is applied.
    fn sync(&mut self, out: &mut String) -> Result<Option<RuleDir>> {
        let candidate = self
            .rules
            .as_ref()
            .map(RuleDir::prepare)
            .transpose()?
            .flatten();
        let changes = self.store.sync_checked(&mut self.kernel, |scene| {
            self.dialogue
                .as_ref()
                .map_or(Ok(()), |script| script.check_scene(scene))
        })?;
        // A failed reload keeps every active voice. A new soundtrack or
        // rule revision must not inherit loops the new game never started.
        if candidate.is_some()
            || changes
                .iter()
                .any(|change| change.key.starts_with("sound."))
        {
            self.mixer = mix::Mixer::default();
        }
        for change in changes {
            writeln!(out, "{change}")?;
        }
        if let Some((new, changed)) = candidate {
            for file in changed {
                writeln!(out, "rules {file}")?;
            }
            return Ok(self.rules.replace(new));
        }
        Ok(None)
    }
}

/// The commands as help text for the text interface.
pub fn help() -> String {
    let mut out = String::new();
    for c in COMMANDS {
        let head = match c.argument {
            Some((arg, _)) => format!("{} <{arg}>", c.name),
            None => c.name.to_string(),
        };
        writeln!(out, "  {head}\n      {}", c.about).unwrap();
    }
    out
}
