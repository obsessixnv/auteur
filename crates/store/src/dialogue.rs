//! A translated conversation. The graph and words are immutable. The
//! active node and the selection are ordinary world values, so snapshots,
//! state hashes and replay contain all the state needed to continue.
use kernel::{Edit, Input, Kernel, Result, Scene};
use std::path::Path;

pub const MAX_SPEAKER: usize = 22;
pub const MAX_LINE: usize = 80;
pub const MAX_REPLY: usize = 38;
pub const MAX_CHOICES: usize = 3;

const NODE: &str = "dialogue_node";
const FOCUS: &str = "dialogue_focus";
const CAPTURED: &str = "_dialogue_";

/// Text for one picture. Translations never enter the kernel.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Panel {
    pub speaker: String,
    pub line: String,
    pub choices: Vec<String>,
    /// Zero-based row within choices.
    pub selected: usize,
}

/// Shared by composition and hit testing, in 640 by 360 logical pixels.
/// The right and bottom edges are exclusive.
pub fn choice_rect(count: usize, index: usize) -> [u16; 4] {
    assert!((1..=MAX_CHOICES).contains(&count) && index < count);
    [66, 336 - 28 * (count - index) as u16, 508, 25]
}

/// Precomposed characters supported by the dialogue typeface. Keep this
/// table in one place so a book can never validate and then lose accents.
pub fn base_letter(c: char) -> Option<(char, char)> {
    if c.is_ascii() {
        return None;
    }
    const GROUPS: &[(char, &str, &str)] = &[
        ('´', "ÁĆÉÍĹŃÓŔŚÚÝŹáćéíĺńóŕśúýź", "ACEILNORSUYZaceilnorsuyz"),
        ('ˇ', "ČĎĚŇŘŠŤŽčďěňřšťž", "CDENRSTZcdenrstz"),
        ('˚', "ÅŮåů", "AUau"),
        ('¨', "ÄËÏÖÜŸäëïöüÿ", "AEIOUYaeiouy"),
        ('^', "ÂÊÎÔÛâêîôû", "AEIOUaeiou"),
        ('`', "ÀÈÌÒÙàèìòù", "AEIOUaeiou"),
        ('~', "ÃÑÕãñõ", "ANOano"),
        ('¸', "ÇŞçş", "CScs"),
    ];
    GROUPS.iter().find_map(|&(mark, decorated, plain)| {
        let i = decorated.chars().position(|v| v == c)?;
        Some((char::from(plain.as_bytes()[i]), mark))
    })
}

mod parse;
#[cfg(test)]
mod tests;

#[derive(Debug)]
struct Choice {
    line: usize,
    next: usize,
    assignments: Vec<Edit>,
}

#[derive(Debug)]
struct Node {
    name: String,
    panel: Panel,
    replies: Vec<Choice>,
}

#[derive(Debug)]
pub struct Dialogue {
    start: u64,
    player: u32,
    first: usize,
    nodes: Vec<Node>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Action {
    Stay,
    Focus(usize),
    Choose(usize),
}

impl Dialogue {
    /// The graph stays fixed while agents compare worlds or edit one in
    /// place. Check every possible answer, including paths not taken.
    pub fn check_scene(&self, scene: &Scene) -> Result<()> {
        for name in [NODE, FOCUS] {
            if scene.values.contains_key(name) {
                return Err(
                    format!("world value `{name}` is reserved while dialogue is enabled").into(),
                );
            }
        }
        for choice in self.nodes.iter().flat_map(|node| &node.replies) {
            for edit in &choice.assignments {
                if let Edit::Value(name, _) = edit
                    && !scene.values.contains_key(name)
                {
                    return Err(
                        format!("line {}: the world has no value `{name}`", choice.line).into(),
                    );
                }
            }
        }
        Ok(())
    }

    pub fn load(path: &Path, strings: Option<&Path>, scene: &Scene) -> Result<Self> {
        let beside = path.with_extension("strings");
        let strings = strings.unwrap_or(&beside);
        let read = |file: &Path| {
            std::fs::read_to_string(file)
                .map_err(|e| format!("cannot read {}: {e}", file.display()))
        };
        Self::parse(&read(path)?, &read(strings)?, scene)
            .map_err(|e| format!("{} with {}: {e}", path.display(), strings.display()).into())
    }

    pub fn install(&self, kernel: &mut Kernel) -> Result<()> {
        let open = self.start == 0;
        kernel.apply(&[
            Edit::Declare(
                NODE.into(),
                Some(if open { self.first as f64 } else { -1. }),
            ),
            Edit::Declare(FOCUS.into(), Some(if open { 1. } else { 0. })),
        ])
    }

    fn active(&self, scene: &Scene) -> Option<(&Node, usize)> {
        let index = (scene.values[NODE] as usize).checked_sub(1)?;
        Some((&self.nodes[index], scene.values[FOCUS] as usize - 1))
    }

    pub fn answering(&self, scene: &Scene, player: u32) -> bool {
        self.player == player && self.active(scene).is_some()
    }

