//! Files needed to open one packaged world. Collect the reads made by
//! the normal importer, so embedded resources, shared textures and new
//! asset formats have exactly the same meaning at build and play time.
use kernel::Result;
mod schedule;
use std::{
    cell::RefCell,
    collections::{BTreeMap, BTreeSet},
    fs,
    io::ErrorKind,
    path::{Component, Path, PathBuf},
    sync::{Arc, Mutex, Weak},
    thread,
};

// Loading a world is synchronous. Scope the collector to that one load,
// even on failure. Other threads can load or package worlds independently.
thread_local! {
    static IMPORT: RefCell<Option<Inventory>> = const { RefCell::new(None) };
}

struct Scope;
impl Drop for Scope {
    fn drop(&mut self) {
        IMPORT.take();
    }
}

struct Inventory {
    root: PathBuf,
    names: BTreeSet<PathBuf>,
    model_files: Option<Vec<PathBuf>>,
}

/// One pass through a set of packaged worlds. Only the caller of
/// `campaign` owns the pass. No editor reload can retrieve a previous mesh.
pub struct Campaign {
    models: BTreeMap<(PathBuf, String, bool), Imported>,
    panel: Weak<crate::panel::Atlas>,
}

struct Imported {
    model: Arc<crate::model::Model>,
    files: Vec<PathBuf>,
}

/// Share checked static models and exact PNG decodes until this read ends.
pub fn campaign<T>(read: impl FnOnce(&mut Campaign) -> T) -> T {
    crate::model::sharing_textures(|| {
        read(&mut Campaign {
            models: BTreeMap::new(),
            panel: Weak::new(),
        })
    })
}

// This world's speculative work is committed only at the corresponding
// authored reference. Errors still surface in stable owner order.
#[derive(Default)]
pub(crate) struct Prepared(BTreeMap<(String, bool), Result<Imported>>);

impl Campaign {
    /// Each world still has its own complete inventory, including shared files.
    pub fn load_with_files(&mut self, path: &Path) -> Result<(crate::World, Vec<PathBuf>)> {
        let (mut world, files) = load(path, Some(self))?;
        if let Some(panel) = &mut world.lighting.atlas {
            // Mesh imports can evict a panel from the bounded PNG table.
            // Still load and check every file. An earlier world may own
            // the same sheet even after we have discarded its PNG key.
            if let Some(previous) = self.panel.upgrade()
                && previous.revision == panel.revision
                && previous == *panel
            {
                *panel = previous;
            }
            self.panel = Arc::downgrade(panel);
        }
        Ok((world, files))
    }
}

