//! A campaign driven by pointer, keyboard, mouse or gamepad. Return the picture
//! and optionally the stereo mix since the previous move. Save the input and replay evidence on finish.
use super::{Journey, Trace};
use crate::{
    Args,
    mix::{Mixer, wav},
    play::{Keys, PadSample},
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
    Mouse(Stroke, Vec<String>, u64),
    Pad(PadSample, u64),
    Finish,
}

#[derive(Debug, Clone, Copy, PartialEq)]
struct Stroke {
    delta: [i32; 2],
    buttons: [bool; 3],
}

impl Stroke {
    fn new(dx: &str, dy: &str, buttons: &str) -> Result<Self> {
        fn count(word: &str) -> Result<i32> {
            let raw = number(word.strip_prefix('-').unwrap_or(word))?;
            let value = i32::try_from(raw).map_err(|_| "mouse count outside signed range")?;
            Ok(if word.starts_with('-') { -value } else { value })
        }
        let mask = number(buttons)?;
        if mask > 7 {
            return Err("mouse buttons must be a bit mask from 0 to 7".into());
        }
        Ok(Self {
            delta: [count(dx)?, count(dy)?],
            buttons: [1, 2, 4].map(|bit| mask & bit != 0),
        })
    }

    fn sample(self, offset: u64, ticks: u64) -> ([i32; 2], [bool; 3]) {
        // Difference the signed cumulative counts. Every prefix is within
        // one count of the requested motion. An early exit takes just its
        // share. The validated duration is at most 600 ticks.
        let step = self.delta.map(|distance| {
            let at = |i: u64| i64::from(distance) * i as i64 / ticks as i64;
            (at(offset + 1) - at(offset)) as i32
        });
        (step, self.buttons)
    }
}

fn number(word: &str) -> Result<u64> {
    if !word.bytes().all(|c| c.is_ascii_digit()) {
        return Err("expected unsigned decimal digits".into());
    }
    Ok(word.parse()?)
}

fn keyboard_keys(held: &[&str]) -> Result<Vec<String>> {
    if held.len() > 12
        || held.iter().any(|key| {
            key.len() > 24
                || key.starts_with("pad_")
                || *key == "escape"
                || !key
                    .bytes()
                    .all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == b'_')
        })
    {
        return Err("expected at most 12 keyboard keys".into());
    }
    let mut keys: Vec<String> = held.iter().map(|s| s.to_string()).collect();
    // The window supplies keys in name order, independent of press order.
    keys.sort_unstable();
    keys.dedup();
    Ok(keys)
}

fn parse(line: &str, left: u64) -> Result<Command> {
    let words: Vec<_> = line.split_ascii_whitespace().collect();
    let command = match words.as_slice() {
        ["finish"] => return Ok(Command::Finish),
        ["wait", ticks] => Command::Wait(number(ticks)?),
        ["pad", ticks, lx, ly, rx, ry, lt, rt, buttons @ ..] => Command::Pad(
            PadSample::new([lx, ly, rx, ry, lt, rt], buttons)?,
            number(ticks)?,
        ),
        ["mouse", ticks, dx, dy, mask, held @ ..] => {
            if held.iter().any(|name| name.starts_with("mouse_")) {
                return Err("use the mouse counts and button mask for mouse controls".into());
            }
            Command::Mouse(
                Stroke::new(dx, dy, mask)?,
                keyboard_keys(held)?,
                number(ticks)?,
            )
        }
        [kind @ ("hold" | "tap"), ticks, held @ ..] => {
            if held.is_empty() {
                return Err("expected 1 to 12 keyboard keys".into());
            }
            let keys = keyboard_keys(held)?;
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
                "expected wait TICKS, click X Y TICKS, mouse TICKS DX DY MASK [KEY...], pad TICKS LX LY RX RY L2 R2 [BUTTON...], hold or tap TICKS KEY... or finish".into(),
            );
        }
    };
    let (ticks, minimum) = match command {
        Command::Click(_, _, n) | Command::Tap(_, n) => (n, 3),
        Command::Wait(n) | Command::Hold(_, n) | Command::Mouse(_, _, n) | Command::Pad(_, n) => {
            (n, 1)
        }
        Command::Finish => unreachable!(),
    };
    if ticks > left || ticks > 600 || ticks < minimum {
        return Err("invalid duration or tick budget exhausted".into());
    }
    Ok(command)
}

pub(super) fn save(path: &Path, bytes: &[u8]) -> Result<()> {
    File::create_new(path)?.write_all(bytes)?;
    Ok(())
}

pub(super) fn draw(game: &mut Journey, renderer: &mut Renderer) -> Result<render::Picture> {
    draw_lit(game, renderer, None)
}

