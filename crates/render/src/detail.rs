//! Screen size selects the level independently for each instance.
//! Keep both handles alive. A switch rewrites only the Mesh3d component.
use crate::{Model, Renderer, model_mesh};
use bevy::prelude::*;
use std::collections::BTreeMap;

/// Rigid model usage before frustum culling. Counts come from the actual
/// triangle lists, once per instance. Shadow passes do not add geometry.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct ModelLevel {
    pub body: u64,
    pub original: usize,
    pub selected: usize,
    pub reduced: bool,
}

impl Renderer {
    /// Geometry of models that opted into a second level, for the last
    /// placement. A visibility test still needs the actual picture.
    pub fn model_levels(&self) -> Vec<ModelLevel> {
        let mut usage = self.stage.detail.usage(self.app.world());
        usage.extend(self.stage.mounts.detail.usage(self.app.world()));
        usage.sort_by_key(|row| row.body);
        usage
    }
}

#[derive(Clone)]
struct Pair {
    original: Handle<Mesh>,
    reduced: Handle<Mesh>,
    bounds: [Vec3; 8],
    pixels: u32,
}

impl Pair {
    fn choose(&self, camera: &Transform, body: &Transform, focal: f32, near: f32) -> &Handle<Mesh> {
        if use_reduced(&self.bounds, self.pixels, camera, body, focal, near) {
            &self.reduced
        } else {
            &self.original
        }
    }
}

pub(super) fn corners(model: &Model) -> [Vec3; 8] {
    let (lo, hi) = model.bounds();
    std::array::from_fn(|i| {
        Vec3::from_array(std::array::from_fn(|axis| {
            if i & (1 << axis) == 0 {
                lo[axis]
            } else {
                hi[axis]
            }
        }))
    })
}

pub(super) fn use_reduced(
    bounds: &[Vec3; 8],
    pixels: u32,
    camera: &Transform,
    body: &Transform,
    focal: f32,
    near: f32,
) -> bool {
    if focal <= 0. {
        return false;
    }
    let inverse = camera.rotation.inverse();
    let rotation = inverse * body.rotation;
    let delta = inverse * (body.translation - camera.translation);
    let mut min = Vec2::splat(f32::INFINITY);
    let mut max = -min;
    for &point in bounds {
        let v = delta + rotation * (point * body.scale);
        if -v.z <= near {
            return false;
        }
        let projected = v.truncate() * (focal / -v.z);
        min = min.min(projected);
        max = max.max(projected);
    }
    (max - min).max_element() < pixels as f32
}

#[derive(Default)]
pub(super) struct Layer {
    entries: BTreeMap<u64, (Entity, Pair)>,
    pub height: u32,
}

impl Layer {
    pub fn remove(&mut self, id: u64) {
        self.entries.remove(&id);
    }

    pub fn install(&mut self, world: &mut World, id: u64, entity: Entity, model: &Model) {
        let Some(detail) = &model.detail else { return };
        let original = world.get::<Mesh3d>(entity).unwrap().0.clone();
        let pair = self
            .entries
            .values()
            .find(|(_, p)| p.original == original)
            .map(|(_, p)| p.clone())
            .unwrap_or_else(|| {
                let mesh = model_mesh(&detail.reduced);
                let reduced = world.resource_mut::<Assets<Mesh>>().add(mesh);
                let bounds = corners(model);
                Pair {
                    original,
                    reduced,
                    bounds,
                    pixels: detail.pixels,
                }
            });
        self.entries.insert(id, (entity, pair));
    }

    pub fn apply(&self, world: &mut World, camera: Entity) {
        if self.entries.is_empty() {
            return;
        }
        let transform = *world.get::<Transform>(camera).unwrap();
        let Projection::Perspective(lens) = world.get::<Projection>(camera).unwrap() else {
            unreachable!("the stage uses a perspective camera")
        };
        let focal = self.height as f32 * 0.5 / (lens.fov * 0.5).tan();
        let near = lens.near;
        for (entity, pair) in self.entries.values() {
            let body = world.get::<Transform>(*entity).unwrap();
            let wanted = pair.choose(&transform, body, focal, near);
            let mut mesh = world.get_mut::<Mesh3d>(*entity).unwrap();
            if mesh.0 != *wanted {
                mesh.0 = wanted.clone();
            }
        }
    }

