//! Read-only surface queries against the same colliders as the next physics step.
//! Reuse the poses already read by the rules. Only construct Avian geometry
//! for the requested pair or shapes near the segment being tested.
#[path = "proximity.rs"]
mod proximity;
pub use proximity::Proximity;

use super::collider;
use crate::{BodyState, Kernel, Result, Shape};
use bevy::prelude::{Quat, Vec3};

/// The colliders and their poses at one instant.
pub struct Surfaces {
    poses: Vec<BodyState>,
    shapes: Vec<Option<Shape>>,
}

/// The closest solid surface along a segment. A start inside the solid
/// reports zero distance and a zero normal.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct RayHit {
    pub id: u64,
    pub distance: f32,
    pub point: [f32; 3],
    pub normal: [f32; 3],
}

impl BodyState {
    /// Convert a point in the body's local coordinates to world metres.
    pub fn world_point(&self, local: [f32; 3]) -> [f32; 3] {
        let offset = Quat::from_array(self.rotation).mul_vec3(Vec3::from_array(local));
        (Vec3::from_array(self.position) + offset).to_array()
    }
}

impl Kernel {
    /// Snapshot current collider poses. Edits applied after this call first
    /// appear in a later snapshot, just as they do for the rules' body data.
    pub fn surfaces(&mut self) -> Surfaces {
        let poses = self.bodies();
        debug_assert!(
            poses
                .iter()
                .map(|p| p.id)
                .eq(self.structure().bodies.iter().map(|b| b.id))
        );
        let shapes = self
            .structure()
            .bodies
            .iter()
            .map(|b| b.collision.then_some(b.shape))
            .collect();
        Surfaces { poses, shapes }
    }
}

impl Surfaces {
    /// Poses in stable-ID order, including scenery without a collider.
    pub fn bodies(&self) -> &[BodyState] {
        &self.poses
    }

    /// Test a closed segment. Ties go to the smaller stable ID. IDs in
    /// `ignore` can include the querying body and its other moving parts.
    pub fn raycast(&self, from: [f32; 3], to: [f32; 3], ignore: &[u64]) -> Result<Option<RayHit>> {
        let start = Vec3::from_array(from);
        let end = Vec3::from_array(to);
        let offset = end - start;
        let length = offset.length();
        let direction = offset
            .try_normalize()
            .ok_or("raycast needs distinct finite endpoints")?;
        let mut hit = None;
        let mut limit = length;
        let low = start.min(end);
        let high = start.max(end);
        for (s, shape) in self.poses.iter().zip(&self.shapes) {
            let Some(shape) = *shape else {
                continue;
            };
            // A conservative extent on any world axis, independent of rotation.
            // Avoid allocating a collider for distant surfaces. Only Avian
            // determines the actual hit, including slopes and rounded ends.
            let extent = match shape {
                Shape::Ball(r) => r,
                Shape::Box([x, y, z]) => (x + y + z) * 0.5,
                Shape::Capsule { radius, length } => radius + length * 0.5,
            };
            let centre = Vec3::from_array(s.position);
            // Pad for roundoff in the pose and endpoints. This never
            // extends the actual segment sent to the collider.
            if (low - centre).max(centre - high).max_element() > extent * 1.001
                || ignore.contains(&s.id)
            {
                continue;
            }
            if let Some((distance, normal)) = collider(shape).cast_ray(
                centre,
                Quat::from_array(s.rotation),
                start,
                direction,
                limit,
                true,
            ) && (hit.is_none() || distance < limit)
            {
                hit = Some(RayHit {
                    id: s.id,
                    distance,
                    point: (start + direction * distance).to_array(),
                    normal: if distance == 0. {
                        [0.; 3]
                    } else {
                        normal.to_array()
                    },
                });
                if distance == 0. {
                    break;
                }
                limit = distance;
            }
        }
        Ok(hit)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{Scene, StableId};
    use avian3d::prelude::{Collider, Position, Rotation};

    #[test]
    fn segment_bounds_keep_the_nearest_hit_on_the_simulated_colliders() {
        let scene = Scene::parse(
            "gravity 0 0 0
            body 1 static box 20 1 4 at 0 -0.5 0
            body 3 static ball 2 at 0 7 0 collision off
            body 5 dynamic ball 1 at 0 2 0
            body 7 static capsule 0.6 3 at -4 3 0 rot 0 0 0.70710677 0.70710677
            body 9 static box 3 0.4 2 at 4 3 0 rot 0 0 0.25881904 0.9659258",
        )
        .unwrap();
        let mut kernel = Kernel::new(&scene);
        let frame = kernel.surfaces();
        let world = kernel.app.world_mut();
        let mut physical = world.query::<(&StableId, &Position, &Rotation, &Collider)>();
        let mut counts = [0; 10];
        for i in -32..=32 {
            for j in -8..=8 {
                let start = Vec3::new(i as f32 * 0.2, 8., j as f32 * 0.25);
                let end = Vec3::new(start.x + start.z * 0.35, -1., start.z);
                let delta = end - start;
                let expected = physical
                    .iter(world)
                    .filter_map(|(id, p, q, c)| {
                        let (distance, normal) =
                            c.cast_ray(p.0, q.0, start, delta.normalize(), delta.length(), true)?;
                        Some((id.0, distance, normal.to_array()))
                    })
                    .min_by(|a, b| a.1.total_cmp(&b.1).then(a.0.cmp(&b.0)));
                let actual = frame
                    .raycast(start.to_array(), end.to_array(), &[])
                    .unwrap()
                    .map(|hit| (hit.id, hit.distance, hit.normal));
                assert_eq!(actual, expected, "segment {start:?} to {end:?}");
                counts[actual.map_or(0, |h| h.0 as usize)] += 1;
            }
        }
        for id in [1, 5, 7, 9] {
            assert!(counts[id] > 10, "insufficient coverage for body {id}");
        }
        assert_eq!(counts[3], 0);
    }
}
