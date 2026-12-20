//! Draws a world off-screen and gives the picture as bytes.
//!
//! Rendering only reads the world. It has an app of its own, apart from the
//! kernel's: [`Renderer::frame`] is given where the bodies are and copies
//! those numbers in. Nothing here can reach simulation state.
//!
//! Collider shapes or checked glTF meshes, shadows, materials and labels.
//! The same stage is used by off-screen drawings and play windows.

use bevy::{
    app::{PanicHandlerPlugin, PluginsState, TerminalCtrlCHandlerPlugin},
    asset::RenderAssetUsages,
    camera::RenderTarget,
    log::LogPlugin,
    prelude::*,
    render::{
        RenderApp, RenderPlugin,
        error_handler::RenderErrorHandler,
        render_asset::RenderAssets,
        render_resource::{
            Buffer, BufferDescriptor, BufferUsages, CommandEncoderDescriptor, MapMode,
            PipelineCache, PollType, TexelCopyBufferInfo, TexelCopyBufferLayout, TextureFormat,
            TextureUsages,
        },
        renderer::{RenderAdapterInfo, RenderDevice, RenderQueue, initialize_renderer},
        settings::{RenderCreation, WgpuFeatures, WgpuSettings},
        texture::GpuImage,
        view::{DebandDither, Msaa, Tonemapping},
    },
    time::TimeUpdateStrategy,
    window::{ExitCondition, WindowPlugin},
};
use kernel::{BodyKind, BodyState, Scene, Shape};
use store::model::{Model, Models};
pub use store::{Colours, Label, View};

/// The visuals for a single frame, without any change to the physics.
pub struct Looks<'a> {
    tick: Option<u64>,
    subtitle: Option<&'a str>,
    dialogue: Option<&'a store::dialogue::Panel>,
    director_note: Option<&'a str>,
    colours: &'a Colours,
    lighting: Option<&'a store::lighting::Lighting>,
    roughness: Option<&'a store::Roughness>,
    models: Option<&'a Models>,
    skins: Option<&'a store::skin::Skins>,
    rigs: Option<&'a store::skin::Rigs>,
    deforms: Option<&'a store::skin::Deforms>,
}

impl<'a> Looks<'a> {
    fn fade_owner(&self, id: u64) -> Option<u64> {
        self.lighting?.fades.contains_key(&id).then_some(id)
    }
    fn dithered(&self, world: &World, id: u64) -> bool {
        self.lighting.is_some_and(|l| l.opacities.contains_key(&id)) && style::pbr(world).is_some()
    }
    /// Show a line of dialogue on this frame. The caller selects the cue
    /// for the displayed tick, including after a cut or seek.
    pub fn with_subtitle(mut self, text: Option<&'a str>) -> Self {
        self.subtitle = text;
        self
    }

    /// A choice panel takes the subtitle's place while it is open.
    pub fn with_dialogue(mut self, panel: Option<&'a store::dialogue::Panel>) -> Self {
        self.dialogue = panel;
        self
    }

    /// Replace the game interface while paused. An empty draft still
    /// displays the editor. Pass None to restore the current interface.
    pub fn with_director_note(mut self, note: Option<&'a str>) -> Self {
        self.director_note = note;
        self
    }

    fn caption(&self) -> controls::Caption<'a> {
        if let Some(note) = self.director_note {
            return controls::Caption::Note(note.into());
        }
        match self.dialogue {
            Some(panel) => controls::Caption::Dialogue(std::borrow::Cow::Borrowed(panel)),
            None => self.subtitle.into(),
        }
    }

    /// Draw a lighting alternative while retaining the world's geometry and UI.
    pub fn with_lighting(mut self, lighting: &'a store::lighting::Lighting) -> Self {
        self.lighting = Some(lighting);
        self
    }

    /// Simulation tick for a direct draw of a scene with active effects.
    /// Films and play windows supply this automatically.
    pub fn at_tick(mut self, tick: u64) -> Self {
        self.tick = Some(tick);
        self
    }
}