    fn usage(&self, world: &World) -> Vec<ModelLevel> {
        let meshes = world.resource::<Assets<Mesh>>();
        let count = |handle: &Handle<Mesh>| {
            meshes
                .get(handle)
                .expect("retained mesh")
                .indices()
                .unwrap()
                .len()
                / 3
        };
        self.entries
            .iter()
            .map(|(&body, (entity, pair))| {
                let actual = &world.get::<Mesh3d>(*entity).unwrap().0;
                ModelLevel {
                    body,
                    original: count(&pair.original),
                    selected: count(actual),
                    reduced: *actual == pair.reduced,
                }
            })
            .collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Stage, View};
    use std::sync::Arc;
    use store::model::Detail;

    fn patch(seed: u64) -> Model {
        // A flat pair of triangles and a coarser triangle spanning the same bounds.
        let mut mesh = Model {
            revision: seed,
            positions: vec![[-1., -1., 0.], [1., -1., 0.], [1., 1., 0.], [-1., 1., 0.]],
            indices: vec![0, 1, 2, 0, 2, 3],
            normals: vec![[0., 0., 1.]; 4],
            uvs: vec![[0., 0.], [1., 0.], [1., 1.], [0., 1.]],
            tangents: vec![[1., 0., 0., 1.]; 4],
            ..Default::default()
        };
        let mut reduced = mesh.clone();
        reduced.indices.truncate(3);
        mesh.detail = Some(Box::new(Detail {
            pixels: 100,
            reduced,
        }));
        mesh
    }

    #[test]
    fn twenty_changes_to_distance_lens_resolution_and_identity() {
        let mut w = World::new();
        w.init_resource::<Assets<Mesh>>();
        w.init_resource::<Assets<StandardMaterial>>();
        w.init_resource::<Assets<Image>>();
        let mut stage = Stage::new(&mut w, None);
        for seed in 1..=20 {
            let model = Arc::new(patch(seed));
            let x = (seed as f32 - 10.) * 0.07;
            let near = 4. + (seed % 7) as f32 * 0.31;
            let far = 17. + (seed % 5) as f32 * 0.25;
            let mut s = store::World::of(
                kernel::Scene::parse(&format!(
                    "body 1 static ball 1 at {x} 0 -{near}\nbody 2 static ball 1 at 0 0 -{far}\n"
                ))
                .unwrap(),
            );
            s.models.insert(1, model.clone());
            s.models.insert(2, model);
            let mut bodies = kernel::Kernel::new(&s.scene).bodies();
            let show = |stage: &mut Stage,
                        w: &mut World,
                        s: &store::World,
                        bodies: &[kernel::BodyState],
                        height,
                        fov| {
                stage.detail.height = height;
                let camera = View {
                    id: 3,
                    position: [0.; 3],
                    target: [0., 0., -1.],
                    fov,
                };
                stage.place(w, &s.scene, bodies, &camera, s.into());
                stage
                    .detail
                    .usage(w)
                    .into_iter()
                    .map(|rec| {
                        assert_eq!(rec.original, 2);
                        assert_eq!(rec.reduced, rec.selected == 1);
                        rec.selected
                    })
                    .collect::<Vec<_>>()
            };
            assert_eq!(show(&mut stage, &mut w, &s, &bodies, 1080, 90.), [2, 1]);
            let ids = stage.drawn.clone();
            let low = &stage.detail.entries[&1].1.reduced;
            assert_eq!(low, &stage.detail.entries[&2].1.reduced);
            let mesh = w.resource::<Assets<Mesh>>().get(low).unwrap();
            assert!(mesh.attribute(Mesh::ATTRIBUTE_TANGENT).is_some());
            assert!(mesh.attribute(Mesh::ATTRIBUTE_UV_0).is_some());
            assert_eq!(show(&mut stage, &mut w, &s, &bodies, 1080, 32.), [2, 2]);
            assert_eq!(show(&mut stage, &mut w, &s, &bodies, 240, 90.), [1, 1]);
            assert_eq!(show(&mut stage, &mut w, &s, &bodies, 0, 90.), [2, 2]);
            assert_eq!(show(&mut stage, &mut w, &s, &bodies, 1080, 90.), [2, 1]);
            bodies[1].position[2] = -0.02;
            assert_eq!(show(&mut stage, &mut w, &s, &bodies, 1, 90.), [1, 2]);
            bodies[1].position[2] = 3.;
            assert_eq!(show(&mut stage, &mut w, &s, &bodies, 1080, 90.), [2, 2]);
            assert!(stage.drawn == ids);
            s.models.remove(&1);
            assert_eq!(show(&mut stage, &mut w, &s, &bodies, 1080, 90.), [2]);
            let empty =
                store::World::of(kernel::Scene::parse("body 8 static ball 1 at 1 1 1\n").unwrap());
            let one = kernel::Kernel::new(&empty.scene).bodies();
            assert!(show(&mut stage, &mut w, &empty, &one, 1080, 90.).is_empty());
        }
    }
}
