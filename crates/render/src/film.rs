//! A film: one picture per tick in a directory, and one video file of them
//! if `ffmpeg` is on this machine.

use crate::{Label, Looks, Picture, Renderer, Result, Size, View};
use kernel::{BodyState, Scene};
use std::{
    path::{Path, PathBuf},
    process::{Command, Stdio},
    sync::mpsc::{self, Receiver, SyncSender},
    thread::{self, JoinHandle},
    time::{Duration, Instant},
};

/// The mean time to draw and save one picture should stay under this. It is
/// a budget for reports, measured outside the simulation; see
/// docs/milestones/f2-report.md for the measured numbers.
pub const PICTURE_BUDGET: Duration = Duration::from_millis(40);

pub struct Film {
    renderer: Renderer,
    dir: PathBuf,
    first_tick: Option<u64>,
    pictures: Vec<PathBuf>,
    spent: Duration,
    worst: Duration,
}

struct Shot {
    start: Instant,
    path: PathBuf,
    picture: Picture,
}

impl Shot {
    fn save(self) -> Result<(Self, Instant)> {
        self.picture.save(&self.path)?;
        Ok((self, Instant::now()))
    }
}

// One worker owns at most one picture. Its reply fits even if drawing or
// simulation fails and the caller drops the recorder without collecting it.
struct Writer {
    send: Option<SyncSender<Shot>>,
    saved: Receiver<Result<(Shot, Instant)>>,
    worker: Option<JoinHandle<()>>,
}

impl Writer {
    fn new() -> Result<Self> {
        let (send, jobs) = mpsc::sync_channel::<Shot>(0);
        let (done, saved) = mpsc::sync_channel(1);
        let worker = thread::Builder::new()
            .name("film-png".into())
            .spawn(move || {
                while let Ok(shot) = jobs.recv() {
                    if done.send(shot.save()).is_err() {
                        break;
                    }
                }
            })?;
        Ok(Self {
            send: Some(send),
            saved,
            worker: Some(worker),
        })
    }
}

impl Drop for Writer {
    fn drop(&mut self) {
        self.send.take();
        if let Some(worker) = self.worker.take() {
            let _ = worker.join();
        }
    }
}

/// A film that overlaps one PNG save with the next draw. Call `finish`
/// to check the last write and recover the film with all its paths ready.
#[must_use]
pub struct Recording {
    film: Film,
    pending: Option<Writer>,
    last_save: Option<Instant>,
}

impl Recording {
    fn collect(&mut self) -> Result<Option<Writer>> {
        let Some(writer) = self.pending.take() else {
            return Ok(None);
        };
        let (shot, end) = writer.saved.recv().map_err(|_| "film writer stopped")??;
        self.film.record(shot, end, self.last_save);
        self.last_save = Some(end);
        Ok(Some(writer))
    }

    /// The new picture may still be encoding on return. Previous pictures
    /// are complete. World access and both settling draws stay on this thread.
    #[allow(clippy::too_many_arguments)]
    pub fn shot_at<'a>(
        &mut self,
        tick: u64,
        local_tick: u64,
        scene: &Scene,
        bodies: &[BodyState],
        view: &View,
        labels: &[Label],
        looks: impl Into<Looks<'a>>,
    ) -> Result<()> {
        let shot = self.film.draw(
            tick,
            local_tick,
            scene,
            bodies,
            view,
            labels,
            looks.into(),
            self.pending.is_some(),
        )?;
        let writer = match self.collect()? {
            Some(writer) => writer,
            None => Writer::new()?,
        };
        writer
            .send
            .as_ref()
            .unwrap()
            .send(shot)
            .map_err(|_| "film writer stopped")?;
        self.pending = Some(writer);
        Ok(())
    }

    pub fn finish(mut self) -> Result<Film> {
        self.collect()?;
        Ok(self.film)
    }
}

