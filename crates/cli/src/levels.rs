//! A directed graph of ordinary authored worlds. Each level keeps its own
//! simulation clock. The player's input log and output movie share a single
//! clock across the whole journey, including revisits.
mod cuts;
mod manifest;
mod player;
mod present;
mod relight;
mod save;
#[cfg(test)]
mod tests;
pub(crate) mod trials;
pub(crate) use manifest::Manifest;
pub(crate) use player::player;
pub(crate) use present::{pictures, present};

use crate::{
    Args, Session,
    play::changes,
    story::trace::{LevelFrame, Trace},
};
use kernel::{Edit, Fnv64, Input, Kernel, Result, View};
use manifest::Level;
use save::{Progress, Record, Slot};
use script::Sound;
use std::{
    fmt::Write as _,
    path::Path,
    sync::Arc,
    thread::{self, JoinHandle},
};
use store::{dialogue::Panel, sound::Sounds};

// Check the literal argument before file_name() can turn "file/." or
// "file/" into a readable file or a writable checkpoint.
fn require_file_argument(path: &Path) -> Result<()> {
    if path.to_string_lossy().ends_with(['/', '\\', '.']) {
        return Err(format!("expected a file path, got {}", path.display()).into());
    }
    Ok(())
}

// Retire at most one large replay log at a time. The old simulation app,
// including all of its thread-local resources, stays on the game thread.
#[derive(Default)]
struct Retirement(Option<JoinHandle<()>>);

impl Retirement {
    const MIN_EDITS: usize = 16 * 1024;

    fn release(&mut self, old: Kernel) {
        if self.0.as_ref().is_some_and(|job| !job.is_finished()) {
            return; // A rapid second exit takes the synchronous path.
        }
        let history = old.into_snapshot();
        if history.edits.len() < Self::MIN_EDITS {
            return;
        }
        self.finish();
        // A failed spawn drops the closure and its owned history here.
        self.0 = thread::Builder::new()
            .name("retire-level".into())
            .spawn(move || drop(history))
            .ok();
    }

    fn finish(&mut self) {
        if let Some(job) = self.0.take() {
            let _ = job.join();
        }
    }
}

impl Drop for Retirement {
    fn drop(&mut self) {
        self.finish();
    }
}

pub(crate) struct Journey {
    map: Arc<Manifest>,
    active: usize,
    pub session: Session,
    pub sounds: Sounds,
    pub now: u64,
    pub first: u64,
    pub hash: u64,
    pub record: String,
    pub local_record: String,
    raw: Input,
    offset: u64,
    pub(crate) progress: Progress,
    retirement: Option<Retirement>,
    event: String,
    evidence: String,
    trace: Option<Trace>,
    answer: Option<(usize, usize)>,
}

fn enter(level: &Level, carried: &[Edit]) -> Result<Kernel> {
    let mut kernel = Kernel::new(&level.world.scene);
    if !carried.is_empty() {
        kernel.apply(carried)?;
    }
    if let Some(script) = &level.dialogue {
        script.install(&mut kernel)?;
    }
    Ok(kernel)
}

impl Journey {
    pub fn open(args: &Args) -> Result<(Self, Vec<Sound>)> {
        Self::open_observed(args, |_| {}, |_, _| {})
    }

    /// Only a saved replay reports progress. Reserve its last tick for the
    /// exact checkpoint comparison, even if a proof also falls on that tick.
    pub fn open_observed(
        args: &Args,
        picture: impl FnMut(u64),
        checked: impl FnMut(u64, u64),
    ) -> Result<(Self, Vec<Sound>)> {
        args.unique()?;
        let map = Manifest::load(&args.file()?, Path::new(args.req("levels")?))?;
        Self::from_manifest(args, map, picture, checked)
    }

    pub(crate) fn from_manifest(
        args: &Args,
        map: Manifest,
        picture: impl FnMut(u64),
        checked: impl FnMut(u64, u64),
    ) -> Result<(Self, Vec<Sound>)> {
        let session = Session::new(enter(&map.levels[0], &[])?, args, None)?;
        Self::start(args, Arc::new(map), session, picture, checked)
    }