impl Prepared {
    pub(crate) fn gather<'a>(
        campaign: Option<&Campaign>,
        dir: &Path,
        references: impl Iterator<Item = (&'a str, bool)>,
        read: impl Fn(&str, bool) -> Result<Arc<crate::model::Model>> + Sync,
    ) -> Prepared {
        // A standalone editor read uses the local importer. A campaign
        // must collect a separate inventory on each worker below. Keep
        // single-package inventory collection on its original thread.
        if IMPORT.with_borrow(Option::is_some) != campaign.is_some() {
            return Prepared::default();
        }
        let mut seen = BTreeSet::new();
        let jobs: Vec<_> = references
            .filter(|&(file, fit)| {
                seen.insert((file, fit))
                    && campaign.is_none_or(|batch| {
                        !batch
                            .models
                            .contains_key(&(dir.to_owned(), file.to_owned(), fit))
                    })
            })
            .collect();
        if jobs.len() < 8 {
            return Prepared::default();
        }
        // Large imports have enough independent meshes to amortise
        // extra readers. Keep the smaller working set for ordinary rooms.
        let large = jobs.len() >= 128;
        let cap = if jobs.len() >= schedule::CAMPAIGN {
            12
        } else if large {
            8
        } else {
            4
        };
        let workers = thread::available_parallelism().map_or(1, |n| n.get().min(cap));
        let Some(decodes) = crate::model::Decodes::current().filter(|_| workers > 1) else {
            return Prepared::default();
        };

        let mut jobs = jobs.into_iter().enumerate().collect::<Vec<_>>();
        if large {
            // A single chamber can already exceed the compressed PNG
            // budget. Schedule by shared stock before advancing a district.
            schedule::group(dir, &mut jobs);
        } else {
            // In smaller rooms interleave blocks to decode distinct maps
            // concurrently. Both queues are consumed from the back.
            let chunk = jobs.len().div_ceil(workers);
            jobs.sort_unstable_by_key(|&(i, _)| std::cmp::Reverse((i % chunk, i)));
        }
        let jobs = Mutex::new(jobs);
        let done = Mutex::new(Prepared::default());
        let packaging = campaign.is_some();
        let work = || {
            decodes.enter(|| {
                loop {
                    let Some((ordinal, (file, fit))) = jobs.lock().unwrap().pop() else {
                        break;
                    };
                    if packaging {
                        // Asset reads use the normal package gate on this thread.
                        // Keep its inventory separate from every other mesh.
                        IMPORT.set(Some(Inventory {
                            root: dir.to_owned(),
                            names: BTreeSet::new(),
                            model_files: None,
                        }));
                    }
                    let _scope = Scope;
                    let result = read(file, fit).map(|model| Imported {
                        model,
                        files: if packaging {
                            IMPORT.take().unwrap().names.into_iter().collect()
                        } else {
                            Vec::new()
                        },
                    });
                    if result.is_err() {
                        // Earlier owners may still be queued. Complete those
                        // so the parser can report the same first failure.
                        jobs.lock().unwrap().retain(|(i, _)| *i < ordinal);
                    }
                    done.lock()
                        .unwrap()
                        .0
                        .insert((file.to_owned(), fit), result);
                }
            });
        };
        thread::scope(|scope| {
            for _ in 0..workers {
                if thread::Builder::new().spawn_scoped(scope, work).is_err() {
                    // Any unclaimed work falls back to the synchronous reader.
                    break;
                }
            }
        });
        done.into_inner().unwrap()
    }

    pub(crate) fn local_model(
        &mut self,
        key: &(String, bool),
    ) -> Option<Result<Arc<crate::model::Model>>> {
        self.0
            .remove(key)
            .map(|result| result.map(|imported| imported.model))
    }
}

impl Campaign {
    pub(crate) fn model(
        &mut self,
        prepared: &mut Prepared,
        dir: &Path,
        file: &str,
        fit: bool,
        read: impl FnOnce() -> Result<Arc<crate::model::Model>>,
    ) -> Result<Arc<crate::model::Model>> {
        // Keep the author's exact spelling. Two sibling folders can each
        // have a flag.gltf, and a fitted collider moves its mesh origin.
        let key = (dir.to_path_buf(), file.to_owned(), fit);
        if let Some(result) = prepared.0.remove(&(file.to_owned(), fit)) {
            self.models.insert(key.clone(), result?);
        }
        if let Some(imported) = self.models.get(&key) {
            for name in &imported.files {
                asset(dir, name)?;
            }
            return Ok(imported.model.clone());
        }

        // Record even reads that were already made for another mesh.
        // On error the enclosing world drops its entire inventory.
        IMPORT.with_borrow_mut(|list| list.as_mut().unwrap().model_files = Some(Vec::new()));
        let model = read()?;
        let files =
            IMPORT.with_borrow_mut(|list| list.as_mut().unwrap().model_files.take().unwrap());
        self.models.insert(
            key,
            Imported {
                model: model.clone(),
                files,
            },
        );
        Ok(model)
    }
}

fn linked(meta: &fs::Metadata) -> bool {
    #[cfg(windows)]
    {
        use std::os::windows::fs::MetadataExt;
        // Reject junctions and other reparse points as well as symlinks.
        meta.file_attributes() & 0x400 != 0
    }
    #[cfg(not(windows))]
    meta.is_symlink()
}

