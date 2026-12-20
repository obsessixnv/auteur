//! Exercise the actual Bevy buffers with physical frames. Read skinning
//! transforms independently around the joints named in the model.
use super::*;
use kernel::{Input, Kernel};
use std::{path::Path, sync::Arc};

fn stage() -> World {
    let mut stage = World::new();
    stage.init_resource::<Assets<Mesh>>();
    stage.init_resource::<Assets<Image>>();
    stage.init_resource::<Assets<StandardMaterial>>();
    stage.init_resource::<Assets<SkinnedMeshInverseBindposes>>();
    stage
}

fn mesh(world: &World, entity: Entity) -> &Mesh {
    let handle = world.get::<Mesh3d>(entity).unwrap();
    world.resource::<Assets<Mesh>>().get(handle).unwrap()
}

fn material(world: &World, entity: Entity) -> &StandardMaterial {
    let handle = world
        .get::<MeshMaterial3d<StandardMaterial>>(entity)
        .unwrap();
    world
        .resource::<Assets<StandardMaterial>>()
        .get(handle)
        .unwrap()
}

fn pixels<'a>(world: &'a World, handle: &Option<Handle<Image>>) -> &'a [u8] {
    world
        .resource::<Assets<Image>>()
        .get(handle.as_ref().unwrap())
        .unwrap()
        .data
        .as_deref()
        .unwrap()
}

fn check_mesh(mesh: &Mesh, rig: &Rig) {
    use VertexAttributeValues::*;
    for (attr, expected) in [
        (Mesh::ATTRIBUTE_NORMAL, Float32x3(rig.mesh.normals.clone())),
        (
            Mesh::ATTRIBUTE_TANGENT,
            Float32x4(rig.mesh.tangents.clone()),
        ),
        (Mesh::ATTRIBUTE_UV_0, Float32x2(rig.mesh.uvs.clone())),
        (Mesh::ATTRIBUTE_JOINT_INDEX, Uint16x4(rig.joints.clone())),
        (Mesh::ATTRIBUTE_JOINT_WEIGHT, Float32x4(rig.weights.clone())),
    ] {
        assert_eq!(mesh.attribute(attr), Some(&expected));
    }
    assert_eq!(mesh.count_vertices(), rig.mesh.positions.len());
    assert_eq!(mesh.skinned_mesh_bounds().unwrap().iter().count(), 13);
    let indices = mesh.indices().unwrap();
    assert!(
        indices
            .iter()
            .eq(rig.mesh.indices.iter().map(|&i| i as usize))
    );

    // Weld UV and normal seams for the edge check. Every edge must
    // have exactly one partner running in the opposite direction.
    let mut edges = BTreeSet::new();
    for triangle in rig.mesh.indices.as_chunks::<3>().0 {
        let [a, b, c] = triangle
            .map(|i| rig.mesh.positions[i as usize].map(|v| if v == 0. { 0 } else { v.to_bits() }));
        for edge in [(a, b), (b, c), (c, a)] {
            assert!(edges.insert(edge), "duplicate edge");
        }
    }
    assert!(
        edges.iter().all(|&(a, b)| edges.contains(&(b, a))),
        "open seam"
    );
    let mut blends = BTreeSet::new();
    for (&ids, &weights) in rig.joints.iter().zip(&rig.weights) {
        for (i, &id) in ids.iter().enumerate() {
            if weights[i] > 0. {
                for j in i + 1..4 {
                    if weights[j] > 0. {
                        blends.insert((id.min(ids[j]), id.max(ids[j])));
                    }
                }
            }
        }
    }
    for (i, &parent) in Rig::PARENTS[..13].iter().enumerate() {
        if let Some(j) = parent {
            assert!(
                blends.contains(&(i.min(j) as u16, i.max(j) as u16)),
                "rigid join {j} to {i}"
            );
        }
    }
}

