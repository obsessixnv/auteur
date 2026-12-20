//! `eng play`: a game in a window, played with keyboard, pointer or controller
//! (docs/decisions/0015).
//!
//! The window and the keys are the render crate's. This file turns keys into
//! named actions for the players, runs the rules and the kernel at 60 ticks
//! a second of the machine's clock, and writes down the input of every tick,
//! so that a session that was played can be run again without a window and
//! gives the same world.

mod audio;
mod campaign;
mod clock;
mod controller;
mod evidence;
mod launch;
mod notes;
mod pacing;
mod resume;
mod together;

pub(crate) use campaign::handoff;
pub(crate) use controller::PadSample;
pub use together::{host, join};

use crate::{Args, Session, mix::Mixer, story::Playback};
use controller::Pad;
use evidence::Hashes;
use kernel::{Input, Result};
use std::{cell::RefCell, collections::BTreeMap, fmt::Write as _, rc::Rc, time::Instant};

/// The keys of play mode when the game gives no table of its own. One key
/// may give several actions, so that one table serves games that name their
/// actions differently.
const KEYS: &str = "\
# key action
left left
left x=-1
a left
a x=-1
right right
right x=1
d right
d x=1
up up
up forward
up z=-1
w up
w forward
w z=-1
down down
down back
down z=1
s down
s back
s z=1
space jump
space fire
enter ok
e on
q off
";

/// At most this many ticks are run in one frame of the window. A machine
/// that cannot keep up plays slower; it does not skip ticks.
const TICKS_PER_FRAME: u64 = 5;

#[derive(Debug, PartialEq)]
struct Binding {
    player: u32,
    action: String,
    value: i32,
}

/// A keyboard and the selected controller can share a window. Old
/// runners need a two-column table, even when every key is player 1's.
#[derive(Debug, Default, PartialEq)]
pub struct Keys {
    bindings: BTreeMap<String, Vec<Binding>>,
    numbered: bool,
    split: bool,
}

impl Keys {
    pub fn numbered(&self) -> bool {
        self.numbered
    }

    /// The socket assigns one seat to each window.
    fn single(text: &str) -> Result<Self> {
        let keys = Self::parse(text)?;
        if keys.split {
            return Err("host and join take one seat per window. Give --keys a player 1 table or use play for a shared window".into());
        }
        Ok(keys)
    }

    /// Each line gives a key, an action (optionally with =value)
    /// and an optional player number. Two columns still mean player 1.
    pub fn parse(text: &str) -> Result<Self> {
        let mut keys = Self::default();
        for (n, line) in text.lines().enumerate() {
            let line = line.split('#').next().unwrap().trim();
            if line.is_empty() {
                continue;
            }
            let err = |what: &str| format!("keys line {}: {what}", n + 1);
            let words: Vec<&str> = line.split_whitespace().collect();
            let (key, action, player) = match words[..] {
                [key, action] => (key, action, 1),
                [key, action, who] => {
                    let player = who
                        .parse::<u32>()
                        .ok()
                        .filter(|n| (1..=4).contains(n))
                        .ok_or_else(|| err("player must be 1, 2, 3 or 4"))?;
                    keys.numbered = true;
                    keys.split |= player != 1;
                    (key, action, player)
                }
                _ => return Err(err("expected `key action[=value] [player]`").into()),
            };
            let (action, value) = match action.split_once('=') {
                Some((action, value)) => match value.parse::<i32>() {
                    Ok(value) if value != 0 => (action, value),
                    _ => return Err(err("a value is a whole number that is not 0").into()),
                },
                None => (action, 1),
            };
            if !kernel::is_name(action) {
                return Err(err(&format!("`{action}` is not an action name")).into());
            }
            if key == "escape" {
                return Err(err("`escape` closes the window and cannot be given an action").into());
            }
            keys.bindings
                .entry(key.to_string())
                .or_default()
                .push(Binding {
                    player,
                    action: action.to_string(),
                    value,
                });
        }
        Ok(keys)
    }

    /// Held keys arrive in name order. The later key wins a conflict
    /// only when both the action and the player are the same.
    pub fn input(&self, held: &[String]) -> Input {
        let mut input = Input::default();
        for key in held {
            for binding in self.bindings.get(key).into_iter().flatten() {
                input.hold(binding.player, &binding.action, binding.value);
            }
        }
        input
    }

