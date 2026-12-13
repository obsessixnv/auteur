//! Snapshot: a serialized world that can be restored in a fresh process.
//!
//! ```text
//! eng-snapshot 1
//! epoch 60
//! tick 300
//! last 1:jump
//! replay 300 4 0 -8
//! edit 301 gravity 0 -1.62 0
//! replay 301 1:jump 2:x=3
//! gravity 0 -9.81 0
//! body ...
//! ```
//!
//! `tick` is the start of the epoch the snapshot was taken in, and the scene
//! lines are the world at that tick. `last` is the input of the step before
//! that tick, if anything was held in it: with it, the first step after a
//! restore knows which actions have just begun. Each `replay` line is an input applied
//! since then. Each `edit` line is an [`Edit`] made when the world was at that
//! tick, before the step from it. The world the snapshot stands for is the one reached by building
//! the scene and going through the replay and edit lines in order, so its tick is `tick` plus
//! the number of replay lines. With `epoch 0` the world is never rebuilt, `tick`
//! is 0 and the replay lines go back to the start. See docs/decisions/0002.

use crate::{Edit, Input, Result, Scene};
use std::fmt::Write as _;

const MAGIC: &str = "eng-snapshot 1";

#[derive(Clone, Debug, PartialEq)]
pub struct Snapshot {
    pub epoch_ticks: u64,
    /// Tick of `scene`.
    pub tick: u64,
    /// The input of the step before `tick`.
    pub last: Input,
    /// Inputs to apply to `scene`, one per tick, starting at `tick`.
    pub replay: Vec<Input>,
    /// Edits made since `tick`, in order. The number says how many of the
    /// `replay` inputs were applied before the edit.
    pub edits: Vec<(usize, Edit)>,
    pub scene: Scene,
}

impl Snapshot {
    /// The tick of the world this snapshot stands for.
    pub fn world_tick(&self) -> u64 {
        self.tick + self.replay.len() as u64
    }

    pub fn to_text(&self) -> String {
        let mut o = format!("{MAGIC}\nepoch {}\ntick {}\n", self.epoch_ticks, self.tick);
        if !self.last.is_empty() {
            writeln!(o, "last {}", self.last.to_text()).unwrap();
        }
        let mut edits = self.edits.iter().peekable();
        for i in 0..=self.replay.len() {
            let tick = self.tick + i as u64;
            while let Some((_, e)) = edits.next_if(|(at, _)| *at == i) {
                writeln!(o, "edit {tick} {}", e.to_text()).unwrap();
            }
            if let Some(r) = self.replay.get(i) {
                writeln!(o, "replay {tick} {}", r.to_text()).unwrap();
            }
        }
        o.push_str(&self.scene.to_text());
        o
    }

    pub fn parse(text: &str) -> Result<Self> {
        let mut lines = text.lines();
        if lines.next() != Some(MAGIC) {
            return Err(format!("not a snapshot: first line is not `{MAGIC}`").into());
        }
        let mut header = |name: &str| -> Result<u64> {
            lines
                .next()
                .and_then(|l| l.strip_prefix(name))
                .and_then(|v| v.trim().parse().ok())
                .ok_or_else(|| format!("snapshot: expected `{name}<number>`").into())
        };
        let epoch_ticks = header("epoch ")?;
        let tick = header("tick ")?;
        let mut replay = Vec::new();
        let mut edits = Vec::new();
        let mut last = Input::default();
        let mut scene_text = String::new();
        for (n, line) in lines.enumerate() {
            if let Some(words) = line.strip_prefix("last ") {
                last = Input::parse(words).map_err(|_| format!("snapshot: bad line `{line}`"))?;
                continue;
            }
            if let Some(e) = line.strip_prefix("edit ") {
                let (at, edit) = e.split_once(' ').unwrap_or((e, ""));
                if at.parse() != Ok(tick + replay.len() as u64) {
                    return Err(format!("snapshot: bad line `{line}`").into());
                }
                let edit = Edit::parse(edit, n + 4)?;
                if let Edit::Effect(e) = &edit {
                    e.check_tick(tick + replay.len() as u64)?;
                }
                edits.push((replay.len(), edit));
                continue;
            }
            let Some(r) = line.strip_prefix("replay ") else {
                scene_text.push_str(line);
                scene_text.push('\n');
                continue;
            };
            let bad = || format!("snapshot: bad line `{line}`");
            let (at, words) = r.split_once(' ').unwrap_or((r, ""));
            if at.parse() != Ok(tick + replay.len() as u64) {
                return Err(bad().into());
            }
            replay.push(Input::parse(words).map_err(|_| bad())?);
        }
        // A timeline starts at tick 0 or at a cold fork, which can be at any
        // tick. No end of an epoch can be among the replayed ticks.
        let fits = match epoch_ticks {
            0 => true,
            e => tick % e + (replay.len() as u64) < e,
        };
        if !fits {
            return Err("snapshot: tick and replay do not fit the epoch length".into());
        }
        Ok(Self {
            epoch_ticks,
            tick,
            last,
            replay,
            edits,
            scene: Scene::parse_at(&scene_text, tick)?,
        })
    }

    pub fn load(path: &std::path::Path) -> Result<Self> {
        let text = std::fs::read_to_string(path)
            .map_err(|e| format!("cannot read snapshot {}: {e}", path.display()))?;
        Self::parse(&text)
    }
}
