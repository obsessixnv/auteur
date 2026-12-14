use super::Journey;
use crate::{Args, highlight::soundtrack, mix::Cameras};
use kernel::Result;
use std::{fmt::Write as _, fs, path::Path, sync::Arc};
use store::sound::{Clip, Sounds};

// Keep the cue sequence intact. In particular, a muted music cue must
// still replace a previous loop and keep its phase on later gain changes.
fn muted(bank: &Sounds, name: &str) -> Result<Sounds> {
    let source = bank
        .get(name)
        .ok_or_else(|| format!("unknown sound {name}"))?;
    let mut copy = bank.clone();
    copy.insert(
        name.to_owned(),
        Arc::new(Clip {
            file: source.file.clone(),
            revision: source.revision,
            channels: source.channels,
            rate: source.rate,
            samples: vec![0; source.samples.len()],
        }),
    );
    Ok(copy)
}

pub(crate) fn present(args: &Args, draw: bool) -> Result<()> {
    let mut allowed = vec![
        "levels", "progress", "inputs", "rules", "ticks", "from", "trace", "hashes",
    ];
    if draw {
        allowed.extend(["size", "render", "out"]);
    } else {
        args.req("hashes")?;
        allowed.extend(["details", "requests", "mix", "without"]);
        if let Some(mode) = args.opt("details") {
            args.req("trace")?;
            if !matches!(mode, "full" | "interface" | "spatial" | "story") {
                return Err("use --details full, interface, spatial or story with --trace".into());
            }
        }
    }
    args.allow(&allowed)?;
    let mix = args.opt("mix").map(Path::new);
    if args.opt("without").is_some() && mix.is_none() {
        return Err("--without requires --mix".into());
    }
    if mix.is_some() && args.num("ticks")? >= 36_000 {
        return Err("--mix supports at most 36000 frames including the initial state".into());
    }
    let (mut game, mut sounds) = Journey::open(args)?;
    let end = game.end(args.num("ticks")?)?;
    let observe = args
        .opt("requests")
        .map(|_| args.num("requests"))
        .transpose()?;
    if let Some(tick) = observe
        && (tick <= game.first || tick > end)
    {
        return Err("--requests needs a picture after the initial state and within the run".into());
    }
    let without = args
        .opt("without")
        .map(|name| muted(&game.sounds, name))
        .transpose()?;
    if let Some(dir) = mix {
        fs::create_dir(dir)
            .map_err(|e| format!("cannot create mix directory {}: {e}", dir.display()))?;
    }
    let mut film = if draw {
        Some(
            render::Film::with_mode(
                Path::new(args.req("out")?),
                crate::size_of(args)?,
                args.render_mode()?,
            )?
            .ok_or("this machine cannot draw: no film was made")?
            .recording(),
        )
    } else {
        None
    };
    let mut cameras = Cameras::default();
    let mut hashes = String::new();
    for tick in game.first..=end {
        let at = if tick == game.first {
            sounds.partition_point(|c| c.tick < tick)
        } else {
            let at = sounds.len();
            let observed = if Some(tick) == observe {
                // Capture the source stage before a possible exit or restart.
                game.session
                    .rules
                    .as_mut()
                    .ok_or("missing campaign rules")?
                    .rules()
                    .observe_next();
                Some((game.level().name.clone(), game.local()))
            } else {
                None
            };
            sounds.extend(game.advance(game.input())?);
            if let Some((stage, local)) = observed {
                let groups = game
                    .session
                    .rules
                    .as_mut()
                    .ok_or("missing campaign rules")?
                    .rules()
                    .take_requests()
                    .ok_or("missing rule observations")?;
                println!("requests {tick} {stage} {local} {}", groups.len());
                for group in groups {
                    println!(
                        "issuer {} {}",
                        kernel::interface::encode(&group.name),
                        group.commands.len()
                    );
                    for request in group.commands {
                        println!("request {request}");
                    }
                }
            }
            at
        };
        for sound in &sounds[at..] {
            println!("{sound}");
        }
        writeln!(hashes, "{tick} {:016x}", game.hash)?;
        if draw || mix.is_some() {
            let view = game.view()?;
            cameras.see(tick, &view);
            let Some(film) = &mut film else { continue };
            let bodies = game.session.kernel.bodies();
            let world = &game.level().world;
            let panel = game.panel();
            let looks = render::Looks::from(world)
                .with_subtitle(game.subtitle())
                .with_dialogue(panel.as_ref());
            film.shot_at(
                tick,
                game.local(),
                game.session.kernel.structure(),
                &bodies,
                &view,
                &world.labels,
                looks,
            )?;
        }
    }
    let film = film.map(|recording| recording.finish()).transpose()?;
    if let Some(path) = args.opt("hashes") {
        crate::write_file(path, &hashes)?;
    }
    let track = |dir: &Path, bank: &Sounds| {
        soundtrack::timeline(dir, &sounds, bank, game.first, end, &cameras)
    };
    if let Some(film) = film {
        let audio = track(Path::new(args.req("out")?), &game.sounds)?;
        crate::write_movie(&film, audio.as_deref())?;
    } else if let Some(dir) = mix {
        track(dir, &game.sounds)?;
        if let Some(bank) = without {
            let muted_dir = dir.join("without");
            fs::create_dir(&muted_dir)?;
            track(&muted_dir, &bank)?;
        }
    }
    println!("{}", game.status());
    Ok(())
}
