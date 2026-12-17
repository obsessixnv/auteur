//! A campaign driven by pointer and optional keyboard. Return the picture
//! and optionally the stereo mix since the previous move. Save the input and replay evidence on finish.
use super::{Journey, Trace};
use crate::{
    Args,
    mix::{Mixer, wav},
    play::Keys,
    size_of,
};
use kernel::{
    Input, Result,
    interface::{HEIGHT, WIDTH},
};
use render::{Looks, Renderer};
use std::{
    fmt::Write as _,
    fs::{self, File},
    io::{self, BufRead, Write},
    path::Path,
};

#[derive(Debug, PartialEq)]
enum Command {
    Wait(u64),
    Click(i32, i32, u64),
    Hold(Vec<String>, u64),
    Tap(Vec<String>, u64),
    Finish,
}

fn number(word: &str) -> Result<u64> {
    if !word.bytes().all(|c| c.is_ascii_digit()) {
        return Err("expected unsigned decimal digits".into());
    }
    Ok(word.parse()?)
}

fn parse(line: &str, left: u64) -> Result<Command> {
    let words: Vec<_> = line.split_ascii_whitespace().collect();
    let command = match words.as_slice() {
        ["finish"] => return Ok(Command::Finish),
        ["wait", ticks] => Command::Wait(number(ticks)?),
        [kind @ ("hold" | "tap"), ticks, held @ ..] => {
            if !(1..=12).contains(&held.len())
                || held.iter().any(|key| {
                    key.len() > 24
                        || key.starts_with("pad_")
                        || *key == "escape"
                        || !key
                            .bytes()
                            .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == b'_')
                })
            {
                return Err("expected 1 to 12 keyboard keys".into());
            }
            let mut keys: Vec<String> = held.iter().map(|s| s.to_string()).collect();
            // The window supplies keys in name order, independent of press order.
            keys.sort_unstable();
            keys.dedup();
            let n = number(ticks)?;
            if *kind == "tap" {
                Command::Tap(keys, n)
            } else {
                Command::Hold(keys, n)
            }
        }
        ["click", x, y, ticks] => {
            let (x, y) = (number(x)?, number(y)?);
            if x >= u64::from(WIDTH) || y >= u64::from(HEIGHT) {
                return Err("pointer outside the logical screen".into());
            }
            Command::Click(x as i32, y as i32, number(ticks)?)
        }
        _ => {
            return Err(
                "expected wait TICKS, click X Y TICKS, hold or tap TICKS KEY... or finish".into(),
            );
        }
    };
    let (ticks, minimum) = match command {
        Command::Click(_, _, n) | Command::Tap(_, n) => (n, 3),
        Command::Wait(n) | Command::Hold(_, n) => (n, 1),
        Command::Finish => unreachable!(),
    };
    if ticks > left || ticks > 600 || ticks < minimum {
        return Err("invalid duration or tick budget exhausted".into());
    }
    Ok(command)
}

fn save(path: &Path, bytes: &[u8]) -> Result<()> {
    File::create_new(path)?.write_all(bytes)?;
    Ok(())
}

pub(super) fn draw(game: &mut Journey, renderer: &mut Renderer) -> Result<render::Picture> {
    let view = game.view()?;
    let bodies = game.session.kernel.bodies();
    let world = &game.level().world;
    let panel = game.panel();
    let looks = Looks::from(world)
        .with_subtitle(game.subtitle())
        .with_dialogue(panel.as_ref())
        .at_tick(game.local());
    renderer.frame(
        game.session.kernel.structure(),
        &bodies,
        &view,
        &world.labels,
        looks,
    )
}

pub(super) fn picture(game: &mut Journey, renderer: &mut Renderer, out: &Path) -> Result<()> {
    let image = draw(game, renderer)?;
    save(
        &out.join(format!("tick_{:06}.png", game.now)),
        &image.png()?,
    )?;
    renderer.recycle(image);
    Ok(())
}

enum Feedback {
    Pictures(Box<Renderer>),
    State(Trace),
}

