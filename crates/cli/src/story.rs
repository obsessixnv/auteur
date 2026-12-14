//! Direction is a function of the tick. To start at T, replay the entire
//! input prefix without drawing it. See decision 0095 for frame boundaries.
mod trace;

use crate::{Args, Session, highlight::soundtrack, play::changes};
use kernel::{Input, Kernel, Result, View};
use script::Sound;
use std::{fmt::Write as _, path::Path};
use store::{
    World,
    dialogue::{Dialogue, Panel},
    timeline::Timeline,
};

/// Shared clock and input path for run, film and the local window.
/// The scene and its solver stay inside Session. The sheet has no cursor.
pub(crate) struct Playback {
    pub session: Session,
    track: Option<Timeline>,
    dialogue: Option<Dialogue>,
    default_view: u64,
    pub first: u64,
    trace: Option<trace::Trace>,
}

impl Playback {
    pub fn new(world: &World, args: &Args, default_view: u64) -> Result<Self> {
        let path = args.opt("timeline");
        let conversation = args.opt("dialogue");
        let strings = args.opt("strings").map(Path::new);
        if strings.is_some() && conversation.is_none() {
            return Err("--strings needs --dialogue".into());
        }
        if path.is_none()
            && conversation.is_none()
            && (args.opt("from").is_some() || args.opt("trace").is_some())
        {
            return Err("--from and --trace need --timeline or --dialogue".into());
        }
        let dialogue = conversation
            .map(|p| Dialogue::load(Path::new(p), strings, &world.scene))
            .transpose()?;
        let first = args.opt("from").map_or(Ok(0), |_| args.num("from"))?;
        let track = path
            .map(|p| Timeline::load(Path::new(p), &world.scene, &world.sounds))
            .transpose()?;
        if track.as_ref().is_some_and(Timeline::has_intents) && args.opt("rules").is_none() {
            return Err("character instructions need --rules to interpret stage_ actions".into());
        }
        let mut session = Session::new(
            Kernel::with_epoch_ticks(&world.scene, args.epoch()?),
            args,
            Some(world.sounds.clone()),
        )?;
        if track.as_ref().is_some_and(Timeline::has_intents)
            && session
                .rules
                .as_mut()
                .is_none_or(|r| r.rules().names().is_empty())
        {
            return Err("character instructions need at least one game rule".into());
        }
        if let Some(script) = &dialogue {
            script.install(&mut session.kernel)?;
        }
        let trace = args
            .opt("trace")
            .map(|p| trace::Trace::create(p, dialogue.is_some()))
            .transpose()?;
        Ok(Self {
            session,
            track,
            dialogue,
            default_view,
            first,
            trace,
        })
    }

    pub fn end(&self, count: u64) -> Result<u64> {
        self.first
            .checked_add(count)
            .ok_or_else(|| "timeline start plus duration overflows the tick counter".into())
    }

    pub fn view(&self) -> Result<View> {
        let kernel = &self.session.kernel;
        let scene = kernel.structure();
        if let Some(track) = &self.track
            && let Some(view) = track.view(kernel.tick(), scene)?
        {
            return Ok(view);
        }
        scene
            .views
            .iter()
            .find(|v| v.id == self.default_view)
            .cloned()
            .ok_or_else(|| format!("view {} is no longer in the world", self.default_view).into())
    }

    pub fn subtitle(&self) -> Option<&str> {
        if self
            .dialogue
            .as_ref()
            .and_then(|d| d.name(self.session.kernel.structure()))
            .is_some()
        {
            return None;
        }
        self.track.as_ref()?.subtitle(self.session.kernel.tick())
    }

    pub fn panel(&self) -> Option<Panel> {
        self.dialogue
            .as_ref()?
            .panel(self.session.kernel.structure())
    }

    pub fn answering(&self, player: u32) -> bool {
        self.dialogue
            .as_ref()
            .is_some_and(|script| script.answering(self.session.kernel.structure(), player))
    }

    fn onsets(&self, cues: &mut Vec<Sound>) {
        if let Some(track) = &self.track {
            let tick = self.session.kernel.tick();
            cues.extend(track.sounds(tick).map(|name| Sound {
                output: Default::default(),
                tick,
                name: name.into(),
            }));
        }
    }