    fn relative_mouse(&self) -> bool {
        self.bindings.contains_key("mouse_dx") || self.bindings.contains_key("mouse_dy")
    }

    pub(crate) fn mouse_input(&self, input: &mut Input, (delta, buttons): ([i32; 2], [bool; 3])) {
        for (down, key) in buttons
            .into_iter()
            .zip(["mouse_left", "mouse_right", "mouse_middle"])
        {
            if down && let Some(bindings) = self.bindings.get(key) {
                for b in bindings {
                    input.hold(b.player, &b.action, b.value);
                }
            }
        }
        for (d, key) in delta.into_iter().zip(["mouse_dx", "mouse_dy"]) {
            if d != 0
                && let Some(bindings) = self.bindings.get(key)
            {
                for b in bindings {
                    input.hold(b.player, &b.action, d.saturating_mul(b.value.signum()));
                }
            }
        }
    }

    fn sample(
        &self,
        window: &mut render::WindowInput,
        pad: &mut controller::Pad,
        input: &mut Input,
        typing: bool,
    ) {
        input.merge(&pad.input(self, window.shortcuts(typing)));
        self.mouse_input(input, window.mouse_sample(typing));
        window.tick(input, typing);
    }
}

/// The lines of an input log that take a world from one tick's input to the
/// next: for each player, what begins and what ends at `tick`.
pub fn changes(tick: u64, before: &Input, now: &Input) -> String {
    let mut by_player: BTreeMap<u32, Vec<String>> = BTreeMap::new();
    for (player, action, _) in before.iter() {
        if !now.held(player, action) {
            by_player
                .entry(player)
                .or_default()
                .push(format!("-{action}"));
        }
    }
    for (player, action, value) in now.iter() {
        if before.value(player, action) != value {
            let change = match value {
                1 => format!("+{action}"),
                v => format!("+{action}={v}"),
            };
            by_player.entry(player).or_default().push(change);
        }
    }
    let mut out = String::new();
    for (player, changes) in by_player {
        writeln!(out, "{tick} {player} {}", changes.join(" ")).unwrap();
    }
    out
}

/// What a session of play mode left behind.
#[derive(Default)]
struct Played {
    /// The input of every tick, as an input log.
    record: String,
    tick: u64,
    hash: u64,
    outcome: Option<kernel::Outcome>,
}

fn key_table(args: &Args, file: &std::path::Path) -> Result<String> {
    // The table the command names, or `play.keys` beside the world file, or
    // the built-in one.
    let beside = file.with_file_name("play.keys");
    let keys = match args.opt("keys") {
        Some(path) => std::fs::read_to_string(path)
            .map_err(|e| format!("cannot read keys {path}: {e}"))
            .map(Some)?,
        None if beside.is_file() => Some(std::fs::read_to_string(&beside)?),
        None => None,
    };
    Ok(keys.unwrap_or_else(|| KEYS.into()))
}

fn check_display() -> Result<()> {
    if std::env::var_os("WAYLAND_DISPLAY").is_none()
        && std::env::var_os("DISPLAY").is_none()
        && cfg!(all(unix, not(target_os = "macos")))
    {
        return Err("play needs a display: neither WAYLAND_DISPLAY nor DISPLAY is set".into());
    }

    Ok(())
}

/// Only the window reads the clock. Drop excess wall time, never a tick.
#[derive(Default)]
struct Pace {
    start: Option<Instant>,
    origin: u64,
    dropped: u64,
    previous: f64,
}

impl Pace {
    // Keep handing the opening pose to the window while it prepares
    // shaders. The network host owns a separate clock and calls due directly.
    fn local_due(&mut self, preparing: bool, done: u64, limit: Option<u64>) -> u64 {
        if preparing {
            return 0;
        }
        self.grant(Instant::now(), done, limit, true)
    }

    // Resume with a new wall-clock origin. A minute spent typing contributes
    // zero ticks, even on the first frame back or after a slow save.
    fn hold(&mut self, done: u64) {
        self.start = None;
        self.origin = done;
        self.dropped = 0;
        self.previous = 0.;
    }

    fn due(&mut self, done: u64, limit: Option<u64>) -> u64 {
        self.grant(Instant::now(), done, limit, false)
    }

