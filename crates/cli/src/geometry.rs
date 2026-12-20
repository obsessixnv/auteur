//! Send accepted, fitted rigid geometry to the offline scene editor. No rules run.
use crate::Args;
use kernel::{BodyKind, Result, Shape};
use std::collections::BTreeMap;
use std::io::Write;

const LIMIT: usize = 128 * 1024 * 1024;

// This is an exchange format for the local editor, never a playable asset.
fn encode(world: &store::World, meshes: bool) -> Result<Vec<u8>> {
    let mut models = Vec::new();
    let mut refs = BTreeMap::new();
    let parts = &world.lighting.mounts;
    for model in world
        .models
        .values()
        .chain(parts.values().map(|m| &m.model))
        .filter(|_| meshes)
    {
        refs.entry((&model.file, model.revision))
            .or_insert_with(|| {
                models.push(model);
                models.len() as u32
            });
    }
    let bodies = &world.scene.bodies;
    let part_count = if meshes { parts.len() } else { 0 };
    if bodies.len() + part_count > 100_000 {
        return Err("the 3D preview supports up to 100000 bodies".into());
    }
    // Distinct meshes can share an atlas. Match dimensions and every byte
    // of the decoded colour image. Keep the per-instance tint above the mesh.
    // The owner is the first mesh in stable export order, numbered from one.
    let mut images = BTreeMap::new();
    let mut owners = Vec::with_capacity(models.len());
    for (i, model) in models.iter().enumerate() {
        let id = i as u32 + 1;
        let owner = model.material.as_ref().map_or(id, |surface| {
            let t = &surface.colour;
            *images
                .entry((t.width, t.height, t.rgba.as_ref()))
                .or_insert(id)
        });
        owners.push(if owner == id { 0 } else { owner });
    }
    let shared = owners.iter().any(|&owner| owner != 0);
    let painted = models.iter().any(|m| !m.colours.is_empty());
    let mut out = if painted {
        b"AUT3D004".to_vec()
    } else if shared {
        b"AUT3D003".to_vec()
    } else if part_count > 0 {
        b"AUT3D002".to_vec()
    } else {
        b"AUT3D001".to_vec()
    };
    out.extend((bodies.len() as u32).to_le_bytes());
    out.extend((models.len() as u32).to_le_bytes());
    if painted || shared || part_count > 0 {
        out.extend((part_count as u32).to_le_bytes());
    }
    for b in bodies {
        let model = world.models.get(&b.id);
        let mesh = model
            .filter(|_| meshes)
            .map_or(0, |m| refs[&(&m.file, m.revision)]);
        let material = model.and_then(|m| m.material.as_ref());
        let colour = world.colours.get(&b.id).copied().unwrap_or_else(|| {
            if material.is_some() {
                [1.; 3]
            } else {
                render::colour(b.kind, b.id)
            }
        });
        let tint = material.map_or([1.; 3], |m| m.tint);
        let (kind, dims) = match b.shape {
            Shape::Box(d) => (0_u32, d),
            Shape::Ball(r) => (1, [r, 0., 0.]),
            Shape::Capsule { radius, length } => (2, [radius, length, 0.]),
        };
        out.extend(b.id.to_le_bytes());
        out.extend(u32::from(b.kind == BodyKind::Dynamic).to_le_bytes());
        out.extend(mesh.to_le_bytes());
        out.extend(kind.to_le_bytes());
        for v in dims
            .into_iter()
            .chain(b.position)
            .chain(b.rotation)
            .chain(colour)
            .chain(tint)
        {
            out.extend(v.to_le_bytes());
        }
    }
    // Export the rest pose in the parent's frame. The editor can then
    // move the whole assembly without modifying the source of each part.
    for (id, mount) in parts.iter().take(part_count) {
        let origin = kernel::BodyState {
            id: mount.parent,
            position: [0.; 3],
            rotation: [0., 0., 0., 1.],
            linear_velocity: [0.; 3],
            angular_velocity: [0.; 3],
        };
        let pose = render::mount_pose(mount, &origin, &world.scene.values);
        let (position, rotation) = pose.unwrap_or(([0.; 3], [0., 0., 0., 1.]));
        let model = &mount.model;
        out.extend(id.to_le_bytes());
        out.extend(mount.parent.to_le_bytes());
        out.extend(refs[&(&model.file, model.revision)].to_le_bytes());
        out.extend(u32::from(pose.is_some()).to_le_bytes());
        let tint = model.material.as_ref().map_or([1.; 3], |m| m.tint);
        for value in position.into_iter().chain(rotation).chain(tint) {
            out.extend(value.to_le_bytes());
        }
    }
    for (model, owner) in models.into_iter().zip(owners) {
        // V3 stores (0, owner) in place of (width, height) for a shared
        // image. (0, 0) still denotes an untextured mesh.
        let tex = model
            .material
            .as_ref()
            .filter(|_| owner == 0)
            .map(|m| &m.colour);
        // V4 adds a per-mesh stride. Leave unpainted vertices at 32 bytes
        // even in the same scene as painted models.
        let stride = if model.colours.is_empty() { 32 } else { 44 };
        let size = 16
            + 4 * usize::from(painted)
            + model.positions.len() * stride
            + model.indices.len() * 4
            + tex.map_or(0, |t| t.rgba.len());
        if out.len() + size > LIMIT {
            return Err("preview exceeds 128 MiB. Use the top view or a smaller scene".into());
        }
        out.extend((model.positions.len() as u32).to_le_bytes());
        out.extend((model.indices.len() as u32).to_le_bytes());
        out.extend(tex.map_or(0, |t| t.width).to_le_bytes());
        out.extend(tex.map_or(owner, |t| t.height).to_le_bytes());
        if painted {
            out.extend((stride as u32).to_le_bytes());
        }
        for (i, p) in model.positions.iter().enumerate() {
            let uv = model.uvs.get(i).copied().unwrap_or_default();
            for v in p.iter().copied().chain(model.normals[i]).chain(uv) {
                out.extend(v.to_le_bytes());
            }
            if let Some(rgb) = model.colours.get(i) {
                for v in rgb {
                    out.extend(v.to_le_bytes());
                }
            }
        }
        for i in &model.indices {
            out.extend(i.to_le_bytes());
        }
        if let Some(t) = tex {
            out.extend_from_slice(&t.rgba);
        }
    }
    Ok(out)
}

