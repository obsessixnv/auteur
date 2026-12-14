//! A fresh campaign driven solely by a pointer. Only the displayed picture
//! crosses the player boundary. Save the input and replay evidence on finish.
use super::Journey;
use crate::{Args, size_of};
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
    let (ticks, click) = match words.as_slice() {
        ["finish"] => return Ok(Command::Finish),
        ["wait", ticks] => (number(ticks)?, None),
        ["click", x, y, ticks] => {
            let (x, y) = (number(x)?, number(y)?);
            if x >= u64::from(WIDTH) || y >= u64::from(HEIGHT) {
                return Err("pointer outside the logical screen".into());
            }
            (number(ticks)?, Some((x as i32, y as i32)))
        }
        _ => return Err("expected wait TICKS, click X Y TICKS or finish".into()),
    };
    if ticks > left || ticks > 600 || ticks < if click.is_some() { 3 } else { 1 } {
        return Err("invalid duration or tick budget exhausted".into());
    }
    Ok(match click {
        Some((x, y)) => Command::Click(x, y, ticks),
        None => Command::Wait(ticks),
    })
}

fn save(path: &Path, bytes: &[u8]) -> Result<()> {
    File::create_new(path)?.write_all(bytes)?;
    Ok(())
}

fn picture(game: &mut Journey, renderer: &mut Renderer, out: &Path) -> Result<()> {
    let view = game.view()?;
    let bodies = game.session.kernel.bodies();
    let world = &game.level().world;
    let panel = game.panel();
    let looks = Looks::from(world)
        .with_subtitle(game.subtitle())
        .with_dialogue(panel.as_ref())
        .at_tick(game.local());
    let image = renderer.frame(
        game.session.kernel.structure(),
        &bodies,
        &view,
        &world.labels,
        looks,
    )?;
    save(
        &out.join(format!("tick_{:06}.png", game.now)),
        &image.png()?,
    )?;
    renderer.recycle(image);
    Ok(())
}

pub(crate) fn player(args: &Args) -> Result<()> {
    args.allow(&["levels", "rules", "size", "render", "out", "ticks"])?;
    args.unique()?;
    let limit = number(args.req("ticks")?)?;
    if limit == 0 || args.req("render")? != "pbr" {
        return Err("player needs a positive --ticks budget and --render pbr".into());
    }
    args.req("size")?;
    let size = size_of(args)?;
    let out = Path::new(args.req("out")?);
    if !out.try_exists()? {
        fs::create_dir(out)?;
    }
    if out.is_symlink() || fs::read_dir(out)?.next().is_some() {
        return Err("player needs an empty output directory".into());
    }
    let (mut game, _) = Journey::open(args)?;
    let mut renderer =
        Renderer::with_mode(size, args.render_mode()?)?.ok_or("no graphics adapter for player")?;
    let mut hashes = format!("0 {:016x}\n", game.hash);
    let mut pointer = Input::default();
    let mut output = io::stdout().lock();
    writeln!(output, "ready 0")?;
    output.flush()?;
    for line in io::stdin().lock().lines() {
        let (ticks, click) = match parse(&line?, limit - game.now)? {
            Command::Finish => {
                save(&out.join("take.log"), game.record.as_bytes())?;
                save(&out.join("hashes"), hashes.as_bytes())?;
                writeln!(output, "done {}", game.now)?;
                output.flush()?;
                return Ok(());
            }
            Command::Wait(ticks) => (ticks, false),
            Command::Click(x, y, ticks) => {
                pointer.hold(1, "pointer_inside", 1);
                pointer.hold(1, "pointer_x", x);
                pointer.hold(1, "pointer_y", y);
                (ticks, true)
            }
        };
        for offset in 0..ticks {
            pointer.hold(1, "pointer_click", i32::from(click && offset == 1));
            // step records every raw sample without printing level exits or
            // touching progress, even when a campaign crosses a checkpoint.
            game.step(pointer.clone())?;
            writeln!(hashes, "{} {:016x}", game.now, game.hash)?;
        }
        picture(&mut game, &mut renderer, out)?;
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
        assert!(parse("wait 1", 0).is_err());
        assert!(parse("click 0 0 4", 3).is_err());
        for line in [
            "",
            "finish 0",
            "read",
            "wait 0",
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
