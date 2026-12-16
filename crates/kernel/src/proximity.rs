//! Signed distances between pairs at the start of the tick.
use super::{Surfaces, collider};
use crate::{Result, Shape};
use avian3d::collision::collider::contact_query::{self, ClosestPoints};
use avian3d::prelude::Collider;
use bevy::prelude::{Quat, Vec3};

/// Two surface points and their signed separation at one instant.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Proximity {
    /// Metres between surfaces. Negative means penetration.
    pub distance: f32,
    /// Point on the first body in world metres.
    pub point_a: [f32; 3],
    /// Point on the second body in world metres.
    pub point_b: [f32; 3],
    /// World unit normal from the first body towards the second.
    /// Projecting point_b minus point_a onto this axis gives distance.
    pub normal: [f32; 3],
}

impl Surfaces {
    /// Measure two distinct solids at these poses, independent of the last
    /// physics step's contact graph. A missing or disabled body gives None.
    /// Reversing the IDs swaps the points and reverses the normal, even
    /// when several pairs of points would be equally close.
    pub fn proximity(&self, a: u64, b: u64) -> Result<Option<Proximity>> {
        if a == b {
            return Err("proximity needs two distinct body IDs".into());
        }
        let body = |id| {
            let i = self.poses.binary_search_by_key(&id, |p| p.id).ok()?;
            let s = &self.poses[i];
            Some((
                Vec3::from_array(s.position),
                Quat::from_array(s.rotation),
                self.shapes[i]?,
            ))
        };
        let (Some((p1, r1, s1)), Some((p2, r2, s2))) = (body(a.min(b)), body(a.max(b))) else {
            return Ok(None);
        };
        let d = p2 - p1;
        if !d.length_squared().is_finite() || !r1.is_normalized() || !r2.is_normalized() {
            return Err("invalid proximity poses".into());
        }
        // Keep the calculations near the origin. Offsetting a segment by
        // its radius avoids a poorly conditioned smooth-surface query when
        // two capsule axes cross or their cylindrical sides are tangent.
        let (c1, h1, radius1) = core(s1);
        let (c2, h2, radius2) = core(s2);
        let mut closest = contact_query::closest_points(&c1, Vec3::ZERO, r1, &c2, d, r2, f32::MAX)
            .map_err(|_| "unsupported proximity shapes")?;
        // At long range GJK can finish with a distant corner when the
        // nearest feature is a face. Refine both witnesses by projection.
        if (radius1 == 0. || radius2 == 0.)
            && let ClosestPoints::WithinMargin(u, v) = &mut closest
        {
            for _ in 0..8 {
                let old = (*u, *v);
                *u = c1.project_point(Vec3::ZERO, r1, *v, true).0;
                *v = c2.project_point(d, r2, *u, true).0;
                if (*u, *v) == old {
                    break;
                }
            }
        }
        let (mut x, mut y, mut normal, distance) = match closest {
            ClosestPoints::OutsideMargin => return Err("unresolved proximity query".into()),
            ClosestPoints::WithinMargin(u, v) if u != v || (radius1 > 0. && radius2 > 0.) => {
                let length = u.distance(v);
                let n = if radius1 > 0. && radius2 > 0. && length <= 8. * f32::EPSILON * (h1 + h2) {
                    // A shared point has no unique radial direction. Pick
                    // one perpendicular to both axes, including parallel axes.
                    let s = r1 * Vec3::Y;
                    let t = r2 * Vec3::Y;
                    if h1 == 0. && h2 == 0. {
                        Vec3::X
                    } else if h1 == 0. {
                        t.any_orthonormal_vector()
                    } else if h2 == 0. {
                        s.any_orthonormal_vector()
                    } else {
                        s.cross(t)
                            .try_normalize()
                            .unwrap_or_else(|| s.any_orthonormal_vector())
                    }
                } else {
                    (v - u) / length
                };
                (
                    u + n * radius1,
                    v - n * radius2,
                    n,
                    length - radius1 - radius2,
                )
            }
            _ => match (s1, s2) {
                (Shape::Box(size), _) if radius2 > 0. => {
                    let (u, n, dist) = inside_box(size, r1, d, r2 * Vec3::Y * h2, radius2);
                    (u, u + n * dist, n, dist)
                }
                (_, Shape::Box(size)) if radius1 > 0. => {
                    let (v, n, dist) = inside_box(size, r2, -d, r1 * Vec3::Y * h1, radius1);
                    (d + v + n * dist, d + v, -n, dist)
                }
                _ => {
                    // The fresh manifold's point is the midpoint between
                    // the surfaces. No cached impulses or anchors are read.
                    let mut manifolds = Vec::new();
                    contact_query::contact_manifolds(
                        &c1,
                        Vec3::ZERO,
                        r1,
                        &c2,
                        d,
                        r2,
                        f32::EPSILON,
                        &mut manifolds,
                    );
                    let (point, n) = manifolds
                        .iter()
                        .filter_map(|m| Some((m.find_deepest_contact()?, m.normal)))
                        .max_by(|a, b| a.0.penetration.total_cmp(&b.0.penetration))
                        .ok_or("proximity could not resolve the contact")?;
                    let half = n * (point.penetration * 0.5);
                    (
                        point.point + half,
                        point.point - half,
                        n,
                        -point.penetration,
                    )
                }
            },
        };
        x += p1;
        y += p1;
        if !distance.is_finite() || !x.is_finite() || !y.is_finite() || !normal.is_normalized() {
            return Err("invalid proximity geometry".into());
        }
        if a > b {
            std::mem::swap(&mut x, &mut y);
            normal = -normal;
        }
        Ok(Some(Proximity {
            distance,
            point_a: x.to_array(),
            point_b: y.to_array(),
            normal: normal.to_array(),
        }))
    }
}