    fn start(
        args: &Args,
        map: Arc<Manifest>,
        mut session: Session,
        mut picture: impl FnMut(u64),
        mut checked: impl FnMut(u64, u64),
    ) -> Result<(Self, Vec<Sound>)> {
        let sounds = map.sounds.clone();
        let rules = session
            .rules
            .as_mut()
            .ok_or("--levels needs --rules")?
            .rules();
        if rules.names().is_empty() {
            return Err("--levels needs at least one registered rule".into());
        }
        let (progress, resume) = Slot::open(args, &map, rules.revision())?;
        let offset = resume.as_ref().map_or(0, |r| r.tick);
        let first = if args.opt("from").is_some() {
            args.num("from")?
        } else {
            offset
        };
        let mut j = Self {
            map,
            active: 0,
            session,
            sounds,
            now: 0,
            first,
            hash: 0,
            record: String::new(),
            local_record: String::new(),
            raw: Input::default(),
            offset,
            progress: Progress::default(),
            retirement: None,
            event: String::new(),
            evidence: String::new(),
            trace: None,
            answer: None,
        };
        j.measure();
        picture(j.hash);
        let mut cues = Vec::new();
        j.onsets(&mut cues);
        if resume.is_some() {
            checked(0, first);
        }
        // Re-run the raw inputs in a fresh kernel. They must reproduce all
        // previous level changes as well as an actual save point.
        for tick in 0..first {
            let log = resume.as_ref().map_or(&j.session.inputs, |r| &r.inputs);
            cues.extend(j.step(log.at(tick))?);
            picture(j.hash);
            if let Some(data) = &resume
                && j.now.is_multiple_of(u64::from(kernel::TICKS_PER_SECOND))
            {
                let proof = (j.now / u64::from(kernel::TICKS_PER_SECOND) - 1) as usize;
                if data.proof[proof] != j.hash {
                    return Err(format!("progress replay differs at tick {}", j.now).into());
                }
                if j.now < first {
                    checked(j.now, first);
                }
            }
        }
        if resume.is_some() {
            progress.as_ref().unwrap().verify(j.checkpoint())?;
            checked(j.now, first);
            println!(
                "resumed {} tick {} local {}",
                j.level().name,
                j.now,
                j.local()
            );
        }
        j.progress = Progress::new(progress);
        j.trace = args
            .opt("trace")
            .map(|path| match args.opt("watch") {
                Some(selection) => Trace::watched(path, selection, args.opt("details")),
                None => Trace::levels(path, args.opt("details"), args.opt("physics").is_some()),
            })
            .transpose()?;
        let mark = cues.partition_point(|c| c.tick < first);
        j.observe(&cues[mark..])?;
        Ok((j, cues))
    }

    pub(crate) fn start_window(&mut self) {
        self.progress.play();
        self.retirement = Some(Retirement::default());
    }

    pub fn local(&self) -> u64 {
        self.session.kernel.tick()
    }

    pub fn level(&self) -> &Level {
        &self.map.levels[self.active]
    }

    /// Validated worlds in declaration order, starting at the current one.
    pub fn worlds(&self) -> impl Iterator<Item = &store::World> {
        let (before, rest) = self.map.levels.split_at(self.active);
        rest.iter().chain(before).map(|level| &level.world)
    }

    pub fn end(&self, steps: u64) -> Result<u64> {
        self.first
            .checked_add(steps)
            .ok_or_else(|| "level duration overflows the tick counter".into())
    }

    pub fn input(&self) -> Input {
        self.session.inputs.at(self.now - self.offset)
    }

    pub fn answering(&self) -> bool {
        self.level()
            .dialogue
            .as_ref()
            .is_some_and(|d| d.answering(self.session.kernel.structure(), 1))
    }

    pub fn panel(&self) -> Option<Panel> {
        self.level()
            .dialogue
            .as_ref()?
            .panel(self.session.kernel.structure())
    }

    pub fn subtitle(&self) -> Option<&str> {
        let level = self.level();
        if level
            .dialogue
            .as_ref()
            .and_then(|d| d.name(self.session.kernel.structure()))
            .is_some()
        {
            return None;
        }
        level.timeline.as_ref()?.subtitle(self.local())
    }

    pub fn view(&self) -> Result<View> {
        let scene = self.session.kernel.structure();
        let level = self.level();
        if let Some(track) = &level.timeline
            && let Some(view) = track.view(self.local(), scene)?
        {
            return Ok(view);
        }
        scene
            .views
            .iter()
            .find(|v| v.id == level.view)
            .cloned()
            .ok_or_else(|| format!("level {} has lost view {}", level.name, level.view).into())
    }

    fn onsets(&self, cues: &mut Vec<Sound>) {
        if let Some(track) = &self.level().timeline {
            cues.extend(track.sounds(self.local()).map(|name| Sound {
                tick: self.now,
                name: name.into(),
                output: Default::default(),
            }));
        }
    }

    fn measure(&mut self) {
        let mut h = Fnv64::new();
        h.write(self.level().name.as_bytes());
        h.write_u64(self.local());
        h.write_u64(self.session.kernel.state_hash());
        self.hash = h.finish();
        if self.now != 0 && self.now.is_multiple_of(u64::from(kernel::TICKS_PER_SECOND)) {
            write!(&mut self.evidence, " {:016x}", self.hash).unwrap();
        }
    }

