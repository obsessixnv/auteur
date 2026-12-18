//! At most one indexed mesh per optical response, spanning all launches.
//! No lights, entities or material instances per particle or stain.
use super::atlas;
use bevy::{
    asset::RenderAssetUsages,
    camera::visibility::NoFrustumCulling,
    light::NotShadowCaster,
    material::OpaqueRendererMethod,
    mesh::{Indices, PrimitiveTopology, UvChannel},
    prelude::*,
};

#[derive(Clone, Copy, PartialEq)]
pub(super) enum Kind {
    Solid,
    Stain,
    Water,
    Puddle,
    Metal,
}

const KINDS: [Kind; 5] = [
    Kind::Solid,
    Kind::Stain,
    Kind::Water,
    Kind::Puddle,
    Kind::Metal,
];

#[derive(Default, Debug, PartialEq)]
pub(super) struct Batch {
    pub xyz: Vec<[f32; 3]>,
    pub normals: Vec<[f32; 3]>,
    pub colours: Vec<[f32; 4]>,
    pub indices: Vec<u32>,
    uv: Vec<[f32; 2]>,
    tangent: Vec<[f32; 4]>,
    pub finish: Vec<[f32; 2]>,
}

impl Batch {
    pub fn first(&self) -> u32 {
        self.xyz.len() as u32
    }

    pub fn vertex(&mut self, p: Vec3, n: Vec3, colour: [f32; 4], roughness: f32) {
        self.xyz.push(p.to_array());
        self.normals.push(n.to_array());
        self.colours.push(colour);
        self.uv.push(atlas::roughness(roughness));
    }

    pub fn mark(
        &mut self,
        p: Vec3,
        n: Vec3,
        tangent: [f32; 4],
        colour: [f32; 4],
        uv: [f32; 2],
        roughness: f32,
    ) {
        self.xyz.push(p.to_array());
        self.normals.push(n.to_array());
        self.colours.push(colour);
        self.uv.push(uv);
        self.tangent.push(tangent);
        self.finish.push(atlas::roughness(roughness));
    }

    /// Move only the newly emitted surface vertices. Rotate the tangent
    /// frame as well, so wet highlights follow a turning receiver.
    pub fn place_since(&mut self, start: usize, position: Vec3, rotation: Quat) {
        for i in start..self.xyz.len() {
            self.xyz[i] = (position + rotation * Vec3::from_array(self.xyz[i])).to_array();
            self.normals[i] = (rotation * Vec3::from_array(self.normals[i])).to_array();
            let [x, y, z, w] = self.tangent[i];
            let t = rotation * Vec3::new(x, y, z);
            self.tangent[i] = [t.x, t.y, t.z, w];
        }
    }

    fn mesh(self) -> Mesh {
        let mut mesh = Mesh::new(
            PrimitiveTopology::TriangleList,
            // These meshes are overwritten as a whole. Let extraction move
            // their vectors rather than cloning every vertex and index.
            RenderAssetUsages::RENDER_WORLD,
        )
        .with_inserted_indices(Indices::U32(self.indices))
        .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, self.xyz)
        .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, self.normals)
        .with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, self.colours)
        .with_inserted_attribute(Mesh::ATTRIBUTE_UV_0, self.uv);
        if !self.tangent.is_empty() {
            mesh.insert_attribute(Mesh::ATTRIBUTE_TANGENT, self.tangent);
            mesh.insert_attribute(Mesh::ATTRIBUTE_UV_1, self.finish);
        }
        mesh
    }
}

#[derive(Default, Debug, PartialEq)]
pub(super) struct Picture([Batch; KINDS.len()]);

/// Approximate next frame's capacity without affecting the geometry budget.
#[derive(Default)]
pub(super) struct Sizes([(usize, usize); KINDS.len()]);

impl Sizes {
    pub fn first(&self) -> Picture {
        let mut picture = Picture::default();
        for (kind, (n, i)) in KINDS.into_iter().zip(self.0) {
            if n == 0 {
                continue;
            }
            let b = picture.batch(kind);
            let n = n + n / 8;
            b.xyz.reserve(n);
            b.normals.reserve(n);
            b.colours.reserve(n);
            b.uv.reserve(n);
            if matches!(kind, Kind::Stain | Kind::Puddle) {
                b.tangent.reserve(n);
                b.finish.reserve(n);
            }
            b.indices.reserve(i + i / 8);
        }
        picture
    }

