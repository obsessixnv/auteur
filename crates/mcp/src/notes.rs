//! A director's saved pause belongs to one project-relative world. A later
//! edit to that world cannot change the picture, snapshot or input prefix.

mod files;
#[cfg(test)]
mod tests;

use crate::review;
use kernel::Result;
use rmcp::serde_json::{self, Value, json};
use std::{fmt::Write, path::Path};

const PICTURE: &str = "picture.png";
const SNAPSHOT: &str = "state.snapshot";
const INPUTS: &str = "inputs.log";
const MANIFEST: &str = "note.json";

/// Evidence from the paused game, before drawing any note-entry controls.
pub struct Capture<'a> {
    pub world: &'a Path,
    pub tick: u64,
    pub hash: u64,
    pub text: &'a str,
    pub view: u64,
    pub mode: &'a str,
    pub rehearsal: bool,
    pub picture: &'a [u8],
    pub snapshot: &'a str,
    pub inputs: &'a str,
}

fn one_line(text: &str) -> bool {
    !text
        .chars()
        .any(|c| c.is_control() || matches!(c, '\u{2028}' | '\u{2029}'))
}

fn validate(text: &str, mode: &str) -> Result<()> {
    if text.trim().is_empty() || !one_line(text) || text.chars().count() > render::MAX_NOTE_CHARS {
        return Err(format!(
            "give a note one line of 1 to {} characters",
            render::MAX_NOTE_CHARS
        )
        .into());
    }
    if !matches!(mode, "judge" | "pbr" | "balanced" | "rays") {
        return Err("a note needs judge, pbr, balanced or rays lighting".into());
    }
    Ok(())
}

// Keep the identity independent of where the project was checked out.
// Only the caller's world paths are resolved. Never open a path from JSON.
fn world_name(root: &Path, path: &Path) -> Result<Option<String>> {
    // A session can outlive a replacement of its world file or directory.
    // A link in its place must not redirect a read to a different world.
    if !path.symlink_metadata()?.is_file()
        || path
            .ancestors()
            .skip(1)
            .take_while(|p| *p != root)
            .any(Path::is_symlink)
    {
        return Ok(None);
    }
    let path = path.canonicalize()?;
    let Ok(relative) = path.strip_prefix(root) else {
        return Ok(None);
    };
    let name = relative
        .to_str()
        .ok_or("note world paths must be UTF-8")?
        .replace(std::path::MAIN_SEPARATOR, "/");
    if name.is_empty() || name.contains('\\') || !one_line(&name) {
        return Err("invalid note world path".into());
    }
    Ok(Some(name))
}

/// Publish all four files together. Repeating an identical capture is a no-op.
pub fn save(item: Capture<'_>) -> Result<String> {
    validate(item.text, item.mode)?;
    if !item.picture.starts_with(b"\x89PNG\r\n\x1a\n") || item.snapshot.is_empty() {
        return Err("a note needs a PNG and a snapshot".into());
    }
    let root = review::record::root()?.canonicalize()?;
    let world = world_name(&root, item.world)?.ok_or("a note needs a world in this project")?;
    let evidence = [
        (PICTURE, item.picture),
        (SNAPSHOT, item.snapshot.as_bytes()),
        (INPUTS, item.inputs.as_bytes()),
    ];
    let mut fingerprints = json!({});
    for (name, bytes) in evidence {
        fingerprints[name] = Value::String(files::digest(bytes));
    }
    let facts = json!({
        "world": world, "tick": item.tick, "hash": format!("{:016x}", item.hash),
        "text": item.text, "view": item.view, "mode": item.mode,
        "rehearsal": item.rehearsal, "files": fingerprints
    });
    let bytes = serde_json::to_vec_pretty(&facts)?;
    let id = files::digest(&bytes);
    files::publish(&root, &id, &world, &bytes, evidence)?;
    Ok(id)
}

struct Note {
    summary: Value,
    picture: Vec<u8>,
}

fn is_id(id: &str) -> bool {
    id.len() == 16
        && id
            .bytes()
            .all(|c| c.is_ascii_hexdigit() && !c.is_ascii_uppercase())
}

