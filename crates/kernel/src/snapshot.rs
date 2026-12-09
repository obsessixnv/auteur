//! Snapshot: a serialized world that can be restored in a fresh process.
//!
//! ```text
//! eng-snapshot 1
//! epoch 60
//! tick 300
//! replay 300 4 0 -8
//! replay 301 -2 0 -8
//! gravity 0 -9.81 0
//! body ...
//! ```
//!
//! `tick` is the start of the epoch the snapshot was taken in, and the scene
//! lines are the world at that tick. Each `replay` line is an input applied
//! since then. The world the snapshot stands for is the one reached by building
//! the scene and stepping through the replay lines, so its tick is `tick` plus
//! the number of replay lines. With `epoch 0` the world is never rebuilt, `tick`
//! is 0 and the replay lines go back to the start. See docs/decisions/0002.

use crate::{Input, Result, Scene};
use std::fmt::Write as _;

const MAGIC: &str = "eng-snapshot 1";

#[derive(Clone, Debug, PartialEq)]
pub struct Snapshot {
    pub epoch_ticks: u64,
    /// Tick of `scene`.
    pub tick: u64,
    /// Inputs to apply to `scene`, one per tick, starting at `tick`.
    pub replay: Vec<Input>,
    pub scene: Scene,
}

impl Snapshot {
    /// The tick of the world this snapshot stands for.
    pub fn world_tick(&self) -> u64 {
        self.tick + self.replay.len() as u64
    }

    pub fn to_text(&self) -> String {
        let mut o = format!("{MAGIC}\nepoch {}\ntick {}\n", self.epoch_ticks, self.tick);
        for (i, r) in self.replay.iter().enumerate() {
            writeln!(o, "replay {} {} {} {}", self.tick + i as u64, r.x, r.y, r.z).unwrap();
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
        let mut scene_text = String::new();
        for line in lines {
            let Some(r) = line.strip_prefix("replay ") else {
                scene_text.push_str(line);
                scene_text.push('\n');
                continue;
            };
            let f: Vec<&str> = r.split_whitespace().collect();
            let bad = || format!("snapshot: bad line `{line}`");
            if f.len() != 4 || f[0].parse() != Ok(tick + replay.len() as u64) {
                return Err(bad().into());
            }
            let v = |s: &str| s.parse::<i32>().map_err(|_| bad());
            replay.push(Input {
                x: v(f[1])?,
                y: v(f[2])?,
                z: v(f[3])?,
            });
        }
        let fits = match epoch_ticks {
            0 => tick == 0,
            e => tick.is_multiple_of(e) && (replay.len() as u64) < e,
        };
        if !fits {
            return Err("snapshot: tick and replay do not fit the epoch length".into());
        }
        Ok(Self {
            epoch_ticks,
            tick,
            replay,
            scene: Scene::parse(&scene_text)?,
        })
    }

    pub fn load(path: &std::path::Path) -> Result<Self> {
        let text = std::fs::read_to_string(path)
            .map_err(|e| format!("cannot read snapshot {}: {e}", path.display()))?;
        Self::parse(&text)
    }
}
