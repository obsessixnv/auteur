//! Screen-space controls in a dedicated pass for windows, pictures and films.
use crate::letters;
use bevy::{asset::RenderAssetUsages, camera::visibility::RenderLayers, prelude::*};
use kernel::{
    Control,
    interface::{HEIGHT, WIDTH},
};
use std::{borrow::Cow, collections::BTreeMap};
use store::dialogue::Panel;

mod note;
mod panels;
pub use note::MAX_NOTE_CHARS;

pub(super) type Controls = BTreeMap<String, Control>;
pub(super) type Ink = [f32; 4];

// Linear RGB vertex colours. An unlit material keeps the contrast in shadow.
const INK: Ink = [0.008, 0.024, 0.042, 1.];
const PAPER: Ink = [0.95, 0.96, 0.86, 1.];
const SEA: Ink = [0.018, 0.14, 0.18, 1.];
const MINT: Ink = [0.19, 0.87, 0.68, 1.];
const GOLD: Ink = [1., 0.63, 0.09, 1.];

/// Use the actual drawn string and dot spacing for status warnings too.
fn caption(c: &Control) -> (&str, f32, usize) {
    let text = match c.text.as_deref() {
        Some(s) if c.active || !s.is_empty() => s,
        _ => &c.label,
    };
    let [_, _, width, height] = c.rect;
    let dot = ((f32::from(height) - 6.) / letters::HEIGHT as f32)
        .floor()
        .clamp(1., 2.);
    let capacity = if width < 10 || height < 10 {
        0
    } else {
        ((f32::from(width) - 8.) / (dot * letters::ADVANCE as f32)) as usize
    };
    (text, dot, capacity)
}

/// Return the character count and number of visible characters when a
/// caption would be cut off. A focused field needs one slot for its caret.
pub fn clipped_caption(c: &Control) -> Option<(usize, usize)> {
    let (text, _, slots) = caption(c);
    let capacity = slots.saturating_sub(usize::from(c.text.is_some() && c.active));
    let length = text.chars().count();
    (length > capacity).then_some((length, capacity))
}

/// Borrow the current caption. Only a change to the mesh needs an owned copy.
#[derive(PartialEq, Eq)]
pub(super) enum Caption<'a> {
    Empty,
    Subtitle(Cow<'a, str>),
    Dialogue(Cow<'a, Panel>),
    Note(Cow<'a, str>),
}

impl<'a> From<Option<&'a str>> for Caption<'a> {
    fn from(text: Option<&'a str>) -> Self {
        match text.map(str::trim).filter(|s| !s.is_empty()) {
            Some(text) => Self::Subtitle(text.into()),
            None => Self::Empty,
        }
    }
}

impl Caption<'_> {
    fn draw(self, canvas: &mut Canvas, seen: &Controls) -> Caption<'static> {
        match self {
            Self::Subtitle(text) => {
                crate::subtitle::draw(canvas, &text, seen);
                Caption::Subtitle(Cow::Owned(text.into_owned()))
            }
            Self::Dialogue(panel) => {
                crate::dialogue::draw(canvas, &panel);
                Caption::Dialogue(Cow::Owned(panel.into_owned()))
            }
            Self::Note(text) => {
                note::draw(canvas, &text);
                Caption::Note(Cow::Owned(text.into_owned()))
            }
            Self::Empty => Caption::Empty,
        }
    }
}

// The scene camera writes the colours. The next camera keeps them,
// clears depth and sees only the control mesh. Its fixed projection is
// the same 640 × 360 coordinate system as pointer hit testing, even
// when the window changes size or the game camera is kilometres away.
const INTERFACE: usize = 1;
const COVER: usize = 2;

/// One presentation layer above both the scene and its live controls.
/// This owns no game state and does not receive clicks.
#[derive(Resource)]
pub(super) struct Cover {
    camera: Entity,
    picture: Entity,
}

impl Cover {
    pub(super) fn show(world: &mut World, atlas: &store::panel::Atlas) {
        let w = atlas.texture.width as f32;
        let h = atlas.texture.height as f32;
        let mesh = world
            .resource_mut::<Assets<Mesh>>()
            .add(Rectangle::new(w, h));
        let paint = panels::material(world, atlas);
        let picture = world
            .spawn((
                Mesh3d(mesh),
                MeshMaterial3d(paint),
                bevy::light::NotShadowCaster,
                RenderLayers::layer(COVER),
            ))
            .id();
        let camera = camera(world, None, Some((w, h)));
        world.insert_resource(Self { camera, picture });
    }

    pub(super) fn hide(world: &mut World) {
        if let Some(cover) = world.remove_resource::<Self>() {
            world.despawn(cover.camera);
            world.despawn(cover.picture);
        }
    }
}

