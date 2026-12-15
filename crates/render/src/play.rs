//! Play mode: the world in a window, drawn as pictures are drawn.
//!
//! This is the one place where the engine opens a window and reads the
//! keyboard and pointer. Once per frame it hands the input to the game
//! and draws what the game gives back. The
//! game decides how many ticks have passed.

use crate::{Colours, Label, Result, Size, Stage, View, WindowInput};
use bevy::{
    app::{PanicHandlerPlugin, TerminalCtrlCHandlerPlugin},
    log::LogPlugin,
    prelude::*,
    window::{PrimaryWindow, WindowResolution},
};
use kernel::{BodyState, Scene};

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

/// What the game said last, kept so the caller of [`play`] can have it.
struct Ended(Option<String>);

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

/// One frame: the keys to the game, and the game's world onto the stage.
fn frame(world: &mut World) {
    if let Err(e) = crate::style::check(world) {
        world.non_send_mut::<Ended>().0 = Some(e.to_string());
        world.write_message(AppExit::Success);
        return;
    }
    // Keep the last picture and the event loop alive during playback of
    // the final ticks. Never advance the game or repeat its final reply.
    if world.contains_resource::<crate::sound::Draining>() {
        return finish(world);
    }
    let mut input = world.remove_non_send::<WindowInput>().unwrap();
    input.read(world);
    let mut game = world.remove_non_send::<Game>().expect("the game is there");
    let shown = game(&mut input);
    world.insert_non_send(input);
    world.insert_non_send(game);
    let shown = match shown {
        Ok(Some(shown)) => shown,
        Ok(None) => return finish(world),
        Err(e) => {
            world.non_send_mut::<Ended>().0 = Some(e.to_string());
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

impl crate::RenderMode {
    pub fn play(self, size: Size, title: &str, game: Game, audio: bool) -> Result<()> {
        open(self, size, title, game, audio, None)
    }

    pub fn local_window(
        self,
        size: Size,
        title: &str,
        game: Game,
        speaker: Option<crate::Speaker>,
    ) -> Result<()> {
        open(self, size, title, game, speaker.is_some(), speaker)
    }
}

fn open(
    mode: crate::RenderMode,
    size: Size,
    title: &str,
    game: Game,
    audio: bool,
    speaker: Option<crate::Speaker>,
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
    let stage = Stage::new(app.world_mut(), None);
    app.insert_resource(stage);
    app.insert_non_send(game);
    app.insert_non_send(WindowInput::default());
    app.insert_non_send(Ended(None));
    app.add_systems(Update, frame);
    app.run();
    match app.world_mut().remove_non_send::<Ended>() {
        Some(Ended(Some(error))) => Err(error.into()),
        _ => Ok(()),
    }
}
