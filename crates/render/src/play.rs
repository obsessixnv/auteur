//! Play mode: the world in a window, drawn as pictures are drawn.
//!
//! This is the one place where the engine opens a window and reads the
//! keyboard and pointer. Once per frame it hands the input to the game
//! and draws what the game gives back. The
//! game decides how many ticks have passed.

mod warmup;
#[cfg(not(target_arch = "wasm32"))]
mod worker;

use crate::{Colours, Label, Result, Size, Stage, View, WindowInput, surfaces::prefilter};
use bevy::{
    app::{PanicHandlerPlugin, TerminalCtrlCHandlerPlugin},
    log::LogPlugin,
    prelude::*,
    render::{Render, RenderApp, RenderSystems, render_resource::PipelineCache},
    window::{CursorGrabMode, CursorOptions, PrimaryWindow, WindowResolution},
};
use kernel::{BodyState, Scene};
use std::sync::{
    Arc,
    atomic::{AtomicBool, Ordering},
};
use std::time::{Duration, Instant};

/// What the window shows in a frame.
pub struct Shown {
    pub tick: u64,
    /// What the world is made of, with its values.
    pub scene: Scene,
    /// Where every body is, in the order of their IDs.
    pub bodies: Vec<BodyState>,
    pub view: View,
    pub labels: Vec<Label>,
    /// Screen-space dialogue for this frame, if any.
    pub subtitle: Option<String>,
    /// Visible dialogue, including the selected choice for this tick.
    pub dialogue: Option<store::dialogue::Panel>,
    /// A director's unsaved draft while play is paused.
    pub director_note: Option<String>,
    pub lighting: store::lighting::Lighting,
    pub colours: Colours,
    pub roughness: store::Roughness,
    pub models: store::model::Models,
    pub skins: store::skin::Skins,
    pub rigs: store::skin::Rigs,
    pub deforms: store::skin::Deforms,
    /// One-shot clips for players without a continuous mix.
    pub sounds: Vec<std::sync::Arc<store::sound::Clip>>,
    /// New mixed ticks since the last frame, in order. Each tick contains
    /// 800 interleaved stereo frames at 48 kHz, including any silence.
    pub pcm: Vec<i16>,
    /// The text in the bar of the window.
    pub title: String,
}

/// Called once per frame. The game drains input edges once per tick and
/// gives back what to draw, or `None` to close the window.
pub type Game = Box<dyn FnMut(&mut WindowInput) -> Result<Option<Shown>>>;

// App::run gives the runner ownership of its world and leaves an
// empty app behind. Retain the first failure outside that world.
#[derive(Clone, Default)]
struct Ended(std::rc::Rc<std::cell::OnceCell<String>>);

impl Ended {
    fn fail(&self, error: String) {
        let _ = self.0.set(error);
    }

    fn result(&self, exit: AppExit) -> Result<()> {
        if let Some(error) = self.0.get() {
            return Err(error.clone().into());
        }
        match exit {
            AppExit::Success => Ok(()),
            AppExit::Error(status) => {
                Err(format!("window runner exited with status {status}").into())
            }
        }
    }
}

// Some drivers still stall after the queue empties. Prefer two clear draws
// within 1.5 simulation ticks of each other. Limit the extra wait on slow
// hardware, and also bound updates if the render pass never reports back.
const MAX_OPENING_UPDATES: u8 = 16;
const SETTLE_LIMIT: Duration = Duration::from_millis(400);

#[derive(Default)]
struct Settling {
    first: Option<Instant>,
    last: Option<Instant>,
}

#[derive(Clone, Default, Resource)]
struct Opening {
    ready: Arc<AtomicBool>,
    mixed_reflections: bool,
}

impl Opening {
    fn observe(&self, pending: bool, clear: &mut Settling, now: Instant) {
        if pending {
            clear.last = None;
            return;
        }
        let first = *clear.first.get_or_insert(now);
        let budget = Duration::from_secs_f64(1.5 / f64::from(kernel::TICKS_PER_SECOND));
        if let Some(last) = clear.last.replace(now)
            && (now - last <= budget || now - first >= SETTLE_LIMIT)
        {
            self.ready.store(true, Ordering::Release);
        }
    }

