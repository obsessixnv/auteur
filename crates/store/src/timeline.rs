//! A text timeline has no playhead. Each query depends only on the requested
//! tick and the world at that tick. A seek can evaluate the same tracks as
//! continuous playback, including the age of an already active gesture.
//!
//! Intervals include their start and exclude their end. Camera commands
//! persist until the next command. Sounds are starts at a single tick.

mod camera;
mod motion;
mod parse;
#[cfg(test)]
mod tests;

pub use parse::{MAX_SUBTITLE_CHARS, parse_strings};

use crate::sound::Sounds;
use kernel::{Input, Result, Scene, View};
use std::{collections::BTreeMap, path::Path};

#[derive(Debug)]
struct Cue<T> {
    line: usize,
    start: u64,
    end: u64,
    value: T,
}

fn latest<T>(track: &[Cue<T>], tick: u64) -> Option<&Cue<T>> {
    track[..track.partition_point(|cue| cue.start <= tick)].last()
}

fn active<T>(track: &[Cue<T>], tick: u64) -> Option<&Cue<T>> {
    latest(track, tick).filter(|cue| tick < cue.end)
}

#[derive(Debug)]
enum Camera {
    Cut(u64),
    Move { from: u64, to: u64 },
    Release,
}

#[derive(Debug, Default)]
struct Player {
    walk: Vec<Cue<[i32; 2]>>,
    look: Vec<Cue<[i32; 3]>>,
    gesture: Vec<Cue<String>>,
    clips: Vec<Cue<motion::Motion>>,
}

/// Validated cues sorted by start tick within each independent track.
#[derive(Debug)]
pub struct Timeline {
    camera: Vec<Cue<Camera>>,
    subtitles: Vec<Cue<String>>,
    sounds: BTreeMap<u64, Vec<String>>,
    players: BTreeMap<u32, Player>,
}

impl Timeline {
    /// Validate the complete file against this world. Only a timeline with
    /// subtitles needs a sibling file with the same stem and extension
    /// `.strings`. No tick query reads from disk.
    pub fn load(path: &Path, scene: &Scene, sounds: &Sounds) -> Result<Self> {
        Self::read(path, scene, sounds, None)
    }

    /// Also bind authored clips to the measured skeletons of this world.
    pub fn for_world(path: &Path, world: &crate::World) -> Result<Self> {
        Self::read(path, &world.scene, &world.sounds, Some(world))
    }

    fn read(
        path: &Path,
        scene: &Scene,
        sounds: &Sounds,
        world: Option<&crate::World>,
    ) -> Result<Self> {
        let text = std::fs::read_to_string(path)
            .map_err(|e| format!("cannot read timeline {}: {e}", path.display()))?;
        let strings = || -> Result<BTreeMap<String, String>> {
            let path = path.with_extension("strings");
            let text = std::fs::read_to_string(&path)
                .map_err(|e| format!("cannot read {}: {e}", path.display()))?;
            parse_strings(&text).map_err(|e| format!("{}: {e}", path.display()).into())
        };
        match world {
            Some(w) => Self::parse_for(&text, scene, sounds, strings, Some(w)),
            None => Self::parse(&text, scene, sounds, strings),
        }
        .map_err(|e| format!("{}: {e}", path.display()).into())
    }

    /// Resolve view IDs in the scene at this tick, since a rule may have
    /// moved a view. `None` hands the camera back to the game.
    pub fn view(&self, tick: u64, scene: &Scene) -> Result<Option<View>> {
        let Some(cue) = latest(&self.camera, tick) else {
            return Ok(None);
        };
        cue.view(tick, scene)
            .map_err(|e| format!("timeline line {}: {e}", cue.line).into())
    }

    pub fn subtitle(&self, tick: u64) -> Option<&str> {
        active(&self.subtitles, tick).map(|cue| cue.value.as_str())
    }

    /// Simultaneous sounds start in file order.
    pub fn sounds(&self, tick: u64) -> impl Iterator<Item = &str> {
        self.sounds
            .get(&tick)
            .into_iter()
            .flatten()
            .map(String::as_str)
    }

    pub fn has_intents(&self) -> bool {
        !self.players.is_empty()
    }

    /// Overlay character intentions on this tick's regular input. The
    /// timeline owns `stage_*` for its players, including during gaps.
    /// Game rules decide how to act on these requests.
    pub fn apply(&self, tick: u64, input: &mut Input) {
        if !self.has_intents() {
            return;
        }
        let reserved: Vec<_> = input
            .iter()
            .filter(|(p, name, _)| name.starts_with("stage_") && self.players.contains_key(p))
            .map(|(p, name, _)| (p, name.to_owned()))
            .collect();
        for (p, name) in reserved {
            input.hold(p, &name, 0);
        }
        for (&p, player) in &self.players {
            if let Some(cue) = active(&player.walk, tick) {
                let [x, z] = cue.value;
                input.hold(p, "stage_walk", 1);
                input.hold(p, "stage_walk_x", x);
                input.hold(p, "stage_walk_z", z);
            }
            if let Some(cue) = active(&player.look, tick) {
                let [x, y, z] = cue.value;
                input.hold(p, "stage_look", 1);
                input.hold(p, "stage_look_x", x);
                input.hold(p, "stage_look_y", y);
                input.hold(p, "stage_look_z", z);
            }
            if let Some(cue) = active(&player.clips, tick) {
                cue.motor_goals(tick, p, input);
            }
            if let Some(cue) = active(&player.gesture, tick) {
                input.hold(p, &cue.value, 1);
                // Duration is checked on load. Zero is also the value of
                // a missing action in the input log.
                input.hold(p, "stage_gesture_age", (tick - cue.start) as i32);
            }
        }
    }
}
