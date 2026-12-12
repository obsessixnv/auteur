//! Rule-declared controls. Pure data, with no window, font or Bevy types.
//! Focus and text belong to the scene and survive restore and late join.
use crate::{Result, scene::Tokens};
use std::fmt::Write as _;

pub const WIDTH: u16 = 640;
pub const HEIGHT: u16 = 360;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Control {
    pub player: u32,
    /// Left, top, width, height in logical pixels.
    pub rect: [u16; 4],
    pub hovered: bool,
    /// Down on a button, focused for a text field.
    pub active: bool,
    /// Caption of a button or prompt in an empty field.
    pub label: String,
    /// None for a button, Some for a single-line text field.
    pub text: Option<String>,
}

/// A word of Unicode scalar values. Spaces, quotes and comment markers
/// cannot be interpreted as scene or input syntax.
pub fn encode(s: &str) -> String {
    let mut word = String::new();
    for c in s.chars() {
        if !word.is_empty() {
            word.push(',');
        }
        write!(word, "{:x}", c as u32).unwrap();
    }
    if word.is_empty() {
        word.push('-');
    }
    word
}

fn decode(s: &str) -> Result<String> {
    if s == "-" {
        return Ok(String::new());
    }
    s.split(',')
        .map(|n| {
            u32::from_str_radix(n, 16)
                .ok()
                .and_then(char::from_u32)
                .filter(|c| !c.is_control())
                .ok_or_else(|| "invalid text character".into())
        })
        .collect()
}

impl Control {
    pub(crate) fn validate(&self) -> Result<()> {
        let [x, y, w, h] = self.rect;
        if self.player == 0
            || w == 0
            || h == 0
            || w > WIDTH
            || h > HEIGHT
            || x > WIDTH - w
            || y > HEIGHT - h
        {
            return Err("control needs a player and a positive rectangle inside 640x360".into());
        }
        for word in std::iter::once(&self.label).chain(&self.text) {
            if word.chars().count() > 64 || word.chars().any(char::is_control) {
                return Err("control text must be one line of at most 64 characters".into());
            }
        }
        Ok(())
    }

    pub(crate) fn parse(t: &mut Tokens) -> Result<Self> {
        let player = crate::scene::parse_player(t)?;
        let mut rect = [0; 4];
        for v in &mut rect {
            *v = t
                .word()?
                .parse()
                .map_err(|_| t.err("invalid control bounds"))?;
        }
        let mut bit = || match t.word()? {
            "1" => Ok(true),
            "0" => Ok(false),
            _ => Err(t.err("invalid control flag")),
        };
        let hovered = bit()?;
        let active = bit()?;
        let label = decode(t.word()?)?;
        let text = match t.word()? {
            "button" => None,
            "field" => Some(decode(t.word()?)?),
            _ => return Err(t.err("expected button or field")),
        };
        let control = Self {
            player,
            rect,
            hovered,
            active,
            label,
            text,
        };
        control.validate()?;
        Ok(control)
    }

    pub(crate) fn line(&self, name: &str) -> String {
        let [x, y, w, h] = self.rect;
        let kind = self
            .text
            .as_ref()
            .map_or_else(|| "button".to_owned(), |s| format!("field {}", encode(s)));
        format!(
            "control {name} {} {x} {y} {w} {h} {} {} {} {kind}",
            self.player,
            self.hovered as u8,
            self.active as u8,
            encode(&self.label)
        )
    }
}

pub fn clear_edges(held: &mut crate::Input, player: u32) {
    held.hold(player, "pointer_click", 0);
    if held.held(player, "text_0") {
        for slot in 0..16 {
            held.hold(player, &format!("text_{slot}"), 0);
        }
    }
}
