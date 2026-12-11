//! Input: what each player holds during a tick, and the log of it.
//!
//! An input is a set of named actions per player, each held with a whole
//! number as its value (1 unless the log gives another). Players are numbered
//! from 1.
//!
//! The log is text. A line says what changes at a tick: an action begins to
//! be held (`+name`, or `+name=value`) or is let go (`-name`). What is held
//! stays held until it is let go, so a key held for a second is two lines.
//!
//! ```text
//! # tick player changes
//! 0 1 +right
//! 30 1 -right +jump
//! 31 1 -jump
//! 31 2 +aim=110
//! ```
//!
//! The first format of the log (M1) is still read: `tick x y z`, four whole
//! numbers. It gives player 1 the actions `x`, `y` and `z` with those values
//! for that one tick only.
//!
//! ```text
//! # tick x y z
//! 0 0 0 0
//! 1 12 0 -3
//! ```
//!
//! The record for tick `t` is applied during the step from tick `t` to
//! `t + 1`. Values are integers so the text has exactly one reading on every
//! platform. Ticks must not go back; in the first format they must be
//! strictly increasing.

use crate::{Result, is_name};
use std::collections::BTreeMap;

/// What every player holds during one tick.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Input {
    /// Player and action to the value it is held with. Never 0.
    held: BTreeMap<(u32, String), i32>,
}

impl Input {
    /// Player 1 holding the actions `x`, `y` and `z` with these values: what
    /// a line of the first log format means.
    pub fn xyz(x: i32, y: i32, z: i32) -> Self {
        let mut input = Self::default();
        input.hold(1, "x", x);
        input.hold(1, "y", y);
        input.hold(1, "z", z);
        input
    }

    /// Holds an action with a value, or lets it go if the value is 0.
    pub fn hold(&mut self, player: u32, action: &str, value: i32) {
        if value == 0 {
            self.held.remove(&(player, action.to_string()));
        } else {
            self.held.insert((player, action.to_string()), value);
        }
    }

    /// The value an action is held with; 0 if it is not held.
    pub fn value(&self, player: u32, action: &str) -> i32 {
        // A lookup without making a `String` would need a key type of its
        // own; inputs are small.
        (self.held.get(&(player, action.to_string())).copied()).unwrap_or(0)
    }

    pub fn held(&self, player: u32, action: &str) -> bool {
        self.value(player, action) != 0
    }

    /// The actions `x`, `y` and `z` of a player.
    pub fn axes(&self, player: u32) -> [i32; 3] {
        ["x", "y", "z"].map(|a| self.value(player, a))
    }

    pub fn is_empty(&self) -> bool {
        self.held.is_empty()
    }

    /// Everything held: player, action, value, in that order.
    pub fn iter(&self) -> impl Iterator<Item = (u32, &str, i32)> {
        (self.held.iter()).map(|((player, action), value)| (*player, action.as_str(), *value))
    }

    /// Only what one player holds.
    pub fn of(&self, player: u32) -> Input {
        let held = (self.held.iter())
            .filter(|((p, _), _)| *p == player)
            .map(|(k, v)| (k.clone(), *v))
            .collect();
        Input { held }
    }

    /// Takes in everything another input holds; for the same player and
    /// action, the other's value stands.
    pub fn merge(&mut self, other: &Input) {
        for (player, action, value) in other.iter() {
            self.hold(player, action, value);
        }
    }

    /// The input as words: `x y z` if it holds nothing but those three
    /// actions of player 1 (the first format), else one word per held action,
    /// `player:action` or `player:action=value`.
    pub fn to_text(&self) -> String {
        let plain =
            (self.held.keys()).all(|(p, a)| *p == 1 && matches!(a.as_str(), "x" | "y" | "z"));
        if plain {
            let [x, y, z] = self.axes(1);
            return format!("{x} {y} {z}");
        }
        let words: Vec<String> = (self.iter())
            .map(|(player, action, value)| match value {
                1 => format!("{player}:{action}"),
                v => format!("{player}:{action}={v}"),
            })
            .collect();
        words.join(" ")
    }

