//! `eng review`: a change to a world file as a film, for the director.
//!
//! Runs the old and the new world file for the same ticks with the same
//! inputs and rules, draws each with the renderer (F2) from one view, and
//! writes one HTML file that plays the two films side by side with the
//! changed values and the judges' numbers. The pictures are in the page
//! itself. The page is `review/page.html`; this module only makes its data.

use judges::Watch;
use kernel::{Fnv64, InputLog, Kernel, Result};
use render::{Renderer, View};
use script::RuleDir;
use std::{fmt::Write as _, path::Path};
use store::World;

const PAGE: &str = include_str!("../../../review/page.html");
/// Where the data goes in the page.
const SLOT: &str = "/*__REVIEW_DATA__*/null";

pub struct Options<'a> {
    pub old: &'a Path,
    pub new: &'a Path,
    pub ticks: u64,
    /// A frame of film is kept every so many ticks.
    pub every: u64,
    /// The judges measure the ticks after this one. A world that starts in a
    /// pose it does not rest in needs some ticks to settle first.
    pub judge_from: u64,
    pub inputs: InputLog,
    pub rules: Option<&'a Path>,
}

fn string(s: &str) -> String {
    let mut out = String::from("\"");
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            // The data sits inside a <script> element.
            '<' => out.push_str("\\u003c"),
            c if (c as u32) < 0x20 => write!(out, "\\u{:04x}", c as u32).unwrap(),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

fn numbers(values: &[f32]) -> String {
    let words: Vec<String> = values.iter().map(|v| v.to_string()).collect();
    words.join(" ")
}

/// Bytes as base64, for a `data:` address.
fn base64(bytes: &[u8]) -> String {
    const LETTERS: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    let mut out = String::with_capacity(bytes.len().div_ceil(3) * 4);
    for chunk in bytes.chunks(3) {
        let n = (0..3).fold(0u32, |n, i| n << 8 | *chunk.get(i).unwrap_or(&0) as u32);
        for i in 0..4 {
            if i <= chunk.len() {
                out.push(LETTERS[(n >> (18 - 6 * i) & 63) as usize] as char);
            } else {
                out.push('=');
            }
        }
    }
    out
}

/// One run of one world file, as JSON, and the hash of the world at its end
/// and of its pictures.
fn side(
    name: &str,
    file: &Path,
    world: &World,
    view: &View,
    renderer: &mut Renderer,
    o: &Options,
) -> Result<(String, u64, u64)> {
    let mut kernel = Kernel::new(&world.scene);
    let mut rules = match o.rules {
        Some(dir) => {
            let work = std::env::temp_dir().join(format!("eng-review-{}", std::process::id()));
            Some(RuleDir::open(dir, &work)?)
        }
        None => None,
    };
    let mut seen = Fnv64::new();
    let mut picture = |kernel: &mut Kernel| -> Result<String> {
        let bodies = kernel.bodies();
        let scene = kernel.structure();
        // A rule may have moved the view.
        let now = (scene.views.iter().find(|v| v.id == view.id)).unwrap_or(view);
        let png = (renderer.frame(scene, &bodies, now, &world.labels, &world.colours)?).png()?;
        seen.write(&png);
        Ok(format!("\"data:image/png;base64,{}\"", base64(&png)))
    };
    let mut pictures = vec![picture(&mut kernel)?];
    let mut watch = Watch::new();
    for tick in 1..=o.ticks {
        let input = o.inputs.at(kernel.tick());
        if let Some(rules) = &mut rules {
            rules.rules().run(&mut kernel, &input)?;
        }
        kernel.step(input);
        if tick > o.judge_from {
            watch.observe(&mut kernel, world);
        }
        if tick % o.every == 0 {
            pictures.push(picture(&mut kernel)?);
        }
    }
    let verdicts: Vec<String> = (watch.verdicts().iter())
        .map(|v| {
            format!(
                "{{\"judge\":{},\"subject\":{},\"pass\":{},\"text\":{}}}",
                string(v.judge),
                v.subject,
                v.pass,
                string(&v.to_string())
            )
        })
        .collect();
    let hash = kernel.state_hash();
    let json = format!(
        "{{\"name\":{},\"file\":{},\"hash\":\"{hash:016x}\",\"verdicts\":[{}],\"pictures\":[{}]}}",
        string(name),
        string(&file.display().to_string()),
        verdicts.join(","),
        pictures.join(",")
    );
    Ok((json, hash, seen.finish()))
}

/// The page for a change from `old` to `new`, and its review ID.
pub fn page(o: &Options) -> Result<(String, String)> {
    if o.every == 0 {
        return Err("--every must be at least 1".into());
    }
    if o.judge_from >= o.ticks {
        return Err("--judge-from must be less than --ticks".into());
    }
    let (old, new) = (store::load(o.old)?, store::load(o.new)?);
    let changes = store::changes(&old, &new);
    // Both films are seen from one place: the first view of the new file.
    let view = new.scene.views.first().ok_or(
        "the new world file has no view to film from: add `N.view <degrees>`, `N.position x y z` and `N.target x y z`",
    )?;
    let size = render::Size::default();
    let mut renderer =
        Renderer::new(size)?.ok_or("this machine cannot draw: no review page was made")?;

    let (before, hash_before, seen_before) = side("Before", o.old, &old, view, &mut renderer, o)?;
    let (after, hash_after, seen_after) = side("After", o.new, &new, view, &mut renderer, o)?;
    // The review ID names exactly what was shown: both runs, their pictures
    // and the change.
    let mut id = Fnv64::new();
    id.write_u64(hash_before);
    id.write_u64(hash_after);
    id.write_u64(seen_before);
    id.write_u64(seen_after);
    id.write_u64(o.ticks);
    id.write_u64(o.judge_from);
    for c in &changes {
        c.to_string().bytes().for_each(|b| id.write_u64(b as u64));
    }
    let id = format!("{:016x}", id.finish());

    let lines: Vec<String> = changes.iter().map(|c| string(&c.to_string())).collect();
    let seen_from = format!(
        "view {}, at {}, looking at {}, {} degrees",
        view.id,
        numbers(&view.position),
        numbers(&view.target),
        view.fov
    );
    let data = format!(
        "{{\"id\":\"{id}\",\"ticks\":{},\"judgeFrom\":{},\"every\":{},\"ticksPerSecond\":{},\"width\":{},\"height\":{},\"view\":{},\"changes\":[{}],\"sides\":[{before},{after}]}}",
        o.ticks,
        o.judge_from,
        o.every,
        kernel::TICKS_PER_SECOND,
        size.width,
        size.height,
        string(&seen_from),
        lines.join(",")
    );
    assert_eq!(
        PAGE.matches(SLOT).count(),
        1,
        "review/page.html has one data slot"
    );
    Ok((PAGE.replace(SLOT, &data), id))
}
