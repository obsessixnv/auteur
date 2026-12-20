//! Standalone game folders. The engine is still the player, with a
//! fixed validated program and its own copy of the world's assets.
mod data;
mod runner;

use crate::{Args, levels::Manifest, play, story};
use kernel::Result;
use std::{
    fs,
    path::{Path, PathBuf},
};

fn validate(args: &Args, has_rules: bool) -> Result<runner::Features> {
    args.render_mode()?;
    crate::size_of(args)?;
    if let Some(path) = args.opt("cover") {
        store::panel::Atlas::cover(Path::new(path))
            .map_err(|e| format!("loading cover PNG {path}: {e}"))?;
    }
    let features = runner::Features {
        levels: args.opt("levels").is_some(),
        window_art: args.window_title()?.is_some() || args.opt("cover").is_some(),
        numbered_keys: match args.opt("keys") {
            Some(keys) => play::Keys::parse(&fs::read_to_string(keys)?)?.numbered(),
            None => false,
        },
    };
    if let Some(levels) = args.opt("levels") {
        // Check the actual delivery, including the files for later levels.
        for level in Manifest::load(&args.file()?, Path::new(levels))?.levels {
            crate::bounce::check(&level.world).map_err(|e| format!("level {}: {e}", level.name))?;
        }
        return Ok(features);
    }
    let world = store::load(&args.file()?)?;
    crate::bounce::check(&world)?;
    crate::view_of(&world, args)?;
    if let Some(file) = args.opt("timeline") {
        let track = store::timeline::Timeline::for_world(Path::new(file), &world)?;
        if track.has_intents() && !has_rules {
            return Err("character instructions need at least one game rule".into());
        }
    }
    if let Some(dialogue) = args.dialogue()? {
        let script = dialogue.load(&world.scene)?;
        script.install(&mut kernel::Kernel::new(&world.scene))?;
    }
    Ok(features)
}

struct Stage(PathBuf);
impl Drop for Stage {
    fn drop(&mut self) {
        // Only a directory created by this invocation is ever cleared.
        let _ = fs::remove_dir_all(&self.0);
    }
}

pub(super) fn game(args: &Args) -> Result<()> {
    args.allow(&[
        "out", "rules", "target", "linux", "windows", "keys", "timeline", "dialogue", "strings",
        "view", "size", "render", "levels", "cover", "title",
    ])?;
    args.unique()?;
    let levels = args.opt("levels").is_some();
    if levels {
        for key in ["timeline", "dialogue", "strings", "view"] {
            if args.opt(key).is_some() {
                return Err(format!("--{key} cannot be used with --levels").into());
            }
        }
    }
    args.file()?;
    let out = Path::new(args.req("out")?);
    let parent = out.parent().ok_or("choose a new output folder")?;
    if out.file_name().is_none() || out.symlink_metadata().is_ok() {
        return Err(format!("choose a new output folder, {} exists", out.display()).into());
    }
    let runners = runner::select(args)?;
    fs::create_dir_all(parent)?;
    let tmp = parent.join(format!(".auteur-build-{}", std::process::id()));
    fs::create_dir(&tmp).map_err(|e| format!("cannot create {}: {e}", tmp.display()))?;
    let work = Stage(tmp);
    let delivery = work.0.join("delivery");
    let program =
        script::package::freeze(args.opt("rules").map(Path::new), &work.0.join("compiler"))?;
    if levels && !program.has_rules() {
        return Err("--levels needs at least one game rule in --rules".into());
    }
    let mut first = None;
    for target in &runners {
        let dir = delivery.join(target.os);
        let assets = dir.join("data");
        let text = data::write(args, &assets)?;
        if first.as_ref().is_some_and(|earlier| earlier != &text) {
            return Err("game data changed between platform builds".into());
        }
        let boot = data::verify(&assets, &text)?;
        let features = validate(&boot, program.has_rules())?;
        target.write(&dir, &program, &text, features)?;
        first = Some(text);
    }
    if out.symlink_metadata().is_ok() {
        return Err("output folder already exists".into());
    }
    fs::rename(&delivery, out).map_err(|e| format!("cannot finish {}: {e}", out.display()))?;
    for target in runners {
        println!("built {}", out.join(target.os).display())
    }
    Ok(())
}

/// No caller-supplied path can switch to another world, program or
/// manifest. The same executable can replay a log or make a film.
pub(super) fn launch(manifest: &[u8], raw: &[String], started: std::time::Instant) -> Result<()> {
    let exe = std::env::current_exe()?;
    let dir = exe.parent().ok_or("missing game directory")?;
    let data = dir.join("data");
    let mut game = data::verify(&data, std::str::from_utf8(manifest)?)?;
    let request = Args::parse(raw)?;
    request.unique()?;
    if !request.positional.is_empty() {
        return Err("start the game with no arguments, or use --verify N --hashes FILE".into());
    }
    let film = request.opt("film").is_some();
    let check = request.opt("verify").is_some();
    let mut allowed = if film {
        vec![
            "film", "out", "inputs", "hashes", "size", "render", "trace", "from", "blood",
        ]
    } else if check {
        game.options
            .retain(|(k, _)| !matches!(k.as_str(), "render" | "size"));
        vec!["verify", "inputs", "hashes", "trace", "from"]
    } else {
        vec![
            "inputs", "for", "record", "hashes", "audio", "pad", "trace", "from", "size", "render",
            "pacing", "blood",
        ]
    };
    if !film && !check && request.opt("hashes").is_some() {
        for key in ["record", "hashes", "trace"] {
            let Some(name) = request.opt(key) else {
                continue;
            };
            let path = std::path::absolute(name)?;
            let parent = path.parent().ok_or("expected an output file")?;
            if parent.canonicalize()?.starts_with(data.canonicalize()?) {
                return Err(format!("keep --{key} outside the game's data folder").into());
            }
        }
    }
    if game.opt("levels").is_some() {
        allowed.push("progress");
        if let Some(save) = request.opt("progress") {
            // Even a new save below data would prevent the next launch.
            let file = std::path::absolute(save)?;
            let parent = file.parent().ok_or("--progress needs a file name")?;
            let folder = parent
                .canonicalize()
                .map_err(|e| format!("progress directory {}: {e}", parent.display()))?;
            if folder.starts_with(data.canonicalize()?) {
                return Err("keep --progress outside the game's data folder".into());
            }
        } else if !film && !check && request.opt("from").is_none() {
            // Seeking an original recording must leave the player's save alone.
            game.options
                .push(("progress".into(), data::string(&dir.join("progress.save"))?));
        }
    }
    request.allow(&allowed)?;
    if film || check {
        game.options
            .retain(|(k, _)| !matches!(k.as_str(), "keys" | "cover" | "title"));
    }
    for (mut key, value) in request.options {
        if key == "film" || key == "verify" {
            key = "ticks".into()
        }
        game.options.retain(|(k, _)| k != &key);
        game.options.push((key, value));
    }
    if film || check {
        story::present(&game, film)
    } else {
        play::play(&game, started)
    }
}
