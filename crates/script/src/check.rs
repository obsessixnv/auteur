//! TypeScript's parser checks the actual code that will run in V8. The
//! checker has a virtual filesystem, so an input cannot select a real path.

use kernel::Result;
use std::{
    io::Write,
    path::PathBuf,
    process::{Command, Stdio},
};

pub fn bindings(files: &[(String, String)]) -> Result<String> {
    if files.is_empty() {
        return Ok(String::new());
    }
    let here = std::env::current_dir()?;
    let compiler = std::env::var_os("ENG_TSC").map(PathBuf::from);
    let base = compiler
        .as_deref()
        .into_iter()
        .chain([
            here.as_path(),
            std::path::Path::new(env!("CARGO_MANIFEST_DIR")),
        ])
        .flat_map(|p| p.ancestors())
        .find(|p| p.join("node_modules/typescript/package.json").is_file())
        .ok_or("cannot find TypeScript 7 for rule checks: run npm ci")?;
    let mut child = Command::new("node")
        .current_dir(base)
        .args([
            "--input-type=module",
            "--eval",
            include_str!("rule_check.mjs"),
        ])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| format!("cannot start Node for TypeScript rule checks: {e}"))?;
    let mut input = child.stdin.take().unwrap();
    let written = files.iter().try_for_each(|(name, js)| -> Result<()> {
        for field in [name, js] {
            input.write_all(&u32::try_from(field.len())?.to_le_bytes())?;
            input.write_all(field.as_bytes())?;
        }
        Ok(())
    });
    drop(input);
    let checked = child.wait_with_output()?;
    if !checked.status.success() {
        return Err(String::from_utf8_lossy(&checked.stderr)
            .trim()
            .to_owned()
            .into());
    }
    written?;
    Ok(String::from_utf8(checked.stdout)?)
}
