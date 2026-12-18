//! Direct skinning. Joint transforms come from the displayed body states.
//! No animation history, rest skeleton fitting or pose solver lives here.
use crate::{Drawn, Looks, model_mesh, surfaces::Batch};
use bevy::{
    camera::visibility::DynamicSkinnedMeshBounds,
    mesh::{
        VertexAttributeValues,
        skinning::{SkinnedMesh, SkinnedMeshInverseBindposes},
    },
    prelude::*,
};
use kernel::{BodyState, Shape};
use std::collections::{BTreeMap, BTreeSet};
use store::skin::Deform;

#[derive(Default)]
pub(super) struct Layer(BTreeMap<u64, Instance>);

struct Instance {
    appearance: Drawn,
    entity: Entity,
    nodes: Vec<Entity>,
}

type Geometry = (Handle<Mesh>, Handle<SkinnedMeshInverseBindposes>);

fn geometry(world: &mut World, binding: &Deform) -> Geometry {
    let source = &binding.asset;
    let mesh = model_mesh(&source.mesh)
        .with_inserted_attribute(
            Mesh::ATTRIBUTE_JOINT_INDEX,
            VertexAttributeValues::Uint16x4(source.joints.clone()),
        )
        .with_inserted_attribute(Mesh::ATTRIBUTE_JOINT_WEIGHT, source.weights.clone())
        .with_generated_skinned_mesh_bounds()
        .expect("validated skin attributes");
    let inverse: Vec<_> = source.inverse.iter().map(Mat4::from_cols_array).collect();
    (
        world.resource_mut::<Assets<Mesh>>().add(mesh),
        world
            .resource_mut::<Assets<SkinnedMeshInverseBindposes>>()
            .add(inverse),
    )
}

impl Instance {
    fn new(
        world: &mut World,
        binding: &Deform,
        appearance: Drawn,
        batch: &mut Batch,
        shared: &mut BTreeMap<u64, Geometry>,
    ) -> Self {
        let model = &binding.asset.mesh;
        let (mesh, inverse_bindposes) = shared
            .entry(model.revision)
            .or_insert_with(|| geometry(world, binding))
            .clone();
        let material = batch.material(world, appearance, Some(model));
        let nodes: Vec<_> = binding
            .parts
            .iter()
            .map(|_| world.spawn(Transform::IDENTITY).id())
            .collect();
        let entity = world
            .spawn((
                Mesh3d(mesh),
                MeshMaterial3d(material),
                SkinnedMesh {
                    inverse_bindposes,
                    joints: nodes.clone(),
                },
                DynamicSkinnedMeshBounds,
            ))
            .id();
        Self {
            appearance,
            entity,
            nodes,
        }
    }

    fn remove(&self, world: &mut World) {
        world.despawn(self.entity);
        for id in &self.nodes {
            world.despawn(*id);
        }
    }
}

impl Layer {
    pub(super) fn draw(
        &mut self,
        world: &mut World,
        bodies: &[BodyState],
        looks: &Looks<'_>,
        deferred: bool,
        batch: &mut Batch,
        covered: &mut BTreeSet<u64>,
    ) {
        let mut current = BTreeMap::new();
        for (&id, binding) in looks.deforms.into_iter().flatten() {
            // A partial frame can be missing a joint. In that case show
            // the remaining primitive bodies and drop the stale mesh.
            let parts: Option<Vec<_>> = binding
                .parts
                .iter()
                .map(|part| {
                    bodies
                        .binary_search_by_key(part, |b| b.id)
                        .ok()
                        .map(|i| &bodies[i])
                })
                .collect();
            let Some(parts) = parts else { continue };
            let appearance = Drawn {
                shape: Shape::Box([1.; 3]),
                colour: looks.colours.get(&id).copied().unwrap_or([1.; 3]),
                roughness: looks
                    .roughness
                    .and_then(|m| m.get(&id))
                    .copied()
                    .unwrap_or(1.),
                model: Some(binding.asset.mesh.revision),
                deferred,
                appearance: default(),
                fade_owner: None,
                dithered: false,
            };
            current.insert(id, (binding, appearance, parts));
        }
        self.0.retain(|id, item| {
            if current
                .get(id)
                .is_some_and(|(_, a, _)| *a == item.appearance)
            {
                return true;
            }
            item.remove(world);
            false
        });
        let mut shared = BTreeMap::new();
        for (id, (binding, appearance, parts)) in current {
            let item = self
                .0
                .entry(id)
                .or_insert_with(|| Instance::new(world, binding, appearance, batch, &mut shared));
            for (&node, state) in item.nodes.iter().zip(parts) {
                world
                    .get_mut::<Transform>(node)
                    .unwrap()
                    .set_if_neq(Transform {
                        translation: Vec3::from_array(state.position),
                        rotation: Quat::from_array(state.rotation),
                        scale: Vec3::ONE,
                    });
                covered.insert(state.id);
            }
        }
    }
}
