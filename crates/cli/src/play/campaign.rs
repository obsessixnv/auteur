//! The window stays open during a transition. A checkpoint keeps the input
//! history for the entire game, while the paused picture uses the local world.
use super::*;
use crate::levels::Journey;

/// A precondition on the first *live* sample. No wall time or partial
/// attempts enter the recording, and a recorded partner cannot satisfy it.
struct StartChord {
    controls: Vec<(u32, String, String)>,
}

impl StartChord {
    fn parse(text: &str, seat: Option<u32>, keys: &Keys) -> Result<Self> {
        let mut controls = Vec::new();
        for token in text.split(',') {
            let (who, action) = token
                .trim()
                .split_once(':')
                .ok_or("--wait-for expects player:action pairs, e.g. 1:forward,2:grab")?;
            let player = who
                .parse::<u32>()
                .map_err(|_| "invalid --wait-for player")?;
            if seat.is_some_and(|p| p != player) {
                return Err(format!("--wait-for {token} belongs to a recorded player").into());
            }
            if controls.iter().any(|(p, a, _)| *p == player && a == action) {
                return Err(format!("duplicate --wait-for action {token}").into());
            }
            let mut names: Vec<_> = keys
                .bindings
                .iter()
                .filter(|(_, bindings)| {
                    bindings
                        .iter()
                        .any(|b| b.player == player && b.action == action)
                })
                .map(|(key, _)| key.to_uppercase())
                .collect();
            if names.is_empty() {
                return Err(format!("no binding for --wait-for {token}").into());
            }
            // Show keyboard hints when available. Bound controllers still
            // work, including games with controller-only actions.
            if names.iter().any(|name| !name.starts_with("PAD_")) {
                names.retain(|name| !name.starts_with("PAD_"));
            }
            controls.push((player, action.to_owned(), names.join("/")));
        }
        Ok(Self { controls })
    }

    /// Show what still needs to register, including a key pressed while
    /// the window was gaining focus. A single key may supply many actions.
    fn prompt(&self, live: &Input) -> Option<String> {
        let mut missing = Vec::new();
        let mut started = false;
        for (seat, action, label) in &self.controls {
            if live.held(*seat, action) {
                started = true;
            } else if !missing.contains(&label.as_str()) {
                missing.push(label.as_str());
            }
        }
        let verb = if started { "Also hold" } else { "Hold" };
        (!missing.is_empty()).then(|| format!("{verb} {} to start", missing.join(" + ")))
    }
}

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

