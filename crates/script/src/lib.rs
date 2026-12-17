//! Game layer: rules written in TypeScript, run against a kernel world.
//!
//! A rule is a function of the world (see `api/engine.d.ts`). Each tick the
//! host hands the rules the state of every body, collects what they ask for,
//! and applies it to the world as edits. Edits are part of the world's history
//! (decision 0005), so a snapshot of a world with rules restores without
//! running any script.
//!
//! Nothing of Bevy appears here or in the author API.

mod budget;
mod check;
mod compile;
pub mod package;
mod requests;
mod sound;
mod standard_library;
mod v8_runtime;

pub use compile::{CompiledRules, RuleDir, compile};
pub use requests::RuleRequests;
pub use sound::{Output, Sound};

use kernel::{BodyKind, BodyPatch, Edit, Input, Kernel, Outcome, Result, Shape, View};
use std::{collections::BTreeMap, fmt::Write as _};

/// The type declarations rule files are checked against.
pub const API: &str = include_str!("../api/engine.d.ts");
const PRELUDE: &str = include_str!("prelude.js");

/// Numbers per body handed to the rules.
const STATE_STRIDE: usize = 19;

/// Runs a script in a new script context, set up as it is for rules, and
/// returns its value as a string. For tests of the runtime itself.
pub fn probe(js: &str) -> Result<String> {
    let mut runtime = v8_runtime::V8::new();
    runtime.eval("prelude.js", PRELUDE)?;
    runtime.eval("probe.js", js)
}

/// A set of rules, loaded and ready to run.
pub struct Rules {
    runtime: v8_runtime::V8,
    names: Vec<String>,
    revision: u64,
    observe: bool,
    last: Option<Vec<RuleRequests>>,
}

impl Rules {
    /// Loads rule files, given as `(file name, JavaScript)`, into a new script
    /// context. Nothing is carried over from any earlier set of rules.
    pub fn load(files: &[(String, String)]) -> Result<Self> {
        Self::checked(files, &check::bindings(files)?)
    }

    // Only the authoring gate and the code built into the running
    // executable can provide a checked set of bindings.
    fn checked(files: &[(String, String)], bindings: &str) -> Result<Self> {
        let mut runtime = v8_runtime::V8::new();
        runtime.eval("prelude.js", PRELUDE)?;
        for (name, js) in files {
            runtime.eval(name, js)?;
        }
        let names = runtime.eval("seal", &format!("__seal([{bindings}])"))?;
        let mut revision = kernel::Fnv64::new();
        // Keep this independent of compiler and installation directories.
        // Authored and packaged sessions run the same ordered program.
        for bytes in [PRELUDE, bindings]
            .into_iter()
            .chain(files.iter().map(|(_, js)| js.as_str()))
        {
            revision.write_u64(bytes.len() as u64);
            revision.write(bytes.as_bytes());
        }
        Ok(Self {
            runtime,
            revision: revision.finish(),
            observe: false,
            last: None,
            names: names.lines().map(str::to_string).collect(),
        })
    }

    /// Fingerprint of the compiled program used to check a game save.
    pub fn revision(&self) -> u64 {
        self.revision
    }

    /// The names of the rules, in the order they run.
    pub fn names(&self) -> &[String] {
        &self.names
    }

    /// Runs every rule against the world as it is now and applies what they
    /// ask for, as one transaction. Call it before [`Kernel::step`] with the
    /// input of that step. If a rule fails, or a command is not valid, the
    /// world is left as it was.
    ///
    /// The commands of all rules are applied in a fixed order (decision
    /// 0012): remove, add, place and turn, stop, push and spin, set, look, report.
    pub fn run(&mut self, kernel: &mut Kernel, input: &Input) -> Result<()> {
        self.run_with_sounds(kernel, input, |_| false).map(drop)
    }

