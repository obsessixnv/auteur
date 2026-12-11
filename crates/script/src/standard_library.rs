//! TypeScript ships the clock in its base library. Give the compiler a
//! private copy of the same declarations, without the Date type or value.
//! Never change the installed compiler or its libraries.

use kernel::Result;
use std::{collections::BTreeSet, fmt::Write, path::Path};

pub fn write(compiler: &Path, work: &Path) -> Result<()> {
    let compiler = compiler.canonicalize()?;
    let lib = compiler
        .parent()
        .ok_or("missing TypeScript lib directory")?;
    let mut declarations = String::new();
    include(lib, "es2023", &mut BTreeSet::new(), &mut declarations)?;
    std::fs::write(work.join("standard.d.ts"), declarations)?;
    Ok(())
}

fn include(lib: &Path, name: &str, seen: &mut BTreeSet<String>, out: &mut String) -> Result<()> {
    if !seen.insert(name.to_string()) {
        return Ok(());
    }
    let path = lib.join(format!("lib.{name}.d.ts"));
    let text = std::fs::read_to_string(&path).map_err(|e| {
        format!(
            "cannot read TypeScript declarations {}: {e}",
            path.display()
        )
    })?;
    let mut date = false;
    for line in text.lines() {
        if date {
            date = line != "}";
        } else if matches!(line, "interface Date {" | "interface DateConstructor {") {
            date = true;
        } else if line == "declare var Date: DateConstructor;" {
            continue;
        } else if let Some(reference) = line.strip_prefix("/// <reference lib=\"") {
            let (other, _) = reference.split_once('"').ok_or("bad lib reference")?;
            include(lib, other, seen, out)?;
        } else {
            // Intl's format methods also accept numbers.
            writeln!(out, "{}", line.replace("Date | number", "number"))?;
        }
    }
    Ok(())
}