pub(super) fn play(args: &Args, started: Instant, loading: Instant) -> Result<()> {
    args.allow(&[
        "levels",
        "progress",
        "rules",
        "inputs",
        "takeover",
        "live-ticks",
        "wait-for",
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
        "blood",
        "pacing",
        "cover",
        "title",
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
    let blood = args.blood()?;
    let limit = args.opt("for").map(|_| args.num("for")).transpose()?;
    let live_ticks = if args.opt("live-ticks").is_some() {
        if takeover.is_none() {
            return Err("--live-ticks requires --takeover".into());
        }
        let total = limit.ok_or("--live-ticks requires --for")?;
        let count = args.num("live-ticks")?;
        if !(1..=total).contains(&count) {
            return Err("--live-ticks must be positive and no greater than --for".into());
        }
        Some(count)
    } else {
        None
    };
    let keys = Keys::parse(&key_table(args, &file)?)?;
    let mut waiting = match args.opt("wait-for") {
        Some(text) if live_only => Some(StartChord::parse(text, seat, &keys)?),
        Some(_) => return Err("--wait-for requires --takeover".into()),
        None => None,
    };
    let mut pad = Pad::new(args.opt("pad"), Some(0))?;
    check_display()?;
    args.unique()?;
    let levels = std::path::PathBuf::from(args.req("levels")?);
    launch::open(
        args,
        started,
        size,
        mode,
        move || crate::levels::Manifest::load(&file, &levels),
        move |args, map, name| {
            let (mut game, history) =
                Journey::from_manifest(args, map, |hash| hashes.push(|| hash), resume::notice())?;
            game.start_window();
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
            let window = name.clone();
            let title = args.opt("title").map(String::from);
            let prepared = mode.prepare_materials(game.worlds()).with_blood(blood);
            let report = pacing::Pacing::new(args, started, loading)?;
            let intervals = report.clone();
            let played = Rc::new(RefCell::new((game, hashes)));
            let state = played.clone();
            let play =
                move |window_input: &mut render::WindowInput| -> Result<Option<render::Shown>> {
                    let (game, hashes) = &mut *state.borrow_mut();
                    game.progress.poll()?;
                    let now = game.now;
                    let done = now - game.first;
                    window_input.relative_mouse(
                        keys.relative_mouse() && live_ticks.is_none_or(|n| done < n),
                    );
                    let frozen = notes.read(window_input, now);
                    if !frozen && (window_input.escape() || limit.is_some_and(|l| done >= l)) {
                        return Ok(None);
                    }
                    let starting = waiting.is_some();
                    let mut prompt = None;
                    let mut pcm = if frozen || starting || window_input.preparing() {
                        Vec::new()
                    } else {
                        std::mem::take(&mut first)
                    };
                    if frozen {
                        pace.hold(done);
                    } else {
                        let due = if starting {
                            1
                        } else {
                            pace.local_due(window_input.preparing(), done, limit)
                        };
                        for _ in 0..due.min(notes.until(now)) {
                            let recorded = game.input();
                            // A frame can straddle the handoff. Resume the entire recorded
                            // sample on the global clock, including holds begun while live.
                            let input = if live_ticks.is_some_and(|n| game.now - game.first >= n) {
                                recorded
                            } else {
                                let mut input = if live_only {
                                    kernel::Input::default()
                                } else {
                                    recorded.clone()
                                };
                                let typing =
                                    !game.answering() && game.session.kernel.structure().typing(1);
                                keys.sample(window_input, &mut pad, &mut input, typing);
                                if let Some(chord) = &waiting {
                                    prompt = chord.prompt(&input);
                                    if prompt.is_some() {
                                        break;
                                    }
                                    // Use this exact sample even for a very short press.
                                    // The next frame gets a fresh clock, without catch-up.
                                    waiting = None;
                                    pace.hold(done + 1);
                                    pcm = std::mem::take(&mut first);
                                }
                                if let Some(player) = seat {
                                    input = handoff(&recorded, &input, player);
                                }
                                input
                            };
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
                    if let Some(title) = &title {
                        frame.title.clone_from(title)
                    }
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
                    if let Some(hint) = prompt {
                        frame.title.push_str(" · ");
                        frame.title.push_str(&hint);
                        frame.subtitle = Some(hint);
                    }
                    frame.pcm = pcm;
                    intervals.campaign_frame(
                        game.now,
                        game.local(),
                        frozen || starting,
                        window_input,
                    );
                    Ok(Some(frame))
                };
            let finish = Box::new(move |args: &Args, run: Result<()>| {
                let saved = played.borrow_mut().0.progress.finish();
                let (game, hashes) = &*played.borrow();
                if let Some(path) = args.opt("record") {
                    let head = format!("# played with `eng play {name}`: {} ticks\n", game.now);
                    hashes.record(path, &format!("{head}{}", game.record))?;
                }
                run?;
                saved?;
                report.report();
                hashes.write(args, game.now, game.hash)?;
                println!("{}", game.status());
                Ok(())
            });
            Ok(launch::Window {
                prepared,
                game: Box::new(play),
                audio,
                finish,
            })
        },
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    use kernel::Input;

    #[test]
    fn start_chord_checks_live_seats_and_nonzero_bindings() {
        let keys = Keys::parse("e grab\nw forward=-50\nenter grab 2\npad_south grab 2").unwrap();
        let both = StartChord::parse("1:forward,2:grab", None, &keys).unwrap();
        assert_eq!(
            both.prompt(&Input::default()).unwrap(),
            "Hold W + ENTER to start"
        );
        assert_eq!(
            both.prompt(&Input::parse("1:forward 1:grab").unwrap())
                .unwrap(),
            "Also hold ENTER to start"
        );
        assert!(
            both.prompt(&keys.input(&["w".into(), "enter".into()]))
                .is_none()
        );
        assert!(StartChord::parse("2:grab", Some(2), &keys).is_ok());
        for invalid in [
            "",
            "grab",
            "1:missing",
            "1:grab,1:grab",
            "1:grab,",
            "2:grab",
        ] {
            assert!(StartChord::parse(invalid, Some(1), &keys).is_err());
        }
    }

    #[test]
    fn start_prompt_tracks_partial_holds_without_advancing_or_latching_them() {
        let keys = Keys::parse("e grab\ne fire\nw forward").unwrap();
        let chord = StartChord::parse("1:grab,1:fire,1:forward", Some(1), &keys).unwrap();
        for (raw, expected) in [
            ("1:pointer_inside", "Hold E + W to start"),
            ("1:grab 1:fire", "Also hold W to start"),
            ("1:forward", "Also hold E to start"),
            ("", "Hold E + W to start"),
        ] {
            assert_eq!(chord.prompt(&Input::parse(raw).unwrap()).unwrap(), expected);
        }
        assert!(
            chord
                .prompt(&keys.input(&["e".into(), "w".into()]))
                .is_none()
        );
    }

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
