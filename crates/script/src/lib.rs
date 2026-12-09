//! Game layer: rules written in TypeScript, run against a kernel world.
//!
//! A rule is a function of the world (see `api/engine.d.ts`). Each tick the
//! host hands the rules the state of every body, collects what they ask for,
//! and applies it to the world as edits. Edits are part of the world's history
//! (decision 0005), so a snapshot of a world with rules restores without
//! running any script.
//!
//! Nothing of Bevy appears here or in the author API.

mod compile;
mod quickjs_runtime;
mod v8_runtime;

pub use compile::{RuleDir, compile};

use kernel::{BodyPatch, Edit, Input, Kernel, Result};
use std::collections::BTreeMap;

/// The type declarations rule files are checked against.
pub const API: &str = include_str!("../api/engine.d.ts");
const PRELUDE: &str = include_str!("prelude.js");

/// Numbers per body handed to the rules, and per command handed back.
const STATE_STRIDE: usize = 14;
const COMMAND_STRIDE: usize = 5;
const PUSH: f64 = 1.0;

/// A JavaScript engine, as much of it as the host needs.
trait Runtime {
    /// Runs a script in the global scope and returns its value as a string.
    fn eval(&mut self, name: &str, js: &str) -> Result<String>;
    /// Calls `__tick` of the prelude and returns the commands of the rules.
    fn tick(&mut self, state: &[f64], tick: u64, input: [f64; 3]) -> Result<Vec<f64>>;
}

/// Which JavaScript engine runs the rules. Both are kept until the director
/// chooses one (decision 0006).
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Engine {
    V8,
    QuickJs,
}

impl Engine {
    pub const ALL: [Engine; 2] = [Engine::V8, Engine::QuickJs];

    pub fn name(self) -> &'static str {
        match self {
            Engine::V8 => "v8",
            Engine::QuickJs => "quickjs",
        }
    }

    pub fn parse(name: &str) -> Result<Self> {
        Self::ALL
            .into_iter()
            .find(|e| e.name() == name)
            .ok_or_else(|| format!("unknown runtime `{name}`: use v8 or quickjs").into())
    }
}

/// Runs a script in a new, bare context of a runtime and returns its value as
/// a string. For tests that compare the runtimes themselves.
pub fn probe(engine: Engine, js: &str) -> Result<String> {
    runtime(engine)?.eval("probe.js", js)
}

fn runtime(engine: Engine) -> Result<Box<dyn Runtime>> {
    Ok(match engine {
        Engine::V8 => Box::new(v8_runtime::V8::new()),
        Engine::QuickJs => Box::new(quickjs_runtime::QuickJs::new()?),
    })
}

/// A set of rules, loaded and ready to run.
pub struct Rules {
    runtime: Box<dyn Runtime>,
    names: Vec<String>,
}

impl Rules {
    /// Loads rule files, given as `(file name, JavaScript)`, into a new script
    /// context. Nothing is carried over from any earlier set of rules.
    pub fn load(engine: Engine, files: &[(String, String)]) -> Result<Self> {
        let mut runtime = runtime(engine)?;
        runtime.eval("prelude.js", PRELUDE)?;
        for (name, js) in files {
            runtime.eval(name, js)?;
        }
        let names = runtime.eval("seal", "__seal()")?;
        Ok(Self {
            runtime,
            names: names.lines().map(str::to_string).collect(),
        })
    }

    /// The names of the rules, in the order they run.
    pub fn names(&self) -> &[String] {
        &self.names
    }

    /// Runs every rule against the world as it is now and applies what they
    /// ask for, as one transaction. Call it before [`Kernel::step`] with the
    /// input of that step. If a rule fails, the world is left as it was.
    pub fn run(&mut self, kernel: &mut Kernel, input: Input) -> Result<()> {
        if self.names.is_empty() {
            return Ok(());
        }
        let bodies = kernel.bodies();
        let mut state = Vec::with_capacity(bodies.len() * STATE_STRIDE);
        for b in &bodies {
            state.push(b.id as f64);
            let values = (b.position.iter())
                .chain(&b.rotation)
                .chain(&b.linear_velocity)
                .chain(&b.angular_velocity);
            state.extend(values.map(|v| *v as f64));
        }
        let input = [input.x as f64, input.y as f64, input.z as f64];
        let commands = self.runtime.tick(&state, kernel.tick(), input)?;

        // Pushes add up in the order they were made, in the kernel's own
        // float width.
        let mut velocities: BTreeMap<u64, [f32; 3]> = BTreeMap::new();
        for c in commands.as_chunks::<COMMAND_STRIDE>().0 {
            if c[0] != PUSH {
                return Err(format!("unknown command {} from the rules", c[0]).into());
            }
            let id = c[1] as u64;
            let body = bodies
                .binary_search_by_key(&id, |b| b.id)
                .map_err(|_| format!("a rule pushed body {id}, which does not exist"))?;
            let v = velocities.entry(id).or_insert(bodies[body].linear_velocity);
            for (v, push) in v.iter_mut().zip(&c[2..5]) {
                *v += *push as f32;
            }
        }
        let edits: Vec<Edit> = velocities
            .into_iter()
            .map(|(id, v)| {
                let patch = BodyPatch {
                    linear_velocity: Some(v),
                    ..Default::default()
                };
                Edit::Set(id, patch)
            })
            .collect();
        if edits.is_empty() {
            return Ok(());
        }
        kernel.apply(&edits)
    }
}
