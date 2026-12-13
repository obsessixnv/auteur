//! The same thirteen independent body transforms drive the suit in a
//! window, a review, and any frame of a film. No animation clock or IK.
mod suit;

use crate::{Looks, style};
use bevy::{
    camera::visibility::DynamicSkinnedMeshBounds,
    mesh::skinning::{SkinnedMesh, SkinnedMeshInverseBindposes},
    prelude::*,
};
use kernel::BodyState;
use std::collections::{BTreeMap, BTreeSet};
use store::skin::Hiker;
use suit::Suit;

#[derive(Clone, Copy, PartialEq)]
struct Pattern {
    hiker: Hiker,
    colour: [f32; 3],
    roughness: f32,
}

struct Figure {
    pattern: Pattern,
    mesh: Entity,
    joints: [Entity; 13],
}

impl Figure {
    fn new(world: &mut World, pattern: Pattern) -> Self {
        let hiker = pattern.hiker;
        let joints = hiker.parts.map(|_| world.spawn(Transform::IDENTITY).id());
        let inverse = hiker
            .rest
            .map(|p| Mat4::from_translation(-Vec3::from_array(p)));
        let inverse_bindposes = world
            .resource_mut::<Assets<SkinnedMeshInverseBindposes>>()
            .add(inverse.to_vec());
        let mesh = world
            .resource_mut::<Assets<Mesh>>()
            .add(Suit::sew(&hiker, pattern.colour).mesh());
        let material = world
            .resource_mut::<Assets<StandardMaterial>>()
            .add(style::material([1.; 3], pattern.roughness));
        let mesh = world
            .spawn((
                Mesh3d(mesh),
                MeshMaterial3d(material),
                SkinnedMesh {
                    inverse_bindposes,
                    joints: joints.to_vec(),
                },
                DynamicSkinnedMeshBounds,
            ))
            .id();
        Self {
            pattern,
            mesh,
            joints,
        }
    }

    fn remove(&self, world: &mut World) {
        world.despawn(self.mesh);
        for id in self.joints {
            world.despawn(id);
        }
    }
}

#[derive(Default)]
pub(super) struct Layer(BTreeMap<u64, Figure>);
impl Layer {
    /// Returns only body IDs currently drawn by a skin. A missing limb
    /// on a partial frame falls back to drawing the available colliders.
    pub(super) fn draw(
        &mut self,
        world: &mut World,
        bodies: &[BodyState],
        looks: &Looks<'_>,
    ) -> BTreeSet<u64> {
        let mut covered = BTreeSet::new();
        let mut patterns = BTreeMap::new();
        for (&id, &hiker) in looks.skins.into_iter().flatten() {
            let indices = hiker
                .parts
                .map(|part| bodies.binary_search_by_key(&part, |b| b.id));
            if indices.iter().any(|i| i.is_err()) {
                continue;
            }
            let colour = looks
                .colours
                .get(&id)
                .copied()
                .unwrap_or([0.96, 0.32, 0.11]);
            let roughness = looks
                .roughness
                .and_then(|m| m.get(&id))
                .copied()
                .unwrap_or(style::DEFAULT_ROUGHNESS);
            patterns.insert(
                id,
                (
                    Pattern {
                        hiker,
                        colour,
                        roughness,
                    },
                    indices,
                ),
            );
        }
        self.0.retain(|id, f| {
            if patterns.get(id).is_some_and(|(p, _)| *p == f.pattern) {
                return true;
            }
            f.remove(world);
            false
        });
        for (id, (p, indices)) in patterns {
            let f = self.0.entry(id).or_insert_with(|| Figure::new(world, p));
            for (bone, i) in f.joints.into_iter().zip(indices) {
                let body = &bodies[i.expect("all parts present")];
                *world.get_mut::<Transform>(bone).unwrap() = Transform {
                    translation: Vec3::from_array(body.position),
                    rotation: Quat::from_array(body.rotation),
                    scale: Vec3::ONE,
                };
                covered.insert(body.id);
            }
        }
        covered
    }
}

#[test]
fn every_bone_follows_the_correct_body_and_reloading_drops_the_old_mesh() {
    let mut scene = store::load(std::path::Path::new("../../games/sundae/game.world")).unwrap();
    let mut stage = World::new();
    stage.init_resource::<Assets<Mesh>>();
    stage.init_resource::<Assets<StandardMaterial>>();
    stage.init_resource::<Assets<SkinnedMeshInverseBindposes>>();
    let mut layer = Layer::default();
    let mut bodies = kernel::Kernel::new(&scene.scene).bodies();
    for frame in 0..3 {
        // Distinct positions AND rotations for each part in every frame.
        // Use detached copies, never a command to the character.
        for b in &mut bodies {
            let i = b.id as f32 * 0.0007 + frame as f32;
            b.position = [i, -i, i * 3.];
            b.rotation = Quat::from_rotation_x(i).to_array();
        }
        let covered = layer.draw(&mut stage, &bodies, &Looks::from(&scene));
        assert_eq!(covered.len(), 52);
        assert_eq!(layer.0.len(), 4);
        for (&chest, h) in &scene.skins {
            let figure = &layer.0[&chest];
            let skin = stage.get::<SkinnedMesh>(figure.mesh).unwrap();
            let bind = stage
                .resource::<Assets<SkinnedMeshInverseBindposes>>()
                .get(&skin.inverse_bindposes)
                .unwrap();
            for (i, &id) in h.parts.iter().enumerate() {
                assert!(covered.contains(&id));
                let b = bodies.iter().find(|b| b.id == id).unwrap();
                let t = stage.get::<Transform>(skin.joints[i]).unwrap();
                assert_eq!(t.translation.to_array(), b.position);
                assert_eq!(t.rotation.to_array(), b.rotation);
                assert_eq!(
                    bind[i],
                    Mat4::from_translation(-Vec3::from_array(h.rest[i]))
                );
            }
        }
    }
    let old = layer.0[&1010].mesh;
    let other = layer.0[&2010].mesh;
    scene.colours.insert(1010, [0., 1., 0.]);
    layer.draw(&mut stage, &bodies, &Looks::from(&scene));
    assert!(stage.get::<SkinnedMesh>(old).is_none());
    assert_eq!(layer.0[&2010].mesh, other);
    let joints = layer.0[&1010].joints;
    scene.skins.remove(&1010);
    let covered = layer.draw(&mut stage, &bodies, &Looks::from(&scene));
    assert_eq!(covered.len(), 39);
    assert!(!covered.contains(&1010));
    assert!(
        joints
            .iter()
            .all(|&id| stage.get::<Transform>(id).is_none())
    );
}
