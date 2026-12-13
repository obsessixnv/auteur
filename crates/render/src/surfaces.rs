//! Build identical primitives and paint just once per batch of new bodies.
//! The stage retains no pointers to removed assets across frames.
use super::{Drawn, Model, Shape, model_mesh, style};
use bevy::prelude::*;
use std::collections::BTreeMap;

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum Geometry {
    Box([u32; 3]),
    Ball(u32),
    Capsule(u32, u32),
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

#[derive(Default)]
pub(super) struct Batch {
    meshes: BTreeMap<Geometry, Handle<Mesh>>,
    finishes: BTreeMap<[u32; 4], Handle<StandardMaterial>>,
}

impl Batch {
    pub fn spawn(
        &mut self,
        world: &mut World,
        drawn: Drawn,
        model: Option<&Model>,
        transform: Transform,
    ) -> Entity {
        let mesh = if let Some(model) = model {
            world.resource_mut::<Assets<Mesh>>().add(model_mesh(model))
        } else {
            self.meshes
                .entry(drawn.shape.into())
                .or_insert_with(|| {
                    let mesh: Mesh = match drawn.shape {
                        Shape::Box([x, y, z]) => Cuboid::new(x, y, z).into(),
                        Shape::Ball(r) => Sphere::new(r).mesh().uv(32, 18),
                        Shape::Capsule { radius, length } => Capsule3d::new(radius, length).into(),
                    };
                    world.resource_mut::<Assets<Mesh>>().add(mesh)
                })
                .clone()
        };
        let [r, g, b] = drawn.colour;
        let key = [r, g, b, drawn.roughness].map(f32::to_bits);
        let material = self
            .finishes
            .entry(key)
            .or_insert_with(|| {
                world
                    .resource_mut::<Assets<StandardMaterial>>()
                    .add(style::material(drawn.colour, drawn.roughness))
            })
            .clone();
        world
            .spawn((Mesh3d(mesh), MeshMaterial3d(material), transform))
            .id()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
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
        };
        let make = |batch: &mut Batch, w: &mut World, d| {
            let e = batch.spawn(w, d, None, Transform::IDENTITY);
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
