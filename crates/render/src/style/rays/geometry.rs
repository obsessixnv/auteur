//! Build the ray scene after transform propagation, before render extraction.
//! A submitted frame can still be in flight when the next pose arrives. Keep
//! its acceleration structures immutable and build only changed meshes anew.
mod material;
#[cfg(test)]
mod tests;

use super::Status;
use bevy::{
    ecs::system::SystemParam,
    light::NotShadowCaster,
    mesh::{
        VertexAttributeValues,
        skinning::{SkinnedMesh, SkinnedMeshInverseBindposes},
    },
    prelude::*,
    render::{
        RenderApp,
        extract_resource::{ExtractResource, ExtractResourcePlugin},
        render_resource::*,
        renderer::{RenderDevice, RenderQueue},
    },
};
use std::{collections::BTreeMap, sync::Arc};

#[derive(Resource, Clone, ExtractResource)]
#[extract_app(RenderApp)]
pub(super) struct Scene {
    pub(super) tlas: Arc<Tlas>,
    pub(super) colours: Buffer,
    pub(super) normals: Buffer,
}

pub(super) fn install(app: &mut App) {
    app.add_plugins(ExtractResourcePlugin::<Scene>::default())
        .add_systems(Last, prepare);
}

type Surface = (
    Entity,
    &'static Mesh3d,
    &'static MeshMaterial3d<StandardMaterial>,
    &'static GlobalTransform,
    &'static InheritedVisibility,
    Option<&'static SkinnedMesh>,
);

#[derive(SystemParam)]
struct Sources<'w, 's> {
    surfaces: Query<'w, 's, Surface, Without<NotShadowCaster>>,
    transforms: Query<'w, 's, &'static GlobalTransform>,
    meshes: Res<'w, Assets<Mesh>>,
    materials: Res<'w, Assets<StandardMaterial>>,
    images: Res<'w, Assets<Image>>,
    binds: Res<'w, Assets<SkinnedMeshInverseBindposes>>,
    mesh_events: MessageReader<'w, 's, AssetEvent<Mesh>>,
    image_events: MessageReader<'w, 's, AssetEvent<Image>>,
}

struct Shape {
    pose: Vec<Mat4>,
    blas: Blas,
    normals: Vec<[f32; 4]>,
    offset: Option<u32>,
}

#[derive(Default)]
struct Cache {
    // All rigid instances of a mesh share one local-space BLAS. A skin
    // needs its own world-space geometry, even with a shared rest mesh.
    shapes: BTreeMap<(AssetId<Mesh>, Option<Entity>), Shape>,
    maps: material::Maps,
}

fn prepare(
    mut commands: Commands,
    device: Res<RenderDevice>,
    queue: Res<RenderQueue>,
    status: Res<Status>,
    mut sources: Sources,
    mut cache: Local<Cache>,
) {
    if status.failed() || !super::supported(&device) {
        return;
    }
    if device.is_changed() {
        cache.shapes.clear();
    }
    for event in sources.mesh_events.read() {
        if let AssetEvent::Modified { id } | AssetEvent::Removed { id } = event {
            cache.shapes.retain(|(mesh, _), _| mesh != id);
        }
    }
    cache.maps.invalidate(sources.image_events.read());
    match cache.build(&sources, &device, &queue) {
        Ok(scene) => commands.insert_resource(scene),
        Err(reason) => status.fail(format!("cannot build ray scene: {reason}")),
    }
}