    /// Validate every sound name against the current world before committing
    /// any edits. If anything fails, no clip from this tick is emitted.
    pub fn run_with_sounds(
        &mut self,
        kernel: &mut Kernel,
        input: &Input,
        known: impl Fn(&str) -> bool,
    ) -> Result<Vec<Sound>> {
        let observe = std::mem::take(&mut self.observe);
        self.last = None;
        if self.names.is_empty() {
            if observe {
                self.last = Some(Vec::new());
            }
            return Ok(Vec::new());
        }
        let surfaces = std::rc::Rc::new(kernel.surfaces());
        let bodies = surfaces.bodies();
        let touching = kernel.touching();
        let scene = kernel.structure();
        let mut state = Vec::with_capacity(bodies.len() * STATE_STRIDE);
        for (b, made) in bodies.iter().zip(&scene.bodies) {
            debug_assert_eq!(b.id, made.id);
            state.push(b.id as f64);
            let values = (b.position.iter())
                .chain(&b.rotation)
                .chain(&b.linear_velocity)
                .chain(&b.angular_velocity);
            state.extend(values.map(|v| *v as f64));
            state.push(match made.kind {
                BodyKind::Static => 0.0,
                BodyKind::Dynamic => 1.0,
            });
            match made.shape {
                Shape::Box(size) => {
                    state.push(0.0);
                    state.extend(size.iter().map(|v| *v as f64));
                }
                Shape::Ball(radius) => state.extend([1.0, radius as f64, 0.0, 0.0]),
                Shape::Capsule { radius, length } => {
                    state.extend([2.0, radius as f64, length as f64, 0.0])
                }
            }
        }
        // Everything else the rules can read, as lines of text. Numbers are
        // written in the shortest form that reads back to the same bits.
        let mut extras = String::new();
        for (name, value) in &scene.values {
            writeln!(extras, "value {name} {value}")?;
        }
        for (a, b) in &touching {
            writeln!(extras, "touch {a} {b}")?;
        }
        for v in &scene.views {
            let numbers = v.position.iter().chain(&v.target);
            let words: Vec<String> = numbers.map(|n| (*n as f64).to_string()).collect();
            writeln!(extras, "view {} {} {}", v.id, v.fov as f64, words.join(" "))?;
        }
        if let Some(o) = &scene.outcome {
            writeln!(extras, "outcome {} {}", o.result, o.score)?;
        }
        for (name, control) in &scene.controls {
            if let Some(text) = &control.text {
                writeln!(
                    extras,
                    "field {name} {} {} {}",
                    control.player,
                    control.active as u8,
                    kernel::interface::encode(text)
                )?;
            }
        }
        // What each player holds, and what has just begun or ended.
        let before = kernel.last_input();
        for (player, action, value) in input.iter() {
            let pressed = !before.held(player, action) as u8;
            writeln!(extras, "held {player} {action} {value} {pressed}")?;
        }
        for (player, action, _) in before.iter() {
            if !input.held(player, action) {
                writeln!(extras, "released {player} {action}")?;
            }
        }
        let legacy = input.axes(1).map(|v| v as f64);
        let result = self.runtime.tick(
            &state,
            kernel.tick(),
            legacy,
            &extras,
            observe,
            surfaces.clone(),
        )?;
        let (commands, requests) = if observe {
            let (counts, commands) = result.split_once('\n').ok_or("missing rule boundaries")?;
            (
                commands,
                Some(requests::split(&self.names, counts, commands)?),
            )
        } else {
            (result.as_str(), None)
        };
        let mut sounds = Vec::new();
        let edits = edits_of(commands, kernel, bodies, &mut sounds)?;
        for cue in &sounds {
            if !cue.name.is_empty() && !known(&cue.name) {
                return Err(format!(
                    "unknown sound `{}`: declare `sound.{} file.wav` in the world",
                    cue.name, cue.name
                )
                .into());
            }
        }
        if !edits.is_empty() {
            kernel.apply(&edits)?;
        }
        self.last = requests;
        Ok(sounds)
    }
}

