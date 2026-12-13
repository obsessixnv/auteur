//! The same screen-space controls in a window, picture or film. A single
//! flat mesh just inside the near plane keeps them independent of the view.
use crate::{View, letters};
use bevy::{asset::RenderAssetUsages, prelude::*};
use kernel::{
    Control,
    interface::{HEIGHT, WIDTH},
};
use std::collections::BTreeMap;

type Controls = BTreeMap<String, Control>;
type Ink = [f32; 4];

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

pub(super) struct Layer {
    material: Handle<StandardMaterial>,
    drawn: Option<(Entity, Controls)>,
}

impl Layer {
    pub fn new(world: &mut World) -> Self {
        let material = world
            .resource_mut::<Assets<StandardMaterial>>()
            .add(StandardMaterial {
                unlit: true,
                cull_mode: None,
                ..default()
            });
        Self {
            material,
            drawn: None,
        }
    }

    pub fn draw(
        &mut self,
        world: &mut World,
        seen: &Controls,
        view: &View,
        facing: Quat,
        aspect: f32,
    ) {
        if self.drawn.is_none() && seen.is_empty() {
            return;
        }
        let depth = PerspectiveProjection::default().near + 0.003;
        let height = 2. * depth * (view.fov.to_radians() * 0.5).tan();
        let transform = Transform {
            translation: Vec3::from_array(view.position) + facing * (Vec3::NEG_Z * depth),
            rotation: facing,
            scale: Vec3::new(
                height * aspect / f32::from(WIDTH),
                height / f32::from(HEIGHT),
                0.00001,
            ),
        };
        if let Some((entity, previous)) = &self.drawn {
            if previous == seen {
                *world.get_mut::<Transform>(*entity).unwrap() = transform;
                return;
            }
            world.despawn(*entity);
            self.drawn = None;
        }
        if seen.is_empty() {
            return;
        }
        let mut canvas = Canvas::default();
        for part in seen.values() {
            canvas.control(part);
        }
        let mesh = world.resource_mut::<Assets<Mesh>>().add(canvas.mesh());
        let entity = world
            .spawn((
                Mesh3d(mesh),
                MeshMaterial3d(self.material.clone()),
                bevy::light::NotShadowCaster,
                transform,
            ))
            .id();
        self.drawn = Some((entity, seen.clone()));
    }
}

#[derive(Default)]
struct Canvas {
    positions: Vec<[f32; 3]>,
    colors: Vec<Ink>,
    indices: Vec<u32>,
}

impl Canvas {
    fn rect(&mut self, area: [f32; 4], z: f32, color: Ink) {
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
