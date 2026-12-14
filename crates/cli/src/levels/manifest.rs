//! Resolve a complete level graph before the first tick. Declaration order
//! gives stable indices. Both a build and ordinary play load every branch.
use kernel::{Kernel, Result};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs,
    path::{Component, Path, PathBuf},
};
use store::{World, dialogue::Dialogue, sound::Sounds, timeline::Timeline};

#[cfg(test)]
mod tests;

#[derive(Debug)]
pub(crate) struct Manifest {
    pub levels: Vec<Level>,
    pub carry: Vec<String>,
    pub sounds: Sounds,
    files: BTreeSet<PathBuf>,
}

#[derive(Debug)]
pub(crate) struct Level {
    pub name: String,
    pub path: PathBuf,
    pub world: World,
    pub view: u64,
    pub timeline: Option<Timeline>,
    pub dialogue: Option<Dialogue>,
    pub checkpoints: Vec<String>,
    pub exits: Vec<(String, usize)>,
}

fn plain(path: &Path, directory: bool) -> Result<()> {
    let meta = path
        .symlink_metadata()
        .map_err(|e| format!("{}: {e}", path.display()))?;
    #[cfg(windows)]
    let linked = {
        use std::os::windows::fs::MetadataExt;
        // A junction is a reparse point too.
        meta.file_attributes() & 0x400 != 0
    };
    #[cfg(not(windows))]
    let linked = meta.is_symlink();
    if linked {
        return Err(format!("level path {} crosses a link", path.display()).into());
    }
    if (directory && !meta.is_dir()) || (!directory && !meta.is_file()) {
        return Err(format!("expected a plain game file or folder at {}", path.display()).into());
    }
    Ok(())
}

fn parent(path: &Path) -> Result<PathBuf> {
    // file_name() would silently strip a trailing slash or "/.".
    if path.to_string_lossy().ends_with(['/', '\\', '.']) {
        return Err(format!("expected a file path, got {}", path.display()).into());
    }
    let dir = path.parent().ok_or("missing game directory")?;
    let dir = if dir.as_os_str().is_empty() {
        Path::new(".")
    } else {
        dir
    };
    plain(dir, true)?;
    Ok(dir.canonicalize()?)
}

// Check every component before asking the world or story reader to open
// anything. Slash is the authored separator on both build hosts.
fn local(root: &Path, name: &Path, extension: &str) -> Result<PathBuf> {
    let invalid = || format!("expected a local .{extension} path, got {}", name.display());
    let text = name.to_str().ok_or_else(invalid)?;
    if name.extension().is_none_or(|s| s != extension)
        || text.ends_with(['/', '.'])
        || text.contains([':', '\\'])
        || text.chars().any(char::is_control)
    {
        return Err(invalid().into());
    }
    let mut relative = PathBuf::new();
    let mut parts = name.components().peekable();
    while let Some(part) = parts.next() {
        if part == Component::CurDir {
            continue;
        }
        let Component::Normal(word) = part else {
            return Err(invalid().into());
        };
        relative.push(word);
        plain(&root.join(&relative), parts.peek().is_some())?;
    }
    Ok(relative)
}

impl Manifest {
    pub fn load(world_path: &Path, levels_path: &Path) -> Result<Self> {
        let root = parent(world_path)?;
        if root != parent(levels_path)? {
            return Err("the starting .world and .levels must be in the same folder".into());
        }
        let first = Path::new(world_path.file_name().ok_or("missing world filename")?);
        let file = Path::new(levels_path.file_name().ok_or("missing levels filename")?);
        let file = local(&root, file, "levels")?;
        let text = fs::read_to_string(root.join(&file))
            .map_err(|e| format!("{}: {e}", levels_path.display()))?;
        let mut manifest = Self {
            levels: Vec::new(),
            carry: Vec::new(),
            sounds: Sounds::new(),
            files: BTreeSet::from([file]),
        };
        manifest
            .parse(&root, first, &text)
            .map_err(|e| format!("{}: {e}", levels_path.display()))?;
        Ok(manifest)
    }