impl<'a> From<&'a Colours> for Looks<'a> {
    fn from(colours: &'a Colours) -> Self {
        Self {
            tick: None,
            subtitle: None,
            dialogue: None,
            director_note: None,
            colours,
            lighting: None,
            roughness: None,
            models: None,
            skins: None,
            rigs: None,
            deforms: None,
        }
    }
}
impl<'a> From<&'a store::World> for Looks<'a> {
    fn from(w: &'a store::World) -> Self {
        Self {
            tick: None,
            subtitle: None,
            dialogue: None,
            director_note: None,
            colours: &w.colours,
            lighting: Some(&w.lighting),
            roughness: Some(&w.roughness),
            models: Some(&w.models),
            skins: Some(&w.skins),
            rigs: Some(&w.rigs),
            deforms: Some(&w.deforms),
        }
    }
}

fn model_mesh(model: &Model) -> Mesh {
    let mut mesh = Mesh::new(
        bevy::mesh::PrimitiveTopology::TriangleList,
        RenderAssetUsages::default(),
    )
    .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, model.positions.clone())
    .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, model.normals.clone())
    .with_inserted_indices(bevy::mesh::Indices::U32(model.indices.clone()));
    if !model.colours.is_empty() {
        let colours: Vec<_> = model
            .colours
            .iter()
            .map(|&[r, g, b]| [r, g, b, 1.])
            .collect();
        mesh.insert_attribute(Mesh::ATTRIBUTE_COLOR, colours);
    }
    if !model.tangents.is_empty() {
        mesh.insert_attribute(Mesh::ATTRIBUTE_UV_0, model.uvs.clone());
        mesh.insert_attribute(Mesh::ATTRIBUTE_TANGENT, model.tangents.clone());
    }
    mesh
}

#[derive(Clone, Copy, PartialEq)]
struct Drawn {
    shape: Shape,
    colour: [f32; 3],
    roughness: f32,
    model: Option<u64>,
    appearance: store::lighting::Appearance,
    fade_owner: Option<u64>,
    dithered: bool,
    deferred: bool,
}

mod assembly;
mod controls;
mod deform;
mod detail;
pub use detail::ModelLevel;
mod dialogue;
mod effects;
mod film;
pub mod framing;
mod letters;
mod mount;
pub mod survey;
pub use mount::{PartPose, mount_pose, part_pose};
mod play;
mod probe;
mod skin;
mod style;
mod subtitle;
mod surfaces;
mod window_input;
pub use window_input::{NoteKey, WindowInput};
mod sound;

pub use controls::{MAX_NOTE_CHARS, clipped_caption};
pub use effects::Blood;
pub use film::Film;
pub use play::{Game, PreparedPlay, Shown, key_name, local_window, play};
pub use sound::stream::{Feed, Speaker, sound_pipe};
use std::{collections::BTreeMap, path::Path, time::Duration};
pub use style::{PbrSettings, RenderMode, bounce, bounce::clearance};

pub type Result<T> = std::result::Result<T, Box<dyn std::error::Error + Send + Sync>>;

#[derive(Resource)]
struct DrawError(String);

/// Width and height of a picture, in pixels.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Size {
    pub width: u32,
    pub height: u32,
}

impl Default for Size {
    fn default() -> Self {
        Self {
            width: 640,
            height: 360,
        }
    }
}

/// One picture: `width * height` pixels of red, green, blue, alpha, a byte
/// each, sRGB, rows from the top.
#[derive(Clone, PartialEq, Eq)]
pub struct Picture {
    pub size: Size,
    pub rgba: Vec<u8>,
}

impl Picture {
    /// The pixel at column `x`, row `y`.
    pub fn pixel(&self, x: u32, y: u32) -> [u8; 4] {
        let at = ((y * self.size.width + x) * 4) as usize;
        self.rgba[at..at + 4].try_into().unwrap()
    }

    /// The picture as the bytes of a PNG file. The same picture gives the
    /// same bytes.
    pub fn png(&self) -> Result<Vec<u8>> {
        let image = Image::new(
            bevy::render::render_resource::Extent3d {
                width: self.size.width,
                height: self.size.height,
                depth_or_array_layers: 1,
            },
            bevy::render::render_resource::TextureDimension::D2,
            self.rgba.clone(),
            TextureFormat::Rgba8UnormSrgb,
            RenderAssetUsages::MAIN_WORLD,
        );
        let mut bytes = std::io::Cursor::new(Vec::new());
        image
            .try_into_dynamic()
            .map_err(|e| format!("cannot make a PNG: {e}"))?
            .write_to(
                &mut bytes,
                bevy::image::ImageFormat::Png
                    .as_image_crate_format()
                    .unwrap(),
            )
            .map_err(|e| format!("cannot make a PNG: {e}"))?;
        Ok(bytes.into_inner())
    }

