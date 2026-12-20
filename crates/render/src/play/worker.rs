//! Keep one window picture in flight while the main thread handles the next
//! input. Only the extracted render world crosses threads. Our pinned Bevy
//! task pool is single-threaded, so polling a scoped future to wait for the
//! other world would occupy a core even while a window is idle.
use bevy::{
    app::{App, Plugin, SubApp},
    render::{RenderApp, pipelined_rendering::RenderExtractApp},
};
use std::{
    panic::{AssertUnwindSafe, catch_unwind, resume_unwind},
    sync::mpsc::{Receiver, SyncSender, sync_channel},
    thread::{self, JoinHandle},
};

pub(super) struct WindowDrawing;

impl Plugin for WindowDrawing {
    fn build(&self, _: &mut App) {}

    fn cleanup(&self, app: &mut App) {
        // Other plugins have had the original render app for setup. On a
        // restricted machine leave it in place if a thread cannot start.
        if app.get_sub_app(RenderApp).is_none() {
            return;
        }
        let Ok(mut worker) = Worker::start() else {
            return;
        };
        let mut render = app.remove_sub_app(RenderApp).unwrap();
        render.cleanup();
        let mut first = Some(Box::new(render));
        let mut bridge = SubApp::new();
        bridge.set_extract(move |world, _| {
            let mut render = first.take().unwrap_or_else(|| worker.finish());
            render.extract(world);
            worker.submit(render);
        });
        app.insert_sub_app(RenderExtractApp, bridge);
    }
}

type Frame = Box<SubApp>;

struct Worker {
    request: Option<SyncSender<Frame>>,
    ready: Receiver<(Frame, thread::Result<()>)>,
    thread: Option<JoinHandle<()>>,
    pending: bool,
}

impl Worker {
    fn start() -> std::io::Result<Self> {
        let (request, work) = sync_channel::<Frame>(1);
        let (return_frame, ready) = sync_channel(1);
        let thread = thread::Builder::new()
            .name("Window drawing".into())
            .spawn(move || {
                while let Ok(mut render) = work.recv() {
                    let result = catch_unwind(AssertUnwindSafe(|| render.update()));
                    if return_frame.send((render, result)).is_err() {
                        break;
                    }
                }
            })?;
        Ok(Self {
            request: Some(request),
            ready,
            thread: Some(thread),
            pending: false,
        })
    }

    fn submit(&mut self, render: Frame) {
        self.request
            .as_ref()
            .unwrap()
            .send(render)
            .expect("window renderer stopped");
        self.pending = true;
    }

    fn finish(&mut self) -> Frame {
        self.pending = false;
        let (render, result) = self.ready.recv().expect("window renderer stopped");
        if let Err(failure) = result {
            if thread::panicking() {
                // Preserve an existing panic if the two worlds failed together.
                std::mem::forget(failure);
            } else {
                resume_unwind(failure);
            }
        }
        render
    }
}

impl Drop for Worker {
    fn drop(&mut self) {
        // A final update may still be presenting. Return the app to its
        // owner for destruction, including its non-send window resources.
        drop(self.request.take());
        if let Err(failure) = self.thread.take().unwrap().join() {
            if !thread::panicking() {
                resume_unwind(failure);
            }
            std::mem::forget(failure);
            return;
        }
        if self.pending {
            drop(self.finish());
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use bevy::{app::Update, ecs::schedule::ScheduleLabel};
    use std::{sync::Mutex, time::Duration};

    const WAIT: Duration = Duration::from_secs(10);

    fn window(mut render: SubApp) -> App {
        render.update_schedule = Some(Update.intern());
        let mut app = App::new();
        app.insert_sub_app(RenderApp, render);
        app.add_plugins(WindowDrawing);
        app.finish();
        app.cleanup();
        app
    }

    struct WindowResource(SyncSender<thread::ThreadId>);

    impl Drop for WindowResource {
        fn drop(&mut self) {
            let _ = self.0.send(thread::current().id());
        }
    }

    #[test]
    fn one_picture_in_flight_with_ordered_extraction_and_final_present() {
        let main = thread::current().id();
        let (draw, entered) = sync_channel(2);
        let (signal, resume) = sync_channel(2);
        let (release, closed) = sync_channel(1);
        let wait = Mutex::new(resume);
        let mut render = SubApp::new();
        render.world_mut().insert_non_send(WindowResource(release));
        let mut extracts = 0;
        render.set_extract(move |_, _| {
            assert_eq!(thread::current().id(), main);
            extracts += 1;
            draw.send(extracts).unwrap();
        });
        let (finished, pictures) = sync_channel(2);
        render.add_systems(Update, move || {
            assert_ne!(thread::current().id(), main);
            let n = wait.lock().unwrap().recv_timeout(WAIT).unwrap();
            finished.send(n).unwrap();
        });
        let mut app = window(render);
        app.update();
        assert_eq!(entered.recv_timeout(WAIT).unwrap(), 1);
        signal.send(1).unwrap();
        app.update();
        assert_eq!(entered.recv_timeout(WAIT).unwrap(), 2);
        assert_eq!(pictures.try_recv().unwrap(), 1);
        signal.send(2).unwrap();
        drop(app);
        assert_eq!(pictures.try_recv().unwrap(), 2);
        assert_eq!(closed.try_recv().unwrap(), main);
    }

    #[test]
    fn drawing_failure_reaches_the_owner_even_on_window_close() {
        for close in [true, false] {
            let mut render = SubApp::new();
            render.add_systems(Update, || {
                panic!("drawing interrupted");
            });
            let mut app = window(render);
            app.update();
            let failure = catch_unwind(AssertUnwindSafe(move || {
                if !close {
                    app.update();
                }
                drop(app);
            }))
            .expect_err("render failure was lost");
            assert_eq!(failure.downcast_ref::<&str>(), Some(&"drawing interrupted"));
        }
    }

    #[test]
    fn no_renderer_or_no_first_update_needs_no_frame() {
        let mut headless = App::new();
        headless.add_plugins(WindowDrawing);
        headless.finish();
        headless.cleanup();
        assert!(headless.get_sub_app(RenderExtractApp).is_none());
        let mut render = SubApp::new();
        let (release, closed) = sync_channel(1);
        render.world_mut().insert_non_send(WindowResource(release));
        drop(window(render));
        assert_eq!(closed.try_recv().unwrap(), thread::current().id());
    }
}
