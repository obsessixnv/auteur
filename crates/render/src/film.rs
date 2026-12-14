//! A film: one picture per tick in a directory, and one video file of them
//! if `ffmpeg` is on this machine.

use crate::{Label, Looks, Renderer, Result, Size, View};
use kernel::{BodyState, Scene};
use std::{
    path::{Path, PathBuf},
    process::{Command, Stdio},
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
        let first = *self.first_tick.get_or_insert(tick);
        if tick != first + self.pictures.len() as u64 {
            return Err(
                format!("a film has one picture per tick: tick {tick} does not follow").into(),
            );
        }
        // The clock is read to report the cost of drawing, not to draw.
        let start = Instant::now();
        let path = self.dir.join(format!("tick_{tick:06}.png"));
        let picture = self.renderer.frame(
            scene,
            bodies,
            view,
            labels,
            looks.into().at_tick(local_tick),
        )?;
        picture.save(&path)?;
        self.renderer.recycle(picture);
        let took = start.elapsed();
        self.spent += took;
        self.worst = self.worst.max(took);
        self.pictures.push(path);
        Ok(self.pictures.last().unwrap())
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
