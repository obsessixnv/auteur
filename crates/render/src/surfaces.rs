//! Build identical meshes, images and paint just once per batch of new bodies.
//! Only weak references to live sources and images can cross a batch boundary.
mod mipmap;
pub(super) mod opacity;
pub(crate) mod prefilter;

use super::{Drawn, Model, Shape, model_mesh, style};
use bevy::{
    asset::{RenderAssetUsages, StrongHandle},
    image::{ImageAddressMode, ImageSampler, ImageSamplerDescriptor},
    prelude::*,
    render::render_resource::{Extent3d, TextureDimension, TextureFormat},
};
use mipmap::Map;
use std::{
    cmp::Ordering,
    collections::BTreeMap,
    sync::{Arc, Weak},
};
use store::model::{Occlusion, Surface, Texture};

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum Geometry {
    Box([u32; 3]),
    Ball(u32),
    Capsule(u32, u32),
    Model(u64),
}

impl From<Shape> for Geometry {
    fn from(shape: Shape) -> Self {
        match shape {
            Shape::Box(d) => Self::Box(d.map(f32::to_bits)),
            Shape::Ball(r) => Self::Ball(r.to_bits()),
            Shape::Capsule { radius, length } => Self::Capsule(radius.to_bits(), length.to_bits()),
        }
    }
}

pub(super) fn primitive(shape: Shape) -> Mesh {
    match shape {
        Shape::Box([x, y, z]) => Cuboid::new(x, y, z).into(),
        Shape::Ball(r) => Sphere::new(r).mesh().uv(32, 18),
        Shape::Capsule { radius, length } => Capsule3d::new(radius, length).into(),
    }
}

// Only rigid surfaces come through this batch. Ray tracing reads the
// CPU geometry and the level-of-detail report reads both index buffers.
fn rigid_mesh(model: &Model, mode: Option<&style::RenderMode>) -> Mesh {
    let mut mesh = model_mesh(model);
    if model.detail.is_none()
        && !model.positions.is_empty()
        && matches!(
            mode,
            Some(style::RenderMode::Pbr(_) | style::RenderMode::Balanced)
        )
    {
        // Every instance of this upload shares these local extents.
        // Leave Bevy the bounds when it moves the arrays to the renderer.
        let (min, max) = model.bounds();
        mesh.final_aabb = Some(bevy::shape::Aabb3d {
            min: bevy::math::Vec3A::from_array(min),
            max: bevy::math::Vec3A::from_array(max),
        });
        mesh.asset_usage = RenderAssetUsages::RENDER_WORLD;
    }
    mesh
}

struct Maps {
    colour: Handle<Image>,
    normal: Handle<Image>,
    roughness: Handle<Image>,
    occlusion: Option<Handle<Image>>,
}

// A shared allocation is an exact match and can be several megabytes.
// Independent allocations still compare by their full pixel contents.
#[derive(Clone, PartialEq, Eq)]
struct Pixels(Arc<[u8]>);

impl Ord for Pixels {
    fn cmp(&self, other: &Self) -> Ordering {
        if Arc::ptr_eq(&self.0, &other.0) {
            Ordering::Equal
        } else {
            self.0.cmp(&other.0)
        }
    }
}

impl PartialOrd for Pixels {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

// The same source bytes can require distinct colour spaces, mip filters
// or dimensions. Dyed skins have a separate cache.
#[derive(Default)]
struct Uploads {
    images: BTreeMap<(Map, bool, u32, u32, Pixels), Handle<Image>>,
    pending: Option<mipmap::Pending>,
}

struct Source {
    kind: Map,
    mips: bool,
    width: u32,
    height: u32,
    pixels: Weak<[u8]>,
    image: Weak<StrongHandle>,
}

type MaskedImage = (Mask<Weak<[u8]>>, Weak<StrongHandle>);

/// A cut often replaces the meshes but keeps the same material library.
/// Keep neither the authored pixels nor their GPU resources alive here.
#[derive(Default)]
pub(super) struct LiveImages {
    sources: Vec<Source>,
    masked: Vec<MaskedImage>,
}

impl LiveImages {
    pub(super) fn batch(&mut self) -> Batch {
        // Drop dead weak references even in an empty scene. An unsized
        // Arc's allocation can otherwise outlive the last source owner.
        self.sources
            .retain(|s| s.pixels.strong_count() > 0 && s.image.strong_count() > 0);
        self.masked.retain(|(source, image)| {
            image.strong_count() > 0 && source.pixels.iter().all(|p| p.strong_count() > 0)
        });
        Batch {
            previous: Some(std::mem::take(self)),
            uploads: Uploads {
                pending: Some(mipmap::Pending::default()),
                ..default()
            },
            ..Batch::default()
        }
    }