    fn grant(&mut self, now: Instant, done: u64, limit: Option<u64>, local: bool) -> u64 {
        // The first step can pay for physics and rule setup. Present it
        // once before starting the normal clock, even after a slow launch.
        if local && done == 1 && self.origin == 0 {
            self.hold(done);
        }
        let start = *self.start.get_or_insert(now);
        let ticks = (now - start).as_secs_f64() * f64::from(kernel::TICKS_PER_SECOND);
        let gap = ticks - self.previous;
        self.previous = ticks;
        let due = ticks as u64;
        let behind = due.saturating_sub(done - self.origin + self.dropped);
        let remaining = limit.map_or(u64::MAX, |l| l.saturating_sub(done));
        if local && done == 0 {
            return behind.min(1).min(remaining);
        }
        // A little jitter near 60 Hz can turn two single updates into a
        // double step and a repeat. Defer a just-due second tick without
        // discarding its debt. Slower displays still get full catch-up.
        if local && behind == 2 && gap < 1.5 && ticks.fract() < 0.25 {
            return 1.min(remaining);
        }
        let run = behind.min(TICKS_PER_FRAME).min(remaining);
        self.dropped += behind - run;
        run
    }
}

fn shown(
    world: &store::World,
    scene: kernel::Scene,
    bodies: Vec<kernel::BodyState>,
    view: u64,
    name: &str,
    tick: u64,
) -> Result<render::Shown> {
    // A rule may have moved the view.
    let seen = (scene.views.iter().find(|v| v.id == view))
        .ok_or_else(|| format!("view {view} is no longer in the world"))?
        .clone();
    let title = match &scene.outcome {
        Some(o) => format!("{name}: {} {} (tick {})", o.result, o.score, tick),
        None => format!("{name}: tick {}", tick),
    };
    Ok(render::Shown {
        tick,
        scene,
        bodies,
        view: seen,
        labels: world.labels.clone(),
        subtitle: None,
        dialogue: None,
        director_note: None,
        lighting: world.lighting.clone(),
        colours: world.colours.clone(),
        roughness: world.roughness.clone(),
        models: world.models.clone(),
        skins: world.skins.clone(),
        rigs: world.rigs.clone(),
        deforms: world.deforms.clone(),
        sounds: Vec::new(),
        pcm: Vec::new(),
        title,
    })
}