pub(super) fn draw_lit(
    game: &mut Journey,
    renderer: &mut Renderer,
    lighting: Option<&store::lighting::Lighting>,
) -> Result<render::Picture> {
    let view = game.view()?;
    let bodies = game.session.kernel.bodies();
    let world = &game.level().world;
    let panel = game.panel();
    let looks = Looks::from(world)
        .with_lighting(lighting.unwrap_or(&world.lighting))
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
        "takeover", "audio", "pause", "blood",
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
        "state" if args.opt("blood").is_some() => {
            return Err("omit --blood when requesting state".into());
        }
        "state" if args.opt("size").is_none() => None,
        "state" => return Err("omit --size when requesting state".into()),
        _ => return Err("player needs --render pbr or state".into()),
    };
    let blood = args.blood()?;
    let audio = match args.opt("audio") {
        None | Some("off") => false,
        Some("on") if limit < 36_000 => true,
        Some("on") => return Err("include picture zero in the 36000-picture audio budget".into()),
        Some("stream") if size.is_some() && limit <= super::cuts::CAMPAIGN_TICKS => true,
        Some("stream") => return Err("stream audio needs pictures and at most 216000 ticks".into()),
        _ => return Err("--audio expects on, off or stream".into()),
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
        let mut renderer = Renderer::with_mode(size, args.render_mode()?)?
            .ok_or("no graphics adapter for player")?;
        renderer.set_blood(blood);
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
        let mut mouse = None;
        let (ticks, click, held) = match command {
            Command::Finish => {
                save(&out.join("take.log"), game.record.as_bytes())?;
                save(&out.join("hashes"), hashes.as_bytes())?;
                writeln!(output, "done {}", game.now)?;
                output.flush()?;
                return Ok(());
            }
            Command::Wait(ticks) => (ticks, false, Input::default()),
            Command::Pad(sample, ticks) => {
                let table = keyboard.as_ref().ok_or("pad requires --keys")?;
                (ticks, false, sample.input(table))
            }
            Command::Mouse(stroke, keys, ticks) => {
                let table = keyboard.as_ref().ok_or("mouse requires --keys")?;
                mouse = Some((table, stroke));
                // A captured mouse has no simultaneous absolute cursor.
                pointer = None;
                (ticks, false, table.input(&keys))
            }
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
            if let Some((table, stroke)) = mouse {
                table.mouse_input(&mut input, stroke.sample(offset, ticks));
            } else if let Some((x, y)) = pointer {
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
    fn relative_input_matches_total_displacement_and_every_interrupted_prefix() {
        for duration in [1, 2, 7, 31, 60, 599, 600] {
            for dx in [0, 1, -1, 5, 901, -815, i32::MAX, -i32::MAX] {
                for mask in 0..=7 {
                    let stroke =
                        Stroke::new(&dx.to_string(), &(-dx).to_string(), &mask.to_string())
                            .unwrap();
                    let mut sum = [0i64; 2];
                    for i in 0..duration {
                        let (movement, buttons) = stroke.sample(i, duration);
                        assert_eq!(buttons, [mask & 1 != 0, mask & 2 != 0, mask & 4 != 0]);
                        for k in 0..2 {
                            sum[k] += i64::from(movement[k]);
                            assert!(
                                (sum[k] * duration as i64
                                    - i64::from(stroke.delta[k]) * (i + 1) as i64)
                                    .abs()
                                    < duration as i64
                            );
                        }
                    }
                    assert_eq!(sum, stroke.delta.map(i64::from));
                }
            }
        }
    }

    #[test]
    fn validate_entire_request_before_playing_any_ticks() {
        assert_eq!(parse("finish", 0).unwrap(), Command::Finish);
        assert_eq!(parse("wait 600", 600).unwrap(), Command::Wait(600));
        assert_eq!(
            parse("mouse 1 -12 7 0", 1).unwrap(),
            Command::Mouse(Stroke::new("-12", "7", "0").unwrap(), vec![], 1)
        );
        assert_eq!(
            parse("mouse 44 24 -13 3 w shift_left", 45).unwrap(),
            Command::Mouse(
                Stroke::new("24", "-13", "3").unwrap(),
                vec!["shift_left".into(), "w".into()],
                44
            )
        );
        assert_eq!(
            parse("click 639 359 3", 3).unwrap(),
            Command::Click(639, 359, 3)
        );
        assert_eq!(
            parse("hold 12 w enter d", 12).unwrap(),
            Command::Hold(vec!["d".into(), "enter".into(), "w".into()], 12)
        );
        assert!(parse("wait 1", 0).is_err());
        assert!(parse("pad 2 0 -500 1000 0 0 1 pad_l1 pad_south", 2).is_ok());
        assert!(parse("pad 2 0 -500 1000 0 0 1 pad_l1 pad_south", 1).is_err());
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
            "mouse 0 0 0 0",
            "mouse 601 0 0 0",
            "mouse 1 -2147483648 0 0",
            "mouse 1 2147483648 0 0",
            "mouse 1 +7 -3 0",
            "mouse 1 --- 0 0",
            "mouse 1 0 1.2 0",
            "mouse 1 0 1 8",
            "mouse 1 0 1 -1",
            "mouse 1 0 1",
            "mouse 1 0 1 1 mouse_dx",
            "mouse 1 0 1 1 pad_view_x",
            "pad 0 0 0 0 0 0 0",
            "pad 601 0 0 0 0 0 0",
            "pad 1 -1001 0 0 0 0 0",
            "pad 1 0 +20 0 0 0 0",
            "pad 1 0 0 --5 0 0 0",
            "pad 1 0 0 0 0 0",
            "pad 1 0 0 0 0 1001 0",
            "pad 1 0 0 0 0 0 -2",
            "pad 1 0 0 0 0 0 0 pad_l2",
            "pad 1 0 0 0 0 0 0 pad_left pad_right",
            "pad 1 0 0 0 0 0 0 pad_up pad_down",
            "pad 1 0 0 0 0 0 0 pad_up pad_up",
            "pad 1 0 0 0 0 0 0 pad_south pad_south",
            "pad 1 0 0 0 0 0 0 q",
            "pad 1 0 0 0 0 0 0 pad_axis_x",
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
