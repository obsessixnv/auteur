//! The window stays open during a transition. A checkpoint keeps the input
//! history for the entire game, while the paused picture uses the local world.
use super::*;
use crate::levels::Journey;

// Replace exactly one input stream. Even unbound live controls (mouse
// coordinates and text entry) must not leak into a recorded partner.
pub(crate) fn handoff(
    recorded: &kernel::Input,
    live: &kernel::Input,
    player: u32,
) -> kernel::Input {
    let mut result = live.of(player);
    for (seat, key, value) in recorded.iter() {
        if seat != player {
            result.hold(seat, key, value);
        }
    }
    result
}

pub(super) fn play(args: &Args) -> Result<()> {
    args.allow(&[
        "levels",
        "progress",
        "rules",
        "inputs",
        "takeover",
        "keys",
        "record",
        "hashes",
        "for",
        "size",
        "pad",
        "trace",
        "from",
        "audio",
        "render",
        "rehearse-notes",
        "note-frames",
    ])?;
    let takeover = args.opt("takeover");
    if takeover.is_some() {
        args.req("inputs")?;
        args.req("from")?;
    }
    let seat = match takeover {
        None | Some("all") => None,
        Some(_) => match args.num("takeover")? {
            n @ 1..=4 => Some(n as u32),
            _ => return Err("--takeover expects all or a player from 1 to 4".into()),
        },
    };
    let live_only = takeover.is_some();
    let mut hashes = Hashes::new(args)?;
    let file = args.file()?;
    let size = crate::size_of(args)?;
    let mode = args.render_mode()?;
    let limit = args.opt("for").map(|_| args.num("for")).transpose()?;
    let keys = Keys::parse(&key_table(args, &file)?)?;
    let mut pad = Pad::new(args.opt("pad"), Some(0))?;
    check_display()?;
    let (game, history) = Journey::open_observed(args, |hash| hashes.push(|| hash))?;
    let end = limit.map(|n| game.end(n)).transpose()?;
    let audio = audio::enabled(args, &game.sounds)?;
    let mut notes = notes::Notebook::new(args, game.first, end, size, mode)?;
    let mut mixer = Mixer::default();
    let mut first = Vec::new();
    if audio {
        mixer.block(
            game.first,
            &history,
            &game.sounds,
            (&game.view()?).into(),
            &mut first,
        )?;
    }
    let mut pace = Pace::default();
    let name = file.display().to_string();
    let window = name.clone();
    let played = Rc::new(RefCell::new((game, hashes)));
    let state = played.clone();
    let play = move |window_input: &mut render::WindowInput| -> Result<Option<render::Shown>> {
        let (game, hashes) = &mut *state.borrow_mut();
        let now = game.now;
        let done = now - game.first;
        let frozen = notes.read(window_input, now);
        if !frozen && (window_input.escape() || limit.is_some_and(|l| done >= l)) {
            return Ok(None);
        }
        let mut pcm = if frozen {
            Vec::new()
        } else {
            std::mem::take(&mut first)
        };
        if frozen {
            pace.hold(done);
        } else {
            for _ in 0..pace.due(done, limit).min(notes.until(now)) {
                let recorded = game.input();
                // A takeover starts from physical controls. Only a single-seat
                // handoff adds the other recorded streams back after polling.
                let mut input = if live_only {
                    kernel::Input::default()
                } else {
                    recorded.clone()
                };
                let typing = !game.answering() && game.session.kernel.structure().typing(1);
                input.merge(&pad.input(&keys, window_input.shortcuts(typing)));
                window_input.tick(&mut input, typing);
                if let Some(player) = seat {
                    input = handoff(&recorded, &input, player);
                }
                let cues = game.advance(input)?;
                hashes.push(|| game.hash);
                if audio {
                    mixer.block(
                        game.now,
                        &cues,
                        &game.sounds,
                        (&game.view()?).into(),
                        &mut pcm,
                    )?;
                }
            }
        }
        let bodies = game.session.kernel.bodies();
        let scene = game.session.kernel.structure().clone();
        let level = game.level();
        let mut frame = shown(
            &level.world,
            scene,
            bodies,
            level.view,
            &format!("{window} · {}", level.name),
            game.local(),
        )?;
        frame.view = game.view()?;
        frame.subtitle = game.subtitle().map(String::from);
        frame.dialogue = game.panel();
        notes.world = level.path.clone();
        notes.show(
            &level.world,
            &mut frame,
            &game.session.kernel,
            &game.local_record,
            frozen,
        )?;
        frame.pcm = pcm;
        Ok(Some(frame))
    };
    let run = mode.play(size, &name, Box::new(play), audio);
    let (game, hashes) = &*played.borrow();
    if let Some(path) = args.opt("record") {
        let head = format!("# played with `eng play {name}`: {} ticks\n", game.now);
        hashes.record(path, &format!("{head}{}", game.record))?;
    }
    run?;
    hashes.write(args, game.now, game.hash)?;
    println!("{}", game.status());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use kernel::Input;

    #[test]
    fn handoff_replaces_one_whole_stream_without_pointer_or_keyboard_leaks() {
        let recorded = Input::parse("1:grip 1:x=-90 2:steer=110 2:grip 3:ready").unwrap();
        let live = Input::parse("1:pointer_x=321 1:pressed 2:steer=-7 3:skip").unwrap();
        for player in 1..=4 {
            let mixed = handoff(&recorded, &live, player);
            for other in 1..=4 {
                let source = if other == player { &live } else { &recorded };
                assert_eq!(mixed.of(other), source.of(other));
            }
            assert!(
                handoff(&recorded, &Input::default(), player)
                    .of(player)
                    .is_empty()
            );
        }
    }
}