impl Inventory {
    fn add(&mut self, name: &Path, optional: bool) -> Result<()> {
        let mut relative = PathBuf::new();
        let mut parts = name.components().peekable();
        while let Some(part) = parts.next() {
            if part == Component::CurDir {
                continue;
            }
            let Component::Normal(word) = part else {
                return Err(
                    format!("expected a local package path, got {}", name.display()).into(),
                );
            };
            let word = word.to_str().ok_or("package paths must be UTF-8")?;
            if word.contains([':', '\\']) || word.chars().any(char::is_control) {
                return Err(format!("invalid package path {}", name.display()).into());
            }
            relative.push(word);
            let path = self.root.join(&relative);
            let last = parts.peek().is_none();
            let meta = match fs::symlink_metadata(&path) {
                Ok(m) => m,
                Err(e) if last && optional && e.kind() == ErrorKind::NotFound => return Ok(()),
                Err(e) => return Err(format!("cannot package {}: {e}", path.display()).into()),
            };
            if linked(&meta) {
                return Err(format!("package path {} crosses a link", path.display()).into());
            }
            if (last && !meta.is_file()) || (!last && !meta.is_dir()) {
                return Err(format!("expected a regular file at {}", name.display()).into());
            }
        }
        if relative.as_os_str().is_empty() {
            return Err("empty package path".into());
        }
        if let Some(files) = &mut self.model_files {
            files.push(relative.clone());
        }
        self.names.insert(relative);
        Ok(())
    }
}

pub(crate) fn asset(dir: &Path, name: &Path) -> Result<()> {
    IMPORT.with_borrow_mut(|current| {
        if let Some(list) = current {
            if dir != list.root {
                return Err("asset base changed during package import".into());
            }
            list.add(name, false)?;
        }
        Ok(())
    })
}

/// Validate a world and return its sorted, unique files relative to its
/// parent directory. Includes the source and its director file if present.
/// The caller supplies any separate input, dialogue and timeline files.
pub fn files(path: &Path) -> Result<Vec<PathBuf>> {
    load_with_files(path).map(|(_, names)| names)
}

/// Keep the validated world together with the inventory collected during
/// that same import. Campaigns can use it without reopening every asset.
pub fn load_with_files(path: &Path) -> Result<(crate::World, Vec<PathBuf>)> {
    load(path, None)
}

fn load(path: &Path, campaign: Option<&mut Campaign>) -> Result<(crate::World, Vec<PathBuf>)> {
    if path.extension().is_none_or(|ext| ext != "world") {
        return Err("a game build needs a .world file".into());
    }
    let mut list = Inventory {
        root: path.parent().ok_or("missing world directory")?.to_owned(),
        names: BTreeSet::new(),
        model_files: None,
    };
    let name = Path::new(path.file_name().ok_or("missing world filename")?);
    list.add(name, false)?;
    list.add(&crate::director_path(name), true)?;
    if IMPORT.with_borrow(Option::is_some) {
        return Err("nested package import".into());
    }
    IMPORT.set(Some(list));
    let _scope = Scope;
    let world = crate::load_in(path, campaign)?;
    // Windows splits backslashes into components. A Linux player would
    // instead read them literally in the original, unchanged world file.
    // Only check authored names. Derived buffer paths use native separators.
    let sources = world
        .sounds
        .values()
        .map(|s| &s.file)
        .chain(world.lighting.horizon.iter().map(|h| &h.file))
        .chain(
            world
                .lighting
                .horizon
                .iter()
                .filter_map(|h| h.detail.as_ref().map(|d| &d.file)),
        )
        .chain(world.lighting.irradiance.iter().map(|g| &g.file))
        .chain(world.lighting.atlas.iter().map(|a| &a.file))
        .chain(world.lighting.projections.iter().map(|a| &a.file))
        .chain(world.lighting.decal_sheet.iter().map(|a| &a.file))
        .chain(world.lighting.mounts.values().map(|m| &m.model.file))
        .chain(world.models.values().map(|m| &m.file))
        .chain(world.deforms.values().map(|b| &b.asset.mesh.file))
        .chain(world.rigs.values().map(|r| &r.mesh.file));
    for name in sources {
        if name.contains('\\') {
            return Err(format!("invalid package path {name}, use / between folders").into());
        }
    }
    Ok((world, IMPORT.take().unwrap().names.into_iter().collect()))
}