    /// The same paths relative to the starting world in source and delivery.
    pub fn files(&self) -> Result<Vec<PathBuf>> {
        Ok(self.files.iter().cloned().collect())
    }

    fn parse(&mut self, root: &Path, first: &Path, text: &str) -> Result<()> {
        let mut rows = text.trim_end().lines();
        if let Some(marker) = rows.next_back()
            && marker.trim() != "levels.complete"
        {
            return Err("expected `levels.complete` on the last line".into());
        }
        let mut lines = rows
            .enumerate()
            .filter_map(|(i, line)| {
                let line = line.trim();
                (!line.is_empty() && !line.starts_with('#')).then_some((i + 1, line))
            })
            .peekable();
        let (n, header) = lines.next().ok_or("line 1: expected `levels 1`")?;
        if header.split_whitespace().ne(["levels", "1"]) {
            return Err(format!("line {n}: expected `levels 1`").into());
        }

        let mut ids = BTreeMap::new();
        let mut worlds = BTreeMap::<PathBuf, usize>::new();
        while let Some((n, line)) =
            lines.next_if(|(_, line)| line.split_whitespace().next() == Some("level"))
        {
            let fields: Vec<_> = line.split_whitespace().collect();
            let ["level", name, path] = fields[..] else {
                return Err(format!("line {n}: expected `level NAME FILE.world`").into());
            };
            if !kernel::is_name(name)
                || name.starts_with('_')
                || name.ends_with('_')
                || name.contains("__")
            {
                return Err(
                    format!("line {n}: invalid level name `{name}`, use lower snake_case").into(),
                );
            }
            if ids.insert(name, self.levels.len()).is_some() {
                return Err(format!("line {n}: duplicate level `{name}`").into());
            }
            let file =
                local(root, Path::new(path), "world").map_err(|e| format!("line {n}: {e}"))?;
            if self.levels.is_empty() && file != first {
                return Err(format!("line {n}: first level must be {}", first.display()).into());
            }
            let source = root.join(&file);
            let world = if let Some(&i) = worlds.get(&file) {
                self.levels[i].world.clone()
            } else {
                // The normal package importer checks the director, buffers,
                // maps and sounds relative to this particular world's folder.
                let dir = file.parent().ok_or("missing world directory")?;
                let assets =
                    store::package::files(&source).map_err(|e| format!("line {n}: {e}"))?;
                self.files
                    .extend(assets.into_iter().map(|name| dir.join(name)));
                worlds.insert(file, self.levels.len());
                store::load(&source)?
            };
            // Notes can still be ringing after a cut. A sound name must
            // keep the same sample on the shared playback clock.
            for (key, clip) in &world.sounds {
                if let Some(other) = self.sounds.insert(key.clone(), clip.clone())
                    && other.revision != clip.revision
                {
                    return Err(format!(
                        "line {n}: different sounds share the name {key} across levels"
                    )
                    .into());
                }
            }
            let view = world
                .scene
                .views
                .first()
                .ok_or_else(|| format!("line {n}: level `{name}` has no view"))?
                .id;
            self.levels.push(Level {
                name: name.into(),
                path: source,
                world,
                view,
                timeline: None,
                dialogue: None,
                checkpoints: Vec::new(),
                exits: Vec::new(),
            });
        }
        if self.levels.is_empty() {
            return Err("expected at least one `level NAME FILE.world`".into());
        }

        self.configure(root, &ids, lines)?;
        self.reachable()
    }

