//! Local sockets must keep moving when a compositor slows an unfocused
//! window. Keep all rule contexts, transports and the fixed clock on one
//! worker. Only the main thread touches Bevy and the OS window.
use crate::Args;
use kernel::Result;
use render::{Shown, Size, WindowInput};
use std::{
    sync::{
        Arc, Mutex,
        mpsc::{self, Receiver, SyncSender, TrySendError},
    },
    thread,
    time::Duration,
};

struct Opening {
    size: Size,
    relative_mouse: bool,
    title: String,
    speaker: Option<render::Speaker>,
    initial: Shown,
    ready: SyncSender<()>,
    pictures: Receiver<()>,
    displayed: SyncSender<()>,
    swap: Arc<Mutex<Swap>>,
}

#[derive(Default)]
struct Swap {
    input: WindowInput,
    latest: Option<(Shown, bool)>,
}

pub(super) struct Screen(SyncSender<Opening>);

/// Only a complete presentation can replace the last one. A slow window
/// may miss intermediate poses, never a click, a cue or the final pose.
impl Screen {
    pub fn play(
        self,
        size: Size,
        initial: Shown,
        audio: bool,
        relative_mouse: bool,
        mut update: impl FnMut(&mut WindowInput, &mut bool) -> Result<Option<Shown>>,
    ) -> Result<()> {
        let swap = Arc::new(Mutex::new(Swap::default()));
        let (ready, start) = mpsc::sync_channel(1);
        let (send, pictures) = mpsc::sync_channel(1);
        let (displayed, ack) = mpsc::sync_channel(1);
        let (feed, speaker) = audio.then(render::sound_pipe).unzip();
        self.0
            .send(Opening {
                size,
                relative_mouse,
                title: initial.title.clone(),
                speaker,
                initial,
                ready,
                pictures,
                displayed,
                swap: swap.clone(),
            })
            .map_err(|_| "local window did not open")?;
        if start.recv().is_err() {
            return Ok(());
        }

        let mut input = WindowInput::default();
        loop {
            swap.lock().unwrap().input.hand_over(&mut input);
            let mut last = false;
            let Some(mut next) = update(&mut input, &mut last)? else {
                return Ok(());
            };
            if let Some(feed) = &feed {
                feed.append(&next.pcm);
                next.pcm.clear();
            }
            swap.lock().unwrap().latest = Some((next, last));
            if let Err(TrySendError::Disconnected(_)) = send.try_send(()) {
                return Ok(());
            }
            if last && ack.recv().is_err() {
                return Ok(());
            }
            // This is the socket poll interval. Only Pace grants fixed
            // simulation ticks and the host still grants every guest tick.
            thread::sleep(Duration::from_millis(4));
        }
    }
}

impl Opening {
    fn draw(self, prepared: render::PreparedPlay) -> Result<()> {
        let Self {
            size,
            relative_mouse,
            title,
            speaker,
            initial,
            ready,
            pictures,
            displayed,
            swap,
        } = self;
        let mut initial = Some(initial);
        let mut starting = true;
        let mut confirm = false;
        let game = move |input: &mut WindowInput| {
            input.relative_mouse(relative_mouse);
            if confirm {
                // Bevy ran the preceding update with the exact final frame.
                confirm = false;
                let _ = displayed.send(());
            }
            input.hand_over(&mut swap.lock().unwrap().input);
            // Upload the real world before opening the input window.
            if let Some(preview) = initial.take() {
                return Ok(Some(preview));
            }
            if starting {
                starting = false;
                let _ = ready.send(());
            }
            while pictures.recv().is_ok() {
                if let Some((frame, last)) = swap.lock().unwrap().latest.take() {
                    confirm = last;
                    return Ok(Some(frame));
                }
            }
            Ok(None)
        };
        prepared.local_window(size, &title, Box::new(game), speaker)
    }
}

/// Construct the non-Send host or guest on its owning thread. Constructor
/// errors close the opening channel. Closing the window wakes the worker.
pub(super) fn run(args: &Args, game: fn(&Args, Screen) -> Result<()>) -> Result<()> {
    let prepared = args
        .render_mode()?
        .prepare_materials(std::iter::empty())
        .with_blood(args.blood()?);
    thread::scope(|scope| {
        let (send, open) = mpsc::sync_channel(1);
        let handle = thread::Builder::new()
            .name("local-session".into())
            .stack_size(8 * 1024 * 1024)
            .spawn_scoped(scope, move || game(args, Screen(send)))?;
        let drawn = match open.recv() {
            Ok(window) => window.draw(prepared),
            Err(_) => Ok(()),
        };
        handle
            .join()
            .map_err(|_| "local session stopped unexpectedly")??;
        drawn
    })
}