/// The edits that the command lines of one tick stand for, in the fixed
/// order of kinds.
fn edits_of(
    commands: &str,
    kernel: &Kernel,
    bodies: &[kernel::BodyState],
    sounds: &mut Vec<Sound>,
) -> Result<Vec<Edit>> {
    let scene = kernel.structure();
    let (mut removes, mut adds) = (Vec::new(), Vec::new());
    let mut controls = BTreeMap::new();
    let (mut values, mut views, mut outcome) = (Vec::new(), Vec::new(), None);
    // What changes on each body: where it is put, whether it is stopped, and
    // the sum of its pushes in the kernel's own float width.
    #[derive(Default)]
    struct Change {
        patch: BodyPatch,
        stopped: bool,
        push: Option<[f32; 3]>,
        spin: Option<[f32; 3]>,
    }
    let mut changes: BTreeMap<u64, Change> = BTreeMap::new();

    for line in commands.lines() {
        let bad = || format!("the rules gave a command that cannot be read: `{line}`");
        let (kind, rest) = line.split_once(' ').ok_or_else(bad)?;
        let words: Vec<&str> = rest.split(' ').collect();
        let id = || words[0].parse::<u64>().map_err(|_| bad());
        // A number goes from the script's 64 bits to the kernel's 32 here.
        let numbers = |from: usize, count: usize| -> Result<Vec<f32>> {
            let words = words.get(from..from + count).ok_or_else(bad)?;
            let parsed = words.iter().map(|w| w.parse::<f64>().map(|v| v as f32));
            Ok(parsed
                .collect::<std::result::Result<_, _>>()
                .map_err(|_| bad())?)
        };
        match kind {
            "motor" | "ball_motor" => {
                let edit = Edit::parse(line, 0)?;
                values.push(edit);
            }
            "effect" => values.push(Edit::parse(&format!("effect {} {rest}", kernel.tick()), 0)?),
            "control" => {
                let Edit::Control(name, Some(c)) = Edit::parse(line, 0)? else {
                    return Err(bad().into());
                };
                if controls.insert(name, c).is_some() {
                    return Err("duplicate control name".into());
                }
            }
            "remove" => {
                let id = id()?;
                if !scene.bodies.iter().any(|b| b.id == id) {
                    return Err(format!("a rule removed body {id}, which does not exist").into());
                }
                removes.push(Edit::Remove(id));
            }
            "add" => match Edit::parse(&format!("body {rest}"), 0) {
                Ok(edit) => adds.push(edit),
                Err(e) => return Err(format!("a rule added a body that is not valid: {e}").into()),
            },
            "place" => {
                let v = numbers(1, 3)?;
                changes.entry(id()?).or_default().patch.position = Some([v[0], v[1], v[2]]);
            }
            "turn" => {
                let v = numbers(1, 4)?;
                changes.entry(id()?).or_default().patch.rotation = Some([v[0], v[1], v[2], v[3]]);
            }
            "stop" => {
                changes.entry(id()?).or_default().stopped = true;
            }
            "push" | "spin" => {
                let v = numbers(1, 3)?;
                let change = changes.entry(id()?).or_default();
                let delta = if kind == "spin" {
                    &mut change.spin
                } else {
                    &mut change.push
                };
                let sum = delta.get_or_insert([0.0; 3]);
                for (sum, push) in sum.iter_mut().zip(v) {
                    *sum += push;
                }
            }
            "set" => {
                let value = words.get(1).and_then(|w| w.parse::<f64>().ok());
                values.push(Edit::Value(words[0].to_string(), value.ok_or_else(bad)?));
            }
            "look" => {
                let id = id()?;
                let v = numbers(1, 6)?;
                let old = (scene.views.iter().find(|view| view.id == id))
                    .ok_or_else(|| format!("a rule moved view {id}, which does not exist"))?;
                views.push(Edit::View(View {
                    id,
                    fov: old.fov,
                    position: [v[0], v[1], v[2]],
                    target: [v[3], v[4], v[5]],
                }));
            }
            "sound" => sounds.push(Sound::from_words(kernel.tick(), &words)?),
            "report" => {
                let score = words.get(1).and_then(|w| w.parse::<f64>().ok());
                outcome = Some(Edit::Outcome(Outcome {
                    result: words[0].to_string(),
                    score: score.ok_or_else(bad)?,
                }));
            }
            _ => return Err(bad().into()),
        }
    }

    let mut edits = removes.clone();
    let added: Vec<u64> = adds
        .iter()
        .filter_map(|e| match e {
            Edit::Body(b) => Some(b.id),
            _ => None,
        })
        .collect();
    edits.append(&mut adds);
    for (id, change) in changes {
        // A body that is removed in this tick takes no other command.
        if removes.contains(&Edit::Remove(id)) && !added.contains(&id) {
            continue;
        }
        let mut patch = change.patch;
        // Pushes add to the velocity the body has, or to none if it was
        // stopped in this tick.
        let now = match bodies.binary_search_by_key(&id, |b| b.id) {
            Ok(at) => Some((bodies[at].linear_velocity, bodies[at].angular_velocity)),
            Err(_) if added.contains(&id) => None,
            Err(_) => return Err(format!("a rule pushed body {id}, which does not exist").into()),
        };
        if change.stopped {
            patch.linear_velocity = Some([0.0; 3]);
            patch.angular_velocity = Some([0.0; 3]);
        }
        for (delta, existing, target, verb) in [
            (
                change.push,
                now.map(|v| v.0),
                &mut patch.linear_velocity,
                "pushed",
            ),
            (
                change.spin,
                now.map(|v| v.1),
                &mut patch.angular_velocity,
                "spun",
            ),
        ] {
            let Some(delta) = delta else { continue };
            let mut v = if change.stopped {
                [0.; 3]
            } else {
                existing.ok_or_else(|| format!(
                    "a rule {verb} body {id} in the tick it was added: give it a velocity in `add`"
                ))?
            };
            for (v, d) in v.iter_mut().zip(delta) {
                *v += d;
            }
            *target = Some(v);
        }
        edits.push(Edit::Set(id, patch));
    }
    edits.append(&mut values);
    edits.append(&mut views);
    for old in scene.controls.keys() {
        if !controls.contains_key(old) {
            edits.push(Edit::Control(old.clone(), None));
        }
    }
    let mut focused = std::collections::BTreeSet::new();
    for (name, control) in controls {
        if control.text.is_some() && control.active && !focused.insert(control.player) {
            return Err("a player cannot focus two overlapping fields".into());
        }
        if scene.controls.get(&name) != Some(&control) {
            edits.push(Edit::Control(name, Some(control)));
        }
    }
    edits.extend(outcome);
    Ok(edits)
}