    pub fn save(&self, path: &Path) -> Result<()> {
        std::fs::write(path, self.png()?)
            .map_err(|e| format!("cannot write {}: {e}", path.display()).into())
    }
}

/// The colour of a body that the world file gives none, chosen by its stable
/// ID: a grey if it is static, else one of a fixed list.
pub fn colour(kind: BodyKind, id: u64) -> [f32; 3] {
    const COLOURS: [[f32; 3]; 6] = [
        [0.85, 0.45, 0.20],
        [0.20, 0.55, 0.80],
        [0.35, 0.70, 0.40],
        [0.80, 0.70, 0.25],
        [0.60, 0.40, 0.75],
        [0.80, 0.35, 0.45],
    ];
    match kind {
        // Four greys, so that fixed things side by side can be told apart.
        BodyKind::Static => [
            [0.42, 0.43, 0.46],
            [0.62, 0.63, 0.65],
            [0.30, 0.31, 0.34],
            [0.52, 0.53, 0.55],
        ][(id % 4) as usize],
        _ => COLOURS[(id % COLOURS.len() as u64) as usize],
    }
}

pub struct Renderer {
    app: App,
    target: Handle<Image>,
    size: Size,
    stage: Stage,
    adapter: String,
    serial_readback: bool,
    // The target size is constant for the lifetime of this renderer.
    readback: [Option<Buffer>; 2],
    spare: Vec<Vec<u8>>,
}

/// What is drawn of a world, in a Bevy world: the camera, the one light,
/// and an entity for every body and label. The same for pictures and for
/// the window of play mode.
#[derive(Resource)]
pub(crate) struct Stage {
    camera: Entity,
    lights: style::Rig,
    /// The drawn bodies by stable ID, each with the shape and colour it was
    /// made for.
    drawn: BTreeMap<u64, (Entity, Drawn)>,
    /// The drawn labels by stable ID, each with the text and letter height
    /// it was made for.
    written: BTreeMap<u64, (Entity, String, f32)>,
    ink: Handle<StandardMaterial>,
    controls: controls::Layer,
    skins: skin::Layer,
    deforms: deform::Layer,
    mounts: mount::Layer,
    detail: detail::Layer,
    effects: effects::Layer,
    images: surfaces::LiveImages,
}

fn adapter_label(info: &RenderAdapterInfo) -> String {
    format!("{} ({:?}, {})", info.name, info.backend, info.driver_info)
}

// Match wgpu-hal's DX12 adapter detection for both readback and shading.
fn warp(info: &RenderAdapterInfo) -> bool {
    info.name.contains("Microsoft Basic Render Driver")
}

impl Renderer {
    /// Applies to subsequent frames from this renderer, including a seek
    /// back to the same tick.
    pub fn set_blood(&mut self, blood: Blood) {
        self.stage.effects.impact.blood = blood;
    }

    /// Starts a renderer. `Ok(None)` if this machine has no graphics adapter
    /// that can draw; the reason is printed to standard error.
    pub fn new(size: Size) -> Result<Option<Self>> {
        Self::with_mode(size, RenderMode::default())
    }

