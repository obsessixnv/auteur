//! Explicit, labelled local rehearsal. These edges can enter only through
//! the play command, never through an authored world, rule or input log.
use kernel::Result;
use render::{MAX_NOTE_CHARS, NoteKey};
use std::collections::VecDeque;

pub(super) struct Rehearsal(VecDeque<(u64, VecDeque<NoteKey>)>);

impl Rehearsal {
    pub fn parse(text: &str, first: u64, end: Option<u64>) -> Result<Self> {
        let mut turns = VecDeque::new();
        let mut earliest = first;
        for (i, line) in text.lines().enumerate() {
            if line.trim().is_empty() || line.trim_start().starts_with('#') {
                continue;
            }
            let bad = || {
                format!(
                    "rehearsal line {} needs TICK save TEXT or TICK cancel TEXT in playback order",
                    i + 1
                )
            };
            let (time, rest) = line.split_once(' ').ok_or_else(bad)?;
            let tick = time.parse::<u64>().map_err(|_| bad())?;
            if tick < earliest || end.is_some_and(|t| tick > t) {
                return Err(bad().into());
            }
            let (action, words) = rest.split_once(' ').ok_or_else(bad)?;
            let last = match action {
                "save" => NoteKey::Enter,
                "cancel" => NoteKey::Cancel,
                _ => return Err(bad().into()),
            };
            if words.trim().is_empty()
                || words.chars().count() > MAX_NOTE_CHARS
                || words
                    .chars()
                    .any(|c| c.is_control() || matches!(c, '\u{2028}' | '\u{2029}'))
            {
                return Err(format!(
                    "rehearsal line {} needs a single line of 1 to {MAX_NOTE_CHARS} characters",
                    i + 1
                )
                .into());
            }
            // One event per displayed frame makes a genuine pause necessary.
            let edges = std::iter::once(NoteKey::Toggle)
                .chain(words.chars().map(NoteKey::Type))
                .chain(std::iter::once(last))
                .collect();
            turns.push_back((tick, edges));
            earliest = tick;
        }
        if turns.is_empty() {
            return Err("no director notes to rehearse".into());
        }
        Ok(Self(turns))
    }

    pub fn until(&self, tick: u64) -> u64 {
        self.0
            .front()
            .map_or(u64::MAX, |(at, _)| at.saturating_sub(tick))
    }

    pub fn edge(&mut self, tick: u64) -> Option<NoteKey> {
        let (at, events) = self.0.front_mut()?;
        if *at != tick {
            return None;
        }
        let edge = events.pop_front();
        if events.is_empty() {
            self.0.pop_front();
        }
        edge
    }
}
