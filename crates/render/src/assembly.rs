//! Copy common rigid vertices to their final slots in a single pass.
//! The source arrays and handles belong to this draw. The standard mesh
//! allocator still handles release, first use and any unfamiliar layout.
use bevy::{
    asset::RenderAssetUsages,
    mesh::{Indices, MeshVertexBufferLayouts},
    prelude::*,
    render::{
        Render, RenderApp, RenderSystems,
        mesh::{
            MeshMetadata, RenderMesh,
            allocator::{
                ElementClass::{self, Index, Metadata, Vertex},
                ElementLayout, MeshAllocationKey, MeshAllocator, MeshAllocatorSettings,
                allocate_and_free_meshes,
            },
        },
        render_asset::{ExtractedAssets, prepare_assets},
        renderer::{RenderDevice, RenderQueue},
        slab_allocator::{Slab, SlabItemLayout},
        storage::ShaderBuffer,
    },
    shape::BoundingVolume,
};

pub(crate) fn install(app: &mut App, deposits_only: bool) {
    app.sub_app_mut(RenderApp)
        .insert_resource(Batch {
            deposits_only,
            ..default()
        })
        .add_systems(
            Render,
            (
                select.before(allocate_and_free_meshes),
                upload
                    .after(allocate_and_free_meshes)
                    .before(prepare_assets::<RenderMesh>),
            )
                .in_set(RenderSystems::PrepareAssets),
        );
}

#[derive(Resource, Default)]
struct Batch {
    deposits_only: bool,
    meshes: Vec<(AssetId<Mesh>, Mesh)>,
    rows: Vec<Buffers>,
}

struct Buffers {
    metadata: Option<ElementLayout>,
    vertex: ElementLayout,
    index: Option<ElementLayout>,
}

fn buffers(
    mesh: &Mesh,
    layout: impl Fn(ElementClass, u64) -> Option<ElementLayout>,
) -> Option<Buffers> {
    if mesh.get_vertex_buffer_size() == 0
        || mesh.get_morph_targets().is_some()
        || mesh.final_uv_ranges.iter().any(Option::is_some)
    {
        return None;
    }
    Some(Buffers {
        metadata: match mesh.final_aabb {
            Some(_) => Some(layout(Metadata, size_of::<MeshMetadata>() as u64)?),
            None => None,
        },
        vertex: layout(Vertex, mesh.get_vertex_size())?,
        index: match mesh.indices() {
            Some(Indices::U32(_)) => Some(layout(Index, 4)?),
            Some(Indices::U16(_)) => Some(layout(Index, 2)?),
            None => None,
        },
    })
}

fn select(
    allocator: Res<MeshAllocator>,
    mut meshes: ResMut<ExtractedAssets<RenderMesh>>,
    mut batch: ResMut<Batch>,
) {
    if !meshes.extracted.iter().any(|(_, mesh)| {
        mesh.final_aabb.is_some()
            && mesh.asset_usage == RenderAssetUsages::RENDER_WORLD
            && (!batch.deposits_only || mesh.get_vertex_size() == 72)
    }) {
        return;
    }
    // A prior general slab confirms both a compatible layout and platform
    // support for packing these objects together. Copy only its description.
    let layout = |class: ElementClass, bytes| {
        allocator
            .slabs
            .values()
            .find(|s| {
                matches!(s, Slab::General(_))
                    && s.element_class() == class
                    && s.element_layout().size() == bytes
            })
            .map(|s| *s.element_layout())
    };
    // Keep an entire extraction together. Never reorder meshes to put a
    // supported prefix or a group of similar models through separately.
    let Some(rows) = meshes
        .extracted
        .iter()
        .map(|(_, mesh)| buffers(mesh, layout))
        .collect::<Option<Vec<_>>>()
    else {
        return;
    };
    // Leave every removal, modification and addition ID for Bevy to free.
    batch.meshes = std::mem::take(&mut meshes.extracted);
    batch.rows = rows;
}