    pub fn panel(&self, scene: &Scene) -> Option<Panel> {
        let (node, selected) = self.active(scene)?;
        Some(Panel {
            selected,
            ..node.panel.clone()
        })
    }

    pub fn name(&self, scene: &Scene) -> Option<&str> {
        self.active(scene).map(|(node, _)| node.name.as_str())
    }

    /// Keep a key down in the recording even when its game action is
    /// captured by the menu. The input before tick zero is always empty.
    pub fn recorded(&self, applied: &Input) -> Input {
        let mut raw = Input::default();
        for (player, key, value) in applied.iter() {
            raw.hold(player, key.strip_prefix(CAPTURED).unwrap_or(key), value);
        }
        raw
    }

    fn hit(&self, count: usize, input: &Input) -> Option<usize> {
        if !input.held(self.player, "pointer_inside") {
            return None;
        }
        let x = input.value(self.player, "pointer_x");
        let y = input.value(self.player, "pointer_y");
        (0..count).find(|&index| {
            let [l, t, w, h] = choice_rect(count, index).map(i32::from);
            (l..l + w).contains(&x) && (t..t + h).contains(&y)
        })
    }

    fn action(&self, count: usize, selected: usize, before: &Input, input: &Input) -> Action {
        let edge = |name: &str| input.held(self.player, name) && !before.held(self.player, name);
        let up = edge("up");
        let down = edge("down");
        let ok = edge("ok");
        let click = edge("pointer_click");
        if [up, down, ok, click].into_iter().filter(|v| *v).count() > 1 {
            return Action::Stay;
        }
        if up || down {
            return Action::Focus((selected + if up { count - 1 } else { 1 }) % count);
        }
        if ok {
            return Action::Choose(selected);
        }
        if let Some(row) = self.hit(count, input) {
            if click {
                return Action::Choose(row);
            }
            if ["pointer_inside", "pointer_x", "pointer_y"]
                .into_iter()
                .any(|k| before.value(self.player, k) != input.value(self.player, k))
            {
                return Action::Focus(row);
            }
        }
        Action::Stay
    }

    /// Run before the game rules. Apply all consequences of an answer in a
    /// single edit batch. While answering, preserve the owner's raw actions
    /// under a reserved prefix for edge detection and exact snapshot restore.
    /// This keeps arrow keys from also driving a body in the same tick.
    pub fn route(&self, kernel: &mut Kernel, before: &Input, input: &Input) -> Result<Input> {
        Ok(self.route_with_choice(kernel, before, input)?.0)
    }

    /// The accepted source line distinguishes replies with identical destinations
    /// and assignments, including a return to the same conversation node.
    pub fn route_with_choice(
        &self,
        kernel: &mut Kernel,
        before: &Input,
        input: &Input,
    ) -> Result<(Input, Option<usize>)> {
        let current = self.active(kernel.structure());
        let mut line = None;
        let mut applied = Input::default();
        for (player, key, value) in input.iter() {
            if key.starts_with(CAPTURED) {
                return Err(format!(
                    "action names starting with `{CAPTURED}` are reserved for dialogue"
                )
                .into());
            }
            let captured = player == self.player
                && !key.starts_with("stage_")
                && (current.is_some()
                    || (!matches!(key, "pointer_inside" | "pointer_x" | "pointer_y")
                        && kernel
                            .last_input()
                            .held(player, &format!("{CAPTURED}{key}"))));
            if captured {
                applied.hold(player, &format!("{CAPTURED}{key}"), value);
            } else {
                applied.hold(player, key, value);
            }
        }
        if let Some((node, selected)) = current {
            match self.action(node.replies.len(), selected, before, input) {
                Action::Focus(index) if index != selected => {
                    kernel.apply(&[Edit::Value(FOCUS.into(), (index + 1) as f64)])?;
                }
                Action::Choose(index) => {
                    let answer = &node.replies[index];
                    let mut edits = answer.assignments.clone();
                    edits.extend(Self::enter(answer.next));
                    kernel.apply(&edits)?;
                    line = Some(answer.line);
                }
                _ => {}
            }
        }
        Ok((applied, line))
    }

    fn enter(id: usize) -> [Edit; 2] {
        [
            Edit::Value(NODE.into(), id as f64),
            Edit::Value(FOCUS.into(), if id == 0 { 0. } else { 1. }),
        ]
    }

    pub fn cursor(&self, scene: &Scene) -> [f64; 2] {
        [scene.values[NODE], scene.values[FOCUS]]
    }

    /// A delayed start opens on the specified picture. A key held from
    /// an earlier picture will not be a new press when the panel appears.
    pub fn after_step(&self, kernel: &mut Kernel, expected: [f64; 2]) -> Result<()> {
        if self.cursor(kernel.structure()) != expected {
            return Err(format!("rules cannot change `{NODE}` or `{FOCUS}`").into());
        }
        if kernel.tick() == self.start {
            kernel.apply(&Self::enter(self.first))?;
        }
        Ok(())
    }
}