pub(crate) fn export(args: &Args) -> Result<()> {
    args.allow(&["out", "meshes"])?;
    let meshes = match args.opt("meshes") {
        None | Some("on") => true,
        Some("off") => false,
        _ => return Err("use --meshes on or off".into()),
    };
    let path = args.req("out")?;
    let world = store::load(&args.file()?)?;
    let bytes = encode(&world, meshes)?;
    let mut target = std::fs::File::create_new(path)?;
    target.write_all(&bytes)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn stable_ids_and_shapes_round_trip_in_source_order_independent_bytes() {
        let scene=store::parse("8.body dynamic\n8.shape ball 0.125\n8.position 3 2 1\n3.body static\n3.shape box 1 4 2\nworld.complete\n").unwrap();
        let data = encode(&scene, true).unwrap();
        assert_eq!(encode(&scene, false).unwrap(), data);
        assert_eq!(&data[0..8], b"AUT3D001");
        let u = |i: usize| u32::from_le_bytes(data[i..i + 4].try_into().unwrap());
        assert_eq!((u(8), u(12)), (2, 0));
        assert_eq!(data.len(), 16 + 2 * 84);
        assert_eq!((u(16), u(100)), (3, 8));
        assert_eq!((u(108), u(116)), (1, 1));
        assert_eq!(f32::from_bits(u(120)), 0.125);
        assert_eq!(f32::from_bits(u(132)), 3.0);
    }

    #[test]
    fn painted_and_plain_meshes_share_a_preview_with_explicit_strides() {
        let mut world = store::parse(
            "1.body static\n1.shape box 1 1 1\n2.body static\n2.shape box 1 1 1\nworld.complete\n",
        )
        .unwrap();
        for id in 1..=2 {
            let model = store::model::Model {
                file: format!("{id}.gltf"),
                positions: vec![[1., 0., 0.]],
                normals: vec![[0., 1., 0.]],
                colours: if id == 2 {
                    vec![[1., 0.25, 0.5]]
                } else {
                    Vec::new()
                },
                ..Default::default()
            };
            world.models.insert(id, model.into());
        }
        let bytes = encode(&world, true).unwrap();
        assert_eq!(&bytes[..8], b"AUT3D004");
        let u = |i: usize| u32::from_le_bytes(bytes[i..i + 4].try_into().unwrap());
        let first = 20 + 84 * 2;
        let second = first + 20 + 32;
        assert_eq!(u(first + 16), 32);
        assert_eq!(u(second + 16), 44);
        assert_eq!(bytes.len(), second + 20 + 44);
        for (i, c) in [1., 0.25, 0.5].into_iter().enumerate() {
            assert_eq!(f32::from_bits(u(second + 20 + 32 + i * 4)), c);
        }
        assert_eq!(&encode(&world, false).unwrap()[..8], b"AUT3D001");
    }

    #[test]
    fn only_equal_colour_images_share_the_first_mesh_in_export_order() {
        use store::model::{Model, Surface, Texture};
        let scene = (1..=5)
            .map(|id| format!("{id}.body static\n{id}.shape box 1 1 1\n"))
            .collect::<String>();
        let mut world = store::parse(&(scene + "world.complete\n")).unwrap();
        for id in (1..=5).rev() {
            let mut pixels = vec![255; 8];
            if id == 3 {
                pixels[7] = 252;
            }
            world.models.insert(
                id,
                Model {
                    file: format!("model-{id}.gltf"),
                    material: Some(Surface {
                        colour: Texture {
                            width: if id == 2 { 2 } else { 1 },
                            height: if id == 2 { 1 } else { 2 },
                            rgba: pixels.into(),
                            ..Default::default()
                        },
                        tint: [id as f32 / 5.; 3],
                        ..Default::default()
                    }),
                    ..Default::default()
                }
                .into(),
            );
        }
        let bytes = encode(&world, true).unwrap();
        assert_eq!(&bytes[..8], b"AUT3D003");
        let u = |i: usize| u32::from_le_bytes(bytes[i..i + 4].try_into().unwrap());
        assert_eq!((u(8), u(12), u(16)), (5, 5, 0));
        let mut offset = 20 + 84 * 5;
        for (width, height) in [(1, 2), (2, 1), (1, 2), (0, 1), (0, 1)] {
            assert_eq!((u(offset + 8), u(offset + 12)), (width, height));
            offset += 16 + (4 * width * height) as usize;
        }
        assert_eq!(offset, bytes.len());
        assert_eq!(bytes, encode(&world, true).unwrap());
        assert_eq!(&encode(&world, false).unwrap()[..8], b"AUT3D001");
    }
}