pub fn play(args: &Args, started: Instant) -> Result<()> {
    let loading = Instant::now();
    if args.opt("levels").is_some() {
        return campaign::play(args, started, loading);
    }
    args.allow(&[
        "rules",
        "inputs",
        "keys",
        "record",
        "hashes",
        "for",
        "view",
        "size",
        "pad",
        "timeline",
        "from",
        "trace",
        "audio",
        "render",
        "blood",
        "dialogue",
        "strings",
        "pacing",
        "cover",
        "title",
        "rehearse-notes",
        "note-frames",
    ])?;
    let mut hashes = Hashes::new(args)?;
    let file = args.file()?;
    let size = crate::size_of(args)?;
    let mode = args.render_mode()?;
    let prepared = mode
        .prepare_materials(std::iter::empty())
        .with_blood(args.blood()?);
    let limit = match args.opt("for") {
        Some(_) => Some(args.num("for")?),
        None => None,
    };
    let keys = Keys::parse(&key_table(args, &file)?)?;
    let mut pad = Pad::new(args.opt("pad"), Some(0))?;
    check_display()?;

    launch::open(
        args,
        started,
        size,
        mode,
        move || store::load(&file),
        move |args, world, name| {
            let view = crate::view_of(&world, args)?;
            let audio = audio::enabled(args, &world.sounds)?;
            let mut show = Playback::new(&world, args, view)?;
            let end = limit.map(|duration| show.end(duration)).transpose()?;
            let mut notes = notes::Notebook::new(args, show.first, end, size, mode)?;
            // A note needs the input prefix even in a game without --record.
            let mut summary = Played::default();
            let history = show.seek(Some(&mut summary.record), |kernel| {
                hashes.push(|| kernel.state_hash())
            })?;
            let played = Rc::new(RefCell::new((summary, hashes)));
            let result = played.clone();
            let mut mixer = Mixer::default();
            let mut first = Vec::new();
            if audio {
                mixer.block(
                    show.first,
                    &history,
                    &world.sounds,
                    (&show.view()?).into(),
                    &mut first,
                )?;
            }
            let report = pacing::Pacing::new(args, started, loading)?;
            let intervals = report.clone();
            let mut pace = Pace::default();

            let window = name.clone();
            let title = args.opt("title").map(String::from);
            let game =
                move |window_input: &mut render::WindowInput| -> Result<Option<render::Shown>> {
                    window_input.relative_mouse(keys.relative_mouse());
                    let name = &window;
                    let now = show.session.kernel.tick();
                    let done = now - show.first;
                    let frozen = notes.read(window_input, now);
                    let ended =
                        !frozen && (window_input.escape() || limit.is_some_and(|l| done >= l));
                    let mut pcm = if frozen || window_input.preparing() {
                        Vec::new()
                    } else {
                        std::mem::take(&mut first)
                    };
                    if frozen {
                        pace.hold(done);
                    } else if !ended {
                        let run = pace
                            .local_due(window_input.preparing(), done, limit)
                            .min(notes.until(now));
                        for _ in 0..run {
                            let tick = show.session.kernel.tick();
                            let mut input = show.session.inputs.at(tick);
                            let typing =
                                !show.answering(1) && show.session.kernel.structure().typing(1);
                            keys.sample(window_input, &mut pad, &mut input, typing);
                            let (played, hashes) = &mut *result.borrow_mut();
                            let cues = show.advance(input, Some(&mut played.record))?;
                            hashes.push(|| show.session.kernel.state_hash());
                            if audio {
                                mixer.block(
                                    tick + 1,
                                    &cues,
                                    &world.sounds,
                                    (&show.view()?).into(),
                                    &mut pcm,
                                )?;
                            }
                        }
                    }
                    let kernel = &mut show.session.kernel;
                    let bodies = kernel.bodies();
                    let scene = kernel.structure().clone();
                    {
                        let played = &mut result.borrow_mut().0;
                        played.tick = kernel.tick();
                        played.hash = kernel.state_hash();
                        played.outcome = scene.outcome.clone();
                    }
                    if ended {
                        return Ok(None);
                    }
                    let mut frame = shown(&world, scene, bodies, view, name, kernel.tick())?;
                    if let Some(title) = &title {
                        frame.title.clone_from(title)
                    }
                    frame.view = show.view()?;
                    frame.subtitle = show.subtitle().map(String::from);
                    frame.dialogue = show.panel();
                    notes.show(
                        &world,
                        &mut frame,
                        &show.session.kernel,
                        &result.borrow().0.record,
                        frozen,
                    )?;
                    frame.pcm = pcm;
                    intervals.frame(show.session.kernel.tick(), frozen, window_input);
                    Ok(Some(frame))
                };
            let finish = Box::new(move |args: &Args, run: Result<()>| {
                // What was played is written down even if the game failed at a tick.
                let (played, hashes) = &*played.borrow();
                if let Some(path) = args.opt("record") {
                    let head = format!("# played with `eng play {name}`: {} ticks\n", played.tick);
                    hashes.record(path, &format!("{head}{}", played.record))?;
                }
                run?;
                report.report();
                hashes.write(args, played.tick, played.hash)?;
                if let Some(o) = &played.outcome {
                    println!("outcome {} {}", o.result, o.score);
                }
                println!("ok tick {} hash {:016x}", played.tick, played.hash);
                Ok(())
            });
            Ok(launch::Window {
                prepared,
                game: Box::new(game),
                audio,
                finish,
            })
        },
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    use kernel::InputLog;

    #[test]
    fn opening_the_local_window_spends_no_ticks() {
        let mut pace = Pace::default();
        for _ in 0..5 {
            assert_eq!(pace.local_due(true, 0, Some(300)), 0);
            assert!(pace.start.is_none());
        }
        assert_eq!(pace.local_due(false, 0, Some(300)), 0);
        assert!(pace.start.is_some());
        assert_eq!(pace.dropped, 0);
        pace.hold(7);
        assert_eq!(pace.local_due(false, 7, Some(300)), 0);
        assert!(pace.start.is_some());
        let mut connected = Pace::default();
        assert_eq!(connected.due(0, Some(300)), 0);
        assert!(connected.start.is_some());
    }

    #[test]
    fn local_clock_shows_the_first_step_and_defers_only_small_jitter() {
        let start = Instant::now();
        let at = |ms| start + std::time::Duration::from_millis(ms);
        let mut pace = Pace::default();
        assert_eq!(pace.grant(at(0), 0, None, true), 0);
        assert_eq!(pace.grant(at(16), 0, None, true), 0);
        assert_eq!(pace.grant(at(70), 0, None, true), 1);
        assert_eq!(pace.grant(at(130), 1, None, true), 0);
        assert_eq!(pace.grant(at(147), 1, None, true), 1);
        // Two ticks due after a small boundary crossing. Preserve both.
        assert_eq!(pace.grant(at(163), 2, None, true), 0);
        assert_eq!(pace.grant(at(181), 2, None, true), 1);
        assert_eq!(pace.grant(at(185), 3, None, true), 1);
        assert_eq!(pace.dropped, 0);
        // A slow frame, a long stall and the final limit retain their caps.
        assert_eq!(pace.grant(at(215), 4, None, true), 2);
        assert_eq!(pace.grant(at(415), 6, None, true), TICKS_PER_FRAME);
        assert_eq!(pace.dropped, 12 - TICKS_PER_FRAME);
        assert_eq!(pace.grant(at(475), 11, Some(12), true), 1);
    }

    #[test]
    fn host_clock_never_waits_for_the_window() {
        let start = Instant::now();
        let mut pace = Pace::default();
        let mut advance = |ms, done| {
            pace.grant(
                start + std::time::Duration::from_millis(ms),
                done,
                None,
                false,
            )
        };
        assert_eq!(advance(0, 0), 0);
        assert_eq!(advance(17, 0), 1);
        assert_eq!(advance(33, 1), 0);
        assert_eq!(advance(51, 1), 2);
    }

    fn held(keys: &[&str]) -> Vec<String> {
        keys.iter().map(|k| k.to_string()).collect()
    }

    #[test]
    fn keys_give_named_actions_to_player_1() {
        let keys = Keys::parse(KEYS).unwrap();
        let input = keys.input(&held(&["a", "space", "f7"]));
        assert_eq!(input.to_text(), "1:fire 1:jump 1:left 1:x=-1");
        assert!(keys.input(&held(&[])).is_empty());
        // Two keys for one action: the later key name stands.
        assert_eq!(keys.input(&held(&["a", "d"])).value(1, "x"), 1);

        let own =
            Keys::parse("space fire\nspace power=110  # a hard shot\n\n1 power=20\n").unwrap();
        assert_eq!(own.input(&held(&["space"])).to_text(), "1:fire 1:power=110");
        for bad in [
            "space",
            "space fire now",
            "space Fire",
            "space power=0",
            "space power=x",
            "escape quit",
        ] {
            assert!(Keys::parse(bad).is_err(), "`{bad}` was read");
        }
    }

    #[test]
    fn the_default_controls_give_the_documented_actions() {
        let keys = Keys::parse(KEYS).unwrap();
        for (names, expected) in [
            ("left a", "1:left 1:x=-1"),
            ("right d", "1:right 1:x"),
            ("up w", "1:forward 1:up 1:z=-1"),
            ("down s", "1:back 1:down 1:z"),
            ("space", "1:fire 1:jump"),
            ("enter", "1:ok"),
            ("e", "1:on"),
            ("q", "1:off"),
        ] {
            for name in names.split_whitespace() {
                assert_eq!(keys.input(&held(&[name])).to_text(), expected, "{name}");
            }
        }
    }

    #[test]
    fn what_is_written_down_reads_back_as_the_same_inputs() {
        // The input of eight ticks, with two players, values and a gap.
        let ticks = [
            "",
            "1:left",
            "1:left 1:jump",
            "1:left 2:aim=110",
            "1:power=20 2:aim=-3",
            "",
            "",
            "1:x=3 1:z=-2",
        ];
        let inputs: Vec<Input> = (ticks.iter())
            .map(|t| {
                if t.is_empty() {
                    Input::default()
                } else {
                    Input::parse(t).unwrap()
                }
            })
            .collect();
        let mut record = String::new();
        let mut before = Input::default();
        for (tick, input) in inputs.iter().enumerate() {
            record += &changes(tick as u64, &before, input);
            before = input.clone();
        }
        assert!(
            record.starts_with("1 1 +left\n2 1 +jump\n3 1 -jump\n3 2 +aim=110\n"),
            "{record}"
        );
        let log = InputLog::parse(&record).unwrap();
        for (tick, input) in inputs.iter().enumerate() {
            assert_eq!(&log.at(tick as u64), input, "tick {tick}");
        }
        assert_eq!(changes(9, &before, &before), "");
    }
}