    /// Draw real-time and recorded views using the same lighting.
    pub fn with_mode(size: Size, mode: RenderMode) -> Result<Option<Self>> {
        let mut settings = style::device_settings();
        let Some(backends) = settings.backends else {
            eprintln!("rendering is off: no graphics backend is built in");
            return Ok(None);
        };
        let open = |settings: &WgpuSettings| {
            probe::adapter(|| bevy::tasks::block_on(initialize_renderer(backends, None, settings)))
        };
        let Some(mut resources) = open(&settings) else {
            eprintln!("rendering is off: no graphics adapter was found on this machine");
            return Ok(None);
        };
        // The masked deferred pass can shade a lit and an unlit surface in
        // adjacent pixels. Use Bevy's direct texture bindings on WARP so
        // those lanes need no dynamic material or environment-map indices.
        // Bevy chooses the adapter and device together. Specialize before
        // installing any passes, never after a failed draw or readback.
        let arrays = WgpuFeatures::TEXTURE_BINDING_ARRAY;
        if warp(&resources.2) && resources.0.features().contains(arrays) {
            bevy::log::info!("Selecting direct texture bindings on WARP");
            drop(resources);
            settings
                .disabled_features
                .get_or_insert_default()
                .insert(arrays);
            resources = open(&settings).ok_or("lost WARP while selecting direct textures")?;
            if !warp(&resources.2) || resources.0.features().contains(arrays) {
                return Err("could not select direct texture bindings on WARP".into());
            }
        }
        // Keep the first driver instance loaded on Linux. Dropping the last
        // Vulkan instance can race the driver cleanup of another exiting
        // thread. Views still own distinct devices, queues and error scopes.
        #[cfg(target_os = "linux")]
        {
            use bevy::render::renderer::RenderInstance;
            static DRIVER: std::sync::OnceLock<RenderInstance> = std::sync::OnceLock::new();
            DRIVER.get_or_init(|| resources.4.clone());
        }

        let mut app = App::new();
        app.add_plugins(
            DefaultPlugins
                .set(WindowPlugin {
                    primary_window: None,
                    exit_condition: ExitCondition::DontExit,
                    close_when_requested: false,
                    ..default()
                })
                .set(RenderPlugin {
                    render_creation: RenderCreation::Manual(Box::new(resources)),
                    synchronous_pipeline_compilation: true,
                    ..default()
                })
                // These three change the whole process: the log, the panic
                // message and Ctrl+C.
                // Pictures need no window, and a machine that draws them may
                // have no display to make one on.
                .disable::<bevy::winit::WinitPlugin>()
                .disable::<bevy::audio::AudioPlugin>()
                .disable::<LogPlugin>()
                .disable::<TerminalCtrlCHandlerPlugin>()
                .disable::<PanicHandlerPlugin>(),
        );
        // Off-screen renders have no process-wide logger. Keep the driver's
        // explanation while leaving Bevy's normal stop policy in place.
        app.insert_resource(RenderErrorHandler(|error, main, render| {
            main.insert_resource(DrawError(format!("{error:?}")));
            (RenderErrorHandler::default().0)(error, main, render)
        }));
        mode.install(&mut app);
        if matches!(mode, RenderMode::Pbr(_) | RenderMode::Balanced) {
            assembly::install(&mut app, true);
        }
        // No clock of the machine: every frame is one tick long.
        app.insert_resource(TimeUpdateStrategy::ManualDuration(Duration::from_nanos(
            1_000_000_000 / kernel::TICKS_PER_SECOND as u64,
        )));
        while app.plugins_state() == PluginsState::Adding {
            bevy::tasks::tick_global_task_pools_on_main_thread();
        }
        app.finish();
        app.cleanup();

        let world = app.world_mut();
        style::check(world)?;
        let mut image =
            Image::new_target_texture(size.width, size.height, TextureFormat::Rgba8UnormSrgb, None);
        image.texture_descriptor.usage |= TextureUsages::COPY_SRC;
        let target = world.resource_mut::<Assets<Image>>().add(image);
        let mut stage = Stage::new(world, Some(target.clone()));
        stage.detail.height = size.height;
        let (adapter, serial_readback) = {
            let info = app
                .sub_app(RenderApp)
                .world()
                .resource::<RenderAdapterInfo>();
            // Keep at most one draw outstanding on the Windows software driver.
            (adapter_label(info), warp(info))
        };
        Ok(Some(Self {
            app,
            target,
            size,
            stage,
            adapter,
            serial_readback,
            readback: [None, None],
            spare: Vec::new(),
        }))
    }

    /// The graphics adapter that draws, for reports.
    pub fn adapter(&self) -> &str {
        &self.adapter
    }

    /// Return a completed picture for reuse. Keep at most the two buffers
    /// needed for a settling comparison. Every byte is overwritten on draw.
    pub fn recycle(&mut self, mut picture: Picture) {
        let size = self.size.width as usize * self.size.height as usize * 4;
        if self.spare.len() < 2 && picture.rgba.capacity() == size {
            picture.rgba.clear();
            self.spare.push(picture.rgba);
        }
    }

