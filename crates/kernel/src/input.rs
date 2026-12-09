//! Input log: text, one record per tick.
//!
//! ```text
//! # tick x y z
//! 0 0 0 0
//! 1 12 0 -3
//! ```
//!
//! The record for tick `t` is applied during the step from tick `t` to `t + 1`.
//! Values are integers so the text has exactly one reading on every platform.
//! Ticks must be strictly increasing. A tick with no record has the zero input.

use crate::Result;
use std::collections::BTreeMap;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Input {
    pub x: i32,
    pub y: i32,
    pub z: i32,
}

#[derive(Clone, Debug, Default)]
pub struct InputLog {
    records: BTreeMap<u64, Input>,
}

impl InputLog {
    pub fn parse(text: &str) -> Result<Self> {
        let mut records = BTreeMap::new();
        let mut last: Option<u64> = None;
        for (n, line) in text.lines().enumerate() {
            let line = line.split('#').next().unwrap().trim();
            if line.is_empty() {
                continue;
            }
            let err = |what: &str| format!("input log line {}: {what}", n + 1);
            let f: Vec<&str> = line.split_whitespace().collect();
            if f.len() != 4 {
                return Err(err("expected `tick x y z`").into());
            }
            let tick: u64 = f[0].parse().map_err(|_| err("bad tick"))?;
            if last.is_some_and(|l| tick <= l) {
                return Err(err("ticks must be strictly increasing").into());
            }
            last = Some(tick);
            let v = |s: &str| s.parse::<i32>().map_err(|_| err("bad value"));
            records.insert(
                tick,
                Input {
                    x: v(f[1])?,
                    y: v(f[2])?,
                    z: v(f[3])?,
                },
            );
        }
        Ok(Self { records })
    }

    pub fn load(path: &std::path::Path) -> Result<Self> {
        let text = std::fs::read_to_string(path)
            .map_err(|e| format!("cannot read input log {}: {e}", path.display()))?;
        Self::parse(&text)
    }

    pub fn at(&self, tick: u64) -> Input {
        self.records.get(&tick).copied().unwrap_or_default()
    }
}