/// A shorter retake must never inherit trailing pictures or sound. There
/// may be user files here, so don't try to clean a previous take in place.
fn prepare(dir: &Path) -> Result<()> {
    std::fs::create_dir_all(dir).map_err(|e| format!("cannot make {}: {e}", dir.display()))?;
    for entry in std::fs::read_dir(dir)? {
        let file = entry?.file_name();
        let name = file.to_string_lossy().to_ascii_lowercase();
        if (name.starts_with("tick_") && name.ends_with(".png"))
            || matches!(
                name.as_str(),
                "timeline.wav" | "soundtrack.wav" | "highlight.txt" | "film.mp4"
            )
        {
            return Err(format!(
                "{} already contains film output {}, use a fresh directory for this take",
                dir.display(),
                file.to_string_lossy()
            )
            .into());
        }
    }
    Ok(())
}

impl Film {
    /// Local pigment presentation for this film.
    pub fn with_blood(mut self, blood: crate::Blood) -> Self {
        self.renderer.set_blood(blood);
        self
    }

    /// Starts a film in `dir`, which is made if it is not there. `Ok(None)`
    /// if this machine cannot draw.
    pub fn new(dir: &Path, size: Size) -> Result<Option<Self>> {
        Self::with_mode(dir, size, crate::RenderMode::default())
    }

    pub fn with_mode(dir: &Path, size: Size, mode: crate::RenderMode) -> Result<Option<Self>> {
        prepare(dir)?;
        let Some(renderer) = Renderer::with_mode(size, mode)? else {
            return Ok(None);
        };
        Ok(Some(Self {
            renderer,
            dir: dir.to_path_buf(),
            first_tick: None,
            pictures: Vec::new(),
            spent: Duration::ZERO,
            worst: Duration::ZERO,
        }))
    }