fn upload(
    mut batch: ResMut<Batch>,
    mut meshes: ResMut<ExtractedAssets<RenderMesh>>,
    mut allocator: ResMut<MeshAllocator>,
    settings: Res<MeshAllocatorSettings>,
    mut layouts: ResMut<MeshVertexBufferLayouts>,
    device: Res<RenderDevice>,
    queue: Res<RenderQueue>,
) {
    if batch.meshes.is_empty() {
        return;
    }
    meshes.extracted = std::mem::take(&mut batch.meshes);
    let rows = std::mem::take(&mut batch.rows);
    let mut stage = allocator.stage_allocation();
    // Match Bevy 0.20.1's per-mesh order and single growth transaction. An
    // extra allocation, even for an identical model, can change draw order.
    for ((id, mesh), row) in meshes.extracted.iter().zip(rows) {
        let key = |class| MeshAllocationKey::new(*id, class);
        if let Some(layout) = row.metadata {
            stage.allocate(&key(Metadata), layout.size(), layout, &settings);
        }
        let _ = mesh.get_mesh_vertex_buffer_layout(&mut layouts);
        stage.allocate(
            &key(Vertex),
            mesh.get_vertex_buffer_size() as u64,
            row.vertex,
            &settings,
        );
        if let (Some(layout), Some(data)) = (row.index, mesh.get_index_buffer_bytes()) {
            stage.allocate(&key(Index), data.len() as u64, layout, &settings);
        }
    }
    stage.commit(&device, &queue);
    for (id, mesh) in &meshes.extracted {
        let key = |class| MeshAllocationKey::new(*id, class);
        if let Some(bounds) = mesh.final_aabb {
            let metadata = MeshMetadata {
                aabb_center: bounds.center().into(),
                aabb_half_extents: bounds.half_size().into(),
                uv_channels_min_and_extents: [Vec4::new(0., 0., 1., 1.); 2],
                ..default()
            };
            let buffer = ShaderBuffer::new(vec![metadata], RenderAssetUsages::RENDER_WORLD);
            let bytes = buffer.cast_slice::<u8>().unwrap();
            allocator.copy_element_data(
                &key(Metadata),
                bytes.len(),
                |mut out| out.copy_from_slice(bytes),
                &device,
                &queue,
            );
        }
        allocator.copy_element_data(
            &key(Vertex),
            mesh.get_vertex_buffer_size(),
            |mut out| {
                if !interleave(mesh, |at, bytes| {
                    out.slice(at..at + bytes.len()).copy_from_slice(bytes)
                }) {
                    mesh.write_packed_vertex_buffer_data(out);
                }
            },
            &device,
            &queue,
        );
        if let Some(bytes) = mesh.get_index_buffer_bytes() {
            allocator.copy_element_data(
                &key(Index),
                bytes.len(),
                |mut out| out.copy_from_slice(bytes),
                &device,
                &queue,
            );
        }
    }
}

// Use the mesh's own order and native byte views. Bevy's general loop
// writes one column at a time with a variable width and vertex stride.
fn interleave(mesh: &Mesh, mut write: impl FnMut(usize, &[u8])) -> bool {
    let mut attrs = mesh
        .attributes()
        .map(|(a, values)| (a.format.size(), values.get_bytes()));
    let (Some((12, p)), Some((12, n)), uv, t) =
        (attrs.next(), attrs.next(), attrs.next(), attrs.next())
    else {
        return false;
    };
    let vertices = mesh.count_vertices();
    if vertices == 0 || p.len() != n.len() || p.len() != vertices * 12 {
        return false;
    }
    let pn = p.as_chunks::<12>().0.iter().zip(n.as_chunks::<12>().0);
    match (uv, t, attrs.next()) {
        (None, None, None) => {
            for (i, (p, n)) in pn.enumerate() {
                write(i * 24, p);
                write(i * 24 + 12, n);
            }
        }
        (Some((8, uv)), Some((16, t)), None)
            if uv.len() == vertices * 8 && t.len() == vertices * 16 =>
        {
            let tail = uv.as_chunks::<8>().0.iter().zip(t.as_chunks::<16>().0);
            for (i, ((p, n), (uv, t))) in pn.zip(tail).enumerate() {
                write(i * 48, p);
                write(i * 48 + 12, n);
                write(i * 48 + 24, uv);
                write(i * 48 + 32, t);
            }
        }
        // A projected, tangent-mapped mark with a second set of UVs for
        // roughness. Stream six attributes in their physical order.
        (Some((8, a)), Some((8, b)), Some((16, t))) => {
            let (Some((16, c)), None) = (attrs.next(), attrs.next()) else {
                return false;
            };
            if a.len() != vertices * 8
                || b.len() != a.len()
                || t.len() != vertices * 16
                || c.len() != t.len()
            {
                return false;
            }
            let uv = a.as_chunks::<8>().0.iter().zip(b.as_chunks::<8>().0);
            let tc = t.as_chunks::<16>().0.iter().zip(c.as_chunks::<16>().0);
            for (i, (((p, n), (a, b)), (t, c))) in pn.zip(uv).zip(tc).enumerate() {
                write(i * 72, p);
                write(i * 72 + 12, n);
                write(i * 72 + 24, a);
                write(i * 72 + 32, b);
                write(i * 72 + 40, t);
                write(i * 72 + 56, c);
            }
        }
        _ => return false,
    }
    true
}