impl Cache {
    fn build(
        &mut self,
        sources: &Sources,
        device: &RenderDevice,
        queue: &RenderQueue,
    ) -> Result<Scene, String> {
        let limits = device.limits();
        let mut builds = Vec::new();
        let mut instances = Vec::new();
        let mut colours = Vec::new();
        let mut normals = Vec::new();
        // InheritedVisibility excludes hidden hierarchies. ViewVisibility
        // would also exclude off-camera surfaces seen by secondary rays.
        for (entity, mesh, paint, transform, visible, skin) in &sources.surfaces {
            let Some(material) = sources.materials.get(&paint.0) else {
                continue;
            };
            if material.unlit || material.alpha_mode != AlphaMode::Opaque {
                continue;
            }
            let colour = self.maps.surface(material, &sources.images);
            if !visible.get() {
                continue;
            }
            let key = (mesh.0.id(), skin.map(|_| entity));
            let (matrix, pose) = match skin {
                Some(skin) => (Mat4::IDENTITY, sources.pose(skin)?),
                None => (transform.to_matrix(), Vec::new()),
            };
            if self.shapes.get(&key).is_none_or(|shape| shape.pose != pose) {
                let Some(mesh) = sources.meshes.get(&mesh.0) else {
                    continue;
                };
                let (input, faces) = Build::new(device, &limits, mesh, &pose)?;
                self.shapes.insert(
                    key,
                    Shape {
                        pose,
                        blas: input.blas.clone(),
                        normals: faces,
                        offset: None,
                    },
                );
                builds.push(input);
            }
            let shape = self.shapes.get_mut(&key).unwrap();
            let offset = if let Some(offset) = shape.offset {
                offset
            } else {
                storage(&limits, normals.len() + shape.normals.len())?;
                let offset = normals.len() as u32;
                normals.extend_from_slice(&shape.normals);
                shape.offset = Some(offset);
                offset
            };
            let index = instances.len();
            capacity(&limits, index + 1)?;
            instances.push(TlasInstance::new(
                &shape.blas,
                rows(matrix)?,
                index as u32,
                0xff,
            ));
            // The fourth word is a raw u32. Add primitive_index in WGSL.
            colours.push(colour.extend(f32::from_bits(offset)).to_array());
        }
        self.shapes.retain(|_, shape| shape.offset.take().is_some());

        // Keep a valid storage binding for an empty scene. An unassigned
        // TLAS slot contributes zero instances to the actual build.
        if colours.is_empty() {
            colours.push([0.; 4]);
            normals.push([0.; 4]);
        }
        let mut tlas = device.wgpu_device().create_tlas(&CreateTlasDescriptor {
            label: Some("ray scene"),
            max_instances: capacity(&limits, instances.len())?,
            flags: AccelerationStructureFlags::PREFER_FAST_BUILD,
            update_mode: AccelerationStructureUpdateMode::Build,
        });
        for (index, instance) in instances.into_iter().enumerate() {
            tlas[index] = Some(instance);
        }
        let mut encoder = device.create_command_encoder(&CommandEncoderDescriptor {
            label: Some("build ray scene"),
        });
        let entries: Vec<_> = builds.iter().map(Build::entry).collect();
        encoder.build_acceleration_structures(&entries, [&tlas]);
        queue.submit([encoder.finish()]);
        let storage_buffer = |label, values| {
            device.create_buffer_with_data(&BufferInitDescriptor {
                label: Some(label),
                contents: VertexAttributeValues::Float32x4(values).get_bytes(),
                usage: BufferUsages::STORAGE,
            })
        };
        Ok(Scene {
            tlas: Arc::new(tlas),
            colours: storage_buffer("ray diffuse albedo and face offset", colours),
            normals: storage_buffer("ray face normals", normals),
        })
    }
}

fn capacity(limits: &WgpuLimits, count: usize) -> Result<u32, String> {
    let count = count.max(1);
    // The instance custom index occupies the low 24 bits.
    if count > 1 << 24 || count > limits.max_tlas_instance_count as usize {
        return Err(format!("{count} instances exceed the ray query limit"));
    }
    storage(limits, count)?;
    Ok(count as u32)
}

fn storage(limits: &WgpuLimits, count: usize) -> Result<(), String> {
    if count > u32::MAX as usize {
        return Err("ray buffer index exceeds 32 bits".into());
    }
    let bytes = count as u64 * size_of::<[f32; 4]>() as u64;
    if bytes
        > limits
            .max_storage_buffer_binding_size
            .min(limits.max_buffer_size)
    {
        return Err(format!(
            "{bytes} bytes of ray data exceed the storage limit"
        ));
    }
    Ok(())
}