fn core(shape: Shape) -> (Collider, f32, f32) {
    let (h, r) = match shape {
        Shape::Ball(r) => (0., r),
        Shape::Capsule { radius, length } => (length * 0.5, radius),
        Shape::Box(_) => return (collider(shape), 0., 0.),
    };
    (Collider::segment(-Vec3::Y * h, Vec3::Y * h), h, r)
}

// A sphere centre or capsule axis intersects the box. Work in box
// coordinates. A separating axis can be a face normal or perpendicular to
// both the segment and a box edge. Move the axis to the closest such face,
// clip it to the box there, then restore the radius and original position.
fn inside_box(
    size: [f32; 3],
    rot: Quat,
    offset: Vec3,
    axis: Vec3,
    radius: f32,
) -> (Vec3, Vec3, f32) {
    let half = Vec3::from_array(size) * 0.5;
    let centre = rot.inverse() * offset;
    let v = rot.inverse() * axis;
    let (mut depth, mut n) = (f32::INFINITY, Vec3::ZERO);
    for edge in Vec3::AXES {
        for dir in [edge, edge.cross(v)] {
            let Some(dir) = dir.try_normalize() else {
                continue;
            };
            let side = dir.dot(centre);
            let d = half.dot(dir.abs()) + v.dot(dir).abs() - side.abs();
            if d < depth {
                depth = d;
                n = if side < 0. { -dir } else { dir };
            }
        }
    }
    let shifted = centre + n * depth;
    let (mut lo, mut hi) = (-1f32, 1f32);
    for i in 0..3 {
        if v[i].abs() > 8. * f32::EPSILON * v.length() {
            let a = (-half[i] - shifted[i]) / v[i];
            let b = (half[i] - shifted[i]) / v[i];
            lo = lo.max(a.min(b));
            hi = hi.min(a.max(b));
        }
    }
    let point = (shifted + v * ((lo + hi) * 0.5)).clamp(-half, half);
    (rot * point, rot * n, -depth - radius)
}
