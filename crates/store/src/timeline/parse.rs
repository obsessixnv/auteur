use super::{Camera, Cue, Timeline};
use crate::sound::Sounds;
use kernel::{Result, Scene, is_name};
use std::collections::BTreeMap;

pub const MAX_SUBTITLE_CHARS: usize = 88;

fn content(text: &str) -> impl Iterator<Item = (usize, &str)> {
    text.lines().enumerate().filter_map(|(i, line)| {
        let line = line.trim();
        (!line.is_empty() && !line.starts_with('#')).then_some((i + 1, line))
    })
}

/// Read `key Display text` entries. Only a full line starting with `#`
/// is a comment. Interior spaces and punctuation belong to the text.
pub fn parse_strings(text: &str) -> Result<BTreeMap<String, String>> {
    let mut strings = BTreeMap::new();
    for (n, line) in content(text) {
        let (key, value) = line
            .split_once(char::is_whitespace)
            .ok_or_else(|| format!("line {n}: expected a key followed by display text"))?;
        if !is_name(key) {
            return Err(format!("line {n}: invalid string key `{key}`").into());
        }
        let value = value.trim_start();
        if !value.bytes().all(|c| (b' '..=b'~').contains(&c)) {
            return Err(format!("line {n}: `{key}` needs printable ASCII text").into());
        }
        if value.len() > MAX_SUBTITLE_CHARS {
            return Err(
                format!("line {n}: `{key}` exceeds {MAX_SUBTITLE_CHARS} characters").into(),
            );
        }
        if strings.insert(key.to_owned(), value.to_owned()).is_some() {
            return Err(format!("line {n}: duplicate string key `{key}`").into());
        }
    }
    Ok(strings)
}

fn tick(text: &str) -> Result<u64> {
    text.parse()
        .map_err(|_| format!("bad tick `{text}`").into())
}

fn player(text: &str) -> Result<u32> {
    match text.parse() {
        Ok(n) if n > 0 => Ok(n),
        _ => Err(format!("bad player `{text}`, players are numbered from 1").into()),
    }
}

fn view_id(text: &str) -> Result<u64> {
    text.parse()
        .map_err(|_| format!("bad view ID `{text}`").into())
}

fn mm(text: &str) -> Result<i32> {
    let metres: f64 = text
        .parse()
        .map_err(|_| format!("bad coordinate `{text}`"))?;
    let mm = (metres * 1000.).round();
    if !(f64::from(i32::MIN)..=f64::from(i32::MAX)).contains(&mm) {
        return Err(format!(
            "coordinate `{text}` must be finite and fit in signed 32-bit millimetres"
        )
        .into());
    }
    Ok(mm as i32)
}

impl<T> Cue<T> {
    fn span(line: usize, a: &str, b: &str, value: T) -> Result<Self> {
        let start = tick(a)?;
        let end = tick(b)?;
        if start >= end {
            return Err("end tick must be greater than start tick".into());
        }
        Ok(Self {
            line,
            start,
            end,
            value,
        })
    }

    fn point(line: usize, at: &str, value: T) -> Result<Self> {
        let start = tick(at)?;
        Ok(Self {
            line,
            start,
            end: start,
            value,
        })
    }
}

fn order<T>(track: &mut [Cue<T>], kind: &str) -> Result<()> {
    track.sort_by_key(|cue| cue.start);
    for [a, b] in track.array_windows() {
        if a.start == b.start || a.end > b.start {
            return Err(format!("line {}: {kind} overlaps line {}", b.line, a.line).into());
        }
    }
    Ok(())
}

