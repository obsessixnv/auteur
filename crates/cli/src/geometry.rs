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
    let mut out = if part_count > 0 {
        b"AUT3D002".to_vec()
    } else {
        b"AUT3D001".to_vec()
    };
    out.extend((bodies.len() as u32).to_le_bytes());
    out.extend((models.len() as u32).to_le_bytes());
    if part_count > 0 {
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
    for model in models {
        let tex = model.material.as_ref().map(|m| &m.colour);
        let size = 16
            + model.positions.len() * 32
            + model.indices.len() * 4
            + tex.map_or(0, |t| t.rgba.len());
        if out.len() + size > LIMIT {
            return Err("preview exceeds 128 MiB. Use the top view or a smaller scene".into());
        }
        out.extend((model.positions.len() as u32).to_le_bytes());
        out.extend((model.indices.len() as u32).to_le_bytes());
        out.extend(tex.map_or(0, |t| t.width).to_le_bytes());
        out.extend(tex.map_or(0, |t| t.height).to_le_bytes());
        for (i, p) in model.positions.iter().enumerate() {
            let uv = model.uvs.get(i).copied().unwrap_or_default();
            for v in p.iter().copied().chain(model.normals[i]).chain(uv) {
                out.extend(v.to_le_bytes());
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
}