fn check_pose(world: &World, entity: Entity, source: &store::World, bodies: &[BodyState]) -> f32 {
    let rig = &source.rigs[&10];
    let h = &source.skins[&10];
    let binding = world.get::<SkinnedMesh>(entity).unwrap();
    let bind = world
        .resource::<Assets<SkinnedMeshInverseBindposes>>()
        .get(&binding.inverse_bindposes)
        .unwrap();
    let Some(VertexAttributeValues::Float32x3(positions)) =
        mesh(world, entity).attribute(Mesh::ATTRIBUTE_POSITION)
    else {
        panic!("no positions")
    };
    let pivots = rig.pivots();
    let mut palette = [Mat4::IDENTITY; 13];
    let mut offset = [Vec3::ZERO; 13];
    let mut posed = [Vec3::ZERO; 13];
    let mut turn = [Quat::IDENTITY; 13];
    for (slot, &id) in h.parts.iter().enumerate() {
        let t = world.get::<Transform>(binding.joints[slot]).unwrap();
        palette[slot] = t.to_matrix() * bind[slot];
        let body = bodies.iter().find(|b| b.id == id).unwrap();
        let initial = source.scene.bodies.iter().find(|b| b.id == id).unwrap();
        let anchor = source
            .scene
            .joints
            .iter()
            .find(|j| j.body2 == id)
            .map_or(Vec3::ZERO, |j| Vec3::from_array(j.anchor2));
        turn[slot] = Quat::from_array(body.rotation);
        posed[slot] = Vec3::from_array(body.position) + turn[slot] * anchor;
        offset[slot] = Vec3::from_array(initial.position) + anchor - Vec3::from_array(pivots[slot]);
    }
    let mut corners = BTreeMap::new();
    let mut worst = 0_f32;
    for (i, &p) in positions.iter().enumerate() {
        let mut actual = Vec3::ZERO;
        let mut expected = Vec3::ZERO;
        let split = rig.joints[i].map(usize::from);
        let weights = rig.weights[i];
        let original = rig.mesh.positions[i];
        let mut fitted = Vec3::from_array(original);
        for (j, w) in split.into_iter().zip(weights) {
            fitted += offset[j] * w;
        }
        for (j, w) in split.into_iter().zip(weights) {
            actual += palette[j].transform_point3(Vec3::from_array(p)) * w;
            let inverse = Mat4::from_cols_array(&rig.inverse[j]);
            let local = inverse.transform_point3(fitted) - offset[j];
            expected += (posed[j] + turn[j] * local) * w;
        }
        let error = expected.distance(actual);
        assert!(
            error < 2e-6,
            "vertex {i}, {error} m away from the weighted joint transform"
        );
        worst = worst.max(error);
        if let Some(first) = corners.insert(original.map(f32::to_bits), actual) {
            assert_eq!(first, actual, "UV seam opened at {original:?}");
        }
    }
    assert!(corners.len() < positions.len(), "no split vertices checked");
    worst
}

#[test]
fn the_model_follows_twenty_motor_inputs_at_each_of_three_hip_widths() {
    for name in [
        "porter/game.world",
        "helm/game.world",
        "walk.world",
        "brace.world",
    ] {
        let src = store::load(&Path::new("../../scenes/body").join(name)).unwrap();
        let mut stage = stage();
        let mut layer = Layer::default();
        let mut poses = BTreeSet::new();
        let mut worst = 0_f32;
        for seed in 0..20 {
            let mut start = src.scene.clone();
            for j in &mut start.joints {
                if matches!(j.id, 53 | 54 | 63 | 64) {
                    let mix = (seed * 17 + j.id * 31) % 97;
                    j.motor.as_mut().unwrap().angle = -0.3 - mix as f32 * 0.012;
                }
            }
            let mut game = Kernel::new(&start);
            for _ in 0..(16 + seed % 9) {
                game.step(Input::default());
            }
            let bodies = game.bodies();
            let hash = game.state_hash();
            let covered = layer.draw(&mut stage, &bodies, &Looks::from(&src));
            assert_eq!(game.state_hash(), hash);
            let arm = bodies.iter().find(|b| b.id == 24).unwrap();
            assert!(poses.insert(arm.position.map(f32::to_bits)));
            assert_eq!(covered.len(), 13);
            let entity = layer.0[&10].mesh;
            if seed == 0 {
                check_mesh(mesh(&stage, entity), &src.rigs[&10]);
                if name == "porter/game.world" {
                    assert!(!src.colours.contains_key(&10));
                    let original = src.rigs[&10].mesh.material.as_ref().unwrap();
                    let paint = material(&stage, entity);
                    assert_eq!(
                        pixels(&stage, &paint.base_color_texture),
                        original.colour.rgba.as_ref()
                    );
                    assert_eq!(paint.perceptual_roughness, original.roughness_factor);
                }
            }
            worst = worst.max(check_pose(&stage, entity, &src, &bodies));
        }
        assert_eq!(stage.resource::<Assets<Mesh>>().len(), 1);
        assert_eq!(stage.resource::<Assets<Image>>().len(), 3);
        println!(
            "{name}: {} distinct motor poses, maximum bind error {worst:.9} m",
            poses.len()
        );
    }
}