    fn seed(self, uploads: &mut Uploads, emissive: &mut EmissiveMaps) {
        for source in self.sources {
            if let (Some(pixels), Some(image)) = (source.pixels.upgrade(), source.image.upgrade()) {
                let key = (
                    source.kind,
                    source.mips,
                    source.width,
                    source.height,
                    Pixels(pixels),
                );
                uploads.images.insert(key, Handle::Strong(image));
            }
        }
        for (source, image) in self.masked {
            if let Some(image) = image.upgrade()
                && let [Some(colour), Some(finish)] = source.pixels.map(|p| p.upgrade())
            {
                let key = Mask {
                    layout: source.layout,
                    pixels: [Pixels(colour), Pixels(finish)],
                };
                emissive.insert(key, Handle::Strong(image));
            }
        }
    }
}

fn anisotropy(world: &World) -> u16 {
    match world.get_resource::<style::RenderMode>() {
        Some(style::RenderMode::Balanced) => 1,
        _ => 2,
    }
}

// Panel sheets use a single level and linear sampling at the edges.
pub(super) fn panel_image(size: Extent3d, data: Option<Vec<u8>>) -> Image {
    let dim = TextureDimension::D2;
    let format = TextureFormat::Rgba8UnormSrgb;
    let usage = RenderAssetUsages::RENDER_WORLD;
    let mut image = match data {
        Some(data) => Image::new(size, dim, data, format, usage),
        None => Image::new_uninit(size, dim, format, usage),
    };
    image.sampler = ImageSampler::linear();
    image
}

// Both an immediate upload and a texture filled by rows have the same
// colour space, size, sampler, GPU usage and level layout.
fn material_image(kind: Map, size: Extent3d, data: Option<Vec<u8>>, anisotropy: u16) -> Image {
    let format = match kind {
        Map::Colour => TextureFormat::Rgba8UnormSrgb,
        Map::Normal | Map::Finish => TextureFormat::Rgba8Unorm,
    };
    let usage = RenderAssetUsages::RENDER_WORLD;
    let dim = TextureDimension::D2;
    let mut image = match data {
        Some(data) => Image::new(size, dim, data, format, usage),
        None => Image::new_uninit(size, dim, format, usage),
    };
    // glTF defaults to repeat on both axes, including across UV seams.
    image.sampler = ImageSampler::Descriptor(ImageSamplerDescriptor {
        address_mode_u: ImageAddressMode::Repeat,
        address_mode_v: ImageAddressMode::Repeat,
        anisotropy_clamp: anisotropy,
        ..ImageSamplerDescriptor::linear()
    });
    image
}

enum PixelSource<'a> {
    Original,
    Dyed(Vec<u8>),
    Masked(&'a Texture),
}

impl Uploads {
    fn image(
        &mut self,
        world: &mut World,
        map: &Texture,
        kind: Map,
        source: PixelSource<'_>,
    ) -> Handle<Image> {
        let mips = !map.base_level_only && style::pbr(world).is_some();
        let key = (kind, mips, map.width, map.height, Pixels(map.rgba.clone()));
        // Raw maps and masked results use separate tables. A skin dye
        // belongs only to its rig and can never claim a prepared texture.
        let cache = matches!(source, PixelSource::Original);
        let prepare = !matches!(source, PixelSource::Dyed(_));
        let mask = match &source {
            PixelSource::Masked(finish) => Some(*finish),
            _ => None,
        };
        if cache && let Some(image) = self.images.get(&key) {
            return image.clone();
        }
        if prepare
            && mips
            && let Some(pending) = &mut self.pending
            && world.contains_resource::<prefilter::Ready>()
            && let Some(image) = world.resource_scope(|world, mut ready: Mut<prefilter::Ready>| {
                ready.request(world, pending, kind, map, mask)
            })
        {
            if cache {
                self.images.insert(key, image.clone());
            }
            return image;
        }
        let data = match source {
            PixelSource::Original => map.rgba.to_vec(),
            PixelSource::Dyed(pixels) => pixels,
            PixelSource::Masked(finish) => masked_pixels(&map.rgba, &finish.rgba),
        };
        let mut image = material_image(
            kind,
            Extent3d {
                width: map.width,
                height: map.height,
                depth_or_array_layers: 1,
            },
            Some(data),
            if mips { anisotropy(world) } else { 1 },
        );
        let handle = if prepare
            && mips
            && mipmap::large(map)
            && let Some(pending) = &mut self.pending
        {
            if let Some(mut ready) = world.get_resource_mut::<prefilter::Ready>() {
                ready.apply(kind, map, mask, &mut image);
            }
            pending.reserve(world.resource::<Assets<Image>>(), kind, image)
        } else {
            if mips {
                kind.add_mips(&mut image);
            }
            world.resource_mut::<Assets<Image>>().add(image)
        };
        if cache {
            self.images.insert(key, handle.clone());
        }
        handle
    }
}

impl Maps {
    #[cfg(test)]
    fn new(world: &mut World, surface: &Surface) -> Self {
        Self::load(world, surface, None, None, &mut Uploads::default())
    }

    fn load(
        world: &mut World,
        surface: &Surface,
        colour: Option<Vec<u8>>,
        shared: Option<&Self>,
        uploads: &mut Uploads,
    ) -> Self {
        let physical = style::pbr(world).is_some();
        let mut upload = |map, kind, source| uploads.image(world, map, kind, source);
        Self {
            colour: upload(
                &surface.colour,
                Map::Colour,
                colour.map_or(PixelSource::Original, PixelSource::Dyed),
            ),
            normal: shared.map_or_else(
                || upload(&surface.normal, Map::Normal, PixelSource::Original),
                |m| m.normal.clone(),
            ),
            roughness: shared.map_or_else(
                || upload(&surface.roughness, Map::Finish, PixelSource::Original),
                |m| m.roughness.clone(),
            ),
            occlusion: match &surface.occlusion {
                Some(Occlusion::Separate(map)) if physical => Some(shared.map_or_else(
                    || upload(map, Map::Finish, PixelSource::Original),
                    |m| m.occlusion.clone().expect("coats share one material"),
                )),
                _ => None,
            },
        }
    }

    fn factors(paint: &mut StandardMaterial, surface: &Surface, physical: bool) {
        if physical {
            // At zero metallic, glTF assumes a dielectric F0 of 4%.
            paint.reflectance = 0.5;
        }
        // World colours are sRGB, glTF baseColorFactor is already linear.
        let c = paint.base_color.to_linear();
        let [r, g, b] = surface.tint;
        paint.base_color = Color::linear_rgb(c.red * r, c.green * g, c.blue * b);
        paint.perceptual_roughness *= surface.roughness_factor;
        paint.metallic = surface.metallic_factor;
    }