#[cfg(test)]
mod tests {
    use super::*;
    use bevy::mesh::{PrimitiveTopology, VertexAttributeValues};

    fn surface(len: usize) -> Mesh {
        // Preserve the sign bit on zero and every float payload.
        let positions = (0..len)
            .map(|i| [i as f32, -0., f32::from_bits(0x7fc0_0000 | i as u32)])
            .collect::<Vec<_>>();
        Mesh::new(
            PrimitiveTopology::TriangleList,
            RenderAssetUsages::RENDER_WORLD,
        )
        .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, vec![[0., 1., -1.]; len])
        .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, positions)
    }

    fn check(mesh: &Mesh) {
        let expected = mesh.create_packed_vertex_buffer_data();
        let mut next = 0;
        assert!(interleave(mesh, |at, bytes| {
            assert_eq!(at, next);
            next += bytes.len();
            assert_eq!(bytes, &expected[at..next]);
        }));
        assert_eq!(next, expected.len());
    }

    #[test]
    fn one_write_per_byte_in_mesh_order() {
        for len in [1, 2, 3, 257, 65_537] {
            let mut mesh = surface(len);
            check(&mesh);
            mesh.insert_attribute(Mesh::ATTRIBUTE_TANGENT, vec![[1., 0., 0., -1.]; len]);
            mesh.insert_attribute(Mesh::ATTRIBUTE_UV_0, vec![[0.25, 0.75]; len]);
            check(&mesh);
            mesh.insert_attribute(Mesh::ATTRIBUTE_UV_1, vec![[0.5, 1.]; len]);
            mesh.insert_attribute(Mesh::ATTRIBUTE_COLOR, vec![[0.3, 0., -0., 1.]; len]);
            check(&mesh);
        }
    }

    #[test]
    fn first_use_or_special_storage_keeps_the_standard_allocator() {
        let skip = |mesh: &Mesh| {
            assert!(buffers(mesh, |_, _| panic!("unsupported layout")).is_none());
        };
        skip(&surface(0));
        skip(&surface(3).with_morph_targets(vec![default(); 3]));
        let mut mesh = surface(3);
        assert!(buffers(&mesh, |_, _| None).is_none());
        mesh.final_uv_ranges[1] = Some(bevy::shape::Aabb2d::new(Vec2::ZERO, Vec2::ONE));
        skip(&mesh);
    }

    #[test]
    fn unusual_or_incomplete_attributes_fall_back_before_any_write() {
        let skip = |mesh: &Mesh| assert!(!interleave(mesh, |_, _| panic!("partial write")));
        skip(&surface(0));
        let mut mesh = surface(2);
        mesh.insert_attribute(Mesh::ATTRIBUTE_UV_0, vec![[0.; 2]; 2]);
        skip(&mesh);
        mesh.insert_attribute(Mesh::ATTRIBUTE_TANGENT, vec![[0.; 4]; 1]);
        skip(&mesh);
        mesh.insert_attribute(Mesh::ATTRIBUTE_TANGENT, vec![[0.; 4]; 2]);
        mesh.insert_attribute(Mesh::ATTRIBUTE_COLOR, vec![[1.; 4]; 2]);
        skip(&mesh);
        mesh.insert_attribute(Mesh::ATTRIBUTE_UV_1, vec![[0.; 2]; 1]);
        skip(&mesh);
        mesh.insert_attribute(Mesh::ATTRIBUTE_UV_1, vec![[0.; 2]; 2]);
        mesh.insert_attribute(Mesh::ATTRIBUTE_COLOR, vec![[1.; 4]; 1]);
        skip(&mesh);
        let mut mesh = surface(2);
        mesh.insert_attribute(Mesh::ATTRIBUTE_NORMAL, vec![[1.; 3]; 1]);
        skip(&mesh);
        *mesh.attribute_mut(Mesh::ATTRIBUTE_POSITION).unwrap() =
            VertexAttributeValues::Float32x4(vec![[0.; 4]; 2]);
        *mesh.attribute_mut(Mesh::ATTRIBUTE_NORMAL).unwrap() =
            VertexAttributeValues::Float32x4(vec![[0.; 4]; 2]);
        skip(&mesh);
    }
}
