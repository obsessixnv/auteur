use super::Journey;
use crate::{Args, highlight::soundtrack, mix::Cameras};
use kernel::Result;
use std::{fmt::Write as _, path::Path};

pub(crate) fn present(args: &Args, draw: bool) -> Result<()> {
    let mut allowed = vec![
        "levels", "progress", "inputs", "rules", "ticks", "from", "trace", "hashes",
    ];
    if draw {
        allowed.extend(["size", "render", "out"]);
    } else {
        args.req("hashes")?;
        allowed.extend(["details", "requests"]);
        if let Some(mode) = args.opt("details") {
            args.req("trace")?;
            if !matches!(mode, "full" | "interface" | "spatial" | "story") {
                return Err("use --details full, interface, spatial or story with --trace".into());
            }
        }
    }
    args.allow(&allowed)?;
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
        if let Some(film) = &mut film {
            let view = game.view()?;
            cameras.see(tick, &view);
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
    if let Some(film) = film {
        let audio = soundtrack::timeline(
            Path::new(args.req("out")?),
            &sounds,
            &game.sounds,
            game.first,
            end,
            &cameras,
        )?;
        crate::write_movie(&film, audio.as_deref())?;
    }
    println!("{}", game.status());
    Ok(())
}