    pub fn remember(&mut self, picture: &Picture) {
        self.0 = picture.0.each_ref().map(|b| (b.xyz.len(), b.indices.len()));
    }
}

impl Picture {
    // Request the same pipelines and texture bindings before a first hit.
    // Three identical positions form a triangle with zero coverage.
    pub fn warm(&mut self) {
        for kind in KINDS {
            let batch = self.batch(kind);
            if !batch.xyz.is_empty() {
                continue;
            }
            for _ in 0..3 {
                if matches!(kind, Kind::Stain | Kind::Puddle) {
                    batch.mark(Vec3::ZERO, Vec3::Z, [1., 0., 0., 1.], [0.; 4], [0.; 2], 1.);
                } else {
                    batch.vertex(Vec3::ZERO, Vec3::Z, [0.; 4], 1.);
                }
            }
            batch.indices.extend([0, 1, 2]);
        }
    }

    pub fn batch(&mut self, kind: Kind) -> &mut Batch {
        &mut self.0[kind as usize]
    }
}

#[derive(Default)]
pub(super) struct Draw {
    deferred: bool,
    finish: Option<Handle<Image>>,
    maps: Option<(Handle<Image>, Handle<Image>)>,
    materials: [Option<Handle<StandardMaterial>>; KINDS.len()],
    meshes: [Option<(Entity, Handle<Mesh>)>; KINDS.len()],
}

impl Draw {
    pub fn update(&mut self, world: &mut World, picture: Picture, deferred: bool) {
        if deferred != self.deferred {
            for mesh in &mut self.meshes {
                if let Some((entity, _)) = mesh.take() {
                    world.despawn(entity);
                }
            }
            self.materials = Default::default();
            self.deferred = deferred;
        }
        for (kind, batch) in KINDS.into_iter().zip(picture.0) {
            let at = kind as usize;
            if batch.indices.is_empty() {
                if let Some((entity, _)) = self.meshes[at].take() {
                    world.despawn(entity);
                }
            } else if let Some((_, mesh)) = &self.meshes[at] {
                *world.resource_mut::<Assets<Mesh>>().get_mut(mesh).unwrap() = batch.mesh();
            } else {
                let mesh = world.resource_mut::<Assets<Mesh>>().add(batch.mesh());
                let material = self.material(world, kind);
                let entity = world
                    .spawn((
                        Mesh3d(mesh.clone()),
                        MeshMaterial3d(material),
                        NotShadowCaster,
                        NoFrustumCulling,
                    ))
                    .id();
                self.meshes[at] = Some((entity, mesh));
            }
        }
    }

    fn material(&mut self, world: &mut World, kind: Kind) -> Handle<StandardMaterial> {
        if let Some(material) = &self.materials[kind as usize] {
            return material.clone();
        }
        let mut material = StandardMaterial::default();
        if kind == Kind::Metal {
            material.unlit = true;
            material.alpha_mode = AlphaMode::Add;
            material.cull_mode = None;
        } else {
            let finish = self
                .finish
                .get_or_insert_with(|| world.resource_mut::<Assets<Image>>().add(atlas::finish()));
            material.perceptual_roughness = 1.;
            material.metallic_roughness_texture = Some(finish.clone());
            if matches!(kind, Kind::Stain | Kind::Puddle) {
                let (colour, normal) = self.maps.get_or_insert_with(|| {
                    let (colour, normal) = atlas::brushes();
                    let mut images = world.resource_mut::<Assets<Image>>();
                    (images.add(colour), images.add(normal))
                });
                material.base_color_texture = Some(colour.clone());
                material.normal_map_texture = Some(normal.clone());
                material.metallic_roughness_channel = UvChannel::Uv1;
                material.alpha_mode = AlphaMode::Mask(0.42);
                material.depth_bias = 1.;
            } else {
                material.double_sided = true;
                material.cull_mode = None;
            }
            if matches!(kind, Kind::Water | Kind::Puddle) {
                material.alpha_mode = AlphaMode::Blend;
                material.reflectance = 0.63;
            } else if self.deferred {
                material.opaque_render_method = OpaqueRendererMethod::Deferred;
            }
        }
        let material = world
            .resource_mut::<Assets<StandardMaterial>>()
            .add(material);
        self.materials[kind as usize] = Some(material.clone());
        material
    }
}
