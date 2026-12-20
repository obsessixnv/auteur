//! Open the window while reading a large game. Only the local asset
//! inventory is read off thread. Rules, seeking, input and the final
//! recording belong to the same owner as in an ordinary launch.
use super::{Args, Result, audio};
use std::{
    cell::RefCell,
    path::Path,
    rc::Rc,
    sync::mpsc::{self, TryRecvError},
    thread,
    time::Instant,
};

type Finish = Box<dyn FnOnce(&Args, Result<()>) -> Result<()>>;

pub(super) struct Window {
    pub prepared: render::PreparedPlay,
    pub game: render::Game,
    pub audio: bool,
    pub finish: Finish,
}

pub(super) fn open<W: Send + 'static>(
    args: &Args,
    started: Instant,
    size: render::Size,
    mode: render::RenderMode,
    read: impl FnOnce() -> Result<W> + Send,
    prepare: impl FnOnce(&Args, W, String) -> Result<Window> + 'static,
) -> Result<()> {
    let name = args.file()?.display().to_string();
    let title = args.window_title()?.unwrap_or(&name).to_owned();
    let Some(file) = args.opt("cover") else {
        let window = prepare(args, read()?, name)?;
        let run = window
            .prepared
            .play(size, &title, window.game, window.audio);
        return (window.finish)(args, run);
    };
    let cover = store::panel::Atlas::cover(Path::new(file))?;
    let sound = audio::requested(args)?;
    let config = args.clone();
    let finish = Rc::new(RefCell::new(None));
    let end = finish.clone();
    let mut setup = Some((prepare, name));
    let mut first = true;
    let run = thread::scope(|scope| {
        // One result, even if the player closes the window during import.
        // On early close join the reader before returning to the caller.
        let (send, receive) = mpsc::sync_channel(1);
        let job = thread::Builder::new()
            .name("auteur-load".into())
            .spawn_scoped(scope, move || {
                let _ = send.send(read());
            })?;
        let run = mode.play_while_loading(size, &title, &cover, sound, move || {
            if first {
                first = false;
                if config.opt("pacing") == Some("summary") {
                    println!(
                        "pacing cover first_update_ms {:.3}",
                        started.elapsed().as_secs_f64() * 1000.
                    );
                }
            }
            let data = match receive.try_recv() {
                Ok(data) => data?,
                Err(TryRecvError::Empty) => return Ok(None),
                Err(TryRecvError::Disconnected) => return Err("game loader stopped".into()),
            };
            let (prepare, name) = setup.take().ok_or("game already loaded")?;
            let window = prepare(&config, data, name)?;
            *end.borrow_mut() = Some(window.finish);
            Ok(Some((window.prepared, window.game)))
        });
        job.join().map_err(|_| "game loader stopped")?;
        run
    });
    let finish = finish.borrow_mut().take();
    match finish {
        Some(complete) => complete(args, run),
        None => run,
    }
}