impl Feedback {
    fn send(&mut self, game: &mut Journey, out: &Path, cues: &[script::Sound]) -> Result<()> {
        match self {
            Self::Pictures(renderer) => picture(game, renderer, out),
            Self::State(trace) => game.write_frame(trace, cues),
        }
    }
}

pub(crate) fn player(args: &Args) -> Result<()> {
    args.allow(&[
        "levels", "rules", "size", "render", "out", "ticks", "keys", "inputs", "handoff",
        "takeover", "audio", "pause",
    ])?;
    args.unique()?;
    let limit = number(args.req("ticks")?)?;
    if limit == 0 {
        return Err("player needs a positive --ticks budget".into());
    }
    let size = match args.req("render")? {
        "pbr" => {
            args.req("size")?;
            Some(size_of(args)?)
        }
        "state" if args.opt("size").is_none() => None,
        "state" => return Err("omit --size when requesting state".into()),
        _ => return Err("player needs --render pbr or state".into()),
    };
    let audio = match args.opt("audio") {
        None | Some("off") => false,
        Some("on") if limit < 36_000 => true,
        Some("on") => return Err("include picture zero in the 36000-picture audio budget".into()),
        _ => return Err("--audio expects on or off".into()),
    };
    let pause = match args.opt("pause") {
        None => false,
        Some("exit") => true,
        _ => return Err("--pause expects exit".into()),
    };
    let handoff = args.opt("handoff").map(number).transpose()?;
    if handoff.is_some() != args.opt("inputs").is_some() || handoff.is_some_and(|at| at >= limit) {
        return Err("use --inputs with --handoff at a picture before the tick limit".into());
    }
    let seat = match args.opt("takeover").map(number).transpose()? {
        Some(n @ 1..=4) if handoff.is_some() && args.opt("keys").is_some() => Some(n as u32),
        Some(_) => return Err("--takeover needs a seat from 1 to 4, --handoff and --keys".into()),
        None => None,
    };
    let out = Path::new(args.req("out")?);
    if !out.try_exists()? {
        fs::create_dir(out)?;
    }
    if out.is_symlink() || fs::read_dir(out)?.next().is_some() {
        return Err("player needs an empty output directory".into());
    }
    let keyboard = args
        .opt("keys")
        .map(|path| Keys::parse(&fs::read_to_string(path)?))
        .transpose()?;
    let (mut game, mut history) = Journey::open(args)?;
    let mut mixer = Mixer::default();
    let mut pcm = Vec::new();
    let mut feedback = if let Some(size) = size {
        let renderer = Renderer::with_mode(size, args.render_mode()?)?
            .ok_or("no graphics adapter for player")?;
        Feedback::Pictures(Box::new(renderer))
    } else {
        let table = out.join("samples.tsv");
        Feedback::State(Trace::levels(
            table.to_str().ok_or("expected a UTF-8 output path")?,
            Some("full"),
            false,
        )?)
    };
    let mut hashes = format!("0 {:016x}\n", game.hash);
    let mut pointer = None;
    if let Some(at) = handoff {
        // Use the ordinary campaign step so the prefix, checkpoint crossings
        // and held controls become part of the new recording. Never apply
        // the replaced player's commands at or beyond the handoff.
        for _ in 0..at {
            let cues = game.step(game.input())?;
            if audio {
                history.extend(cues);
            } else if game.now == at {
                history = cues;
            }
            writeln!(hashes, "{} {:016x}", game.now, game.hash)?;
        }
        if game.raw.held(1, "pointer_inside") {
            pointer = Some((
                game.raw.value(1, "pointer_x"),
                game.raw.value(1, "pointer_y"),
            ));
        }
    }
    if handoff.is_some() || matches!(feedback, Feedback::State(_)) {
        let mark = history.partition_point(|c| c.tick < game.now);
        feedback.send(&mut game, out, &history[mark..])?;
    }
    // Start the first clip on the initial picture, including the phase of
    // earlier loops and tails at a handoff. Never return the approach audio.
    if audio {
        mixer.block(
            game.now,
            &history,
            &game.sounds,
            (&game.view()?).into(),
            &mut pcm,
        )?;
    }
    drop(history);
    let mut output = io::stdout().lock();
    writeln!(output, "ready {}", game.now)?;
    output.flush()?;
    for line in io::stdin().lock().lines() {
        let command = parse(&line?, limit - game.now)?;
        let tap = matches!(command, Command::Tap(..));
        let (ticks, click, held) = match command {
            Command::Finish => {
                save(&out.join("take.log"), game.record.as_bytes())?;
                save(&out.join("hashes"), hashes.as_bytes())?;
                writeln!(output, "done {}", game.now)?;
                output.flush()?;
                return Ok(());
            }
            Command::Wait(ticks) => (ticks, false, Input::default()),
            Command::Hold(keys, ticks) | Command::Tap(keys, ticks) => {
                let table = keyboard.as_ref().ok_or("hold and tap require --keys")?;
                (ticks, false, table.input(&keys))
            }
            Command::Click(x, y, ticks) => {
                if seat.is_some_and(|player| player != 1) {
                    return Err("only player one controls the pointer".into());
                }
                pointer = Some((x, y));
                (ticks, true, Input::default())
            }
        };
        // Preserve the entire press and release of a tap or click even
        // when an exit occurs during its first two ticks.
        let minimum = if tap || click { 3 } else { 1 };
        let mut crossed = false;
        for offset in 0..ticks {
            // A tap begins with a release even if the previous move held
            // this same key. At offset 1 it supplies a fresh press.
            let mut input = if tap && offset != 1 {
                Input::default()
            } else {
                held.clone()
            };
            if let Some((x, y)) = pointer {
                input.hold(1, "pointer_inside", 1);
                input.hold(1, "pointer_x", x);
                input.hold(1, "pointer_y", y);
                input.hold(1, "pointer_click", i32::from(click && offset == 1));
            }
            if let Some(player) = seat {
                input = crate::play::handoff(&game.input(), &input, player);
            }
            // step records every raw sample without printing level exits or
            // touching progress, even when a campaign crosses a checkpoint.
            let cues = game.step(input)?;
            if audio {
                mixer.block(
                    game.now,
                    &cues,
                    &game.sounds,
                    (&game.view()?).into(),
                    &mut pcm,
                )?;
            }
            writeln!(hashes, "{} {:016x}", game.now, game.hash)?;
            // Entering a level resets local time, including on self exits.
            crossed |= game.local() == 0;
            if offset + 1 == ticks || (pause && crossed && offset + 1 >= minimum) {
                feedback.send(&mut game, out, &cues)?;
                break;
            }
        }
        if audio {
            let mut bytes = wav::header((pcm.len() / 2) as u64)?;
            wav::samples(&mut bytes, &pcm)?;
            save(&out.join(format!("tick_{:06}.wav", game.now)), &bytes)?;
            pcm.clear();
        }
        writeln!(output, "picture {}", game.now)?;
        output.flush()?;
    }
    Err("player input ended before finish".into())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn validate_entire_request_before_playing_any_ticks() {
        assert_eq!(parse("finish", 0).unwrap(), Command::Finish);
        assert_eq!(parse("wait 600", 600).unwrap(), Command::Wait(600));
        assert_eq!(
            parse("click 639 359 3", 3).unwrap(),
            Command::Click(639, 359, 3)
        );
        assert_eq!(
            parse("hold 12 w enter d", 12).unwrap(),
            Command::Hold(vec!["d".into(), "enter".into(), "w".into()], 12)
        );
        assert!(parse("wait 1", 0).is_err());
        assert!(parse("click 0 0 4", 3).is_err());
        for line in [
            "",
            "finish 0",
            "read",
            "wait 0",
            "tap 2 w",
            "hold 1",
            "hold 0 a",
            "hold 601 a",
            "hold 1 pad_up",
            "hold 1 escape",
            "hold 1 a=1",
            "hold 1 a b c d e f g h i j k l m",
            "wait 601",
            "wait -3",
            "wait +1",
            "wait 18446744073709551616",
            "click 640 0 3",
            "click 0 360 3",
            "click 1 1 2",
            "click -1 0 3",
            "click 2.0 0 3",
            "click 3 4",
            "click 3 4 5 6",
        ] {
            assert!(parse(line, u64::MAX).is_err(), "{line}");
        }
    }
}
