//! From rule files in TypeScript to rules that run.

use crate::{API, Rules};
use kernel::Result;
use std::{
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

/// The rule files of a directory: its `.ts` files, and every file they take
/// in with `/// <reference path="..." />`, each once. By file name, with the
/// text; a file comes after the files it refers to.
fn sources(dir: &Path) -> Result<Vec<(String, String)>> {
    let mut names = Vec::new();
    let entries = std::fs::read_dir(dir)
        .map_err(|e| format!("cannot read rules in {}: {e}", dir.display()))?;
    for entry in entries {
        let path = entry?.path();
        let name = path.file_name().unwrap().to_string_lossy().to_string();
        if name.ends_with(".ts") && !name.ends_with(".d.ts") {
            names.push(path);
        }
    }
    names.sort();
    let mut out: Vec<(String, String)> = Vec::new();
    let mut seen: Vec<PathBuf> = Vec::new();
    for path in names {
        take_in(&path, &mut seen, &mut out)?;
    }
    Ok(out)
}

/// Adds a rule file and, before it, the files it refers to.
fn take_in(path: &Path, seen: &mut Vec<PathBuf>, out: &mut Vec<(String, String)>) -> Result<()> {
    let real = path
        .canonicalize()
        .map_err(|e| format!("cannot read {}: {e}", path.display()))?;
    if seen.contains(&real) {
        return Ok(());
    }
    seen.push(real.clone());
    let text = std::fs::read_to_string(&real)
        .map_err(|e| format!("cannot read {}: {e}", path.display()))?;
    for line in text.lines() {
        let Some(rest) = line.trim().strip_prefix("/// <reference path=\"") else {
            continue;
        };
        let Some((to, _)) = rest.split_once('"') else {
            continue;
        };
        let to = real.parent().unwrap().join(to);
        take_in(&to, seen, out).map_err(|e| format!("{}: reference: {e}", path.display()))?;
    }
    let name = real.file_name().unwrap().to_string_lossy().to_string();
    if out.iter().any(|(n, _)| *n == name) {
        return Err(format!(
            "two rule files are named {name}: give {} another name",
            path.display()
        )
        .into());
    }
    out.push((name, text));
    Ok(())
}

/// Checks the rule files of `dir` with TypeScript 7 and returns them as
/// JavaScript, `(file name, text)` in name order. `work` is a directory for
/// the compiler's output. Any type error fails the whole set.
pub fn compile(dir: &Path, work: &Path) -> Result<Vec<(String, String)>> {
    compile_sources(dir, work, &sources(dir)?)
}

// Native tsc treats a verbatim Windows path as a UNC name starting
// with "//?/". Only use a shorter spelling if it names the same workspace.
#[cfg(windows)]
fn compiler_workspace(work: &Path) -> Result<PathBuf> {
    use std::path::{Component, Prefix};

    let mut parts = work.components();
    let Some(Component::Prefix(prefix)) = parts.next() else {
        return Ok(work.to_owned());
    };
    let mut ordinary = match prefix.kind() {
        Prefix::VerbatimDisk(letter) => PathBuf::from(format!("{}:\\", char::from(letter))),
        Prefix::VerbatimUNC(server, share) => {
            let mut unc = std::ffi::OsString::from(r"\\");
            unc.push(server);
            unc.push(r"\");
            unc.push(share);
            PathBuf::from(unc)
        }
        _ => return Ok(work.to_owned()),
    };
    for part in parts {
        if let Component::Normal(name) = part {
            ordinary.push(name);
        }
    }
    if ordinary.canonicalize()? != work.canonicalize()? {
        return Err(format!("ambiguous TypeScript workspace: {}", work.display()).into());
    }
    Ok(ordinary)
}

fn compile_sources(
    dir: &Path,
    work: &Path,
    sources: &[(String, String)],
) -> Result<Vec<(String, String)>> {
    if sources.is_empty() {
        return Ok(Vec::new());
    }
    let _ = std::fs::remove_dir_all(work);
    std::fs::create_dir_all(work).map_err(|e| format!("{}: {e}", work.display()))?;

    #[cfg(windows)]
    let work = &compiler_workspace(work)?;

    // The compiler is given copies, side by side in one directory, so that
    // files taken in from elsewhere are compiled like the others. A reference
    // line is blanked in the copy: every file is named to the compiler here.
    let copies = work.join("ts");
    std::fs::create_dir_all(&copies).map_err(|e| format!("{}: {e}", copies.display()))?;
    let api = copies.join("engine.d.ts");
    std::fs::write(&api, API).map_err(|e| format!("{}: {e}", api.display()))?;
    for (name, text) in sources {
        let lines: Vec<&str> = (text.lines())
            .map(|l| match l.trim().starts_with("/// <reference path=") {
                true => "",
                false => l,
            })
            .collect();
        let copy = copies.join(name);
        std::fs::write(&copy, lines.join("\n")).map_err(|e| format!("{}: {e}", copy.display()))?;
    }
    let out = work.join("js");
    let compiler = tsc(dir)?;
    crate::standard_library::write(&compiler, work)?;
    let mut command = Command::new(compiler);
    command.arg(work.join("standard.d.ts"));
    command.arg(&api);
    command.args(sources.iter().map(|(name, _)| copies.join(name)));
    command.args(["--outDir".as_ref(), out.as_os_str()]);
    // The target is ES2015 for one reason: it has no `**` operator, so the
    // compiler writes `a ** b` as `Math.pow(a, b)`, and `Math.pow` is the
    // host's (decision 0006). Newer syntax is rewritten too, which costs a
    // little speed in rules that use it.
    command.args([
        "--target",
        "es2015",
        "--noLib",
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
        // The messages name the copies; say the directory the author knows.
        let text = format!("{}{}", errors, String::from_utf8_lossy(&done.stderr));
        let shown = format!("{}{}", dir.display(), std::path::MAIN_SEPARATOR);
        let copy_unix = format!("{}/", copies.display()).replace('\\', "/");
        let copy_native = format!("{}{}", copies.display(), std::path::MAIN_SEPARATOR);
        return Err(text
            .replace(&copy_native, &shown)
            .replace(&copy_unix, &shown)
            .trim()
            .into());
    }
    let mut files = Vec::new();
    for (name, _) in sources {
        let js = name.strip_suffix(".ts").unwrap().to_string() + ".js";
        let path = out.join(&js);
        let text = std::fs::read_to_string(&path)
            .map_err(|e| format!("the compiler did not write {}: {e}", path.display()))?;
        files.push((name.clone(), text));
    }
    Ok(files)
}

/// A short-lived workspace for one compile, including a failed live reload.
/// Never clear a path left by another process, even after PID reuse.
struct Scratch(PathBuf);

impl Scratch {
    fn new() -> Result<Self> {
        use std::sync::atomic::{AtomicU64, Ordering};
        static NEXT: AtomicU64 = AtomicU64::new(0);
        let mut builder = std::fs::DirBuilder::new();
        #[cfg(unix)]
        {
            use std::os::unix::fs::DirBuilderExt;
            builder.mode(0o700);
        }
        loop {
            let serial = NEXT.fetch_add(1, Ordering::Relaxed);
            let dir =
                std::env::temp_dir().join(format!("eng-rules-{}-{serial}", std::process::id()));
            match builder.create(&dir) {
                Ok(()) => return Ok(Self(dir)),
                Err(e) if e.kind() == std::io::ErrorKind::AlreadyExists => continue,
                Err(e) => return Err(format!("{}: {e}", dir.display()).into()),
            }
        }
    }
}

impl Drop for Scratch {
    fn drop(&mut self) {
        if let Err(e) = std::fs::remove_dir_all(&self.0) {
            eprintln!("cannot remove compiler output {}: {e}", self.0.display());
        }
    }
}

fn load(dir: &Path, work: Option<&Path>, sources: &[(String, String)]) -> Result<Rules> {
    let scratch;
    let work = match work {
        Some(path) => path,
        None => {
            scratch = Scratch::new()?;
            &scratch.0.join("compile")
        }
    };
    Rules::load(&compile_sources(dir, work, sources)?)
}

/// An immutable, checked program for independent simulations. Neither a
/// live V8 context nor a directory watcher is shared between trials.
pub struct CompiledRules {
    files: Vec<(String, String)>,
    bindings: String,
}

impl CompiledRules {
    pub fn from_directory(dir: &Path) -> Result<Self> {
        let scratch = Scratch::new()?;
        let files = compile(dir, &scratch.0.join("compile"))?;
        let bindings = crate::check::bindings(&files)?;
        Ok(Self { files, bindings })
    }

    pub fn instantiate(&self) -> Result<RuleDir> {
        Ok(RuleDir::embedded(Rules::checked(
            &self.files,
            &self.bindings,
        )?))
    }
}

struct Project {
    dir: PathBuf,
    work: Option<PathBuf>,
    /// The files as they were when last loaded. Only used to see a change.
    loaded: Vec<(String, String)>,
}

/// A set of rules, optionally backed by an editable directory.
pub struct RuleDir {
    project: Option<Project>,
    rules: Rules,
}

impl RuleDir {
    pub fn open(dir: &Path, work: &Path) -> Result<Self> {
        Self::open_with(dir, Some(work))
    }

    /// Check and load rules without keeping compiler output on disk.
    pub fn temporary(dir: &Path) -> Result<Self> {
        Self::open_with(dir, None)
    }

    fn open_with(dir: &Path, work: Option<&Path>) -> Result<Self> {
        let loaded = sources(dir)?;
        let rules = load(dir, work, &loaded)?;
        Ok(Self {
            project: Some(Project {
                dir: dir.to_path_buf(),
                work: work.map(Path::to_path_buf),
                loaded,
            }),
            rules,
        })
    }

    pub(super) fn embedded(rules: Rules) -> Self {
        Self {
            project: None,
            rules,
        }
    }

    pub fn rules(&mut self) -> &mut Rules {
        &mut self.rules
    }

    /// Reads the rule files again. If any changed, checks and loads the whole
    /// set and returns the names of the files that changed. If the new set
    /// has an error, the rules that were running stay.
    pub fn sync(&mut self) -> Result<Vec<String>> {
        if let Some((new, changed)) = self.prepare()? {
            *self = new;
            return Ok(changed);
        }
        Ok(Vec::new())
    }

    /// Check a candidate set without replacing the active rules. A session
    /// installs it only when the world file was accepted in the same sync.
    pub fn prepare(&self) -> Result<Option<(Self, Vec<String>)>> {
        let Some(project) = &self.project else {
            return Ok(None);
        };
        let now = sources(&project.dir)?;
        if now == project.loaded {
            return Ok(None);
        }
        let rules = load(&project.dir, project.work.as_deref(), &now)?;
        let old = |name: &str| project.loaded.iter().find(|(n, _)| n == name);
        let mut changed: Vec<String> = (now.iter())
            .filter(|(name, text)| old(name).map(|(_, t)| t) != Some(text))
            .map(|(name, _)| name.clone())
            .chain(
                (project.loaded.iter())
                    .filter(|(n, _)| !now.iter().any(|(m, _)| m == n))
                    .map(|(n, _)| n.clone()),
            )
            .collect();
        changed.sort();
        Ok(Some((
            Self {
                project: Some(Project {
                    dir: project.dir.clone(),
                    work: project.work.clone(),
                    loaded: now,
                }),
                rules,
            },
            changed,
        )))
    }
}
