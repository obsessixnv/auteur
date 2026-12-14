//! Standalone game folders. The engine is still the player, with a
//! fixed validated program and its own copy of the world's assets.
mod data;
mod runner;

use crate::{Args, play, story};
use kernel::Result;
use std::{
    collections::BTreeSet,
    fs,
    path::{Path, PathBuf},
};

fn once(args: &Args) -> Result<()> {
    let mut seen = BTreeSet::new();
    for (name, _) in &args.options {
        if !seen.insert(name) {
            return Err(format!("give --{name} only once").into());
        }
    }
    Ok(())
}

fn validate(args: &Args, has_rules: bool) -> Result<()> {
    let world = store::load(&args.file()?)?;
    crate::view_of(&world, args)?;
    args.render_mode()?;
    crate::size_of(args)?;
    if let Some(keys) = args.opt("keys") {
        play::Keys::parse(&fs::read_to_string(keys)?)?;
    }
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
    Ok(())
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
        "view", "size", "render",
    ])?;
    once(args)?;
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
    let mut first = None;
    for target in &runners {
        let dir = delivery.join(target.os);
        let assets = dir.join("data");
        let text = data::write(args, &assets)?;
        if first.as_ref().is_some_and(|earlier| earlier != &text) {
            return Err("game data changed between platform builds".into());
        }
        let boot = data::verify(&assets, &text)?;
        validate(&boot, program.has_rules())?;
        target.write(&dir, &program, &text)?;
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
pub(super) fn launch(manifest: &[u8], raw: &[String]) -> Result<()> {
    let dir = std::env::current_exe()?
        .parent()
        .ok_or("missing game directory")?
        .join("data");
    let mut game = data::verify(&dir, std::str::from_utf8(manifest)?)?;
    let request = Args::parse(raw)?;
    once(&request)?;
    if !request.positional.is_empty() {
        return Err("start the game with no arguments, or use --verify N --hashes FILE".into());
    }
    let film = request.opt("film").is_some();
    let check = request.opt("verify").is_some();
    if film {
        request.allow(&[
            "film", "out", "inputs", "hashes", "size", "render", "trace", "from",
        ])?;
    } else if check {
        request.allow(&["verify", "inputs", "hashes", "trace", "from"])?;
        game.options
            .retain(|(k, _)| !matches!(k.as_str(), "render" | "size"));
    } else {
        request.allow(&[
            "inputs", "for", "record", "audio", "pad", "trace", "from", "size", "render",
        ])?;
    }
    if film || check {
        game.options.retain(|(k, _)| k != "keys");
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
        play::play(&game)
    }
}
