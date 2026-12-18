//! Pause at a committed tick, without advancing the simulation or feeding
//! the editor's keystrokes to a rule. The observed image is a settled
//! game frame with the current assets. It never includes the desktop.
mod rehearsal;
#[cfg(test)]
mod tests;

use crate::Args;
use kernel::{Kernel, Result};
use mcp::notes::{Capture, save};
use rehearsal::Rehearsal;
use render::{Looks, MAX_NOTE_CHARS, NoteKey, RenderMode, Renderer, Shown, Size, WindowInput};
use std::{fs, path::PathBuf, time::Instant};

#[derive(Default)]
struct Editor {
    text: Option<String>,
    save: bool,
    frames: u64,
}

impl Editor {
    /// Returns true if this frame belongs to the director. That includes
    /// the frame on which the director commits or cancels an observation.
    fn process(&mut self, keys: impl IntoIterator<Item = NoteKey>) -> bool {
        let mut freeze = self.text.is_some();
        for key in keys {
            let Some(text) = &mut self.text else {
                if key == NoteKey::Toggle {
                    self.text = Some(String::new());
                    freeze = true;
                    self.frames = 0;
                }
                continue;
            };
            match key {
                NoteKey::Toggle | NoteKey::Cancel => {
                    self.text = None;
                    break;
                }
                NoteKey::Enter if !text.trim().is_empty() => {
                    self.save = true;
                    break;
                }
                NoteKey::Backspace => {
                    text.pop();
                }
                NoteKey::Type(c)
                    if !c.is_control()
                        && !matches!(c, '\u{2028}' | '\u{2029}')
                        && text.chars().count() < MAX_NOTE_CHARS =>
                {
                    text.push(c);
                }
                _ => {}
            }
        }
        if freeze {
            self.frames += 1;
        }
        freeze
    }
}

pub(super) struct Notebook {
    pub(super) world: PathBuf,
    size: Size,
    mode: RenderMode,
    blood: render::Blood,
    editor: Editor,
    camera: Option<Renderer>,
    rehearsal: Option<Rehearsal>,
    pictures: Option<(PathBuf, u64)>,
    message: Option<(u64, String)>,
}

impl Notebook {
    pub fn new(
        args: &Args,
        first: u64,
        end: Option<u64>,
        size: Size,
        mode: RenderMode,
    ) -> Result<Self> {
        let rehearsal = args
            .opt("rehearse-notes")
            .map(|path| Rehearsal::parse(&fs::read_to_string(path)?, first, end))
            .transpose()?;
        let pictures = if let Some(dir) = args.opt("note-frames") {
            if rehearsal.is_none() {
                return Err("--note-frames needs --rehearse-notes".into());
            }
            fs::create_dir(dir)
                .map_err(|e| format!("give --note-frames a fresh directory ({dir}): {e}"))?;
            Some((PathBuf::from(dir), 0))
        } else {
            None
        };
        Ok(Self {
            world: args.file()?,
            size,
            mode,
            blood: args.blood()?,
            editor: Editor::default(),
            camera: None,
            rehearsal,
            pictures,
            message: None,
        })
    }

    pub fn read(&mut self, input: &mut WindowInput, tick: u64) -> bool {
        let physical = input.note_keys();
        let freeze = match &mut self.rehearsal {
            Some(events) => self.editor.process(events.edge(tick)),
            None => self.editor.process(physical),
        };
        if freeze {
            input.consume_note_keys();
        }
        freeze
    }

    pub fn until(&self, tick: u64) -> u64 {
        self.rehearsal.as_ref().map_or(u64::MAX, |r| r.until(tick))
    }

    fn image(&mut self, world: &store::World, frame: &Shown) -> Result<Vec<u8>> {
        if self.camera.is_none() {
            self.camera = Renderer::with_mode(self.size, self.mode)?;
        }
        let camera = self.camera.as_mut().ok_or("cannot draw the paused game")?;
        camera.set_blood(self.blood);
        let looks = Looks::from(world)
            .at_tick(frame.tick)
            .with_subtitle(frame.subtitle.as_deref())
            .with_dialogue(frame.dialogue.as_ref())
            .with_director_note(frame.director_note.as_deref());
        let pic = camera.frame(
            &frame.scene,
            &frame.bodies,
            &frame.view,
            &frame.labels,
            looks,
        )?;
        let bytes = pic.png()?;
        camera.recycle(pic);
        Ok(bytes)
    }

    fn capture(
        &mut self,
        world: &store::World,
        frame: &Shown,
        kernel: &Kernel,
        inputs: &str,
    ) -> Result<(String, Vec<u8>)> {
        let bytes = self.image(world, frame)?;
        let state = kernel.snapshot();
        if state.world_tick() != frame.tick {
            return Err("paused picture and snapshot are from different ticks".into());
        }
        let hash = frame.scene.frame_hash_at(&frame.bodies, frame.tick);
        let id = save(Capture {
            world: &self.world,
            tick: frame.tick,
            hash,
            text: self.editor.text.as_deref().ok_or("no open note")?,
            view: frame.view.id,
            mode: match self.mode {
                RenderMode::Judge => "judge",
                RenderMode::Pbr(_) => "pbr",
                RenderMode::Balanced => "balanced",
                RenderMode::Rays => "rays",
            },
            rehearsal: self.rehearsal.is_some(),
            picture: &bytes,
            snapshot: &state.to_text(),
            inputs,
        })?;
        println!("note {id} tick {} hash {hash:016x}", frame.tick);
        Ok((id, bytes))
    }

    /// Commit before adding the editor to the frame. Retain the text in
    /// case a human needs to retry a save after a filesystem error.
    pub fn show(
        &mut self,
        world: &store::World,
        frame: &mut Shown,
        kernel: &Kernel,
        inputs: &str,
        frozen: bool,
    ) -> Result<()> {
        let mut clean = None;
        if std::mem::take(&mut self.editor.save) {
            let start = Instant::now();
            match self.capture(world, frame, kernel, inputs) {
                Ok((id, bytes)) => {
                    eprintln!(
                        "saved {id} after {} paused frames in {:.3} ms",
                        self.editor.frames,
                        start.elapsed().as_secs_f64() * 1000.
                    );
                    self.message = Some((
                        frame.tick.saturating_add(120),
                        format!("Note {id} saved at tick {}", frame.tick),
                    ));
                    clean = Some(bytes);
                    self.editor.text = None;
                }
                Err(e) if self.rehearsal.is_some() => return Err(e),
                Err(e) => {
                    let msg = format!("Could not save note at tick {}. {e}", frame.tick);
                    eprintln!("{msg}");
                    self.message = Some((frame.tick, msg));
                }
            }
        }
        frame.director_note = self.editor.text.clone();
        if let Some((until, msg)) = &self.message
            && frame.tick <= *until
        {
            frame.title.push_str(" · ");
            frame.title.push_str(msg);
        }
        if frozen && self.pictures.is_some() {
            let bytes = match clean {
                Some(bytes) => bytes,
                None => self.image(world, frame)?,
            };
            if let Some((folder, index)) = &mut self.pictures {
                fs::write(folder.join(format!("frame_{index:06}.png")), bytes)?;
                *index += 1;
            }
        }
        Ok(())
    }
}
