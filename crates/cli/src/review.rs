//! `eng review`: a change to a world file as a film, for the director.
//!
//! Runs the old and the new world file for the same ticks with the same
//! inputs and rules, records where every body is, and writes one HTML file
//! that plays the two runs side by side with the changed values and the
//! judges' numbers. The page itself is `review/page.html`; this module only
//! makes its data.

use judges::Watch;
use kernel::{BodyKind, Fnv64, InputLog, Kernel, Result, Shape};
use script::RuleDir;
use std::{fmt::Write as _, path::Path};
use store::{IntentKind, World};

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
    let words: Vec<String> = values.iter().map(|v| format!("{v:.4}")).collect();
    format!("[{}]", words.join(","))
}

/// One run of one world file, as JSON, and the hash of the world at its end.
fn side(name: &str, file: &Path, world: &World, o: &Options) -> Result<(String, u64)> {
    let mut kernel = Kernel::new(&world.scene);
    let mut rules = match o.rules {
        Some(dir) => {
            let work = std::env::temp_dir().join(format!("eng-review-{}", std::process::id()));
            Some(RuleDir::open(dir, &work)?)
        }
        None => None,
    };
    let frame = |kernel: &mut Kernel| {
        let mut values = Vec::new();
        for b in kernel.bodies() {
            values.extend(b.position);
            values.extend(b.rotation);
        }
        numbers(&values)
    };
    let mut frames = vec![frame(&mut kernel)];
    let mut watch = Watch::new();
    for tick in 1..=o.ticks {
        let input = o.inputs.at(kernel.tick());
        if let Some(rules) = &mut rules {
            rules.rules().run(&mut kernel, input)?;
        }
        kernel.step(input);
        if tick > o.judge_from {
            watch.observe(&mut kernel, world);
        }
        if tick % o.every == 0 {
            frames.push(frame(&mut kernel));
        }
    }

    let bodies: Vec<String> = (world.scene.bodies.iter())
        .map(|b| {
            let shape = match b.shape {
                Shape::Box(e) => format!("[\"box\",{},{},{}]", e[0], e[1], e[2]),
                Shape::Ball(r) => format!("[\"ball\",{r}]"),
            };
            let fixed = b.kind == BodyKind::Static;
            format!("{{\"id\":{},\"fixed\":{fixed},\"shape\":{shape}}}", b.id)
        })
        .collect();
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
    // What a `hold` asks for, so the page can draw it.
    let holds: Vec<String> = (world.intents.iter())
        .filter(|i| i.kind == IntentKind::Hold)
        .map(|i| {
            format!(
                "{{\"id\":{},\"body1\":{},\"body2\":{},\"anchor1\":{},\"anchor2\":{},\"tolerance\":{}}}",
                i.id,
                i.body1,
                i.body2,
                numbers(&i.anchor1),
                numbers(&i.anchor2),
                i.tolerance
            )
        })
        .collect();
    let hash = kernel.state_hash();
    let json = format!(
        "{{\"name\":{},\"file\":{},\"hash\":\"{hash:016x}\",\"bodies\":[{}],\"frames\":[{}],\"verdicts\":[{}],\"holds\":[{}]}}",
        string(name),
        string(&file.display().to_string()),
        bodies.join(","),
        frames.join(","),
        verdicts.join(","),
        holds.join(",")
    );
    Ok((json, hash))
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
    // The bodies a changed line belongs to: a body's own lines, and both
    // bodies of a changed joint or intent.
    let mut changed: Vec<u64> = Vec::new();
    for c in &changes {
        let Some(id) = c.key.split('.').next().and_then(|o| o.parse::<u64>().ok()) else {
            continue;
        };
        for world in [&old, &new] {
            if world.scene.bodies.iter().any(|b| b.id == id) {
                changed.push(id);
            }
            let joints = world.scene.joints.iter().filter(|j| j.id == id);
            changed.extend(joints.flat_map(|j| [j.body1, j.body2]));
            let intents = world.intents.iter().filter(|i| i.id == id);
            changed.extend(intents.flat_map(|i| [i.body1, i.body2]));
        }
    }
    changed.sort_unstable();
    changed.dedup();

    let (before, hash_before) = side("Before", o.old, &old, o)?;
    let (after, hash_after) = side("After", o.new, &new, o)?;
    // The review ID names exactly what was shown: both runs and the change.
    let mut id = Fnv64::new();
    id.write_u64(hash_before);
    id.write_u64(hash_after);
    id.write_u64(o.ticks);
    id.write_u64(o.judge_from);
    for c in &changes {
        c.to_string().bytes().for_each(|b| id.write_u64(b as u64));
    }
    let id = format!("{:016x}", id.finish());

    let lines: Vec<String> = changes.iter().map(|c| string(&c.to_string())).collect();
    let ids: Vec<String> = changed.iter().map(u64::to_string).collect();
    let data = format!(
        "{{\"id\":\"{id}\",\"ticks\":{},\"judgeFrom\":{},\"every\":{},\"ticksPerSecond\":{},\"changes\":[{}],\"changed\":[{}],\"sides\":[{before},{after}]}}",
        o.ticks,
        o.judge_from,
        o.every,
        kernel::TICKS_PER_SECOND,
        lines.join(","),
        ids.join(",")
    );
    assert_eq!(
        PAGE.matches(SLOT).count(),
        1,
        "review/page.html has one data slot"
    );
    Ok((PAGE.replace(SLOT, &data), id))
}