    /// Draws one picture of the bodies of `scene`, each where `bodies` says
    /// it is, and of the labels, seen from `view`. A label shows the values
    /// of `scene` that its text names.
    pub fn frame<'a>(
        &mut self,
        scene: &Scene,
        bodies: &[BodyState],
        view: &View,
        labels: &[Label],
        looks: impl Into<Looks<'a>>,
    ) -> Result<Picture> {
        self.prepare(scene, bodies, view, labels, looks)?;
        // Both settling draws are mandatory. Hardware can draw the first
        // while we build the second. WARP completes each copy in turn.
        let [mut picture, second] = if self.serial_readback {
            [self.single_draw()?, self.single_draw()?]
        } else {
            self.capture::<2>()?
        };
        let mut second = Some(second);
        // The first pictures of a renderer can lack shapes whose shaders are
        // still being loaded. Draw until nothing is waiting and two pictures
        // in a row are the same.
        for _ in 0..200 {
            let again = match second.take() {
                Some(ready) => ready,
                None => self.single_draw()?,
            };
            let settled = self.settled()? && again == picture;
            self.recycle(picture);
            picture = again;
            if settled {
                return Ok(picture);
            }
        }
        Err("the renderer did not settle on one picture in 200 frames".into())
    }

    /// A single stage update, draw and readback after the renderer has
    /// warmed up. Films still use `frame` to check that the image is stable.
    pub fn single_frame<'a>(
        &mut self,
        scene: &Scene,
        bodies: &[BodyState],
        view: &View,
        labels: &[Label],
        looks: impl Into<Looks<'a>>,
    ) -> Result<Picture> {
        self.prepare(scene, bodies, view, labels, looks)?;
        self.single_draw()
    }

    fn prepare<'a>(
        &mut self,
        scene: &Scene,
        bodies: &[BodyState],
        view: &View,
        labels: &[Label],
        looks: impl Into<Looks<'a>>,
    ) -> Result<()> {
        let world = self.app.world_mut();
        let looks = looks.into();
        if !scene.effects.is_empty() && looks.tick.is_none() {
            return Err("give Looks::at_tick for a scene with active effects".into());
        }
        let caption = looks.caption();
        self.stage.place(world, scene, bodies, view, looks);
        self.stage.write(world, scene, view, labels, caption);
        Ok(())
    }

    fn single_draw(&mut self) -> Result<Picture> {
        let [picture] = self.capture::<1>()?;
        Ok(picture)
    }

    fn settled(&self) -> Result<bool> {
        let cache = self
            .app
            .sub_app(RenderApp)
            .world()
            .resource::<PipelineCache>();
        if cache.waiting_pipelines().next().is_some() {
            return Ok(false);
        }
        // A failed shader can also yield two identical pictures if its
        // pass never executes. Do not silently approve that fallback.
        for pipeline in cache.pipelines() {
            if let bevy::render::render_resource::CachedPipelineState::Err(error) = &pipeline.state
            {
                return Err(format!("drawing failed to prepare a shader: {error}").into());
            }
        }
        Ok(true)
    }

    /// Submit one draw and an ordered copy before the next draw can
    /// overwrite the render target. Single draws only allocate one slot.
    fn submit(&mut self, slot: usize) -> Result<()> {
        let rays = style::rays::ticket(self.app.world());
        self.app.update();
        if let Some(ticket) = rays {
            ticket.verify()?;
        }
        if self.app.should_exit().is_some() {
            if let Some(reason) = self.app.world().get_resource::<DrawError>() {
                return Err(format!("drawing failed: {}", reason.0).into());
            }
            return Err("the renderer stopped with an error".into());
        }
        let world = self.app.sub_app(RenderApp).world();
        let device = world.resource::<RenderDevice>();
        let queue = world.resource::<RenderQueue>();
        let image = (world.resource::<RenderAssets<GpuImage>>().get(&self.target))
            .ok_or("the picture to draw into is not on the graphics adapter")?;
        let (width, height) = (self.size.width as usize, self.size.height as usize);
        let row = width * 4;
        let padded = RenderDevice::align_copy_bytes_per_row(row);
        let buffer = self.readback[slot].get_or_insert_with(|| {
            device.create_buffer(&BufferDescriptor {
                label: Some("picture"),
                size: (padded * height) as u64,
                usage: BufferUsages::MAP_READ | BufferUsages::COPY_DST,
                mapped_at_creation: false,
            })
        });
        let mut encoder = device.create_command_encoder(&CommandEncoderDescriptor::default());
        encoder.copy_texture_to_buffer(
            image.texture.as_image_copy(),
            TexelCopyBufferInfo {
                buffer,
                layout: TexelCopyBufferLayout {
                    offset: 0,
                    bytes_per_row: Some(padded as u32),
                    rows_per_image: None,
                },
            },
            image.texture_descriptor.size,
        );
        queue.submit([encoder.finish()]);
        Ok(())
    }

    fn capture<const N: usize>(&mut self) -> Result<[Picture; N]> {
        for slot in 0..N {
            self.submit(slot)?;
        }
        // Reuse the slots only after a successful read. If a map fails or
        // polling stops early, drop both handles. Explicitly unmapping an
        // idle or failed slot would itself be a validation error.
        let slots = std::mem::take(&mut self.readback);
        let buffers: [&Buffer; N] = std::array::from_fn(|i| slots[i].as_ref().unwrap());
        let (send, results) = std::sync::mpsc::sync_channel(N);
        for (slot, buffer) in buffers.into_iter().enumerate() {
            let send = send.clone();
            buffer.slice(..).map_async(MapMode::Read, move |result| {
                let _ = send.send((slot, result));
            });
        }
        let device = self
            .app
            .sub_app(RenderApp)
            .world()
            .resource::<RenderDevice>();
        device
            .poll(PollType::wait_indefinitely())
            .map_err(|e| format!("waiting for the picture: {e:?}"))?;
        for _ in 0..N {
            let (slot, result) = results
                .try_recv()
                .map_err(|e| format!("waiting for a picture mapping: {e}"))?;
            result.map_err(|e| {
                format!(
                    "mapping the picture on {} (copy {} of {N}): {e}",
                    self.adapter,
                    slot + 1
                )
            })?;
        }
        let row = self.size.width as usize * 4;
        let padded = RenderDevice::align_copy_bytes_per_row(row);
        let mut pictures = std::array::from_fn(|_| Picture {
            size: self.size,
            rgba: self
                .spare
                .pop()
                .unwrap_or_else(|| Vec::with_capacity(row * self.size.height as usize)),
        });
        for (picture, buffer) in pictures.iter_mut().zip(buffers) {
            let data = buffer
                .slice(..)
                .get_mapped_range()
                .map_err(|e| format!("reading the picture: {e:?}"))?;
            if row == padded {
                picture.rgba.extend_from_slice(&data);
            } else {
                for line in data.chunks_exact(padded) {
                    picture.rgba.extend_from_slice(&line[..row]);
                }
            }
            drop(data);
            buffer.unmap();
        }
        self.readback = slots;
        Ok(pictures)
    }
}