    /// Return all prior cues to the mixer so a note already sounding
    /// starts partway through. Only report onsets at the first new frame.
    pub fn seek(&mut self, mut record: Option<&mut String>) -> Result<Vec<Sound>> {
        // Diagnostics only. The replay itself always uses the fixed tick rate.
        let start = std::time::Instant::now();
        let mut history = Vec::new();
        self.onsets(&mut history);
        for tick in 0..self.first {
            let input = self.session.inputs.at(tick);
            history.extend(self.advance(input, record.as_deref_mut())?);
        }
        if self.first == 0 {
            self.observe(&history)?;
        } else {
            eprintln!(
                "timeline replay {} ticks in {:.3} ms",
                self.first,
                start.elapsed().as_secs_f64() * 1000.
            );
        }
        Ok(history)
    }

    pub fn advance(&mut self, mut input: Input, record: Option<&mut String>) -> Result<Vec<Sound>> {
        let tick = self.session.kernel.tick();
        if let Some(track) = &self.track {
            track.apply(tick, &mut input);
        }
        let mut cues = if let Some(script) = &self.dialogue {
            let previous = script.recorded(self.session.kernel.last_input());
            let applied = script.route(&mut self.session.kernel, &previous, &input)?;
            if let Some(log) = record {
                *log += &changes(tick, &previous, &input);
            }
            let cursor = script.cursor(self.session.kernel.structure());
            let events = self.session.step_with(applied)?;
            script.after_step(&mut self.session.kernel, cursor)?;
            events
        } else {
            if let Some(log) = record {
                *log += &changes(tick, self.session.kernel.last_input(), &input);
            }
            self.session.step_with(input)?
        };
        // A rule at tick t produces the state and sound of picture t + 1.
        for cue in &mut cues {
            cue.tick = self.session.kernel.tick();
        }
        self.onsets(&mut cues);
        if self.session.kernel.tick() >= self.first {
            self.observe(&cues)?;
        }
        Ok(cues)
    }

    fn observe(&mut self, cues: &[Sound]) -> Result<()> {
        if let Some(mut log) = self.trace.take() {
            let view = self.view()?;
            let subtitle = self.subtitle().unwrap_or("").to_string();
            log.write(
                &mut self.session.kernel,
                &view,
                &subtitle,
                cues,
                self.dialogue.as_ref(),
            )?;
            self.trace = Some(log);
        }
        Ok(())
    }
}

pub(super) fn present(args: &Args, draw: bool) -> Result<()> {
    let mut options = vec![
        "timeline", "trace", "from", "rules", "ticks", "inputs", "hashes", "view", "dialogue",
        "strings",
    ];
    if draw {
        options.extend(["out", "size", "render"]);
    } else {
        options.push("epoch");
        args.req("hashes")?;
    }
    args.allow(&options)?;
    let world = store::load(&args.file()?)?;
    let mut show = Playback::new(&world, args, crate::view_of(&world, args)?)?;
    let last = show.end(args.num("ticks")?)?;
    let mut cues = show.seek(None)?;
    let mut film = if draw {
        let out = Path::new(args.req("out")?);
        Some(
            render::Film::with_mode(out, crate::size_of(args)?, args.render_mode()?)?
                .ok_or("this machine cannot draw: no film was made")?,
        )
    } else {
        None
    };
    let mut hashes = String::new();
    let mut cameras = crate::mix::Cameras::default();
    for tick in show.first..=last {
        let before = if tick == show.first {
            cues.partition_point(|c| c.tick < tick)
        } else {
            let at = cues.len();
            let input = show.session.inputs.at(tick - 1);
            cues.extend(show.advance(input, None)?);
            at
        };
        for cue in &cues[before..] {
            println!("{cue}");
        }
        let bodies = show.session.kernel.bodies();
        let scene = show.session.kernel.structure();
        let hash = scene.frame_hash_at(&bodies, tick);
        writeln!(hashes, "{tick} {hash:016x}")?;
        if let Some(film) = film.as_mut() {
            let panel = show.panel();
            let looks = render::Looks::from(&world)
                .with_subtitle(show.subtitle())
                .with_dialogue(panel.as_ref());
            let view = show.view()?;
            cameras.see(tick, &view);
            film.shot(tick, scene, &bodies, &view, &world.labels, looks)?;
        }
    }
    if show.dialogue.is_some()
        && let Some(result) = &show.session.kernel.structure().outcome
    {
        println!("outcome {} {}", result.result, result.score);
    }
    if let Some(path) = args.opt("hashes") {
        crate::write_file(path, &hashes)?;
    }
    if let Some(film) = film {
        let dir = Path::new(args.req("out")?);
        let audio = soundtrack::timeline(dir, &cues, &world.sounds, show.first, last, &cameras)?;
        crate::finish_film(&film, audio.as_deref(), &mut show.session.kernel)?;
    }
    Ok(())
}