    fn holding(&self, updates: &mut u8) -> bool {
        if self.ready.load(Ordering::Acquire) {
            return false;
        }
        if *updates >= MAX_OPENING_UPDATES {
            self.ready.store(true, Ordering::Release);
            return false;
        }
        *updates += 1;
        true
    }
}

pub(super) fn preparing(world: &World) -> bool {
    world
        .get_resource::<Opening>()
        .is_some_and(|opening| !opening.ready.load(Ordering::Acquire))
}

fn after_draw(
    opening: Option<Res<Opening>>,
    cache: Res<PipelineCache>,
    mut clear: Local<Settling>,
) {
    let Some(opening) = opening else { return };
    if !opening.ready.load(Ordering::Acquire) {
        opening.observe(
            cache.waiting_pipelines().next().is_some(),
            &mut clear,
            Instant::now(),
        );
    }
}

/// The name of a key: `KeyA` is `a`, `ArrowLeft` is `left`, `Digit1` is `1`,
/// and every other key is its name in lower-case letters with `_` between
/// the words (`Space` is `space`, `ShiftLeft` is `shift_left`).
pub fn key_name(key: KeyCode) -> String {
    let name = format!("{key:?}");
    let name = ["Key", "Arrow", "Digit"]
        .iter()
        .find_map(|prefix| name.strip_prefix(prefix))
        .unwrap_or(&name);
    let mut out = String::new();
    for c in name.chars() {
        if c.is_uppercase() && !out.is_empty() {
            out.push('_');
        }
        out.extend(c.to_lowercase());
    }
    out
}

fn finish(world: &mut World) {
    if crate::sound::drained(world) {
        world.write_message(AppExit::Success);
    }
}

// winit 0.30 chooses Wayland when either Wayland variable is set. Its X11
// fallback turns a locked cursor into an X pointer grab, which can deliver
// every raw device displacement twice. Recentering creates cursor events,
// never raw device motion. Keep native locking on the other backends.
#[derive(Resource)]
struct Recenter(bool);

fn pointer(window: &mut Window, cursor: &mut CursorOptions, requested: bool, recenter: bool) {
    let active = requested && window.focused;
    let mode = if active && !recenter {
        CursorGrabMode::Locked
    } else {
        CursorGrabMode::None
    };
    cursor.visible = !active;
    cursor.grab_mode = mode;
    if recenter && active {
        let centre = Vec2::new(window.width() * 0.5, window.height() * 0.5);
        if window
            .cursor_position()
            .is_none_or(|p| p.distance_squared(centre) > 1.)
        {
            window.set_cursor_position(Some(centre));
        }
    }
}

/// One frame: the keys to the game, and the game's world onto the stage.
fn frame(world: &mut World, mut updates: Local<u8>) {
    if let Err(e) = crate::style::check(world) {
        world.non_send::<Ended>().fail(e.to_string());
        world.write_message(AppExit::Success);
        return;
    }
    if loading(world) {
        return;
    }
    // Keep the last picture and the event loop alive during playback of
    // the final ticks. Never advance the game or repeat its final reply.
    if world.contains_resource::<crate::sound::Draining>() {
        return finish(world);
    }
    let mut input = world.remove_non_send::<WindowInput>().unwrap();
    input.read(world);
    input.preparing = world.resource::<Opening>().holding(&mut updates);
    if !input.preparing {
        crate::controls::Cover::hide(world);
    }
    let mut game = world.remove_non_send::<Game>().expect("the game is there");
    let shown = game(&mut input);
    let captured = input.capturing() && matches!(shown, Ok(Some(_)));
    world.insert_non_send(input);
    world.insert_non_send(game);
    let recenter = world.resource::<Recenter>().0;
    let mut pointers =
        world.query_filtered::<(&mut Window, &mut CursorOptions), With<PrimaryWindow>>();
    if let Ok((mut window, mut cursor)) = pointers.single_mut(world)
        && (captured || !cursor.visible)
    {
        pointer(&mut window, &mut cursor, captured, recenter);
    }
    let shown = match shown {
        Ok(Some(shown)) => shown,
        Ok(None) => return finish(world),
        Err(e) => {
            world.non_send::<Ended>().fail(e.to_string());
            world.write_message(AppExit::Success);
            return;
        }
    };
    world.resource_scope(|world, mut stage: Mut<Stage>| {
        let looks = crate::Looks {
            tick: Some(shown.tick),
            subtitle: shown.subtitle.as_deref(),
            dialogue: shown.dialogue.as_ref(),
            director_note: shown.director_note.as_deref(),
            colours: &shown.colours,
            lighting: Some(&shown.lighting),
            roughness: Some(&shown.roughness),
            models: Some(&shown.models),
            skins: Some(&shown.skins),
            rigs: Some(&shown.rigs),
            deforms: Some(&shown.deforms),
        };
        let caption = looks.caption();
        stage.detail.height = world
            .query_filtered::<&Window, With<PrimaryWindow>>()
            .single(world)
            .map_or(0, Window::physical_height);
        stage.place(world, &shown.scene, &shown.bodies, &shown.view, looks);
        stage.write(world, &shown.scene, &shown.view, &shown.labels, caption);
    });
    crate::sound::play(world, shown.sounds, shown.pcm);
    let mut windows = world.query_filtered::<&mut Window, With<PrimaryWindow>>();
    if let Ok(mut window) = windows.single_mut(world) {
        if window.title != shown.title {
            window.title = shown.title;
        }
        let editing = shown.director_note.is_some();
        if window.ime_enabled != editing {
            window.ime_enabled = editing;
        }
    }
}