impl Stage {
    /// Makes the camera, the light and the ink in a Bevy world. The camera
    /// draws into `target`, or into the window if there is none.
    pub(crate) fn new(world: &mut World, target: Option<Handle<Image>>) -> Self {
        let lights = style::light(world);
        let mut camera = world.spawn((
            Camera3d::default(),
            // Indirect instance compaction uses an atomic counter. Draw
            // identical meshes in their preassigned slots even on ties.
            bevy::render::view::NoIndirectDrawing,
            bevy::light::ShadowFilteringMethod::Gaussian,
            // Nothing that adds noise or needs a table of colours.
            Msaa::Off,
            Tonemapping::None,
            DebandDither::Disabled,
        ));
        if let Some(target) = target.clone() {
            camera.insert(RenderTarget::from(target));
        }
        let camera = camera.id();
        style::camera(world, camera);
        let ink = world
            .resource_mut::<Assets<StandardMaterial>>()
            .add(StandardMaterial {
                base_color: Color::srgb(0.07, 0.09, 0.10),
                unlit: true,
                cull_mode: None,
                ..default()
            });
        Self {
            camera,
            lights,
            drawn: BTreeMap::new(),
            written: BTreeMap::new(),
            ink,
            controls: controls::Layer::new(world, target),
            skins: skin::Layer::default(),
            deforms: deform::Layer::default(),
            mounts: mount::Layer::default(),
            detail: detail::Layer::default(),
            effects: effects::Layer::default(),
            images: surfaces::LiveImages::default(),
        }
    }