    fn apply(&self, paint: &mut StandardMaterial, surface: &Surface, physical: bool) {
        Self::factors(paint, surface, physical);
        paint.base_color_texture = Some(self.colour.clone());
        paint.normal_map_texture = Some(self.normal.clone());
        // Bevy reads G for roughness and B for metallic on RGBA textures.
        paint.metallic_roughness_texture = Some(self.roughness.clone());
        if physical {
            paint.occlusion_texture = match &surface.occlusion {
                Some(Occlusion::Packed) => Some(self.roughness.clone()),
                Some(Occlusion::Separate(_)) => self.occlusion.clone(),
                None => None,
            };
        }
    }
}

/// One rig revision. Only a garment which explicitly opts in can use
/// the otherwise unused red component of its glTF finish map as a mask.
#[derive(Default)]
pub(super) struct Coats(BTreeMap<Option<[u32; 3]>, Maps>);

impl Coats {
    pub(super) fn material(
        &mut self,
        world: &mut World,
        surface: &Surface,
        dye: Option<[f32; 3]>,
        roughness: f32,
    ) -> Handle<StandardMaterial> {
        let key = dye.map(|c| c.map(f32::to_bits));
        if !self.0.contains_key(&key) {
            let mut pixels = surface.colour.rgba.to_vec();
            if let Some(rgb) = dye {
                for (p, mask) in pixels
                    .as_chunks_mut::<4>()
                    .0
                    .iter_mut()
                    .zip(surface.roughness.rgba.as_chunks::<4>().0)
                {
                    if mask[0] == 0 {
                        continue;
                    }
                    // Retain the painted highlights and shadows in sRGB.
                    let value = f32::from(p[0].max(p[1]).max(p[2]));
                    let t = f32::from(mask[0]) / 255.;
                    for (ch, tint) in p[..3].iter_mut().zip(rgb) {
                        *ch = (f32::from(*ch) * (1. - t) + tint * value * t).round() as u8;
                    }
                }
            }
            let maps = Maps::load(
                world,
                surface,
                Some(pixels),
                self.0.values().next(),
                &mut Uploads::default(),
            );
            self.0.insert(key, maps);
        }
        let mut paint = style::material([1.; 3], roughness);
        self.0[&key].apply(&mut paint, surface, style::pbr(world).is_some());
        world.resource_mut::<Assets<StandardMaterial>>().add(paint)
    }
}

/// A surface can share GPU resources only if all material parameters agree.
/// Position and lamp power belong to the entity, outside this key.
#[derive(PartialOrd, Ord, PartialEq, Eq)]
struct PaintKey {
    revision: Option<u64>,
    base: [u32; 4],
    unlit: bool,
    deferred: bool,
    emission: Option<[u32; 3]>,
    masked: bool,
    additive: bool,
    fade_owner: Option<u64>,
    flow: Option<[u32; 2]>,
    relief: Option<u32>,
}

// An additive material keeps the masked result but releases the input
// images. Match the two immutable sources in colour, finish order. The
// tint and emission strength still belong to each paint.
#[derive(PartialEq, Eq, PartialOrd, Ord)]
struct Mask<P> {
    layout: [(u32, u32, bool); 2],
    pixels: [P; 2],
}

impl Mask<Pixels> {
    fn new(surface: &Surface) -> Self {
        let maps = [&surface.colour, &surface.roughness];
        Self {
            layout: maps.map(|map| (map.width, map.height, map.base_level_only)),
            pixels: maps.map(|map| Pixels(map.rgba.clone())),
        }
    }
}

type EmissiveMaps = BTreeMap<Mask<Pixels>, Handle<Image>>;

fn masked_pixels(colour: &[u8], finish: &[u8]) -> Vec<u8> {
    let mut pixels = colour.to_vec();
    apply_mask(&mut pixels, finish);
    pixels
}

fn apply_mask(pixels: &mut [u8], finish: &[u8]) {
    for (p, mask) in pixels
        .as_chunks_mut::<4>()
        .0
        .iter_mut()
        .zip(finish.as_chunks::<4>().0)
    {
        for c in &mut p[..3] {
            *c = ((u16::from(*c) * u16::from(mask[0]) + 127) / 255) as u8;
        }
    }
}

fn emission_only(finish: &store::lighting::Finish) -> bool {
    finish.additive && finish.emission.is_some() && finish.relief.is_none()
}

fn emission_map(
    world: &mut World,
    surface: &Surface,
    masked: bool,
    shared: &mut EmissiveMaps,
    uploads: &mut Uploads,
) -> Handle<Image> {
    if !masked {
        return uploads.image(world, &surface.colour, Map::Colour, PixelSource::Original);
    }
    shared
        .entry(Mask::new(surface))
        .or_insert_with(|| {
            uploads.image(
                world,
                &surface.colour,
                Map::Colour,
                PixelSource::Masked(&surface.roughness),
            )
        })
        .clone()
}

/// A gain is an absolute value in the displayed snapshot. Keep each
/// independently driven material separate even when its maps are shared.
pub(super) fn fade(
    world: &mut World,
    drawn: &BTreeMap<u64, (Entity, Drawn)>,
    scene: &kernel::Scene,
    looks: &super::Looks<'_>,
) {
    let Some(lighting) = looks.lighting else {
        return;
    };
    if lighting.fades.is_empty() || style::pbr(world).is_none() {
        return;
    }
    for (id, name) in &lighting.fades {
        let Some((entity, body)) = drawn.get(id) else {
            continue;
        };
        let Some([r, g, b]) = body.appearance.finish.emission else {
            continue;
        };
        let factor = scene
            .values
            .get(name)
            .copied()
            .unwrap_or_default()
            .clamp(0., 1.) as f32;
        let material = world
            .get::<MeshMaterial3d<StandardMaterial>>(*entity)
            .unwrap()
            .0
            .id();
        let mut paints = world.resource_mut::<Assets<StandardMaterial>>();
        if body.appearance.finish.additive {
            let colour = Color::linear_rgb(r * factor, g * factor, b * factor);
            if paints.get(material).unwrap().base_color != colour {
                paints.get_mut(material).unwrap().base_color = colour;
            }
        } else {
            // A lamp that goes out still reflects its surroundings. Preserve
            // the albedo, mask and depth of every part of the solid mesh.
            let light = LinearRgba::rgb(r * factor, g * factor, b * factor);
            if paints.get(material).unwrap().emissive != light {
                paints.get_mut(material).unwrap().emissive = light;
            }
        }
    }
}

/// Reconstruct the UV translation from the absolute local tick, including
/// the first draw after a seek. Never accumulate per-render-frame deltas.
pub(super) fn animate(world: &mut World, drawn: &BTreeMap<u64, (Entity, Drawn)>, tick: u64) {
    let mut moving = BTreeMap::new();
    for (entity, body) in drawn.values() {
        if let Some(rate) = body.appearance.finish.flow {
            let paint = world
                .get::<MeshMaterial3d<StandardMaterial>>(*entity)
                .unwrap();
            moving.insert(paint.0.id(), rate);
        }
    }
    if moving.is_empty() {
        return;
    }
    let mut paints = world.resource_mut::<Assets<StandardMaterial>>();
    for (id, rate) in moving {
        let uv = rate.map(|r| {
            (f64::from(r) * tick as f64 / f64::from(kernel::TICKS_PER_SECOND)).rem_euclid(1.) as f32
        });
        paints.get_mut(id).unwrap().uv_transform =
            bevy::math::Affine2::from_translation(Vec2::from_array(uv));
    }
}

#[derive(Default)]
pub(super) struct Batch {
    previous: Option<LiveImages>,
    meshes: BTreeMap<Geometry, Handle<Mesh>>,
    maps: BTreeMap<u64, Maps>,
    uploads: Uploads,
    emissive: EmissiveMaps,
    finishes: BTreeMap<PaintKey, Handle<StandardMaterial>>,
}

impl Batch {
    pub(super) fn finish(self, world: &mut World) -> LiveImages {
        // No new textured body or mount. Ordinary movement never rebuilds
        // the upload tables or touches a GPU handle.
        if let Some(previous) = self.previous {
            return previous;
        }
        if let Some(pending) = self.uploads.pending {
            pending.finish(&mut world.resource_mut::<Assets<Image>>());
        }
        let mut live = LiveImages::default();
        for ((kind, mips, width, height, pixels), image) in self.uploads.images {
            if let Handle::Strong(handle) = image {
                live.sources.push(Source {
                    kind,
                    mips,
                    width,
                    height,
                    pixels: Arc::downgrade(&pixels.0),
                    image: Arc::downgrade(&handle),
                });
            }
        }
        for (key, image) in self.emissive {
            if let Handle::Strong(handle) = image {
                let source = Mask {
                    layout: key.layout,
                    pixels: key.pixels.map(|p| Arc::downgrade(&p.0)),
                };
                live.masked.push((source, Arc::downgrade(&handle)));
            }
        }
        live
    }

    pub fn spawn(
        &mut self,
        world: &mut World,
        owner: u64,
        drawn: Drawn,
        model: Option<&Model>,
        transform: Transform,
    ) -> Entity {
        let geometry = model.map_or_else(|| drawn.shape.into(), |m| Geometry::Model(m.revision));
        let mesh = self
            .meshes
            .entry(geometry)
            .or_insert_with(|| {
                let mesh: Mesh = if let Some(model) = model {
                    rigid_mesh(model, world.get_resource::<style::RenderMode>())
                } else {
                    primitive(drawn.shape)
                };
                world.resource_mut::<Assets<Mesh>>().add(mesh)
            })
            .clone();
        let material = self.material(world, drawn, model);
        let f = drawn.appearance.finish;
        let physical = style::pbr(world).is_some();
        let mut entity = world.spawn((Mesh3d(mesh), MeshMaterial3d(material), transform));
        if f.unlit || (physical && f.additive) {
            entity.insert(bevy::light::NotShadowCaster);
        }
        if physical && let Some([r, g, b, intensity, range]) = drawn.appearance.light {
            entity.insert((
                style::order::Lamp(owner),
                PointLight {
                    color: Color::srgb(r, g, b),
                    intensity,
                    range,
                    shadow_maps_enabled: drawn.appearance.shadow_near.is_some(),
                    shadow_map_near_z: drawn
                        .appearance
                        .shadow_near
                        .unwrap_or(PointLight::DEFAULT_SHADOW_MAP_NEAR_Z),
                    ..default()
                },
            ));
        }
        entity.id()
    }