fn rows(matrix: Mat4) -> Result<[f32; 12], String> {
    let det = matrix.determinant();
    if !matrix.is_finite() || !det.is_finite() || det == 0. {
        return Err("invalid instance transform".into());
    }
    // wgpu takes the first three rows in row-major order.
    Ok(matrix.transpose().to_cols_array()[..12].try_into().unwrap())
}

impl Sources<'_, '_> {
    fn pose(&self, skin: &SkinnedMesh) -> Result<Vec<Mat4>, String> {
        let inverse = self
            .binds
            .get(&skin.inverse_bindposes)
            .ok_or("missing inverse binds")?;
        if skin.joints.is_empty() || skin.joints.len() != inverse.len() {
            return Err("joint and inverse bind counts disagree".into());
        }
        skin.joints
            .iter()
            .zip(inverse.iter())
            .map(|(&joint, &bind)| {
                let transform = self
                    .transforms
                    .get(joint)
                    .map_err(|_| "missing skin joint")?;
                Ok(transform.affine() * bind)
            })
            .collect()
    }
}

// Match skinning.wesl: blend the four joint matrices first. The resulting
// positions are in world space, independent of the mesh entity transform.
fn deform(
    mesh: &Mesh,
    points: &[[f32; 3]],
    pose: &[Mat4],
) -> Result<VertexAttributeValues, String> {
    let Some(VertexAttributeValues::Uint16x4(joints)) = mesh.attribute(Mesh::ATTRIBUTE_JOINT_INDEX)
    else {
        return Err("missing joint indices".into());
    };
    let Some(VertexAttributeValues::Float32x4(weights)) =
        mesh.attribute(Mesh::ATTRIBUTE_JOINT_WEIGHT)
    else {
        return Err("missing skin weights".into());
    };
    if points.len() != joints.len() || points.len() != weights.len() {
        return Err("incomplete skin attributes".into());
    }
    let mut positions = Vec::with_capacity(points.len());
    for ((&point, indices), weights) in points.iter().zip(joints).zip(weights) {
        let mut matrix = Mat4::ZERO;
        for (&index, &weight) in indices.iter().zip(weights) {
            let joint = pose
                .get(usize::from(index))
                .ok_or("invalid skin joint index")?;
            matrix += *joint * weight;
        }
        let p = matrix * Vec3::from_array(point).extend(1.);
        positions.push(p.truncate().to_array());
    }
    Ok(VertexAttributeValues::Float32x3(positions))
}

struct Build {
    blas: Blas,
    size: BlasTriangleGeometrySizeDescriptor,
    vertices: Buffer,
    indices: Option<Buffer>,
}

impl Build {
    fn new(
        device: &RenderDevice,
        limits: &WgpuLimits,
        mesh: &Mesh,
        pose: &[Mat4],
    ) -> Result<(Self, Vec<[f32; 4]>), String> {
        let rest = mesh
            .try_attribute(Mesh::ATTRIBUTE_POSITION)
            .map_err(|_| "missing mesh positions")?;
        let points = rest.as_float3().ok_or("invalid position format")?;
        let size = descriptor(limits, mesh, points.len())?;
        let deformed;
        let positions = if pose.is_empty() {
            rest
        } else {
            deformed = deform(mesh, points, pose)?;
            &deformed
        };
        let points = positions.as_float3().unwrap();
        if points.iter().flatten().any(|v| !v.is_finite()) {
            return Err("non-finite vertex in ray mesh".into());
        }
        let faces = normals(mesh, points);
        let upload = |contents| {
            device.create_buffer_with_data(&BufferInitDescriptor {
                label: Some("ray triangle input"),
                contents,
                usage: BufferUsages::BLAS_INPUT,
            })
        };
        let blas = device.wgpu_device().create_blas(
            &CreateBlasDescriptor {
                label: Some("ray mesh"),
                flags: if pose.is_empty() {
                    AccelerationStructureFlags::PREFER_FAST_TRACE
                } else {
                    AccelerationStructureFlags::PREFER_FAST_BUILD
                },
                update_mode: AccelerationStructureUpdateMode::Build,
            },
            BlasGeometrySizeDescriptors::Triangles {
                descriptors: vec![size.clone()],
            },
        );
        Ok((
            Self {
                blas,
                size,
                vertices: upload(positions.get_bytes()),
                indices: mesh.get_index_buffer_bytes().map(upload),
            },
            faces,
        ))
    }

