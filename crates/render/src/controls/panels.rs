//! Draw a sprite sheet in ID order, using the same logical coordinates
//! and camera as controls. The game cannot intercept input with artwork.
use super::{Canvas, HEIGHT, INTERFACE, WIDTH};
use crate::surfaces::{panel_image, prefilter::Ready};
use bevy::{camera::visibility::RenderLayers, prelude::*, render::render_resource::Extent3d};
use std::collections::BTreeMap;
use store::{
    lighting::Lighting,
    panel::{Atlas, Quad},
};

type Tile = (Quad, [f32; 4]);

#[derive(Default)]
pub(crate) struct Layer {
    sheet: Option<(u64, Handle<StandardMaterial>)>,
    entity: Option<Entity>,
    quads: Vec<Tile>,
    scratch: Vec<Tile>,
}

pub(super) fn material(world: &mut World, atlas: &Atlas) -> Handle<StandardMaterial> {
    let tex = &atlas.texture;
    let handle = world
        .get_resource_mut::<Ready>()
        .and_then(|mut ready| ready.panel(tex))
        .unwrap_or_else(|| {
            let size = Extent3d {
                width: tex.width,
                height: tex.height,
                depth_or_array_layers: 1,
            };
            let image = panel_image(size, Some(tex.rgba.to_vec()));
            world.resource_mut::<Assets<Image>>().add(image)
        });
    world
        .resource_mut::<Assets<StandardMaterial>>()
        .add(StandardMaterial {
            unlit: true,
            cull_mode: None,
            alpha_mode: AlphaMode::Blend,
            base_color_texture: Some(handle),
            ..default()
        })
}

// Linear filtering reaches half a texel beyond a sample. Clamp at the
// outermost texel centres, keeping the original slope in the interior.
// Insetting just the two endpoints would shrink the entire picture.
fn axis(q: &Quad, tile: &[f32; 4], i: usize, pixels: u32) -> ([(f32, f32); 4], usize) {
    let start = q.crop[i];
    let extent = q.crop[i + 2];
    let lo = tile[i] + 0.5;
    let hi = tile[i] + tile[i + 2] - 0.5;
    let point = |t: f32, u: f32| {
        (
            q.rect[i] + t * q.rect[i + 2],
            u.clamp(lo, hi) / pixels as f32,
        )
    };
    let mut points = [point(0., start); 4];
    let mut n = 1;
    if hi > lo {
        for u in [lo, hi] {
            if u > start && u < start + extent {
                points[n] = point((u - start) / extent, u);
                n += 1;
            }
        }
    }
    points[n] = point(1., start + extent);
    (points, n + 1)
}

fn mesh(quads: &[Tile], atlas: &Atlas) -> Mesh {
    let mut canvas = Canvas::default();
    let mut uv = Vec::with_capacity(4 * quads.len());
    let tex = &atlas.texture;
    for (q, tile) in quads {
        let (cols, width) = axis(q, tile, 0, tex.width);
        let (rows, height) = axis(q, tile, 1, tex.height);
        for (j, &(y, v)) in rows[..height].iter().enumerate() {
            for (i, &(x, u)) in cols[..width].iter().enumerate() {
                let br = canvas.positions.len() as u32;
                canvas
                    .positions
                    .push([x - f32::from(WIDTH) / 2., f32::from(HEIGHT) / 2. - y, -1.]);
                canvas.colors.push([1., 1., 1., q.opacity]);
                uv.push([u, v]);
                if i > 0 && j > 0 {
                    let tr = br - width as u32;
                    canvas.indices.extend([tr - 1, br, tr, tr - 1, br - 1, br]);
                }
            }
        }
    }
    canvas
        .mesh()
        .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, uv)
}

impl Layer {
    pub fn prepare(
        &mut self,
        world: &mut World,
        lighting: Option<&Lighting>,
        values: &BTreeMap<String, f64>,
    ) {
        let Some((lighting, atlas)) = lighting.and_then(|l| Some((l, l.atlas.as_deref()?))) else {
            if let Some(entity) = self.entity.take() {
                world.despawn(entity);
            }
            self.sheet = None;
            self.quads.clear();
            return;
        };
        self.scratch.clear();
        for p in lighting.panels.values() {
            p.draw_tiles(values, |q, tile| self.scratch.push((q, tile)));
        }
        // A lock-on or first hit can reveal a hidden HUD. Resolve the
        // overlay camera, texture and blend pipeline during window
        // preparation, before any input. The first live update removes
        // this transparent pixel if the panels still have no content.
        if self.scratch.is_empty() && !lighting.panels.is_empty() && crate::play::preparing(world) {
            let crop = [0., 0., 1., 1.];
            self.scratch.push((
                Quad {
                    rect: crop,
                    crop,
                    opacity: 0.,
                },
                crop,
            ));
        }
        let same = self
            .sheet
            .as_ref()
            .is_some_and(|(key, _)| *key == atlas.revision);
        if same && self.quads == self.scratch {
            return;
        }
        std::mem::swap(&mut self.quads, &mut self.scratch);
        if self.quads.is_empty() {
            if let Some(entity) = self.entity.take() {
                world.despawn(entity);
            }
            if !same {
                self.sheet = None;
            }
            return;
        }
        if !same {
            self.sheet = Some((atlas.revision, material(world, atlas)));
        }
        let paint = MeshMaterial3d(self.sheet.as_ref().unwrap().1.clone());
        let geometry = Mesh3d(
            world
                .resource_mut::<Assets<Mesh>>()
                .add(mesh(&self.quads, atlas)),
        );
        match self.entity {
            Some(entity) => {
                world.entity_mut(entity).insert((geometry, paint));
            }
            None => {
                self.entity = Some(
                    world
                        .spawn((
                            geometry,
                            paint,
                            bevy::light::NotShadowCaster,
                            RenderLayers::layer(INTERFACE),
                        ))
                        .id(),
                );
            }
        }
    }

    pub fn visible(&self, world: &mut World, show: bool) -> bool {
        let Some(entity) = self.entity else {
            return false;
        };
        let visibility = if show {
            Visibility::Inherited
        } else {
            Visibility::Hidden
        };
        world
            .get_mut::<Visibility>(entity)
            .unwrap()
            .set_if_neq(visibility);
        show
    }
}
