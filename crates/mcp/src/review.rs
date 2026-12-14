//! `eng review`: a change to a world file as a film, for the director.
//!
//! Runs the old and the new world file for the same ticks with the same
//! inputs and rules, draws each with the renderer (F2) from one view, and
//! writes one HTML file that plays the two films side by side with the
//! changed values and the judges' numbers. The pictures are in the page
//! itself. The page is `review/page.html`; this module only makes its data.

mod choices;
mod local;
pub use choices::choose;
pub(crate) use choices::{file_options, relative};
mod record;

pub(crate) use local::Listener;
pub use record::decide;

use judges::Watch;
use kernel::{Fnv64, InputLog, Kernel, Result};
use render::{Renderer, View};
use rmcp::serde_json::{Value, json};
use script::RuleDir;
use std::{
    fmt::Write as _,
    path::{Path, PathBuf},
};
use store::World;

const PAGE: &str = include_str!("../../../review/page.html");
/// Where the data goes in the page.
const SLOT: &str = "/*__REVIEW_DATA__*/null";

pub struct Options<'a> {
    pub old: &'a Path,
    pub new: &'a Path,
    pub mode: render::RenderMode,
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
    rules: &mut Option<RuleDir>,
) -> Result<(String, Value)> {
    let mut kernel = Kernel::new(&world.scene);
    let mut seen = Fnv64::new();
    let mut picture = |kernel: &mut Kernel| -> Result<String> {
        let bodies = kernel.bodies();
        let scene = kernel.structure();
        // A rule may have moved the view.
        let now = (scene.views.iter().find(|v| v.id == view.id)).unwrap_or(view);
        let png = (renderer.frame(
            scene,
            &bodies,
            now,
            &world.labels,
            render::Looks::from(world).at_tick(kernel.tick()),
        )?)
        .png()?;
        seen.write(&png);
        Ok(format!("\"data:image/png;base64,{}\"", base64(&png)))
    };
    let mut pictures = vec![picture(&mut kernel)?];
    let mut watch = Watch::new();
    let mut sounds = Vec::new();
    for tick in 1..=o.ticks {
        let input = o.inputs.at(kernel.tick());
        if let Some(rules) = rules {
            let cues = rules
                .rules()
                .run_with_sounds(&mut kernel, &input, |name| world.sounds.contains_key(name))?;
            sounds.extend(cues.into_iter().map(|cue| cue.to_string()));
        }
        kernel.step(input);
        if tick > o.judge_from {
            watch.observe(&mut kernel, world);
        }
        if tick % o.every == 0 {
            pictures.push(picture(&mut kernel)?);
        }
    }
    let verdicts: Vec<Value> = watch
        .verdicts()
        .iter()
        .map(|v| {
            json!({
                "judge": v.judge, "subject": v.subject, "pass": v.pass, "text": v.to_string()
            })
        })
        .collect();
    let hash = kernel.state_hash();
    let details = json!({
        "name": name, "file": file.display().to_string(), "hash": format!("{hash:016x}"),
        "verdicts": verdicts,
        "sounds": sounds,
        "filmHash": format!("{:016x}", seen.finish()),
    });
    let side = format!(
        "{{\"name\":{},\"file\":{},\"hash\":{},\"verdicts\":{},\"pictures\":[{}]}}",
        string(name),
        string(&file.display().to_string()),
        details["hash"],
        details["verdicts"],
        pictures.join(",")
    );
    Ok((side, details))
}

pub struct Page {
    pub fragment: String,
    pub id: String,
    facts: Value,
    pending_choices: Vec<String>,
}

impl Page {
    pub fn sound_lines(&self) -> Vec<String> {
        let mut out = Vec::new();
        for side in self.facts["sides"].as_array().into_iter().flatten() {
            for cue in side["sounds"].as_array().into_iter().flatten() {
                if let Some(line) = cue.as_str() {
                    out.push(format!("{} {line}", side["name"].as_str().unwrap_or("")));
                }
            }
        }
        out
    }
    pub fn file(&self) -> String {
        format!(
            "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n\
             <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n\
             <style>body {{ margin: 0 }}</style>\n</head>\n<body>\n{}</body>\n</html>\n",
            self.fragment
        )
    }

    /// Keep a small, verifiable description so a director can decide later.
    pub fn remember(&self) -> Result<PathBuf> {
        record::remember(&self.id, &self.facts)
    }

    pub(crate) fn serve(&self) -> Result<(PathBuf, Listener)> {
        let path = self.remember()?.with_extension("html");
        let file = self.file();
        std::fs::write(&path, &file)?;
        let listener = Listener::new(file, self.id.clone(), self.pending_choices.clone())?;
        Ok((path, listener))
    }
}

/// The page for a change from the old world to the new one.
pub fn page(o: &Options, old: &World, new: &World) -> Result<Page> {
    if o.every == 0 {
        return Err("--every must be at least 1".into());
    }
    if o.judge_from >= o.ticks {
        return Err("--judge-from must be less than --ticks".into());
    }
    let changes = store::changes(old, new);
    // Both films are seen from one place: the first view of the new file.
    let view = new.scene.views.first().ok_or(
        "the new world file has no view to film from: add `N.view <degrees>`, `N.position x y z` and `N.target x y z`",
    )?;
    let size = render::Size::default();
    let mut renderer = Renderer::with_mode(size, o.mode)?
        .ok_or("this machine cannot draw: no review page was made")?;

    let mut rules = match o.rules {
        Some(dir) => {
            let work = std::env::temp_dir().join(format!("eng-review-{}", std::process::id()));
            Some(RuleDir::open(dir, &work)?)
        }
        None => None,
    };
    let (before, left) = side("Before", o.old, old, view, &mut renderer, o, &mut rules)?;
    let (after, right) = side("After", o.new, new, view, &mut renderer, o, &mut rules)?;
    let lines: Vec<String> = changes.iter().map(|c| string(&c.to_string())).collect();
    // In the permanent record, preserve both complete lines so each
    // side is meaningful without parsing the compact arrow notation.
    let changes: Vec<Value> = changes
        .iter()
        .map(|c| {
            let line = |value: &String| format!("{} {value}", c.key);
            json!({"before": c.old.as_ref().map(line), "after": c.new.as_ref().map(line)})
        })
        .collect();
    let mut seen_from = format!(
        "view {}, at {}, looking at {}, {} degrees",
        view.id,
        numbers(&view.position),
        numbers(&view.target),
        view.fov
    );
    // The view goes into the page and the review identifier. Preserve older
    // review identifiers when the original judge lighting is selected.
    if let render::RenderMode::Pbr(_) = o.mode {
        seen_from.push_str(", PBR lighting");
    }
    let facts = json!({
        "ticks": o.ticks, "judgeFrom": o.judge_from, "every": o.every,
        "ticksPerSecond": kernel::TICKS_PER_SECOND, "width": size.width, "height": size.height,
        "view": seen_from, "changes": changes, "sides": [left, right]
    });
    let id = record::id(&facts);
    // Queue choices are independent of approval of this particular film.
    let queue = choices::entries()?;
    let pending_choices = queue
        .iter()
        .filter(|v| v["choice"].is_null())
        .filter_map(|v| v["id"].as_str().map(str::to_owned))
        .collect();
    let queue = rmcp::serde_json::to_string(&queue)?.replace('<', "\\u003c");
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
    Ok(Page {
        fragment: PAGE.replace(SLOT, &data).replace("/*__QUEUE__*/[]", &queue),
        pending_choices,
        id,
        facts,
    })
}