fn read(
    dir: &Path,
    id: &str,
    facts: Value,
    worlds: &[String],
    picture: bool,
) -> Result<Option<Note>> {
    let world = facts["world"].as_str().ok_or("missing note world")?;
    if !worlds.iter().any(|w| w == world) {
        return Ok(None);
    }
    validate(
        facts["text"].as_str().ok_or("missing note text")?,
        facts["mode"].as_str().ok_or("missing note lighting")?,
    )?;
    if !facts["hash"].as_str().is_some_and(is_id)
        || !facts["tick"].is_u64()
        || !facts["view"].is_u64()
        || !facts["rehearsal"].is_boolean()
    {
        return Err("invalid note metadata".into());
    }
    let verify = |name, keep| files::verify(dir, name, &facts["files"][name], keep);
    verify(SNAPSHOT, false)?;
    verify(INPUTS, false)?;
    let picture = verify(PICTURE, picture)?;
    let path = |name| format!("review/notes/{id}/{name}");
    let summary = json!({
        "id": id, "world": world, "tick": facts["tick"], "hash": facts["hash"],
        "text": facts["text"], "view": facts["view"], "mode": facts["mode"],
        "rehearsal": facts["rehearsal"], "picture": path(PICTURE),
        "snapshot": path(SNAPSHOT), "inputs": path(INPUTS)
    });
    Ok(Some(Note { summary, picture }))
}

fn matching(paths: &[&Path], requested: Option<&str>, picture: bool) -> Result<Vec<Note>> {
    if requested.is_some_and(|id| !is_id(id)) {
        return Err("a note ID is 16 lowercase hexadecimal digits".into());
    }
    let root = review::record::root()?.canonicalize()?;
    let Some(folder) = files::folder(&root, false)? else {
        return Ok(Vec::new());
    };
    let mut worlds = Vec::new();
    for path in paths {
        if let Some(name) = world_name(&root, path)? {
            worlds.push(name);
        }
    }
    if worlds.is_empty() {
        return Ok(Vec::new());
    }
    let mut notes = Vec::new();
    for entry in std::fs::read_dir(folder)? {
        let entry = entry?;
        let Some(id) = entry.file_name().to_str().map(str::to_owned) else {
            continue;
        };
        if !is_id(&id) || requested.is_some_and(|key| key != id) {
            continue;
        }
        let dir = entry.path();
        let facts = match files::manifest(&dir, &id) {
            Ok(facts) => facts,
            Err(error) => {
                let message = format!("note {id}: {error}");
                if requested.is_some() {
                    return Err(message.into());
                }
                // A failed manifest cannot tell us its world. Only a separate
                // verified fingerprint can exclude it from this comparison.
                let hint = files::world_hint(&root, &id)
                    .map_err(|why| format!("{message} (cannot verify its world: {why})"))?;
                if worlds.iter().any(|w| files::digest(w.as_bytes()) == hint) {
                    return Err(message.into());
                }
                eprintln!("warning: skipping damaged note {id} from another world: {error}");
                continue;
            }
        };
        if let Some(note) = read(&dir, &id, facts, &worlds, picture)
            .map_err(|error| format!("note {id}: {error}"))?
        {
            notes.push(note);
        }
    }
    notes.sort_by(|a, b| {
        a.summary["tick"]
            .as_u64()
            .cmp(&b.summary["tick"].as_u64())
            .then_with(|| a.summary["id"].as_str().cmp(&b.summary["id"].as_str()))
    });
    Ok(notes)
}

/// Embed verified pictures but leave large replay files on disk.
pub fn for_review(old: &Path, new: &Path) -> Result<Vec<Value>> {
    let notes = matching(&[old, new], None, true)?;
    Ok(notes
        .into_iter()
        .map(|mut note| {
            let png = review::base64(&note.picture);
            note.summary["picture"] = Value::String(format!("data:image/png;base64,{png}"));
            note.summary
        })
        .collect())
}

/// The two interfaces share one text result. MCP also gets the exact bytes
/// checked by the reader, without reopening a path from the text result.
pub(crate) fn command(world: &Path, id: Option<&str>, out: &mut String) -> Result<Option<Vec<u8>>> {
    let notes = matching(&[world], id, id.is_some())?;
    if id.is_some() && notes.is_empty() {
        return Err("no such note for this world".into());
    }
    let mut picture = None;
    for note in notes {
        let line = note.summary.to_string().replace('<', "\\u003c");
        writeln!(out, "note {line}")?;
        if id.is_some() {
            picture = Some(note.picture);
        }
    }
    Ok(picture)
}