    /// Draws the world at `tick` and saves it as `tick_NNNNNN.png`. Ticks
    /// must come one after the other.
    pub fn shot<'a>(
        &mut self,
        tick: u64,
        scene: &Scene,
        bodies: &[BodyState],
        view: &View,
        labels: &[Label],
        looks: impl Into<Looks<'a>>,
    ) -> Result<&Path> {
        self.shot_at(tick, tick, scene, bodies, view, labels, looks)
    }

    /// Use a continuous movie clock while each newly loaded level starts
    /// its effects at local tick zero.
    #[allow(clippy::too_many_arguments)]
    pub fn shot_at<'a>(
        &mut self,
        tick: u64,
        local_tick: u64,
        scene: &Scene,
        bodies: &[BodyState],
        view: &View,
        labels: &[Label],
        looks: impl Into<Looks<'a>>,
    ) -> Result<&Path> {
        let shot = self.draw(
            tick,
            local_tick,
            scene,
            bodies,
            view,
            labels,
            looks.into(),
            false,
        )?;
        let (shot, end) = shot.save()?;
        self.record(shot, end, None);
        Ok(self.pictures.last().unwrap())
    }

    /// Start a batched recording. Synchronous callers can keep using `shot`.
    pub fn recording(self) -> Recording {
        Recording {
            film: self,
            pending: None,
            last_save: None,
        }
    }

    #[allow(clippy::too_many_arguments)]
    fn draw(
        &mut self,
        tick: u64,
        local_tick: u64,
        scene: &Scene,
        bodies: &[BodyState],
        view: &View,
        labels: &[Label],
        looks: Looks<'_>,
        pending: bool,
    ) -> Result<Shot> {
        let first = *self.first_tick.get_or_insert(tick);
        if tick != first + self.pictures.len() as u64 + u64::from(pending) {
            return Err(
                format!("a film has one picture per tick: tick {tick} does not follow").into(),
            );
        }
        // The clock is read to report the cost of drawing, not to draw.
        let start = Instant::now();
        let path = self.dir.join(format!("tick_{tick:06}.png"));
        let picture =
            self.renderer
                .frame(scene, bodies, view, labels, looks.at_tick(local_tick))?;
        Ok(Shot {
            start,
            path,
            picture,
        })
    }

    fn record(&mut self, shot: Shot, end: Instant, previous_end: Option<Instant>) {
        // Count the union of draw-to-save intervals, including cold startup
        // and the last save. Exclude only gaps with no film work in progress.
        let start = shot.start;
        self.spent += end - previous_end.unwrap_or(start).max(start);
        self.worst = self.worst.max(end - start);
        self.renderer.recycle(shot.picture);
        self.pictures.push(shot.path);
    }

    pub fn pictures(&self) -> &[PathBuf] {
        &self.pictures
    }

    /// One line on the cost of the pictures so far.
    pub fn cost(&self) -> String {
        let n = self.pictures.len().max(1) as u32;
        let mean = self.spent / n;
        format!(
            "{} pictures, mean {:.1} ms and worst {:.1} ms each, budget {} ms: {}; drawn by {}",
            self.pictures.len(),
            mean.as_secs_f64() * 1000.0,
            self.worst.as_secs_f64() * 1000.0,
            PICTURE_BUDGET.as_millis(),
            if mean <= PICTURE_BUDGET {
                "within budget"
            } else {
                "OVER BUDGET"
            },
            self.renderer.adapter()
        )
    }

    /// Mean time per picture so far.
    pub fn mean(&self) -> Duration {
        self.spent / self.pictures.len().max(1) as u32
    }

    /// Writes `film.mp4` in the directory from the pictures, if `ffmpeg` is
    /// on this machine. `Ok(None)` if it is not.
    pub fn video(&self) -> Result<Option<PathBuf>> {
        self.video_with_soundtrack(None)
    }

    /// The caller aligns the beginning of the audio to the first picture.
    pub fn video_with_soundtrack(&self, track: Option<&Path>) -> Result<Option<PathBuf>> {
        let Some(first) = self.first_tick else {
            return Ok(None);
        };
        let out = self.dir.join("film.mp4");
        let mut command = Command::new("ffmpeg");
        command
            .args(["-y", "-loglevel", "error", "-framerate"])
            .arg(kernel::TICKS_PER_SECOND.to_string())
            .arg("-start_number")
            .arg(first.to_string())
            .arg("-i")
            .arg(self.dir.join("tick_%06d.png"));
        if let Some(path) = track {
            // -frames:v can stop muxing before the last audio packet.
            // Limit both streams to the same time interval instead.
            let seconds = self.pictures.len() as f64 / f64::from(kernel::TICKS_PER_SECOND);
            command
                .arg("-i")
                .arg(path)
                .args([
                    "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-t",
                ])
                .arg(seconds.to_string());
        } else {
            command.args(["-frames:v", &self.pictures.len().to_string()]);
        }
        let run = command
            .args(["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18"])
            .arg(&out)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .output();
        match run {
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(None),
            Err(e) => Err(format!("cannot run ffmpeg: {e}").into()),
            Ok(done) if done.status.success() => Ok(Some(out)),
            Ok(done) => {
                Err(format!("ffmpeg: {}", String::from_utf8_lossy(&done.stderr).trim()).into())
            }
        }
    }
}

#[test]
fn a_new_film_cannot_inherit_or_remove_parts_of_a_previous_take() {
    let dir = std::env::temp_dir().join(format!("retake-{}", std::process::id()));
    std::fs::create_dir(&dir).unwrap();
    let notes = dir.join("notes.md");
    std::fs::write(&notes, b"keep").unwrap();
    for seed in 0..20u32 {
        let n = seed.wrapping_mul(1_664_525).wrapping_add(1_013_904_223) % 3_600_000;
        for name in [
            format!("tick_{n:06}.png"),
            "timeline.wav".into(),
            "soundtrack.wav".into(),
            "film.mp4".into(),
            "highlight.txt".into(),
        ] {
            prepare(&dir).unwrap();
            let file = dir.join(&name);
            std::fs::write(&file, n.to_le_bytes()).unwrap();
            let reason = prepare(&dir).unwrap_err().to_string();
            assert!(reason.contains(&name) && reason.contains("fresh directory"));
            assert_eq!(std::fs::read(&file).unwrap(), n.to_le_bytes());
            std::fs::remove_file(file).unwrap();
        }
    }
    assert_eq!(std::fs::read(&notes).unwrap(), b"keep");
    std::fs::remove_file(notes).unwrap();
    std::fs::remove_dir(dir).unwrap();
}
