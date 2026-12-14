//! Validate the entire conversation before installing any state. Use
//! declaration order for IDs. Never derive them from translated text.
use super::{
    Choice, Dialogue, FOCUS, MAX_CHOICES, MAX_LINE, MAX_REPLY, MAX_SPEAKER, NODE, Node, Panel,
    base_letter,
};
use crate::strings::{self, content};
use kernel::{Edit, Result, Scene, is_name};
use std::collections::{BTreeMap, BTreeSet};

fn value_edits(scene: &Scene, number: usize, fields: &[&str]) -> Result<Vec<Edit>> {
    let mut keys = BTreeSet::new();
    let mut edits = Vec::new();
    let (pairs, extra) = fields.as_chunks::<2>();
    for pair in pairs {
        let name = pair[0];
        if !scene.values.contains_key(name) {
            return Err(format!("line {number}: the world has no value `{name}`").into());
        }
        if !keys.insert(name) {
            return Err(format!("line {number}: two assignments to `{name}` in one answer").into());
        }
        let value = pair[1]
            .parse::<f64>()
            .ok()
            .filter(|v| v.is_finite())
            .ok_or_else(|| format!("line {number}: `{name}` needs a finite number"))?;
        edits.push(Edit::Value(name.into(), value));
    }
    if !extra.is_empty() {
        return Err(format!("line {number}: expected pairs of value name and number").into());
    }
    Ok(edits)
}

/// Mark the nodes reachable from start and, going backwards, the nodes
/// with a path to an exit. Cycles are allowed. A dead end is not.
fn paths(first: usize, nodes: &[Node]) -> Result<()> {
    fn visit(start: usize, graph: &[Vec<usize>]) -> Vec<bool> {
        let mut seen = vec![false; graph.len()];
        let mut todo = vec![start];
        while let Some(at) = todo.pop() {
            if !std::mem::replace(&mut seen[at], true) {
                todo.extend(graph[at].iter().copied());
            }
        }
        seen
    }
    let mut forward = vec![vec![]; nodes.len() + 1];
    let mut reverse = forward.clone();
    for (index, node) in nodes.iter().enumerate() {
        for answer in &node.replies {
            forward[index + 1].push(answer.next);
            reverse[answer.next].push(index + 1);
        }
    }
    let reachable = visit(first, &forward);
    let exits = visit(0, &reverse);
    for (index, node) in nodes.iter().enumerate() {
        if !reachable[index + 1] {
            return Err(format!("dialogue node `{}` is unreachable", node.name).into());
        }
        if !exits[index + 1] {
            return Err(format!("dialogue node `{}` has no path to end", node.name).into());
        }
    }
    Ok(())
}

impl Dialogue {
    pub fn parse(text: &str, bank: &str, scene: &Scene) -> Result<Self> {
        for name in [NODE, FOCUS] {
            if scene.values.contains_key(name) {
                return Err(
                    format!("world value `{name}` is reserved while dialogue is enabled").into(),
                );
            }
        }
        let words = strings::parse(
            bank,
            MAX_LINE,
            |c| (' '..='~').contains(&c) || base_letter(c).is_some(),
            "printable ASCII or supported accented Latin",
        )
        .map_err(|e| format!("strings {e}"))?;
        let display = |line: usize, key: &str, max: usize| -> Result<String> {
            let value = words
                .get(key)
                .ok_or_else(|| format!("line {line}: missing string `{key}`"))?;
            if value.chars().count() > max {
                return Err(format!("line {line}: string `{key}` exceeds {max} characters").into());
            }
            Ok(value.clone())
        };
        let mut lines = content(text);
        let (n, header) = lines.next().ok_or("line 1: expected `dialogue 1`")?;
        if header.split_whitespace().ne(["dialogue", "1"]) {
            return Err(format!("line {n}: expected `dialogue 1`").into());
        }
        let (n, start) = lines.next().ok_or("missing dialogue start")?;
        let fields = start.split_whitespace().collect::<Vec<_>>();
        let ["start", tick, player, entry] = fields[..] else {
            return Err(format!("line {n}: expected `start TICK PLAYER NAME`").into());
        };
        let start = tick
            .parse::<u64>()
            .map_err(|_| format!("line {n}: invalid start tick `{tick}`"))?;
        let player = player
            .parse::<u32>()
            .ok()
            .filter(|&p| p > 0)
            .ok_or_else(|| format!("line {n}: player numbers begin at 1"))?;
        let mut body = lines
            .map(|(i, l)| (i, l.split_whitespace().collect::<Vec<_>>()))
            .collect::<Vec<_>>();
        if !matches!(body.last(), Some((_, parts)) if parts == &["dialogue.complete"]) {
            return Err("dialogue needs `dialogue.complete` on its last line".into());
        }
        body.pop();
        let mut ids = BTreeMap::new();
        for (i, fields) in &body {
            if let ["node", id, _, _] = fields[..] {
                if !is_name(id) || id == "end" {
                    return Err(format!("line {i}: invalid node name `{id}`").into());
                }
                if ids.insert(id, ids.len() + 1).is_some() {
                    return Err(format!("line {i}: duplicate node `{id}`").into());
                }
            }
        }
        let first = *ids
            .get(entry)
            .ok_or_else(|| format!("line {n}: missing start node `{entry}`"))?;
        let mut nodes: Vec<Node> = Vec::with_capacity(ids.len());
        for (i, fields) in body {
            match fields[..] {
                ["node", id, speaker, line] => {
                    let panel = Panel {
                        speaker: display(i, speaker, MAX_SPEAKER)?,
                        line: display(i, line, MAX_LINE)?,
                        choices: vec![],
                        selected: 0,
                    };
                    nodes.push(Node {
                        name: id.into(),
                        panel,
                        replies: vec![],
                    });
                }
                ["choice", caption, to, ref changes @ ..] => {
                    let node = nodes
                        .last_mut()
                        .ok_or_else(|| format!("line {i}: choice before a node"))?;
                    if node.replies.len() >= MAX_CHOICES {
                        return Err(
                            format!("line {i}: at most {MAX_CHOICES} choices per node").into()
                        );
                    }
                    let label = display(i, caption, MAX_REPLY)?;
                    if node.panel.choices.contains(&label) {
                        return Err(format!(
                            "line {i}: duplicate choice caption `{label}` at `{}`",
                            node.name
                        )
                        .into());
                    }
                    let next = if to == "end" {
                        0
                    } else {
                        *ids.get(to)
                            .ok_or_else(|| format!("line {i}: missing destination `{to}`"))?
                    };
                    node.panel.choices.push(label);
                    node.replies.push(Choice {
                        next,
                        assignments: value_edits(scene, i, changes)?,
                    });
                }
                _ => {
                    let syntax =
                        "`node NAME SPEAKER LINE` or `choice TEXT DESTINATION [VALUE NUMBER]...`";
                    return Err(format!("line {i}: expected {syntax}").into());
                }
            }
        }
        if let Some(node) = nodes.iter().find(|node| node.replies.is_empty()) {
            return Err(format!("dialogue node `{}` needs at least one choice", node.name).into());
        }
        paths(first, &nodes)?;
        Ok(Self {
            start,
            player,
            first,
            nodes,
        })
    }
}