fn camera(world: &mut World, target: Option<Handle<Image>>, cover: Option<(f32, f32)>) -> Entity {
    use bevy::{
        camera::{Hdr, RenderTarget, ScalingMode},
        render::view::{DebandDither, NoIndirectDrawing, Tonemapping},
    };

    let hdr = crate::style::pbr(world).is_some();
    let (layer, clear_color, scaling_mode) = match cover {
        Some((min_width, min_height)) => (
            COVER,
            ClearColorConfig::Custom(Color::BLACK),
            ScalingMode::AutoMin {
                min_width,
                min_height,
            },
        ),
        None => (
            INTERFACE,
            ClearColorConfig::None,
            ScalingMode::Fixed {
                width: WIDTH.into(),
                height: HEIGHT.into(),
            },
        ),
    };
    let mut camera = world.spawn((
        Camera3d::default(),
        Camera {
            order: layer as isize,
            clear_color,
            ..default()
        },
        Projection::Orthographic(OrthographicProjection {
            scaling_mode,
            ..OrthographicProjection::default_3d()
        }),
        Transform::from_xyz(0., 0., 64.),
        RenderLayers::layer(layer),
        Msaa::Off,
        NoIndirectDrawing,
        Tonemapping::None,
        DebandDither::Disabled,
    ));
    if let Some(target) = target {
        camera.insert(RenderTarget::from(target));
    }
    // Both passes need the same target format. Only the first applies
    // lighting, tone mapping and lens effects.
    if hdr {
        camera.insert(Hdr);
    }
    camera.id()
}

pub(super) struct Layer {
    pub(super) panels: panels::Layer,
    target: Option<Handle<Image>>,
    camera: Option<Entity>,
    material: Handle<StandardMaterial>,
    drawn: Option<(Entity, Controls, Caption<'static>)>,
}

impl Layer {
    pub fn new(world: &mut World, target: Option<Handle<Image>>) -> Self {
        let material = world
            .resource_mut::<Assets<StandardMaterial>>()
            .add(StandardMaterial {
                unlit: true,
                cull_mode: None,
                ..default()
            });
        Self {
            panels: panels::Layer::default(),
            material,
            target,
            camera: None,
            drawn: None,
        }
    }

    pub fn draw<'a>(
        &mut self,
        world: &mut World,
        seen: &Controls,
        caption: impl Into<Caption<'a>>,
    ) {
        let caption = caption.into();
        let art = self
            .panels
            .visible(world, !matches!(caption, Caption::Note(_)));
        let seen = if matches!(caption, Caption::Note(_)) {
            &Controls::new()
        } else {
            seen
        };
        let empty = seen.is_empty() && caption == Caption::Empty;
        if let Some((entity, previous, text)) = &self.drawn {
            if previous == seen && *text == caption {
                return;
            }
            world.despawn(*entity);
            self.drawn = None;
        }
        if empty && !art {
            if let Some(camera) = self.camera.take() {
                world.despawn(camera);
            }
            return;
        }
        self.camera
            .get_or_insert_with(|| camera(world, self.target.clone(), None));
        if empty {
            return;
        }
        let mut canvas = Canvas::default();
        for part in seen.values() {
            canvas.control(part);
        }
        let caption = caption.draw(&mut canvas, seen);
        let mesh = world.resource_mut::<Assets<Mesh>>().add(canvas.mesh());
        let entity = world
            .spawn((
                Mesh3d(mesh),
                MeshMaterial3d(self.material.clone()),
                bevy::light::NotShadowCaster,
                RenderLayers::layer(INTERFACE),
            ))
            .id();
        self.drawn = Some((entity, seen.clone(), caption));
    }
}

#[derive(Default)]
pub(super) struct Canvas {
    positions: Vec<[f32; 3]>,
    colors: Vec<Ink>,
    indices: Vec<u32>,
}

impl Canvas {
    pub(super) fn rect(&mut self, area: [f32; 4], z: f32, color: Ink) {
        let [x, y, w, h] = area;
        let (x, y) = (x - f32::from(WIDTH) / 2., f32::from(HEIGHT) / 2. - y);
        let i = self.positions.len() as u32;
        self.positions
            .extend([[x, y, z], [x + w, y, z], [x + w, y - h, z], [x, y - h, z]]);
        self.colors.extend([color; 4]);
        self.indices.extend([i, i + 2, i + 1, i, i + 3, i + 2]);
    }