impl Timeline {
    pub(super) fn parse(
        text: &str,
        scene: &Scene,
        sounds: &Sounds,
        read_strings: impl FnOnce() -> Result<BTreeMap<String, String>>,
    ) -> Result<Self> {
        let mut lines = content(text);
        let (n, header) = lines.next().ok_or("line 1: expected `timeline 1`")?;
        if header.split_whitespace().ne(["timeline", "1"]) {
            return Err(format!("line {n}: expected `timeline 1`").into());
        }
        let mut timeline = Self {
            camera: Vec::new(),
            subtitles: Vec::new(),
            sounds: BTreeMap::new(),
            players: BTreeMap::new(),
        };
        let mut complete = false;
        let mut empty = true;
        for (n, line) in lines {
            if complete {
                return Err(
                    format!("line {n}: unexpected content after `timeline.complete`").into(),
                );
            }
            if line == "timeline.complete" {
                if empty {
                    return Err(format!("line {n}: empty timeline").into());
                }
                complete = true;
                continue;
            }
            let fields: Vec<_> = line.split_whitespace().collect();
            timeline
                .add(n, &fields, scene, sounds)
                .map_err(|e| format!("line {n}: {e}"))?;
            empty = false;
        }
        if !complete {
            return Err(format!(
                "line {}: missing `timeline.complete`",
                text.lines().count() + 1
            )
            .into());
        }
        order(&mut timeline.camera, "camera command")?;
        order(&mut timeline.subtitles, "subtitle")?;
        for tracks in timeline.players.values_mut() {
            order(&mut tracks.walk, "walk_to")?;
            order(&mut tracks.look, "look_at")?;
            order(&mut tracks.gesture, "gesture")?;
        }
        if let Some(first) = timeline.subtitles.first() {
            let strings = read_strings().map_err(|e| format!("line {}: {e}", first.line))?;
            for cue in &mut timeline.subtitles {
                cue.value = strings
                    .get(&cue.value)
                    .ok_or_else(|| {
                        format!("line {}: unknown subtitle key `{}`", cue.line, cue.value)
                    })?
                    .clone();
            }
        }
        Ok(timeline)
    }

    fn add(&mut self, n: usize, fields: &[&str], scene: &Scene, sounds: &Sounds) -> Result<()> {
        match fields {
            ["cut", at, id] => {
                let cut = Camera::cut(scene, view_id(id)?)?;
                self.camera.push(Cue::point(n, at, cut)?);
            }
            ["move", start, end, a, b] => {
                let movement = Camera::movement(scene, view_id(a)?, view_id(b)?)?;
                self.camera.push(Cue::span(n, start, end, movement)?);
            }
            ["release", at] => self.camera.push(Cue::point(n, at, Camera::Release)?),
            ["subtitle", start, end, key] => {
                if !is_name(key) {
                    return Err(format!("invalid subtitle key `{key}`").into());
                }
                self.subtitles
                    .push(Cue::span(n, start, end, key.to_string())?);
            }
            ["sound", at, name] => {
                if !sounds.contains_key(*name) {
                    return Err(format!("unknown sound `{name}`").into());
                }
                let starts = self.sounds.entry(tick(at)?).or_default();
                if starts.iter().any(|other| other == *name) {
                    return Err(format!("duplicate sound `{name}` at tick {at}").into());
                }
                starts.push(name.to_string());
            }
            ["walk_to", start, end, p, x, z] => {
                let cue = Cue::span(n, start, end, [mm(x)?, mm(z)?])?;
                self.players.entry(player(p)?).or_default().walk.push(cue);
            }
            ["look_at", start, end, p, x, y, z] => {
                let cue = Cue::span(n, start, end, [mm(x)?, mm(y)?, mm(z)?])?;
                self.players.entry(player(p)?).or_default().look.push(cue);
            }
            ["gesture", start, end, p, name] => {
                if !is_name(name) || *name == "age" {
                    return Err(format!("invalid or reserved gesture name `{name}`").into());
                }
                let cue = Cue::span(n, start, end, format!("stage_gesture_{name}"))?;
                if cue.end - cue.start - 1 > i32::MAX as u64 {
                    return Err("gesture age would overflow the signed 32-bit action value".into());
                }
                self.players
                    .entry(player(p)?)
                    .or_default()
                    .gesture
                    .push(cue);
            }
            _ => {
                return Err(format!(
                    "unknown or malformed timeline record `{}`",
                    fields.join(" ")
                )
                .into());
            }
        }
        Ok(())
    }
}