    fn entry(&self) -> BlasBuildEntry<'_> {
        BlasBuildEntry {
            blas: &self.blas,
            geometry: BlasGeometries::TriangleGeometries(vec![BlasTriangleGeometry {
                size: &self.size,
                vertex_buffer: &self.vertices,
                first_vertex: 0,
                vertex_stride: size_of::<[f32; 3]>() as u64,
                index_buffer: self.indices.as_deref(),
                first_index: self.indices.as_ref().map(|_| 0),
                transform_buffer: None,
                transform_buffer_offset: None,
            }]),
        }
    }
}

fn descriptor(
    limits: &WgpuLimits,
    mesh: &Mesh,
    vertices: usize,
) -> Result<BlasTriangleGeometrySizeDescriptor, String> {
    let indices = mesh.indices();
    let count = indices.map_or(vertices, |i| i.len());
    if mesh.primitive_topology() != PrimitiveTopology::TriangleList
        || count == 0
        || !count.is_multiple_of(3)
    {
        return Err("expected complete triangles".into());
    }
    // wgpu-core 30 also checks vertex_count against the primitive limit.
    let max = limits.max_blas_primitive_count as usize;
    if limits.max_blas_geometry_count == 0
        || vertices > max
        || count / 3 > max
        || vertices as u64 * size_of::<[f32; 3]>() as u64 > limits.max_buffer_size
    {
        return Err(format!(
            "mesh with {vertices} positions and {} triangles exceeds the BLAS limit",
            count / 3
        ));
    }
    if let Some(indices) = indices {
        let bytes = mesh.get_index_buffer_bytes().unwrap().len() as u64;
        if bytes > u64::from(u32::MAX) || bytes.next_multiple_of(4) > limits.max_buffer_size {
            return Err("index buffer exceeds device limit".into());
        }
        if indices.iter().any(|i| i >= vertices) {
            return Err("index outside mesh".into());
        }
    }
    storage(limits, count / 3)?;
    Ok(BlasTriangleGeometrySizeDescriptor {
        vertex_format: VertexFormat::Float32x3,
        vertex_count: vertices as u32,
        index_format: indices.map(IndexFormat::from),
        index_count: indices.map(|i| i.len() as u32),
        flags: AccelerationStructureGeometryFlags::OPAQUE,
    })
}

fn normals(mesh: &Mesh, points: &[[f32; 3]]) -> Vec<[f32; 4]> {
    let paint = match mesh.attribute(Mesh::ATTRIBUTE_COLOR) {
        Some(VertexAttributeValues::Float32x4(rgb)) if rgb.len() == points.len() => Some(rgb),
        _ => None,
    };
    let face = |ids: [usize; 3]| {
        let [a, b, c] = ids.map(|i| Vec3::from_array(points[i]));
        // The second hit uses the triangle mean. Pack three linear
        // attenuation bytes as an exact integer in the spare float.
        // White leaves this word zero for an ordinary unpainted mesh.
        let loss = paint.map_or(0, |colours| {
            let [x, y, z] = ids.map(|i| colours[i]);
            let mut rgb = 0;
            for k in 0..3 {
                let mean = (x[k] + y[k] + z[k]) * (1. / 3.);
                rgb |= (((1. - mean.clamp(0., 1.)) * 255.).round() as u32) << (8 * k);
            }
            rgb
        });
        (b - a)
            .cross(c - a)
            .normalize_or_zero()
            .extend(loss as f32)
            .to_array()
    };
    if let Some(indices) = mesh.indices() {
        let mut order = indices.iter();
        (0..indices.len() / 3)
            .map(|_| face(std::array::from_fn(|_| order.next().unwrap())))
            .collect()
    } else {
        (0..points.len() / 3)
            .map(|i| face([i * 3, i * 3 + 1, i * 3 + 2]))
            .collect()
    }
}
