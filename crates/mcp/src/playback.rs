//! One input tick for local play, recordings and agent sessions.
//! Timelines supply actions before this point. Only the game world
//! holds the current dialogue node, selection and captured inputs.

use kernel::{Input, Kernel, Result, Scene};
use script::{RuleDir, Sound};
use std::path::PathBuf;
use store::{dialogue::Dialogue, sound::Sounds};

pub struct DialogueFiles {
    pub graph: PathBuf,
    pub strings: Option<PathBuf>,
}

impl DialogueFiles {
    pub fn load(&self, scene: &Scene) -> Result<Dialogue> {
        Dialogue::load(&self.graph, self.strings.as_deref(), scene)
    }
}

/// Profiling can time this part separately from physics.
pub fn run_rules(
    kernel: &mut Kernel,
    rules: Option<&mut RuleDir>,
    sounds: Option<&Sounds>,
    input: &Input,
) -> Result<Vec<Sound>> {
    let Some(dir) = rules else {
        return Ok(Vec::new());
    };
    dir.rules()
        .run_with_sounds(kernel, input, |name| {
            sounds.is_none_or(|bank| bank.contains_key(name))
        })
        .map_err(|e| format!("at tick {}: {e}", kernel.tick()).into())
}

/// Record the player's original actions. Game rules see the consequences
/// of the answer and only the actions the conversation left uncaptured.
pub fn step(
    kernel: &mut Kernel,
    rules: Option<&mut RuleDir>,
    sounds: Option<&Sounds>,
    input: Input,
    dialogue: Option<&Dialogue>,
    record: impl FnOnce(&Input, &Input),
) -> Result<Vec<Sound>> {
    step_observed(
        kernel,
        rules,
        sounds,
        input,
        dialogue,
        |previous, input, _| record(previous, input),
    )
}

/// Receive the accepted choice line from the same transaction that applied the answer.
pub fn step_observed(
    kernel: &mut Kernel,
    rules: Option<&mut RuleDir>,
    sounds: Option<&Sounds>,
    input: Input,
    dialogue: Option<&Dialogue>,
    record: impl FnOnce(&Input, &Input, Option<usize>),
) -> Result<Vec<Sound>> {
    let (applied, cursor) = if let Some(script) = dialogue {
        let previous = script.recorded(kernel.last_input());
        let (applied, answer) = script.route_with_choice(kernel, &previous, &input)?;
        record(&previous, &input, answer);
        (applied, Some((script, script.cursor(kernel.structure()))))
    } else {
        record(kernel.last_input(), &input, None);
        (input, None)
    };
    let events = run_rules(kernel, rules, sounds, &applied)?;
    kernel.step(applied);
    if let Some((script, cursor)) = cursor {
        script.after_step(kernel, cursor)?;
    }
    Ok(events)
}