    fn control(&mut self, c: &Control) {
        let bounds = c.rect.map(f32::from);
        let [x, y, w, h] = bounds;
        let field = c.text.is_some();
        let (bg, fg) = if field {
            (
                INK,
                if c.active || c.text.as_deref() != Some("") {
                    PAPER
                } else {
                    [0.34, 0.51, 0.54, 1.]
                },
            )
        } else if c.active {
            (GOLD, INK)
        } else if c.hovered {
            (MINT, INK)
        } else {
            (SEA, PAPER)
        };
        self.rect(bounds, 0., bg);
        if w < 10. || h < 10. {
            return;
        }
        let line = if c.active {
            GOLD
        } else if field || !c.hovered {
            MINT
        } else {
            SEA
        };
        self.rect([x, y + h - 2., w, 2.], 1., line);
        let (caption, dot, capacity) = caption(c);
        if capacity == 0 {
            return;
        }
        let text: String = if field {
            let count = capacity - usize::from(c.active);
            caption
                .chars()
                .skip(caption.chars().count().saturating_sub(count))
                .collect()
        } else {
            caption.chars().take(capacity).collect()
        };
        let width = letters::width(&text) as f32 * dot;
        let left = x + if field {
            5.
        } else {
            ((w - width) / 2.).floor()
        };
        let top = y + ((h - 2. - dot * letters::HEIGHT as f32) / 2.).floor();
        for (col, row) in letters::dots(&text) {
            self.rect(
                [left + dot * col as f32, top + dot * row as f32, dot, dot],
                2.,
                fg,
            );
        }
        if field && c.active {
            self.rect(
                [left + width + dot, top, dot, dot * letters::HEIGHT as f32],
                2.,
                GOLD,
            );
        }
    }

    fn mesh(self) -> Mesh {
        let n = self.positions.len();
        Mesh::new(
            bevy::mesh::PrimitiveTopology::TriangleList,
            RenderAssetUsages::default(),
        )
        .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, self.positions)
        .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, vec![[0., 0., 1.]; n])
        .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, vec![[0., 0.]; n])
        .with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, self.colors)
        .with_inserted_indices(bevy::mesh::Indices::U32(self.indices))
    }
}

#[test]
fn the_guide_predicts_the_exact_character_budget() {
    let mut c = Control {
        player: 1,
        rect: [0, 0, 152, 20],
        hovered: false,
        active: true,
        label: "ONE TOO LONG".into(),
        text: None,
    };
    assert_eq!(clipped_caption(&c), None);
    c.rect[2] = 151;
    assert_eq!(clipped_caption(&c), Some((12, 11)));
    c.rect = [0, 0, 80, 19];
    assert_eq!(clipped_caption(&c), None);
    c.text = Some("ONE TOO LONG".into());
    assert_eq!(clipped_caption(&c), Some((12, 11)));
    c.active = false;
    assert_eq!(clipped_caption(&c), None);
    c.text = Some(String::new());
    c.rect[3] = 9;
    assert_eq!(clipped_caption(&c), Some((12, 0)));
    assert_eq!(letters::width("ONE TOO LONG"), 71);
}

#[test]
fn subtitle_changes_and_seeks_leave_the_original_controls_intact() {
    let mut world = World::new();
    world.init_resource::<Assets<Mesh>>();
    world.init_resource::<Assets<StandardMaterial>>();
    let mut layer = Layer::new(&mut world, None);
    let mut show = |controls: &Controls, text: Option<&str>| {
        layer.draw(&mut world, controls, text);
        layer.drawn.as_ref().map(|(entity, ..)| {
            let handle = world.get::<Mesh3d>(*entity).unwrap();
            (
                *entity,
                world
                    .resource::<Assets<Mesh>>()
                    .get(handle)
                    .unwrap()
                    .clone(),
            )
        })
    };
    let mut controls = Controls::new();
    assert!(show(&controls, None).is_none());
    let (first, original) = show(&controls, Some("Wait!")).unwrap();
    assert_eq!(show(&controls, Some("Wait!")).unwrap().0, first);
    assert_ne!(show(&controls, Some("Wait?")).unwrap().1, original);
    assert!(show(&controls, Some("   ")).is_none());
    assert_eq!(show(&controls, Some("Wait!")).unwrap().1, original);
    controls.insert(
        "exit".into(),
        Control {
            player: 1,
            rect: [256, 300, 128, 24],
            hovered: false,
            active: false,
            label: "EXIT".into(),
            text: None,
        },
    );
    let base = show(&controls, None).unwrap().1;
    let both = show(&controls, Some("Wait!")).unwrap().1;
    assert_eq!(
        both.count_vertices(),
        original.count_vertices() + base.count_vertices()
    );
    assert_eq!(show(&controls, None).unwrap().1, base);
    assert!(show(&Controls::new(), None).is_none());
}

#[cfg(test)]
mod dialogue;