    /// Puts the camera where the view is and every body where it is.
    pub(crate) fn place(
        &mut self,
        world: &mut World,
        scene: &Scene,
        bodies: &[BodyState],
        view: &View,
        looks: Looks<'_>,
    ) {
        let mut camera = world.entity_mut(self.camera);
        *camera.get_mut::<Transform>().unwrap() =
            Transform::from_translation(Vec3::from_array(view.position))
                .looking_at(Vec3::from_array(view.target), Vec3::Y);
        *camera.get_mut::<Projection>().unwrap() = Projection::Perspective(PerspectiveProjection {
            fov: view.fov.to_radians(),
            ..default()
        });

        self.lights.apply(world, self.camera, looks.lighting);
        style::grade(
            world,
            self.camera,
            looks.lighting.and_then(|l| l.grade.as_ref()),
            &scene.values,
        );
        style::mist::place(
            world,
            self.camera,
            looks.lighting,
            view.position,
            bodies,
            &scene.values,
            looks.tick.unwrap_or_default(),
        );
        style::weather::place(
            world,
            self.camera,
            looks.lighting,
            looks.tick.unwrap_or_default(),
        );
        style::ripples::place(
            world,
            self.camera,
            style::ripples::settings(scene, &looks),
            looks.tick.unwrap_or_default(),
        );
        style::focus::place(
            world,
            self.camera,
            looks.lighting.and_then(|l| l.focus.as_ref()),
            &scene.values,
        );
        let soft = looks.lighting.is_some_and(|l| l.environment.soft_particles);
        let eye = world.get::<Transform>(self.camera).unwrap().rotation;
        self.effects.draw(
            world,
            &scene.effects,
            looks.tick.unwrap_or_default(),
            soft.then_some(eye),
        );
        let mut covered = self.skins.draw(world, bodies, &looks);
        let mut seen = Vec::with_capacity(scene.bodies.len());
        let mut batch = self.images.batch();
        self.deforms.draw(
            world,
            bodies,
            &looks,
            self.lights.reflections,
            &mut batch,
            &mut covered,
        );
        self.effects.impact.draw(
            world,
            scene,
            bodies,
            &looks,
            &covered,
            self.lights.reflections,
        );
        for (body, state) in scene.bodies.iter().zip(bodies) {
            assert_eq!(body.id, state.id, "bodies are in stable-ID order");
            if covered.contains(&body.id) {
                continue;
            }
            seen.push(body.id);
            let transform = Transform {
                translation: Vec3::from_array(state.position),
                rotation: Quat::from_array(state.rotation),
                scale: Vec3::ONE,
            };
            let model = looks
                .models
                .and_then(|m| m.get(&body.id))
                .map(AsRef::as_ref);
            // Textured looks have their own colour and finish. Only explicit
            // world fields should tint them or scale their roughness.
            let (default_colour, default_roughness) = if model.is_some_and(|m| m.material.is_some())
            {
                ([1.; 3], 1.)
            } else {
                (colour(body.kind, body.id), style::DEFAULT_ROUGHNESS)
            };
            let desired = Drawn {
                shape: body.shape,
                fade_owner: looks.fade_owner(body.id),
                dithered: looks.dithered(world, body.id),
                colour: looks
                    .colours
                    .get(&body.id)
                    .copied()
                    .unwrap_or(default_colour),
                roughness: looks
                    .roughness
                    .and_then(|m| m.get(&body.id))
                    .copied()
                    .unwrap_or(default_roughness),
                model: model.map(|m| m.revision),
                deferred: self.lights.reflections,
                appearance: looks
                    .lighting
                    .and_then(|l| l.bodies.get(&body.id))
                    .copied()
                    .unwrap_or_default(),
            };
            if let Some(&(entity, drawn)) = self.drawn.get(&body.id) {
                if drawn == desired {
                    world
                        .get_mut::<Transform>(entity)
                        .unwrap()
                        .set_if_neq(transform);
                    continue;
                }
                self.detail.remove(body.id);
                world.despawn(entity);
            }
            let entity = batch.spawn(world, body.id, desired, model, transform);
            self.drawn.insert(body.id, (entity, desired));
            if let Some(model) = model {
                self.detail.install(world, body.id, entity, model);
            }
        }
        let gone: Vec<u64> = (self.drawn.keys().copied())
            .filter(|id| seen.binary_search(id).is_err())
            .collect();
        for id in gone {
            let (entity, ..) = self.drawn.remove(&id).unwrap();
            self.detail.remove(id);
            world.despawn(entity);
        }
        surfaces::animate(world, &self.drawn, looks.tick.unwrap_or_default());
        surfaces::fade(world, &self.drawn, scene, &looks);
        surfaces::opacity::apply(world, &self.drawn, scene, &looks);
        self.detail.apply(world, self.camera);
        self.place_mounts(world, scene, bodies, &looks, &mut batch);
        self.images = batch.finish(world);
        self.controls
            .panels
            .prepare(world, looks.lighting, &scene.values);
    }