    pub(super) fn material(
        &mut self,
        world: &mut World,
        drawn: Drawn,
        model: Option<&Model>,
    ) -> Handle<StandardMaterial> {
        let surface = model.and_then(|m| m.material.as_ref().map(|s| (m.revision, s)));
        if surface.is_some()
            && let Some(previous) = self.previous.take()
        {
            previous.seed(&mut self.uploads, &mut self.emissive);
        }
        let [r, g, b] = drawn.colour;
        let f = drawn.appearance.finish;
        let physical = style::pbr(world).is_some();
        let key = PaintKey {
            revision: surface.map(|(revision, _)| revision),
            base: [r, g, b, drawn.roughness].map(f32::to_bits),
            unlit: f.unlit,
            deferred: drawn.deferred,
            masked: f.masked,
            additive: f.additive,
            fade_owner: drawn.fade_owner,
            emission: f.emission.map(|rgb| rgb.map(f32::to_bits)),
            flow: f.flow.map(|rate| rate.map(f32::to_bits)),
            relief: f.relief.map(f32::to_bits),
        };
        self.finishes
            .entry(key)
            .or_insert_with(|| {
                let mut paint = style::material(drawn.colour, drawn.roughness);
                if let Some((_, surface)) = surface
                    && physical
                    && emission_only(&f)
                {
                    // This material only samples its emission. The ordinary
                    // surface textures would be discarded before drawing.
                    Maps::factors(&mut paint, surface, physical);
                    paint.emissive_texture = Some(emission_map(
                        world,
                        surface,
                        f.masked,
                        &mut self.emissive,
                        &mut self.uploads,
                    ));
                } else if let Some((revision, surface)) = surface {
                    let maps = self.maps.entry(revision).or_insert_with(|| {
                        Maps::load(world, surface, None, None, &mut self.uploads)
                    });
                    maps.apply(&mut paint, surface, physical);
                    if physical && let Some(scale) = f.relief {
                        // The PBR depth lookup reads R. This reuses the same
                        // linear image as the roughness and metallic lookup.
                        paint.depth_map = Some(maps.roughness.clone());
                        paint.parallax_depth_scale = scale;
                        if world.get_resource::<style::RenderMode>()
                            == Some(&style::RenderMode::Balanced)
                        {
                            paint.max_parallax_layer_count = 8.;
                        }
                    }
                    if physical && f.emission.is_some() {
                        paint.emissive_texture = Some(if f.masked {
                            emission_map(
                                world,
                                surface,
                                true,
                                &mut self.emissive,
                                &mut self.uploads,
                            )
                        } else {
                            maps.colour.clone()
                        });
                    }
                }
                paint.unlit = f.unlit;
                paint.fog_enabled = !f.unlit;
                if physical {
                    if let Some([r, g, b]) = f.emission
                        && f.additive
                    {
                        // Keep the emission mask, UV motion and opaque depth
                        // test. An additive fragment carries its own light,
                        // including where two faces of a trail overlap.
                        paint.base_color = Color::linear_rgb(r, g, b);
                        paint.base_color_texture = paint.emissive_texture.take();
                        paint.normal_map_texture = None;
                        paint.metallic_roughness_texture = None;
                        paint.unlit = true;
                        paint.fog_enabled = false;
                        paint.alpha_mode = AlphaMode::Add;
                    } else if let Some([r, g, b]) = f.emission {
                        paint.emissive = LinearRgba::rgb(r, g, b);
                    }
                    if drawn.deferred && !f.additive {
                        paint.opaque_render_method = bevy::material::OpaqueRendererMethod::Deferred;
                    }
                }
                world.resource_mut::<Assets<StandardMaterial>>().add(paint)
            })
            .clone()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use bevy::mesh::VertexAttributeValues;

    fn swatch(seed: u8) -> Model {
        let tile = |rgb: [u8; 3]| {
            let width = 1 + u32::from(seed % 5);
            let height = 1 + u32::from(seed / 5);
            Texture {
                width,
                height,
                base_level_only: false,
                rgba: (0..width * height)
                    .flat_map(|i| [rgb[0] + i as u8, rgb[1], rgb[2], 255])
                    .collect(),
            }
        };
        let t = f32::from(seed) / 20.;
        let u = if seed.is_multiple_of(2) { 1. } else { -1. };
        Model {
            file: format!("swatch{seed}.gltf"),
            revision: u64::from(seed),
            positions: vec![[0.; 3], [1. + t, 0., 0.], [0., 1., 0.]],
            normals: vec![[0., 0., 1.]; 3],
            indices: vec![0, 1, 2],
            uvs: vec![[0., 0.], [u, 0.], [0., 1.]],
            tangents: vec![[u, 0., 0., -u]; 3],
            material: Some(Surface {
                colour: tile([seed * 10, 78, 162]),
                normal: tile([113, 120 + seed, 254]),
                roughness: tile([13, seed * 12, 255 - seed * 9]),
                occlusion: None,
                tint: [0.8, 1. - t, 0.5],
                roughness_factor: 1. - t,
                metallic_factor: t,
            }),
            ..default()
        }
    }

    #[test]
    fn painted_models_keep_linear_rgb_without_changing_opacity() {
        let mut model = swatch(1);
        assert!(
            model_mesh(&model)
                .attribute(Mesh::ATTRIBUTE_COLOR)
                .is_none()
        );
        model.colours = vec![[0., 0.25, 1.], [1., 0.5, 0.], [0.125; 3]];
        let mesh = model_mesh(&model);
        assert_eq!(
            mesh.attribute(Mesh::ATTRIBUTE_COLOR),
            Some(&VertexAttributeValues::Float32x4(vec![
                [0., 0.25, 1., 1.],
                [1., 0.5, 0., 1.],
                [0.125, 0.125, 0.125, 1.]
            ]))
        );
        assert_eq!(
            mesh.attribute(Mesh::ATTRIBUTE_UV_0),
            Some(&VertexAttributeValues::Float32x2(model.uvs))
        );
    }

    fn check_maps(images: &Assets<Image>, paint: &StandardMaterial, surface: &Surface) {
        assert!(!paint.flip_normal_map_y);
        assert_eq!(paint.metallic, surface.metallic_factor);
        let linear = TextureFormat::Rgba8Unorm;
        let srgb = TextureFormat::Rgba8UnormSrgb;
        for (handle, map, format) in [
            (&paint.base_color_texture, &surface.colour, srgb),
            (&paint.normal_map_texture, &surface.normal, linear),
            (
                &paint.metallic_roughness_texture,
                &surface.roughness,
                linear,
            ),
        ] {
            let image = images.get(handle.as_ref().unwrap()).unwrap();
            let size = image.texture_descriptor.size;
            assert_eq!((size.width, size.height), (map.width, map.height));
            assert_eq!(image.texture_descriptor.format, format);
            assert_eq!(image.data.as_deref().unwrap(), map.rgba.as_ref());
            let ImageSampler::Descriptor(sampler) = &image.sampler else {
                panic!("default sampler clamps instead of repeating");
            };
            assert_eq!(sampler.address_mode_u, ImageAddressMode::Repeat);
            assert_eq!(sampler.address_mode_v, ImageAddressMode::Repeat);
        }
    }

    #[test]
    fn rigid_raster_meshes_move_the_original_arrays_and_keep_local_bounds() {
        use bevy::camera::primitives::MeshAabb;

        let mut model = swatch(9);
        model.positions = vec![[3., -4., 1.], [-8.5, 6., 0.3], [0., 0., -7.]];
        let original = model_mesh(&model);
        let bounds = original.get_aabb().unwrap();
        let check = |mesh: &Mesh| {
            let actual = mesh.get_aabb().unwrap();
            assert_eq!(actual.center, bounds.center);
            assert_eq!(actual.half_extents, bounds.half_extents);
        };
        for mode in [
            style::RenderMode::Pbr(Default::default()),
            style::RenderMode::Balanced,
        ] {
            let mut mesh = rigid_mesh(&model, Some(&mode));
            assert_eq!(mesh.asset_usage, RenderAssetUsages::RENDER_WORLD);
            assert!(mesh.final_aabb.is_some());
            check(&mesh);
            let upload = mesh.take_gpu_data().unwrap();
            check(&mesh);
            check(&upload);
            assert!(mesh.try_attribute(Mesh::ATTRIBUTE_POSITION).is_err());
            for key in [
                Mesh::ATTRIBUTE_POSITION,
                Mesh::ATTRIBUTE_NORMAL,
                Mesh::ATTRIBUTE_TANGENT,
                Mesh::ATTRIBUTE_UV_0,
            ] {
                assert_eq!(upload.attribute(key), original.attribute(key));
            }
            assert_eq!(
                upload.get_index_buffer_bytes(),
                original.get_index_buffer_bytes()
            );
        }
    }

    #[test]
    fn other_renderers_and_models_with_detail_retain_cpu_geometry() {
        let mut model = swatch(9);
        for mode in [
            None,
            Some(style::RenderMode::Judge),
            Some(style::RenderMode::Rays),
        ] {
            let mesh = rigid_mesh(&model, mode.as_ref());
            assert_eq!(mesh.asset_usage, RenderAssetUsages::default());
        }
        model.detail = Some(Box::new(store::model::Detail {
            pixels: 25,
            reduced: swatch(8),
        }));
        let mode = style::RenderMode::Pbr(Default::default());
        let mesh = rigid_mesh(&model, Some(&mode));
        assert_eq!(mesh.asset_usage, RenderAssetUsages::default());
        assert_eq!(mesh.indices().unwrap().len(), model.indices.len());
    }

    #[test]
    fn packed_visibility_adds_no_upload_and_coats_share_separate_visibility() {
        let mut world = World::new();
        world.insert_resource(style::RenderMode::Pbr(Default::default()));
        world.init_resource::<Assets<Image>>();
        world.init_resource::<Assets<StandardMaterial>>();
        let mut surface = swatch(1).material.unwrap();
        surface.occlusion = Some(Occlusion::Packed);
        let mut paint = style::material([1.; 3], 1.);
        Maps::new(&mut world, &surface).apply(&mut paint, &surface, true);
        assert_eq!(paint.occlusion_texture, paint.metallic_roughness_texture);
        assert_eq!(world.resource::<Assets<Image>>().len(), 3);
        surface.occlusion = Some(Occlusion::Separate(swatch(2).material.unwrap().roughness));
        let mut coats = Coats::default();
        let a = coats.material(&mut world, &surface, None, 1.);
        let b = coats.material(&mut world, &surface, Some([0., 0.3, 0.7]), 1.);
        let paints = world.resource::<Assets<StandardMaterial>>();
        let original = paints.get(&a).unwrap();
        let dyed = paints.get(&b).unwrap();
        assert_ne!(original.base_color_texture, dyed.base_color_texture);
        assert_ne!(original.metallic_roughness_texture, dyed.occlusion_texture);
        assert!(original.occlusion_texture.is_some());
        assert_eq!(original.occlusion_texture, dyed.occlusion_texture);
        assert_eq!(world.resource::<Assets<Image>>().len(), 8);
    }

    #[test]
    fn upload_keys_use_pixels_role_and_dimensions_across_models() {
        let mut world = World::new();
        world.init_resource::<Assets<Image>>();
        let mut uploads = Uploads::default();
        let mut surface = swatch(1).material.unwrap();
        surface.normal = surface.colour.clone();
        let a = Maps::load(&mut world, &surface, None, None, &mut uploads);
        assert_ne!(a.colour, a.normal);
        surface.colour.rgba = surface.colour.rgba.to_vec().into();
        surface.tint = [0.2; 3];
        let b = Maps::load(&mut world, &surface, None, None, &mut uploads);
        assert_eq!(a.colour, b.colour);
        assert_eq!(uploads.images.len(), 3);
        surface.colour.width = 1;
        surface.colour.height = 2;
        let c = Maps::load(&mut world, &surface, None, None, &mut uploads);
        assert_ne!(a.colour, c.colour);
        assert_eq!(a.roughness, c.roughness);
        assert_eq!(uploads.images.len(), 4);
    }

    #[test]
    fn masked_emitters_reuse_only_identical_live_images_within_one_stage() {
        let mut world = World::new();
        world.insert_resource(style::RenderMode::Pbr(Default::default()));
        world.init_resource::<Assets<Mesh>>();
        world.init_resource::<Assets<StandardMaterial>>();
        world.init_resource::<Assets<Image>>();
        let mut batch = Batch::default();
        let mut model = swatch(1);
        let source = model.material.as_mut().unwrap();
        source.colour.rgba = [20, 40, 60, 255, 80, 100, 120, 255].into();
        source.roughness.rgba = [0, 0, 0, 255, 128, 255, 0, 255].into();

        let show = |world: &mut World, batch: &mut Batch, model: &Model, strength, masked| {
            let mut appearance = store::lighting::Appearance::default();
            appearance.finish.emission = Some([strength, 2., 1.]);
            appearance.finish.masked = masked;
            let body = Drawn {
                shape: Shape::Ball(1.),
                colour: [1.; 3],
                roughness: 1.,
                model: Some(model.revision),
                deferred: false,
                fade_owner: None,
                dithered: false,
                appearance,
            };
            let id = batch.spawn(world, 1, body, Some(model), Transform::default());
            let handle = world.get::<MeshMaterial3d<StandardMaterial>>(id).unwrap();
            let paint = world
                .resource::<Assets<StandardMaterial>>()
                .get(handle)
                .unwrap();
            assert_eq!(paint.emissive, LinearRgba::rgb(strength, 2., 1.));
            assert_eq!(paint.emissive_texture == paint.base_color_texture, !masked);
            paint.emissive_texture.clone().unwrap()
        };
        let first = show(&mut world, &mut batch, &model, 3., true);
        let image = world.resource::<Assets<Image>>().get(&first).unwrap();
        assert_eq!(image.texture_descriptor.mip_level_count, 2);
        assert_eq!(
            &image.data.as_ref().unwrap()[..8],
            &[0, 0, 0, 255, 40, 50, 60, 255]
        );

        // Distinct meshes, material tints and light strengths can use the
        // same two uploaded sources, even with separate CPU allocations.
        let mut other = model.clone();
        other.revision = 2;
        let surface = other.material.as_mut().unwrap();
        surface.tint = [0.25; 3];
        surface.colour.rgba = surface.colour.rgba.to_vec().into();
        surface.roughness.rgba = surface.roughness.rgba.to_vec().into();
        assert_eq!(show(&mut world, &mut batch, &other, 7., true), first);
        show(&mut world, &mut batch, &other, 7., false);
        assert_eq!(batch.emissive.len(), 1);

        // A later batch in the same stage gets the masked and all three
        // source maps without keeping any strong reference between batches.
        let mut live = batch.finish(&mut world);
        assert_eq!(live.sources.len(), 3);
        assert_eq!(live.masked.len(), 1);
        let mut batch = live.batch().finish(&mut world).batch();
        assert_eq!(show(&mut world, &mut batch, &other, 2., true), first);
        assert_eq!(world.resource::<Assets<Image>>().len(), 4);

        for variant in 0..3 {
            let mut other = model.clone();
            other.revision = 3 + variant;
            let surface = other.material.as_mut().unwrap();
            match variant {
                0 => std::sync::Arc::make_mut(&mut surface.colour.rgba)[4] = 220,
                1 => std::sync::Arc::make_mut(&mut surface.roughness.rgba)[0] = 255,
                _ => surface.colour.base_level_only = true,
            }
            let changed = show(&mut world, &mut batch, &other, 3., true);
            assert_ne!(changed, first);
            let image = world.resource::<Assets<Image>>().get(&changed).unwrap();
            let data = image.data.as_ref().unwrap();
            match variant {
                0 => assert_eq!(data[4], 110),
                1 => assert_eq!(data[0], 20),
                _ => assert_eq!(image.texture_descriptor.mip_level_count, 1),
            }
        }
        assert_eq!(batch.emissive.len(), 4);
        // A separate stage must not inherit these asset IDs.
        assert_ne!(
            show(&mut world, &mut Batch::default(), &model, 3., true),
            first
        );
        let mut live = batch.finish(&mut world);
        drop(first);
        world.remove_resource::<Assets<StandardMaterial>>();
        let mut live = live.batch().finish(&mut world);
        assert!(live.sources.is_empty());
        assert!(live.masked.is_empty());
        assert!(live.batch().finish(&mut world).sources.is_empty());
    }

    fn additive_mask(
        world: &mut World,
        batch: &mut Batch,
        model: &Model,
        id: u64,
    ) -> Handle<Image> {
        let mut appearance = store::lighting::Appearance::default();
        appearance.finish.emission = Some([id as f32, 2., 1.]);
        appearance.finish.masked = true;
        appearance.finish.additive = true;
        let body = Drawn {
            shape: Shape::Ball(1.),
            colour: [1.; 3],
            roughness: 0.75,
            model: Some(model.revision),
            deferred: true,
            fade_owner: Some(id),
            dithered: false,
            appearance,
        };
        let entity = batch.spawn(world, id, body, Some(model), Transform::IDENTITY);
        let handle = world
            .get::<MeshMaterial3d<StandardMaterial>>(entity)
            .unwrap();
        let paint = world
            .resource::<Assets<StandardMaterial>>()
            .get(handle)
            .unwrap();
        let surface = model.material.as_ref().unwrap();
        assert_eq!(paint.alpha_mode, AlphaMode::Add);
        assert!(paint.unlit && !paint.fog_enabled);
        assert_eq!(paint.base_color, Color::linear_rgb(id as f32, 2., 1.));
        assert_eq!(paint.perceptual_roughness, 0.75 * surface.roughness_factor);
        assert_eq!(paint.metallic, surface.metallic_factor);
        assert_eq!(paint.reflectance, 0.5);
        assert!(paint.emissive_texture.is_none());
        assert!(paint.normal_map_texture.is_none());
        assert!(paint.metallic_roughness_texture.is_none());
        paint.base_color_texture.clone().unwrap()
    }

    #[test]
    fn additive_masks_survive_their_input_images_and_reject_edits() {
        for mode in [
            style::RenderMode::Pbr(default()),
            style::RenderMode::Balanced,
        ] {
            let mut world = World::new();
            world.insert_resource(mode);
            world.init_resource::<Assets<Mesh>>();
            world.init_resource::<Assets<StandardMaterial>>();
            world.init_resource::<Assets<Image>>();
            let mut batch = LiveImages::default().batch();
            let mut model = swatch(1);
            let surface = model.material.as_mut().unwrap();
            surface.colour.rgba = [20, 40, 60, 37, 80, 100, 120, 255].into();
            surface.roughness.rgba = [0, 0, 0, 255, 128, 255, 0, 255].into();
            let first = additive_mask(&mut world, &mut batch, &model, 1);
            let mut live = batch.finish(&mut world).batch().finish(&mut world);
            assert!(live.sources.is_empty());
            assert_eq!(live.masked.len(), 1);
            let images = world.resource::<Assets<Image>>();
            let count = images.len();
            assert_eq!(count, 1);
            let image = images.get(&first).unwrap();
            assert_eq!(
                &image.data.as_ref().unwrap()[..8],
                &[0, 0, 0, 37, 40, 50, 60, 255]
            );

            // Another mesh, normal map, paint and independent pixel buffers.
            let mut other = model.clone();
            other.revision = 2;
            let surface = other.material.as_mut().unwrap();
            surface.colour.rgba = surface.colour.rgba.to_vec().into();
            surface.roughness.rgba = surface.roughness.rgba.to_vec().into();
            Arc::make_mut(&mut surface.normal.rgba)[0] ^= 1;
            surface.metallic_factor = 0.5;
            let mut batch = live.batch();
            assert_eq!(additive_mask(&mut world, &mut batch, &other, 2), first);
            let mut live = batch.finish(&mut world);
            assert_eq!(world.resource::<Assets<Image>>().len(), count);
            assert!(live.sources.is_empty());

            let mut batch = live.batch();
            for edit in 0..6 {
                let mut changed = model.clone();
                changed.revision = 3 + edit;
                let surface = changed.material.as_mut().unwrap();
                match edit {
                    0 => Arc::make_mut(&mut surface.colour.rgba)[7] ^= 1,
                    1 => Arc::make_mut(&mut surface.roughness.rgba)[0] ^= 1,
                    2 => Arc::make_mut(&mut surface.roughness.rgba)[1] ^= 1,
                    3 => surface.colour.base_level_only = true,
                    4 => surface.roughness.base_level_only = true,
                    _ => {
                        for map in [&mut surface.colour, &mut surface.roughness] {
                            std::mem::swap(&mut map.width, &mut map.height);
                        }
                    }
                }
                assert_ne!(
                    additive_mask(&mut world, &mut batch, &changed, 3 + edit),
                    first
                );
            }
            assert_eq!(batch.emissive.len(), 7);

            // A live material alone cannot pin or resurrect its old pixels.
            let mut live = batch.finish(&mut world);
            drop(model);
            drop(other);
            assert!(live.batch().finish(&mut world).masked.is_empty());
        }
    }

    #[test]
    fn additive_and_solid_materials_share_only_the_images_they_sample() {
        let mut world = World::new();
        world.insert_resource(style::RenderMode::Pbr(default()));
        world.init_resource::<Assets<Mesh>>();
        world.init_resource::<Assets<StandardMaterial>>();
        world.init_resource::<Assets<Image>>();
        let mut live = LiveImages::default();
        let tile = swatch(9);
        let mut show = |additive, masked| {
            let mut batch = live.batch();
            let mut appearance = store::lighting::Appearance::default();
            appearance.finish.emission = Some([3., 2., 1.]);
            appearance.finish.masked = masked;
            appearance.finish.additive = additive;
            let body = Drawn {
                shape: Shape::Ball(1.),
                colour: [1.; 3],
                roughness: 1.,
                model: Some(tile.revision),
                deferred: false,
                fade_owner: None,
                dithered: false,
                appearance,
            };
            let entity = batch.spawn(&mut world, 1, body, Some(&tile), Transform::IDENTITY);
            live = batch.finish(&mut world);
            let handle = world
                .get::<MeshMaterial3d<StandardMaterial>>(entity)
                .unwrap();
            let paint = world
                .resource::<Assets<StandardMaterial>>()
                .get(handle)
                .unwrap();
            (paint.clone(), world.resource::<Assets<Image>>().len())
        };
        let (plain, count) = show(true, false);
        assert_eq!(count, 1);
        let (glow, count) = show(true, true);
        assert_eq!(count, 2);
        assert_ne!(glow.base_color_texture, plain.base_color_texture);
        let (solid, count) = show(false, true);
        assert_eq!(count, 4);
        assert_eq!(solid.base_color_texture, plain.base_color_texture);
        assert_eq!(solid.emissive_texture, glow.base_color_texture);
        assert!(solid.normal_map_texture.is_some());
        assert!(solid.metallic_roughness_texture.is_some());
        let (lit, count) = show(false, false);
        assert_eq!(count, 4);
        assert_eq!(lit.emissive_texture, plain.base_color_texture);
    }

    #[test]
    fn coverage_steps_keep_the_entity_mesh_and_shared_textured_material() {
        use bevy::camera::visibility::VisibilityRange;
        let mut world = World::new();
        world.init_resource::<Assets<Mesh>>();
        world.init_resource::<Assets<StandardMaterial>>();
        world.init_resource::<Assets<Image>>();
        world.insert_resource(crate::RenderMode::Pbr(crate::PbrSettings {
            sky_light: false,
            ..default()
        }));
        let mut stage = crate::Stage::new(&mut world, None);
        let mut s = store::parse(
            "1.body static
1.shape box 1 1 1
1.position 0 0 0
1.opacity cover
2.body static
2.shape box 1 1 1
2.position 2 0 0
value.cover 1
3.view 45
3.position 0 0 5
3.target 0 0 0
world.complete",
        )
        .unwrap();
        let tile = Arc::new(swatch(9));
        s.models = BTreeMap::from([(1, tile.clone()), (2, tile)]);
        let poses = kernel::Kernel::new(&s.scene).bodies();
        let mut first = None;
        for step in (0..=16).rev().chain(0..=16) {
            s.scene.values.insert("cover".into(), f64::from(step) / 16.);
            stage.place(&mut world, &s.scene, &poses, &s.scene.views[0], (&s).into());
            let entity = stage.drawn[&1].0;
            let control = stage.drawn[&2].0;
            let mesh = |id| world.get::<Mesh3d>(id).unwrap().clone();
            let paint = |id| {
                world
                    .get::<MeshMaterial3d<StandardMaterial>>(id)
                    .unwrap()
                    .clone()
            };
            let handles = (entity, control, mesh(entity), paint(entity));
            assert_eq!(first.get_or_insert_with(|| handles.clone()), &handles);
            assert_eq!(mesh(entity), mesh(control));
            assert_eq!(paint(entity), paint(control));
            assert!(world.get::<VisibilityRange>(control).is_none());
            assert!(world.get::<VisibilityRange>(entity).is_some());
        }
    }

    #[test]
    fn twenty_models_share_each_mesh_and_three_maps_across_four_copies() {
        let mut world = World::new();
        world.init_resource::<Assets<Mesh>>();
        world.init_resource::<Assets<StandardMaterial>>();
        world.init_resource::<Assets<Image>>();
        let mut stage = crate::Stage::new(&mut world, None);
        let initial_images = world.resource::<Assets<Image>>().len();
        let initial_paints = world.resource::<Assets<StandardMaterial>>().len();
        let rows: String = (1..=80)
            .map(|id| format!("body {id} static ball 0.1 at {id} 0 0\n"))
            .collect();
        let mut scene = store::World::of(kernel::Scene::parse(&rows).unwrap());
        for seed in 0..20 {
            let first = 1 + u64::from(seed) * 4;
            let model = std::sync::Arc::new(swatch(seed));
            for id in first..first + 4 {
                scene.models.insert(id, model.clone());
            }
            scene.colours.insert(first + 2, [0.5, 0.25, 0.75]);
            scene.roughness.insert(first + 3, 0.375);
        }
        let bodies = kernel::Kernel::new(&scene.scene).bodies();
        let place = |stage: &mut crate::Stage, w: &mut World, scene: &store::World| {
            let view = crate::View {
                id: 81,
                position: [0., 0., 6.],
                target: [0.; 3],
                fov: 45.,
            };
            stage.place(w, &scene.scene, &bodies, &view, scene.into());
        };
        place(&mut stage, &mut world, &scene);
        let old = stage.drawn.clone();
        place(&mut stage, &mut world, &scene);
        assert!(stage.drawn == old);
        let meshes = world.resource::<Assets<Mesh>>();
        let paints = world.resource::<Assets<StandardMaterial>>();
        let images = world.resource::<Assets<Image>>();
        assert_eq!(meshes.len(), 20);
        assert_eq!(images.len() - initial_images, 60);
        assert_eq!(paints.len() - initial_paints, 60);
        for first in (1..=80).step_by(4) {
            let model = &scene.models[&first];
            let surface = model.material.as_ref().unwrap();
            let mesh = |id| world.get::<Mesh3d>(stage.drawn[&id].0).unwrap();
            let paint = |id| {
                world
                    .get::<MeshMaterial3d<StandardMaterial>>(stage.drawn[&id].0)
                    .unwrap()
            };
            let data = meshes.get(mesh(first)).unwrap();
            assert_eq!(
                data.attribute(Mesh::ATTRIBUTE_UV_0),
                Some(&VertexAttributeValues::Float32x2(model.uvs.clone()))
            );
            assert_eq!(
                data.attribute(Mesh::ATTRIBUTE_TANGENT),
                Some(&VertexAttributeValues::Float32x4(model.tangents.clone()))
            );
            let base = paints.get(paint(first)).unwrap();
            assert_eq!(paint(first), paint(first + 1));
            let [r, g, b] = surface.tint;
            assert_eq!(base.base_color, Color::linear_rgb(r, g, b));
            assert_eq!(base.perceptual_roughness, surface.roughness_factor);
            let tint = paints.get(paint(first + 2)).unwrap();
            let c = Color::srgb(0.5, 0.25, 0.75).to_linear();
            assert_eq!(
                tint.base_color,
                Color::linear_rgb(r * c.red, g * c.green, b * c.blue)
            );
            assert_eq!(tint.perceptual_roughness, base.perceptual_roughness);
            let finish = paints.get(paint(first + 3)).unwrap();
            assert_eq!(finish.base_color, base.base_color);
            assert_eq!(
                finish.perceptual_roughness,
                0.375 * surface.roughness_factor
            );
            for id in first..first + 4 {
                assert_eq!(mesh(id), mesh(first));
                let p = paints.get(paint(id)).unwrap();
                check_maps(images, p, surface);
                assert_eq!(p.base_color_texture, base.base_color_texture);
                assert_eq!(p.normal_map_texture, base.normal_map_texture);
                assert_eq!(
                    p.metallic_roughness_texture,
                    base.metallic_roughness_texture
                );
            }
        }

        // Change just the colour map. The path and all world fields stay put.
        let replacement = std::sync::Arc::make_mut(scene.models.get_mut(&1).unwrap());
        replacement.revision = 100;
        std::sync::Arc::make_mut(&mut replacement.material.as_mut().unwrap().colour.rgba)[0] ^= 255;
        place(&mut stage, &mut world, &scene);
        assert!(world.get::<Mesh3d>(old[&1].0).is_none());
        assert_eq!(stage.drawn[&2].0, old[&2].0);
        let paints = world.resource::<Assets<StandardMaterial>>();
        let images = world.resource::<Assets<Image>>();
        // The reused normal and finish textures each have a live owner.
        assert_eq!(images.len() - initial_images, 61);
        for id in [1, 2] {
            let handle = world
                .get::<MeshMaterial3d<StandardMaterial>>(stage.drawn[&id].0)
                .unwrap();
            check_maps(
                images,
                paints.get(handle).unwrap(),
                scene.models[&id].material.as_ref().unwrap(),
            );
        }

        // An untextured replacement recovers the original palette and finish.
        let replacement = std::sync::Arc::make_mut(scene.models.get_mut(&1).unwrap());
        replacement.revision = 101;
        replacement.material = None;
        replacement.uvs.clear();
        replacement.tangents.clear();
        place(&mut stage, &mut world, &scene);
        assert_eq!(stage.drawn[&2].0, old[&2].0);
        let (entity, drawn) = stage.drawn[&1];
        assert_eq!(drawn.colour, crate::colour(kernel::BodyKind::Static, 1));
        assert_eq!(drawn.roughness, style::DEFAULT_ROUGHNESS);
        let handle = world
            .get::<MeshMaterial3d<StandardMaterial>>(entity)
            .unwrap();
        let paint = world
            .resource::<Assets<StandardMaterial>>()
            .get(handle)
            .unwrap();
        assert!(paint.base_color_texture.is_none());
        assert!(paint.normal_map_texture.is_none());
        assert!(paint.metallic_roughness_texture.is_none());
    }

    #[test]
    fn scrolling_one_instance_preserves_a_stationary_copy_across_seeks() {
        let mut world = World::new();
        world.init_resource::<Assets<Mesh>>();
        world.init_resource::<Assets<StandardMaterial>>();
        world.init_resource::<Assets<Image>>();
        let mut batch = Batch::default();
        let tile = swatch(1);
        let mut d = Drawn {
            shape: Shape::Ball(1.),
            colour: [1.; 3],
            roughness: 0.5,
            model: Some(tile.revision),
            fade_owner: None,
            dithered: false,
            appearance: default(),
            deferred: false,
        };
        let mut drawn = BTreeMap::new();
        for id in 0..3 {
            if id != 0 {
                d.appearance.finish.flow = Some([0.25, -0.5]);
            }
            let entity = batch.spawn(&mut world, id, d, Some(&tile), Transform::IDENTITY);
            drawn.insert(id, (entity, d));
        }
        for (tick, offset) in [(60, [0.25, 0.5]), (240, [0., 0.]), (60, [0.25, 0.5])] {
            animate(&mut world, &drawn, tick);
            let paints = world.resource::<Assets<StandardMaterial>>();
            assert_eq!(paints.len(), 2);
            for (id, (e, _)) in &drawn {
                let key = world.get::<MeshMaterial3d<StandardMaterial>>(*e).unwrap();
                let uv = paints.get(key).unwrap().uv_transform.translation;
                assert_eq!(uv.to_array(), if *id == 0 { [0.; 2] } else { offset });
            }
        }
    }

    #[test]
    fn share_only_the_dimensions_and_finishes_that_match() {
        let mut world = World::new();
        world.init_resource::<Assets<Mesh>>();
        world.init_resource::<Assets<StandardMaterial>>();
        let mut batch = Batch::default();
        let tile = Drawn {
            shape: Shape::Box([1., 0.4, 0.2]),
            colour: [0.2, 0.5, 0.9],
            roughness: 0.65,
            model: None,
            fade_owner: None,
            dithered: false,
            appearance: default(),
            deferred: false,
        };
        let make = |batch: &mut Batch, w: &mut World, d| {
            let e = batch.spawn(w, 1, d, None, Transform::IDENTITY);
            (
                e,
                w.get::<Mesh3d>(e).unwrap().clone(),
                w.get::<MeshMaterial3d<StandardMaterial>>(e)
                    .unwrap()
                    .clone(),
            )
        };
        let (e, m, p) = make(&mut batch, &mut world, tile);
        for _ in 1..500 {
            let (other, mesh, paint) = make(&mut batch, &mut world, tile);
            assert_ne!(other, e);
            assert_eq!(mesh, m);
            assert_eq!(paint, p);
        }
        let (_, m2, p2) = make(
            &mut batch,
            &mut world,
            Drawn {
                roughness: 0.65001,
                ..tile
            },
        );
        assert_eq!(m2, m);
        assert_ne!(p2, p);
        let (_, m3, p3) = make(
            &mut batch,
            &mut world,
            Drawn {
                shape: Shape::Box([1., 0.4, 0.21]),
                ..tile
            },
        );
        assert_ne!(m3, m);
        assert_eq!(p3, p);
        let (_, m4, p4) = make(
            &mut batch,
            &mut world,
            Drawn {
                shape: Shape::Ball(1.),
                colour: [0.21, 0.5, 0.9],
                ..tile
            },
        );
        assert_ne!(m4, m);
        assert_ne!(p4, p);
        assert_eq!(world.resource::<Assets<Mesh>>().len(), 3);
        assert_eq!(world.resource::<Assets<StandardMaterial>>().len(), 3);
    }
}