    fn configure<'a>(
        &mut self,
        root: &Path,
        ids: &BTreeMap<&str, usize>,
        lines: impl Iterator<Item = (usize, &'a str)>,
    ) -> Result<()> {
        let mut views = BTreeSet::new();
        let mut flags = BTreeSet::new();
        let mut carried = BTreeSet::new();
        for (n, line) in lines {
            let id = |name: &str| {
                ids.get(name)
                    .copied()
                    .ok_or_else(|| format!("line {n}: unknown level `{name}`"))
            };
            let fields: Vec<_> = line.split_whitespace().collect();
            match fields[..] {
                ["carry", value] => {
                    if !carried.insert(value) {
                        return Err(format!("line {n}: duplicate carry `{value}`").into());
                    }
                    for level in &self.levels {
                        if !level.world.scene.values.contains_key(value) {
                            return Err(format!(
                                "line {n}: level `{}` has no value `{value}` to carry",
                                level.name
                            )
                            .into());
                        }
                    }
                    self.carry.push(value.into());
                }
                ["exit", name, flag, _] | ["checkpoint", name, flag] => {
                    let level = &mut self.levels[id(name)?];
                    if !flags.insert((name, flag)) {
                        return Err(
                            format!("line {n}: duplicate flag `{flag}` in level `{name}`").into(),
                        );
                    }
                    if level.world.scene.values.get(flag) != Some(&0.) {
                        return Err(format!(
                            "line {n}: level `{name}` must declare `value.{flag} 0`"
                        )
                        .into());
                    }
                    if let Some(next) = fields.get(3) {
                        level.exits.push((flag.into(), id(next)?));
                    } else {
                        level.checkpoints.push(flag.into());
                    }
                }
                ["view", name, value] => {
                    let level = &mut self.levels[id(name)?];
                    if !views.insert(name) {
                        return Err(format!("line {n}: duplicate view for level `{name}`").into());
                    }
                    let view = value
                        .parse::<u64>()
                        .map_err(|_| format!("line {n}: invalid view ID `{value}`"))?;
                    if !level.world.scene.views.iter().any(|v| v.id == view) {
                        return Err(format!("line {n}: level `{name}` has no view {view}").into());
                    }
                    level.view = view;
                }
                ["timeline" | "dialogue", name, file] => {
                    self.story(root, id(name)?, fields[0], file)
                        .map_err(|e| format!("line {n}: {e}"))?;
                }
                ["level", ..] => return Err(format!("line {n}: declare all levels first").into()),
                _ => {
                    return Err(
                        format!("line {n}: unknown or malformed levels record `{line}`").into(),
                    );
                }
            }
        }
        for (name, flag) in flags {
            if carried.contains(flag) {
                return Err(format!("cannot carry flag `{flag}` used by level `{name}`").into());
            }
        }
        Ok(())
    }

    fn story(&mut self, root: &Path, index: usize, kind: &str, file: &str) -> Result<()> {
        let level = &mut self.levels[index];
        let dialogue = kind == "dialogue";
        if (dialogue && level.dialogue.is_some()) || (!dialogue && level.timeline.is_some()) {
            return Err(format!("duplicate {kind} for level `{}`", level.name).into());
        }
        let relative = local(root, Path::new(file), kind)?;
        let path = root.join(&relative);
        if dialogue
            || fs::read_to_string(&path)
                .map_err(|e| format!("{}: {e}", path.display()))?
                .lines()
                .any(|line| line.split_whitespace().next() == Some("subtitle"))
        {
            let strings = relative.with_extension("strings");
            plain(&root.join(&strings), false)?;
            self.files.insert(strings);
        }
        self.files.insert(relative);
        if dialogue {
            let script = Dialogue::load(&path, None, &level.world.scene)?;
            script.install(&mut Kernel::new(&level.world.scene))?;
            level.dialogue = Some(script);
        } else {
            let timeline = Timeline::for_world(&path, &level.world)?;
            timeline.view(0, &level.world.scene)?;
            level.timeline = Some(timeline);
        }
        Ok(())
    }

    fn reachable(&self) -> Result<()> {
        let mut seen = vec![false; self.levels.len()];
        let mut pending = vec![0];
        while let Some(i) = pending.pop() {
            if !std::mem::replace(&mut seen[i], true) {
                pending.extend(self.levels[i].exits.iter().map(|&(_, next)| next));
            }
        }
        if let Some(i) = seen.iter().position(|v| !v) {
            return Err(format!(
                "level `{}` is unreachable from `{}`",
                self.levels[i].name, self.levels[0].name
            )
            .into());
        }
        Ok(())
    }
}