/// Opens a window and runs the game in it until the game gives `None`, the
/// game fails, or the window is closed. Call it from the main thread.
pub fn play(size: Size, title: &str, game: Game, audio: bool) -> Result<()> {
    crate::RenderMode::default().play(size, title, game, audio)
}

/// A multiplayer session can keep filling its speaker while the window
/// redraws slowly. A muted player opens no output device.
pub fn local_window(
    size: Size,
    title: &str,
    game: Game,
    speaker: Option<crate::Speaker>,
) -> Result<()> {
    crate::RenderMode::default().local_window(size, title, game, speaker)
}

/// A window with optional background filtering for upcoming materials.
pub struct PreparedPlay {
    mode: crate::RenderMode,
    blood: crate::Blood,
    materials: prefilter::Plan,
    mixed_reflections: bool,
}

impl PreparedPlay {
    pub fn with_blood(mut self, blood: crate::Blood) -> Self {
        self.blood = blood;
        self
    }

    pub fn play(self, size: Size, title: &str, game: Game, audio: bool) -> Result<()> {
        open(self.mode, size, title, audio, None, |world| {
            begin(world, self, game)
        })
    }

    pub fn local_window(
        self,
        size: Size,
        title: &str,
        game: Game,
        speaker: Option<crate::Speaker>,
    ) -> Result<()> {
        open(
            self.mode,
            size,
            title,
            speaker.is_some(),
            speaker,
            |world| begin(world, self, game),
        )
    }
}

impl crate::RenderMode {
    /// Display an authored cover in the play window during a background
    /// load. Poll returns immediately. Its first ready game takes over the
    /// same window once all the usual opening draws have completed.
    pub fn play_while_loading(
        self,
        size: Size,
        title: &str,
        cover: &store::panel::Atlas,
        audio: bool,
        poll: impl FnMut() -> Result<Option<(PreparedPlay, Game)>> + 'static,
    ) -> Result<()> {
        open(self, size, title, audio, None, |world| {
            crate::controls::Cover::show(world, cover);
            world.insert_non_send::<Pending>(Box::new(poll));
        })
    }

    /// Pass the current world first, followed by any other loaded worlds
    /// that might appear later in the same window.
    pub fn prepare_materials<'a>(
        self,
        worlds: impl Iterator<Item = &'a store::World>,
    ) -> PreparedPlay {
        let worlds = worlds.collect::<Vec<_>>();
        let mixed_reflections = self != Self::Judge
            && worlds.windows(2).any(|pair| {
                pair[0].lighting.environment.reflections != pair[1].lighting.environment.reflections
            });
        PreparedPlay {
            mode: self,
            blood: crate::Blood::default(),
            materials: prefilter::Plan::new(self, worlds.into_iter()),
            mixed_reflections,
        }
    }

    pub fn play(self, size: Size, title: &str, game: Game, audio: bool) -> Result<()> {
        self.prepare_materials(std::iter::empty())
            .play(size, title, game, audio)
    }

    pub fn local_window(
        self,
        size: Size,
        title: &str,
        game: Game,
        speaker: Option<crate::Speaker>,
    ) -> Result<()> {
        self.prepare_materials(std::iter::empty())
            .local_window(size, title, game, speaker)
    }
}

