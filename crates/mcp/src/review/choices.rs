//! A queue file is immutable. A choice is a separate, create-once record.
//! Recording a preference can never edit, stage or approve a world.
use super::record;
use kernel::Result;
use rmcp::serde_json::{self, Value, json};
use std::{
    fs,
    io::{ErrorKind, Write},
    path::{Path, PathBuf},
};

pub(crate) fn relative(path: &Path) -> Result<String> {
    let root = record::root()?.canonicalize()?;
    Ok(path
        .strip_prefix(&root)
        .unwrap_or(path)
        .display()
        .to_string()
        .replace('\\', "/"))
}

fn path(folder: &str, key: &str) -> Result<PathBuf> {
    if key.len() != 16 || !key.bytes().all(|c| c.is_ascii_hexdigit()) {
        return Err("a queue ID is 16 hexadecimal digits".into());
    }
    Ok(record::root()?
        .join("review")
        .join(folder)
        .join(format!("{key}.json")))
}

fn load(key: &str) -> Result<Value> {
    let entry: Value = serde_json::from_slice(&fs::read(path("queue", key)?)?)?;
    if record::id(&entry) != key || entry["options"].as_array().is_none_or(|a| a.len() < 2) {
        return Err(format!("the evidence for queue entry {key} has changed").into());
    }
    Ok(entry)
}

fn create(target: &Path, value: &Value) -> Result<()> {
    fs::create_dir_all(target.parent().unwrap())?;
    let data = serde_json::to_string_pretty(value)?;
    let mut file = fs::File::create_new(target)?;
    writeln!(file, "{data}")?;
    file.sync_all()?;
    Ok(())
}

pub(crate) fn file_options(value: &Value) -> Result<(String, PathBuf)> {
    let id = record::id(value);
    let target = path("queue", &id)?;
    if target.exists() {
        if load(&id)? != *value {
            return Err("another entry already has this ID".into());
        }
    } else {
        create(&target, value)?;
    }
    Ok((id, target))
}

pub fn choose(key: &str, option: usize) -> Result<PathBuf> {
    let entry = load(key)?;
    let selected = option
        .checked_sub(1)
        .and_then(|i| entry["options"].get(i))
        .ok_or("choose one of the numbered options in this entry")?;
    let target = path("choices", key)?;
    let record = json!({"queue":key,"world":entry["world"],"option":option,"selected":selected});
    create(&target, &record).map_err(|e| {
        if e.downcast_ref::<std::io::Error>()
            .is_some_and(|io| io.kind() == ErrorKind::AlreadyExists)
        {
            format!("queue entry {key} already has a choice")
        } else {
            e.to_string()
        }
    })?;
    Ok(target)
}

pub(super) fn entries() -> Result<Vec<Value>> {
    let dir = record::root()?.join("review/queue");
    if !dir.exists() {
        return Ok(Vec::new());
    }
    let mut out = Vec::new();
    for file in fs::read_dir(dir)? {
        let path_on_disk = file?.path();
        if path_on_disk.extension().is_none_or(|e| e != "json") {
            continue;
        }
        let key = path_on_disk
            .file_stem()
            .and_then(|s| s.to_str())
            .ok_or("invalid queue file name")?;
        let entry = load(key)?;
        let mark = path("choices", key)?;
        let choice = if mark.exists() {
            let saved: Value = serde_json::from_slice(&fs::read(&mark)?)?;
            let at = saved["option"]
                .as_u64()
                .and_then(|i| usize::try_from(i).ok())
                .and_then(|i| i.checked_sub(1));
            if saved["queue"] != key
                || at.and_then(|i| entry["options"].get(i)) != Some(&saved["selected"])
            {
                return Err(
                    format!("the recorded choice for {key} does not match the queue").into(),
                );
            }
            saved["option"].clone()
        } else {
            Value::Null
        };
        out.push(json!({"id":key,"proposal":entry,"choice":choice}));
    }
    out.sort_by(|a, b| {
        let key = |v: &Value| (!v["choice"].is_null(), v["id"].to_string());
        key(a).cmp(&key(b))
    });
    Ok(out)
}