    fn checkpoint(&self) -> Record<'_> {
        Record {
            tick: self.now,
            level: &self.level().name,
            local: self.local(),
            state: self.hash,
            event: &self.event,
            evidence: &self.evidence,
            inputs: &self.record,
        }
    }

    fn step(&mut self, raw: Input) -> Result<Vec<Sound>> {
        let here = &self.map.levels[self.active];
        let local = self.session.kernel.tick();
        let mut input = raw.clone();
        if let Some(track) = &here.timeline {
            track.apply(local, &mut input);
        }
        let before = self.session.kernel.structure();
        let finished = before
            .outcome
            .as_ref()
            .filter(|o| matches!(o.result.as_str(), "won" | "lost"))
            .cloned();
        let armed: Vec<_> = here
            .exits
            .iter()
            .map(|(key, _)| key)
            .chain(&here.checkpoints)
            .filter(|key| before.values[*key] <= 0.)
            .collect();
        let mut cues = mcp::playback::step_observed(
            &mut self.session.kernel,
            self.session.rules.as_mut(),
            Some(&here.world.sounds),
            input,
            here.dialogue.as_ref(),
            |prev, applied, answer| {
                self.answer = answer.map(|line| (self.active, line));
                self.local_record += &changes(local, prev, applied);
            },
        )
        .map_err(|error| {
            // These are the input clocks, before either advances or the stage changes.
            format!(
                "{error} (stage={} global_tick={} local_tick={local})",
                here.name, self.now
            )
        })?;
        self.record += &changes(self.now, &self.raw, &raw);
        self.raw = raw;
        self.now += 1;
        for cue in &mut cues {
            cue.tick = self.now;
        }
        self.event.clear();
        let scene = self.session.kernel.structure();
        if let Some(final_outcome) = finished {
            // A return to "playing" here would rearm checkpoints on the
            // following tick, even during a replay of a lost game.
            if scene.outcome.as_ref() != Some(&final_outcome) {
                return Err(format!(
                    "level {} changed terminal outcome {} {} on tick {local}",
                    here.name, final_outcome.result, final_outcome.score
                )
                .into());
            }
        } else {
            // Status reports like "playing" leave navigation active until
            // the first win or loss.
            let mut raised = armed.into_iter().filter(|key| scene.values[*key] > 0.);
            let first = raised.next();
            if let Some(key) = first
                && let Some(other) = raised.next()
            {
                return Err(format!(
                    "level {} raised {key} and {other} on tick {local}",
                    here.name
                )
                .into());
            }
            if let Some(result @ ("won" | "lost")) =
                scene.outcome.as_ref().map(|o| o.result.as_str())
            {
                if let Some(key) = first {
                    return Err(format!(
                        "level {} raised {key} and reported {result} on tick {local}",
                        here.name
                    )
                    .into());
                }
                if result == "won" {
                    self.event = "won".into();
                }
            } else if let Some(key) = first {
                if let Some((_, to)) = here.exits.iter().find(|(flag, _)| flag == key) {
                    let carry: Vec<_> = self
                        .map
                        .carry
                        .iter()
                        .map(|k| Edit::Value(k.clone(), scene.values[k]))
                        .collect();
                    let next = &self.map.levels[*to];
                    let kernel = enter(next, &carry)?;
                    self.event = format!("exit {} {key} {}", here.name, next.name);
                    self.active = *to;
                    let old = std::mem::replace(&mut self.session.kernel, kernel);
                    if let Some(retirement) = &mut self.retirement {
                        retirement.release(old);
                    }
                    self.local_record.clear();
                } else {
                    self.event = format!("checkpoint {key}");
                }
            }
        }
        self.onsets(&mut cues);
        self.measure();
        Ok(cues)
    }

    pub fn advance(&mut self, input: Input) -> Result<Vec<Sound>> {
        self.advance_with(input, |event| println!("{event}"))
    }

    fn advance_with(&mut self, input: Input, event: impl FnOnce(&str)) -> Result<Vec<Sound>> {
        let cues = self.step(input)?;
        self.observe(&cues)?;
        if !self.event.is_empty() {
            event(&format!(
                "{} tick {} local {}",
                self.event,
                self.now,
                self.local()
            ));
            let mut progress = std::mem::take(&mut self.progress);
            progress.commit(self.checkpoint())?;
            self.progress = progress;
        }
        Ok(cues)
    }

    fn observe(&mut self, cues: &[Sound]) -> Result<()> {
        if let Some(mut trace) = self.trace.take() {
            self.write_frame(&mut trace, cues)?;
            self.trace = Some(trace);
        }
        Ok(())
    }

    fn write_frame(&mut self, trace: &mut Trace, cues: &[Sound]) -> Result<()> {
        let view = self.view()?;
        let subtitle = self.subtitle().unwrap_or("").to_string();
        let level = &self.map.levels[self.active];
        let frame = LevelFrame {
            lights: &level.world.lighting,
            tick: self.now,
            name: &level.name,
            hash: self.hash,
            event: &self.event,
            raw: &self.raw,
            answer: self
                .answer
                .map(|(i, line)| (self.map.levels[i].name.as_str(), line)),
        };
        trace.frame(
            &mut self.session.kernel,
            &view,
            &subtitle,
            cues,
            level.dialogue.as_ref(),
            Some(frame),
        )
    }

    pub fn status(&self) -> String {
        let mut report = String::new();
        if let Some(o) = &self.session.kernel.structure().outcome {
            writeln!(report, "outcome {} {}", o.result, o.score).unwrap();
        }
        writeln!(report, "level {} local {}", self.level().name, self.local()).unwrap();
        write!(report, "ok tick {} hash {:016x}", self.now, self.hash).unwrap();
        report
    }
}
