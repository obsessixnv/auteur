//! Draw a sprite sheet in ID order, using the same logical coordinates
//! and camera as controls. The game cannot intercept input with artwork.
use super::{Canvas, INTERFACE};
use bevy::{
    asset::RenderAssetUsages,
    camera::visibility::RenderLayers,
    image::ImageSampler,
    prelude::*,
    render::render_resource::{Extent3d, TextureDimension, TextureFormat},
};
use std::collections::BTreeMap;
use store::{
    lighting::Lighting,
    panel::{Atlas, Quad},
};

#[derive(Default)]
pub(crate) struct Layer {
    sheet: Option<(u64, Handle<StandardMaterial>)>,
    entity: Option<Entity>,
    quads: Vec<Quad>,
    scratch: Vec<Quad>,
}

fn material(world: &mut World, atlas: &Atlas) -> Handle<StandardMaterial> {
    let tex = &atlas.texture;
    let mut image = Image::new(
        Extent3d {
            width: tex.width,
            height: tex.height,
            depth_or_array_layers: 1,
        },
        TextureDimension::D2,
        tex.rgba.to_vec(),
        TextureFormat::Rgba8UnormSrgb,
        RenderAssetUsages::RENDER_WORLD,
    );
    image.sampler = ImageSampler::linear();
    let handle = world.resource_mut::<Assets<Image>>().add(image);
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

fn mesh(quads: &[Quad], atlas: &Atlas) -> Mesh {
    let mut canvas = Canvas::default();
    let mut uv = Vec::with_capacity(4 * quads.len());
    let tex = &atlas.texture;
    for q in quads {
        canvas.rect(q.rect, -1., [1., 1., 1., q.opacity]);
        let [x, y, w, h] = q.crop;
        for (u, v) in [(x, y), (x + w, y), (x + w, y + h), (x, y + h)] {
            uv.push([u / tex.width as f32, v / tex.height as f32]);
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
            p.draw(values, |q| self.scratch.push(q));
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
