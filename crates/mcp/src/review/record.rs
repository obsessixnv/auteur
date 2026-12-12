//! Only an explicit director decision creates a versionable record.
//! Work from the filmed evidence, never from a later edit to a world.
use kernel::{Fnv64, Result};
use rmcp::serde_json::{self, Value, json};
use std::{fs, io::Write, path::PathBuf};

pub(super) fn root() -> Result<PathBuf> {
    let dir = std::env::current_dir()?;
    Ok(dir
        .ancestors()
        .find(|p| p.join(".git").exists())
        .unwrap_or(&dir)
        .to_path_buf())
}

pub(super) fn id(facts: &Value) -> String {
    let mut hash = Fnv64::new();
    hash.write(facts.to_string().as_bytes());
    format!("{:016x}", hash.finish())
}

fn pending(key: &str) -> Result<PathBuf> {
    if key.len() != 16 || !key.bytes().all(|c| c.is_ascii_hexdigit()) {
        return Err("a review ID is 16 hexadecimal digits".into());
    }
    Ok(root()?.join("target/reviews").join(format!("{key}.json")))
}

pub(super) fn remember(key: &str, facts: &Value) -> Result<PathBuf> {
    let path = pending(key)?;
    fs::create_dir_all(path.parent().unwrap())?;
    fs::write(&path, serde_json::to_vec_pretty(facts)?)?;
    Ok(path)
}

pub fn decide(key: &str, action: &str) -> Result<PathBuf> {
    let decision = match action {
        "approve" => "approved",
        "reject" => "rejected",
        _ => return Err("expected approve or reject".into()),
    };
    let bytes = fs::read(pending(key)?).map_err(|e| format!("cannot read review {key}: {e}"))?;
    let facts: Value = serde_json::from_slice(&bytes)?;
    if id(&facts) != key {
        return Err(format!("the evidence for review {key} has changed").into());
    }
    let record = json!({"review": key, "decision": decision, "evidence": facts});
    let dir = root()?.join("review/records");
    fs::create_dir_all(&dir)?;
    let path = dir.join(format!("{key}.json"));
    let mut file = fs::File::create_new(&path).map_err(|e| {
        if e.kind() == std::io::ErrorKind::AlreadyExists {
            format!("review {key} already has a decision")
        } else {
            format!("cannot write {}: {e}", path.display())
        }
    })?;
    writeln!(file, "{}", serde_json::to_string_pretty(&record)?)?;
    file.sync_all()?;
    Ok(path)
}