// The loader owns no Bevy world. Poll it on the window thread so the
// session and any thread-local script VM are created and dropped there.
type Pending = Box<dyn FnMut() -> Result<Option<(PreparedPlay, Game)>>>;

fn begin(world: &mut World, play: PreparedPlay, game: Game) {
    let opening = Opening {
        mixed_reflections: play.mixed_reflections,
        ..default()
    };
    if let Some(worker) = play.materials.start(opening.ready.clone()) {
        world.insert_resource(worker);
    }
    world.resource_mut::<Stage>().effects.impact.blood = play.blood;
    world.insert_resource(opening);
    world.insert_non_send(game);
}

/// Keep pumping the event loop during the load without touching the
/// game clock. A short click on a loading card cannot select a choice.
fn loading(world: &mut World) -> bool {
    let Some(mut pending) = world.remove_non_send::<Pending>() else {
        return false;
    };
    if world
        .resource::<ButtonInput<KeyCode>>()
        .pressed(KeyCode::Escape)
    {
        world.write_message(AppExit::Success);
        return true;
    }
    match pending() {
        Ok(None) => world.insert_non_send(pending),
        Ok(Some((play, game))) if play.mode == *world.resource::<crate::RenderMode>() => {
            let mut input = world.remove_non_send::<WindowInput>().unwrap();
            input.skip_loading(world);
            world.insert_non_send(input);
            begin(world, play, game);
            return false;
        }
        result => {
            let message = match result {
                Err(error) => error.to_string(),
                _ => "loading cannot change the render mode".into(),
            };
            world.non_send::<Ended>().fail(message);
            world.write_message(AppExit::Success);
        }
    }
    true
}

