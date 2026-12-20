//! Keep a campaign's clocks intact while selecting a bounded set of frames.
//! Text on stdout is interleaved with length-prefixed raw frames when requested.
//! Hashes and cue events cover the entire take, including its unfilmed tail.
use super::{Journey, player};
use crate::{
    Args,
    mix::{BLOCK, Mixer, wav},
};
use kernel::Result;
use std::{
    fmt::Write as _,
    fs,
    io::{self, IsTerminal, Write},
    path::Path,
};

pub(super) const CAMPAIGN_TICKS: u64 = 216_000;

fn pictures(segments: &str, end: u64) -> Result<Vec<u64>> {
    if end > CAMPAIGN_TICKS {
        return Err("--cuts supports recordings up to 216000 ticks".into());
    }
    let number = |s: &str| -> Result<u64> {
        if s.is_empty() || !s.bytes().all(|c| c.is_ascii_digit()) {
            return Err("--cuts expects decimal ticks".into());
        }
        Ok(s.parse()?)
    };
    let mut ticks = Vec::new();
    for (index, segment) in segments.split(',').enumerate() {
        let (first, last) = segment
            .split_once(':')
            .ok_or("--cuts expects START:END pairs")?;
        let (first, last) = (number(first)?, number(last)?);
        if index >= 64 || first > last || last > end || ticks.last().is_some_and(|&n| n >= first) {
            return Err(
                format!("--cuts needs 1–64 ascending, disjoint ranges within 0..={end}").into(),
            );
        }
        if ticks.len() as u64 + last - first + 1 > 36_000 {
            return Err("--cuts supports at most 36000 pictures".into());
        }
        ticks.extend(first..=last);
    }
    Ok(ticks)
}

pub(super) fn run(args: &Args) -> Result<()> {
    let mut allowed = vec!["levels", "inputs", "rules", "ticks", "hashes"];
    let end = args.num("ticks")?;
    let (ticks, dir) = if let Some(dir) = args.opt("soundtrack") {
        allowed.push("soundtrack");
        if end > CAMPAIGN_TICKS {
            return Err("--soundtrack supports up to 216000 ticks".into());
        }
        // A whole campaign needs one reusable audio block. Do not retain
        // a picture list, rendered frames, camera history or cue history.
        (None, Path::new(dir))
    } else {
        allowed.extend(["cuts", "mix"]);
        if let Some(stream) = args.opt("stream") {
            if stream != "rgba" || io::stdout().is_terminal() {
                return Err("use --stream rgba with stdout redirected to a binary pipe".into());
            }
            allowed.extend(["stream", "size", "render", "blood"]);
        }
        (
            Some(pictures(args.req("cuts")?, end)?),
            Path::new(args.req("mix")?),
        )
    };
    args.allow(&allowed)?;
    let blood = args.blood()?;
    let path = args.req("hashes")?;
    if Path::new(path).starts_with(dir) {
        return Err("keep --hashes outside the audio output directory".into());
    }
    let (mut game, mut sounds) = Journey::open(args)?;
    let mut renderer = if args.opt("stream").is_some() {
        let mut renderer = render::Renderer::with_mode(crate::size_of(args)?, args.render_mode()?)?
            .ok_or("no graphics adapter for the reel")?;
        renderer.set_blood(blood);
        Some(renderer)
    } else {
        None
    };
    fs::create_dir(dir)
        .map_err(|e| format!("cannot create mix directory {}: {e}", dir.display()))?;
    let count = ticks.as_ref().map_or(end + 1, |keep| keep.len() as u64);
    let mut writer = wav::create(&dir.join("timeline.wav"), count * BLOCK as u64)?;
    let mut metadata = String::from("picture\ttick\tlevel\tlocal\thash\tview\n");
    let mut hashes = String::new();
    let mut mixer = Mixer::default();
    let mut pcm = Vec::new();
    let mut index = 0;
    for tick in 0..=end {
        if tick != 0 {
            sounds = game.advance(game.input())?;
        }
        for sound in &sounds {
            println!("{sound}");
        }
        writeln!(hashes, "{tick} {:016x}", game.hash)?;
        if ticks
            .as_ref()
            .is_some_and(|keep| keep.get(index) != Some(&tick))
        {
            mixer.observe(tick, &sounds, &game.sounds)?;
            continue;
        }
        let view = game.view()?;
        pcm.clear();
        mixer.block(tick, &sounds, &game.sounds, (&view).into(), &mut pcm)?;
        wav::samples(&mut writer, &pcm)?;
        if ticks.is_none() {
            continue;
        }
        let [x, y, z] = view.position;
        let [a, b, c] = view.target;
        writeln!(
            metadata,
            "{index}\t{tick}\t{}\t{}\t{:016x}\t{} {x} {y} {z} {a} {b} {c} {}",
            game.level().name,
            game.local(),
            game.hash,
            view.id,
            view.fov
        )?;
        if let Some(renderer) = &mut renderer {
            let frame = player::draw(&mut game, renderer)?;
            let mut out = io::stdout().lock();
            writeln!(out, "rgba {tick} {}", frame.rgba.len())?;
            out.write_all(&frame.rgba)?;
            renderer.recycle(frame);
        }
        index += 1;
    }
    writer.flush()?;
    if ticks.is_some() {
        fs::write(dir.join("timeline.tsv"), metadata)?;
        // A named case can use values as outcomes. Record the names
        // equal to exactly one after the whole take, including its
        // unfilmed tail. Only the authoring layer knows the case order.
        let values = &game.session.kernel.structure().values;
        let active = values.iter().filter(|(_, value)| **value == 1.);
        let mut file = io::BufWriter::new(fs::File::create_new(dir.join("final.tsv"))?);
        writeln!(
            file,
            "{end}\t{:016x}\t{}",
            game.hash,
            active.clone().count()
        )?;
        for (name, _) in active {
            writeln!(file, "{name}")?;
        }
        file.flush()?;
    }
    crate::write_file(path, &hashes)?;
    println!("{}", game.status());
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::pictures;

    #[test]
    fn cuts_are_absolute_inclusive_and_bounded_before_allocating() {
        assert_eq!(
            pictures("0:0,2:3,216000:216000", 216000).unwrap(),
            [0, 2, 3, 216000]
        );
        assert_eq!(pictures("1:36000", 36000).unwrap().len(), 36_000);
        assert!(pictures("0:0", 216001).is_err());
        assert!(pictures("0:0,1:36000", 36000).is_err());
        let rows: Vec<_> = (0..65).map(|i| format!("{i}:{i}")).collect();
        assert_eq!(pictures(&rows[..64].join(","), 64).unwrap().len(), 64);
        assert!(pictures(&rows.join(","), 64).is_err());
        for bad in [
            "",
            "0",
            ":1",
            "3:3,",
            "0:+1",
            "1: 1",
            "1:2:3",
            "1:0",
            "0:1,1:2",
            "2:3,0:1",
            "4:5",
            "0:18446744073709551615",
            "18446744073709551616:0",
        ] {
            assert!(pictures(bad, 4).is_err(), "{bad}");
        }
    }
}