#[test]
fn multiplayer_shares_the_textures_except_for_the_masked_coat() {
    let source = store::load(Path::new("../../fixtures/sundae/game.world")).unwrap();
    let mut stage = stage();
    let mut layer = Layer::default();
    let bodies = Kernel::new(&source.scene).bodies();
    layer.draw(&mut stage, &bodies, &Looks::from(&source));
    let rig = &source.rigs[&1010];
    assert!(rig.tint);
    let skin = rig.mesh.material.as_ref().unwrap();
    let first = material(&stage, layer.0[&1010].mesh);
    assert_eq!(
        pixels(&stage, &first.normal_map_texture),
        skin.normal.rgba.as_ref()
    );
    assert_eq!(
        pixels(&stage, &first.metallic_roughness_texture),
        skin.roughness.rgba.as_ref()
    );
    let mut examples = BTreeSet::new();
    for (&id, f) in &layer.0 {
        let paint = material(&stage, f.mesh);
        assert_eq!(paint.normal_map_texture, first.normal_map_texture);
        assert_eq!(
            paint.metallic_roughness_texture,
            first.metallic_roughness_texture
        );
        let colour = pixels(&stage, &paint.base_color_texture);
        assert_eq!(colour.len(), skin.colour.rgba.len());
        let mut unchanged = 0;
        let mut dyed = 0;
        let mut brightest = [0; 3];
        let mut peak = 0;
        for ((orig, out), mask) in skin
            .colour
            .rgba
            .as_chunks::<4>()
            .0
            .iter()
            .zip(colour.as_chunks::<4>().0)
            .zip(skin.roughness.rgba.as_chunks::<4>().0)
        {
            if mask[0] == 0 {
                assert_eq!(orig, out, "changed unmasked texel of player {id}");
                unchanged += 1;
            } else if mask[0] == 255 {
                let v = orig[0].max(orig[1]).max(orig[2]);
                let expected = source.colours[&id].map(|c| (c * f32::from(v)).round() as u8);
                assert_eq!(out[..3], expected);
                if v > peak {
                    peak = v;
                    brightest = expected;
                }
                dyed += 1;
            }
        }
        assert!(unchanged > 0 && dyed > 0);
        assert!(examples.insert(brightest), "indistinguishable coats");
    }
    assert_eq!(examples.len(), 4);
    assert_eq!(stage.resource::<Assets<Mesh>>().len(), 1);
    assert_eq!(stage.resource::<Assets<Image>>().len(), 6);
    println!("four coat colours, shared normal and finish, one mesh");
}

#[test]
fn twenty_changes_at_the_same_path_drop_only_the_affected_binding() {
    let mut source = store::load(Path::new("../../fixtures/sundae/game.world")).unwrap();
    let mut stage = stage();
    let mut layer = Layer::default();
    let bodies = Kernel::new(&source.scene).bodies();
    layer.draw(&mut stage, &bodies, &Looks::from(&source));
    let neighbour = layer.0[&2010].mesh;
    let path = source.rigs[&1010].mesh.file.clone();
    for seed in 0..20u8 {
        let old = layer.0[&1010].mesh;
        let joints = layer.0[&1010].joints;
        let rig = Arc::make_mut(source.rigs.get_mut(&1010).unwrap());
        rig.mesh.revision = rig.mesh.revision.wrapping_add(1);
        assert_eq!(rig.mesh.file, path);
        // Keep only a tiny map in memory for repeated reloads.
        let s = rig.mesh.material.as_mut().unwrap();
        rig.tint = false;
        for map in [&mut s.colour, &mut s.normal, &mut s.roughness] {
            map.width = 1;
            map.height = 1;
            map.rgba = [89, 173, seed, 255].into();
        }
        let covered = layer.draw(&mut stage, &bodies, &Looks::from(&source));
        assert_eq!(covered.len(), 52);
        let next = layer.0[&1010].mesh;
        assert_ne!(old, next);
        assert_eq!(neighbour, layer.0[&2010].mesh);
        assert!(stage.get::<SkinnedMesh>(old).is_none());
        assert!(
            joints
                .iter()
                .all(|&id| stage.get::<Transform>(id).is_none())
        );
        let m = material(&stage, next);
        assert_eq!(pixels(&stage, &m.base_color_texture), [89, 173, seed, 255]);
    }
    let old = layer.0[&1010].mesh;
    source.rigs.remove(&1010);
    let covered = layer.draw(&mut stage, &bodies, &Looks::from(&source));
    assert_eq!(covered.len(), 39);
    assert!(stage.get::<SkinnedMesh>(old).is_none());
    assert!(
        source.skins[&1010]
            .parts
            .iter()
            .all(|id| !covered.contains(id))
    );
    println!(
        "20/20 replacements, three neighbours retained, all 13 colliders uncovered on removal"
    );
}