    /// Place screen text and turn world labels to face the view.
    pub(crate) fn write(
        &mut self,
        world: &mut World,
        scene: &Scene,
        view: &View,
        labels: &[Label],
        caption: controls::Caption<'_>,
    ) {
        let facing = Transform::from_translation(Vec3::from_array(view.position))
            .looking_at(Vec3::from_array(view.target), Vec3::Y)
            .rotation;
        self.controls.draw(world, &scene.controls, caption);
        for label in labels {
            let text = label.shown(&scene.values);
            let transform = Transform {
                translation: Vec3::from_array(label.position),
                rotation: facing,
                scale: Vec3::ONE,
            };
            if let Some((entity, old, size)) = self.written.get(&label.id) {
                if *old == text && *size == label.size {
                    world
                        .get_mut::<Transform>(*entity)
                        .unwrap()
                        .set_if_neq(transform);
                    continue;
                }
                world.despawn(*entity);
            }
            let mesh = world
                .resource_mut::<Assets<Mesh>>()
                .add(text_mesh(&text, label.size));
            let entity = world
                .spawn((
                    Mesh3d(mesh),
                    MeshMaterial3d(self.ink.clone()),
                    transform,
                    bevy::light::NotShadowCaster,
                ))
                .id();
            self.written.insert(label.id, (entity, text, label.size));
        }
        let gone: Vec<u64> = (self.written.keys().copied())
            .filter(|id| !labels.iter().any(|l| l.id == *id))
            .collect();
        for id in gone {
            let (entity, ..) = self.written.remove(&id).unwrap();
            world.despawn(entity);
        }
    }
}

/// A line of text as one flat mesh: a square for every dot of its letters,
/// in the plane of x and y, with its middle at the origin. `size` is the
/// height of a letter in metres.
fn text_mesh(text: &str, size: f32) -> Mesh {
    let dot = size / letters::HEIGHT as f32;
    let left = -(letters::width(text) as f32) * dot / 2.0;
    let top = size / 2.0;
    let mut positions: Vec<[f32; 3]> = Vec::new();
    let mut indices: Vec<u32> = Vec::new();
    for (column, row) in letters::dots(text) {
        let (x, y) = (left + column as f32 * dot, top - row as f32 * dot);
        let first = positions.len() as u32;
        positions.extend([
            [x, y, 0.0],
            [x + dot, y, 0.0],
            [x + dot, y - dot, 0.0],
            [x, y - dot, 0.0],
        ]);
        indices.extend([first, first + 2, first + 1, first, first + 3, first + 2]);
    }
    let count = positions.len();
    Mesh::new(
        bevy::mesh::PrimitiveTopology::TriangleList,
        RenderAssetUsages::default(),
    )
    .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, positions)
    .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, vec![[0.0, 0.0, 1.0]; count])
    .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, vec![[0.0, 0.0]; count])
    .with_inserted_indices(bevy::mesh::Indices::U32(indices))
}