fn open(
    mode: crate::RenderMode,
    size: Size,
    title: &str,
    audio: bool,
    speaker: Option<crate::Speaker>,
    start: impl FnOnce(&mut World),
) -> Result<()> {
    let mut app = App::new();
    let plugins = DefaultPlugins
        .set(bevy::render::RenderPlugin {
            render_creation: crate::style::device_settings().into(),
            ..default()
        })
        .set(WindowPlugin {
            primary_window: Some(Window {
                title: title.to_string(),
                resolution: WindowResolution::new(size.width, size.height),
                ..default()
            }),
            ..default()
        })
        // These three change the whole process: the log, the panic
        // message and Ctrl+C.
        .disable::<LogPlugin>()
        .disable::<TerminalCtrlCHandlerPlugin>()
        .disable::<PanicHandlerPlugin>();
    if audio {
        app.add_plugins(plugins);
        crate::sound::register(&mut app);
        if let Some(speaker) = speaker {
            speaker.attach(app.world_mut(), None);
        }
    } else {
        app.add_plugins(plugins.disable::<bevy::audio::AudioPlugin>());
    }
    mode.install(&mut app);
    if matches!(
        mode,
        crate::RenderMode::Pbr(_) | crate::RenderMode::Balanced
    ) {
        prefilter::install(&mut app);
        crate::assembly::install(&mut app, false);
    }
    app.sub_app_mut(RenderApp)
        .add_systems(Render, after_draw.in_set(RenderSystems::Cleanup));
    let stage = Stage::new(app.world_mut(), None);
    warmup::install(app.sub_app_mut(RenderApp), stage.camera);
    app.insert_resource(stage);
    start(app.world_mut());
    let wayland = ["WAYLAND_DISPLAY", "WAYLAND_SOCKET"]
        .iter()
        .any(|key| std::env::var(key).is_ok_and(|value| !value.is_empty()));
    app.insert_resource(Recenter(cfg!(target_os = "linux") && !wayland));
    app.insert_non_send(WindowInput::default());
    let ended = Ended::default();
    app.insert_non_send(ended.clone());
    app.add_systems(Update, frame);
    #[cfg(not(target_arch = "wasm32"))]
    if !app.is_plugin_added::<bevy::render::pipelined_rendering::PipelinedRenderingPlugin>() {
        app.add_plugins(worker::WindowDrawing);
    }
    ended.result(app.run())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn hidden_panels_warm_up_only_in_the_opening_window() {
        let mut game = store::parse_in(
            "../../scenes/body/post".as_ref(),
            "world.atlas models/inks.png
value.enabled 0
1.panel 20 24 200 60
1.crop 0 0 64 128
1.show enabled 1
world.complete",
            "",
        )
        .unwrap();
        let mut world = World::new();
        world.register_required_components::<Mesh3d, Visibility>();
        world.init_resource::<Assets<Image>>();
        world.init_resource::<Assets<Mesh>>();
        world.init_resource::<Assets<StandardMaterial>>();
        let mut panels = crate::controls::Layer::new(&mut world, None).panels;
        let mut draw = |world: &mut World, game: &store::World| {
            panels.prepare(world, Some(&game.lighting), &game.scene.values);
            panels.visible(world, true)
        };
        // Headless renders have no window or warm-up phase.
        assert!(!draw(&mut world, &game));
        assert_eq!(world.resource::<Assets<Image>>().len(), 0);

        let opening = Opening::default();
        world.insert_resource(opening.clone());
        assert!(draw(&mut world, &game));
        assert!(draw(&mut world, &game));
        assert_eq!(world.resource::<Assets<Mesh>>().len(), 1);
        assert_eq!(world.resource::<Assets<Image>>().len(), 1);
        let materials = world.resource::<Assets<StandardMaterial>>().len();

        opening.ready.store(true, Ordering::Release);
        assert!(!draw(&mut world, &game));
        game.scene.values.insert("enabled".into(), 1.);
        assert!(draw(&mut world, &game));
        assert_eq!(world.resource::<Assets<Image>>().len(), 1);
        assert_eq!(
            world.resource::<Assets<StandardMaterial>>().len(),
            materials
        );
    }

    #[test]
    fn failure_survives_the_runner_consuming_the_world() {
        let mut app = App::new();
        let ended = Ended::default();
        app.insert_non_send(ended.clone());
        app.add_systems(Update, |world: &mut World| {
            world.non_send::<Ended>().fail("rule stopped".into());
            world.non_send::<Ended>().fail("later failure".into());
            world.write_message(AppExit::Success);
        });
        let result = ended.result(app.run());
        assert_eq!(result.unwrap_err().to_string(), "rule stopped");
        assert!(Ended::default().result(AppExit::Success).is_ok());
        assert!(Ended::default().result(AppExit::error()).is_err());
    }

    #[test]
    fn relative_cursor_uses_one_backend_and_releases_on_focus_loss() {
        for recenter in [false, true] {
            let mut window = Window {
                focused: true,
                ..default()
            };
            let mut cursor = CursorOptions::default();
            pointer(&mut window, &mut cursor, true, recenter);
            assert!(!cursor.visible);
            assert_eq!(cursor.grab_mode == CursorGrabMode::Locked, !recenter);
            assert_eq!(window.cursor_position().is_some(), recenter);
            window.focused = false;
            pointer(&mut window, &mut cursor, true, recenter);
            assert!(cursor.visible);
            assert_eq!(cursor.grab_mode, CursorGrabMode::None);
            window.focused = true;
            pointer(&mut window, &mut cursor, true, recenter);
            pointer(&mut window, &mut cursor, false, recenter);
            assert!(cursor.visible);
        }
    }

    #[test]
    fn opening_waits_for_two_clear_draws_once_and_has_an_update_limit() {
        let window = Opening::default();
        let renderer = window.clone();
        let mut updates = 0;
        let mut clear = Settling::default();
        let start = Instant::now();
        for (ms, pending) in [
            (0, true),
            (20, false),
            (30, true),
            (40, false),
            (110, false),
            (126, false),
        ] {
            assert!(window.holding(&mut updates));
            renderer.observe(pending, &mut clear, start + Duration::from_millis(ms));
        }
        assert!(!window.holding(&mut updates));
        renderer.observe(true, &mut clear, start + Duration::from_millis(140));
        assert!(!window.holding(&mut updates));

        let slow = Opening::default();
        clear = Settling::default();
        slow.observe(false, &mut clear, start);
        assert!(slow.holding(&mut updates));
        slow.observe(false, &mut clear, start + SETTLE_LIMIT);
        assert!(!slow.holding(&mut updates));

        let stalled = Opening::default();
        updates = 0;
        for _ in 0..MAX_OPENING_UPDATES {
            assert!(stalled.holding(&mut updates));
        }
        assert!(!stalled.holding(&mut updates));
    }
}
