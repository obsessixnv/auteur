//! The window stays open during a transition. A checkpoint keeps the input
//! history for the entire game, while the paused picture uses the local world.
use super::*;
use crate::levels::Journey;

pub(super) fn play(args: &Args) -> Result<()> {
    args.allow(&[
        "levels",
        "progress",
        "rules",
        "inputs",
        "keys",
        "record",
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
    let file = args.file()?;
    let size = crate::size_of(args)?;
    let mode = args.render_mode()?;
    let limit = args.opt("for").map(|_| args.num("for")).transpose()?;
    let keys = Keys::parse(&key_table(args, &file)?)?;
    let mut pad = Pad::new(args.opt("pad"), Some(0))?;
    check_display()?;
    let (game, history) = Journey::open(args)?;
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
    let played = Rc::new(RefCell::new(game));
    let state = played.clone();
    let play = move |window_input: &mut render::WindowInput| -> Result<Option<render::Shown>> {
        let mut game = state.borrow_mut();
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
                let mut input = game.input();
                let typing = !game.answering() && game.session.kernel.structure().typing(1);
                input.merge(&pad.input(&keys, window_input.shortcuts(typing)));
                window_input.tick(&mut input, typing);
                let cues = game.advance(input)?;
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
    let game = played.borrow();
    if let Some(path) = args.opt("record") {
        let head = format!("# played with `eng play {name}`: {} ticks\n", game.now);
        crate::write_file(path, &format!("{head}{}", game.record))?;
    }
    run?;
    println!("{}", game.status());
    Ok(())
}
