//! From rule files in TypeScript to rules that run.

use crate::{API, Rules};
use kernel::Result;
use std::{
    collections::BTreeMap,
    path::{Path, PathBuf},
    process::Command,
};

/// The TypeScript 7 compiler: `ENG_TSC` if set, else the one `npm install`
/// put under `node_modules` in `start` or a directory above it.
fn tsc(start: &Path) -> Result<PathBuf> {
    if let Some(path) = std::env::var_os("ENG_TSC") {
        return Ok(path.into());
    }
    let start = start
        .canonicalize()
        .map_err(|e| format!("{}: {e}", start.display()))?;
    for dir in start.ancestors() {
        let Ok(packages) = std::fs::read_dir(dir.join("node_modules/@typescript")) else {
            continue;
        };
        // One package per platform is installed, named typescript-<os>-<cpu>.
        let mut found: Vec<PathBuf> = packages
            .flatten()
            .map(|p| {
                p.path()
                    .join("lib")
                    .join(format!("tsc{}", std::env::consts::EXE_SUFFIX))
            })
            .filter(|p| p.is_file())
            .collect();
        found.sort();
        if let Some(path) = found.into_iter().next() {
            return Ok(path);
        }
    }
    Err("TypeScript 7 was not found: run `npm install` in the repository, or set ENG_TSC".into())
}

/// The `.ts` files of a directory, by name, with their text.
fn sources(dir: &Path) -> Result<BTreeMap<String, String>> {
    let mut out = BTreeMap::new();
    let entries = std::fs::read_dir(dir)
        .map_err(|e| format!("cannot read rules in {}: {e}", dir.display()))?;
    for entry in entries {
        let path = entry?.path();
        let name = path.file_name().unwrap().to_string_lossy().to_string();
        if name.ends_with(".ts") && !name.ends_with(".d.ts") {
            let text = std::fs::read_to_string(&path)
                .map_err(|e| format!("cannot read {}: {e}", path.display()))?;
            out.insert(name, text);
        }
    }
    Ok(out)
}

/// Checks the rule files of `dir` with TypeScript 7 and returns them as
/// JavaScript, `(file name, text)` in name order. `work` is a directory for
/// the compiler's output. Any type error fails the whole set.
pub fn compile(dir: &Path, work: &Path) -> Result<Vec<(String, String)>> {
    compile_sources(dir, work, &sources(dir)?)
}

fn compile_sources(
    dir: &Path,
    work: &Path,
    sources: &BTreeMap<String, String>,
) -> Result<Vec<(String, String)>> {
    if sources.is_empty() {
        return Ok(Vec::new());
    }
    let _ = std::fs::remove_dir_all(work);
    std::fs::create_dir_all(work).map_err(|e| format!("{}: {e}", work.display()))?;
    let api = work.join("engine.d.ts");
    std::fs::write(&api, API).map_err(|e| format!("{}: {e}", api.display()))?;

    let out = work.join("js");
    let mut command = Command::new(tsc(dir)?);
    command.arg(&api);
    command.args(sources.keys().map(|name| dir.join(name)));
    command.args(["--outDir".as_ref(), out.as_os_str()]);
    // The target is ES2015 for one reason: it has no `**` operator, so the
    // compiler writes `a ** b` as `Math.pow(a, b)`, and `Math.pow` is the
    // host's (decision 0006). Newer syntax is rewritten too, which costs a
    // little speed in rules that use it.
    command.args([
        "--target",
        "es2015",
        "--lib",
        "es2023",
        "--strict",
        "--noEmitOnError",
        "--pretty",
        "false",
    ]);
    let done = command
        .output()
        .map_err(|e| format!("cannot run the TypeScript compiler: {e}"))?;
    if !done.status.success() {
        let errors = String::from_utf8_lossy(&done.stdout);
        return Err(
            format!("{}{}", errors, String::from_utf8_lossy(&done.stderr))
                .trim()
                .into(),
        );
    }
    let mut files = Vec::new();
    for name in sources.keys() {
        let js = name.strip_suffix(".ts").unwrap().to_string() + ".js";
        let path = out.join(&js);
        let text = std::fs::read_to_string(&path)
            .map_err(|e| format!("the compiler did not write {}: {e}", path.display()))?;
        files.push((name.clone(), text));
    }
    Ok(files)
}

/// A directory of rule files and the rules last loaded from it.
pub struct RuleDir {
    dir: PathBuf,
    work: PathBuf,
    /// The files as they were when last loaded. Only used to see a change.
    loaded: BTreeMap<String, String>,
    rules: Rules,
}

impl RuleDir {
    pub fn open(dir: &Path, work: &Path) -> Result<Self> {
        let loaded = sources(dir)?;
        let rules = Rules::load(&compile_sources(dir, work, &loaded)?)?;
        Ok(Self {
            dir: dir.to_path_buf(),
            work: work.to_path_buf(),
            loaded,
            rules,
        })
    }

    pub fn rules(&mut self) -> &mut Rules {
        &mut self.rules
    }

    /// Reads the rule files again. If any changed, checks and loads the whole
    /// set and returns the names of the files that changed. If the new set
    /// has an error, the rules that were running stay.
    pub fn sync(&mut self) -> Result<Vec<String>> {
        let now = sources(&self.dir)?;
        if now == self.loaded {
            return Ok(Vec::new());
        }
        self.rules = Rules::load(&compile_sources(&self.dir, &self.work, &now)?)?;
        let mut changed: Vec<String> = (now.iter())
            .filter(|(name, text)| self.loaded.get(*name) != Some(text))
            .map(|(name, _)| name.clone())
            .chain(
                self.loaded
                    .keys()
                    .filter(|n| !now.contains_key(*n))
                    .cloned(),
            )
            .collect();
        changed.sort();
        self.loaded = now;
        Ok(changed)
    }
}