    /// Reads what [`Input::to_text`] writes.
    pub fn parse(text: &str) -> Result<Self> {
        let words: Vec<&str> = text.split_whitespace().collect();
        let bad = || format!("bad input `{text}`");
        if let [x, y, z] = words.as_slice()
            && let (Ok(x), Ok(y), Ok(z)) = (x.parse(), y.parse(), z.parse())
        {
            return Ok(Self::xyz(x, y, z));
        }
        let mut input = Self::default();
        for word in words {
            let (player, rest) = word.split_once(':').ok_or_else(bad)?;
            let (action, value) = match rest.split_once('=') {
                Some((action, value)) => (action, value.parse::<i32>().map_err(|_| bad())?),
                None => (rest, 1),
            };
            let player: u32 = player.parse().map_err(|_| bad())?;
            if player == 0 || !is_name(action) || value == 0 {
                return Err(bad().into());
            }
            input.hold(player, action, value);
        }
        Ok(input)
    }
}

#[derive(Clone, Debug, Default)]
pub struct InputLog {
    /// What is held from each tick at which something changes, until the
    /// next such tick.
    held: BTreeMap<u64, Input>,
    /// Lines of the first format: held for their one tick only.
    once: BTreeMap<u64, Input>,
}

impl InputLog {
    pub fn parse(text: &str) -> Result<Self> {
        let mut log = Self::default();
        let mut now = Input::default();
        let mut last: Option<u64> = None;
        for (n, line) in text.lines().enumerate() {
            let line = line.split('#').next().unwrap().trim();
            if line.is_empty() {
                continue;
            }
            let err = |what: &str| format!("input log line {}: {what}", n + 1);
            let f: Vec<&str> = line.split_whitespace().collect();
            let tick: u64 = f[0].parse().map_err(|_| err("bad tick"))?;
            // The first format: four whole numbers.
            let numbers: Vec<i32> = f[1..].iter().filter_map(|w| w.parse().ok()).collect();
            if f.len() == 4 && numbers.len() == 3 {
                if last.is_some_and(|l| tick <= l) {
                    return Err(err("ticks must be strictly increasing").into());
                }
                last = Some(tick);
                log.once
                    .insert(tick, Input::xyz(numbers[0], numbers[1], numbers[2]));
                continue;
            }
            if f.len() < 3 {
                return Err(err("expected `tick player +action ...` or `tick x y z`").into());
            }
            if last.is_some_and(|l| tick < l) {
                return Err(err("ticks must not go back").into());
            }
            last = Some(tick);
            let player: u32 = match f[1].parse() {
                Ok(p) if p > 0 => p,
                _ => return Err(err("bad player: players are numbered from 1").into()),
            };
            for change in &f[2..] {
                let (on, rest) = match change.split_at_checked(1) {
                    Some(("+", rest)) => (true, rest),
                    Some(("-", rest)) => (false, rest),
                    _ => {
                        return Err(
                            err(&format!("`{change}` is not `+action` or `-action`")).into()
                        );
                    }
                };
                let (action, value) = match rest.split_once('=') {
                    Some((action, value)) if on => {
                        let value: i32 = value.parse().map_err(|_| err("bad value"))?;
                        if value == 0 {
                            return Err(err("a held action has a value that is not 0").into());
                        }
                        (action, value)
                    }
                    Some(_) => return Err(err("`-action` takes no value").into()),
                    None => (rest, on as i32),
                };
                if !is_name(action) {
                    return Err(err(&format!(
                        "`{action}` is not an action name: use lower-case letters, digits and `_`"
                    ))
                    .into());
                }
                now.hold(player, action, value);
            }
            log.held.insert(tick, now.clone());
        }
        Ok(log)
    }

    pub fn load(path: &std::path::Path) -> Result<Self> {
        let text = std::fs::read_to_string(path)
            .map_err(|e| format!("cannot read input log {}: {e}", path.display()))?;
        Self::parse(&text)
    }

    /// What is held during the step from `tick`.
    pub fn at(&self, tick: u64) -> Input {
        let mut input = match self.held.range(..=tick).next_back() {
            Some((_, held)) => held.clone(),
            None => Input::default(),
        };
        if let Some(once) = self.once.get(&tick) {
            input.merge(once);
        }
        input
    }

    /// Sets what a player holds from a tick on, as a line of the log would.
    /// For inputs that are made while a world runs (play mode, a network
    /// host). Ticks must not go back.
    pub fn hold(&mut self, tick: u64, player: u32, action: &str, value: i32) {
        let mut now = match self.held.range(..=tick).next_back() {
            Some((_, held)) => held.clone(),
            None => Input::default(),
        };
        now.hold(player, action, value);
        self.held.insert(tick, now);
    }
}
