//! Find narrow, sheltered joints on a rigid assembly before the artist applies
//! pigment. Sample real triangles across material boundaries and UV seams.
use super::tree::{Face, Tree};
use bevy::math::{Vec2, Vec3};
use kernel::Result;
use std::thread;

pub const MAX_VERTICES: usize = 2_000_000;
pub const MAX_TRIANGLES: usize = 2_000_000;

/// The first `receivers` corners get samples. All faces can block them. An
/// unblocked hemisphere returns zero. A lid right over a point approaches one.
pub fn measure(
    corners: &[[f32; 6]],
    indices: &[[u32; 3]],
    receivers: usize,
    radius: f32,
    samples: usize,
    jobs: usize,
) -> Result<Vec<f32>> {
    if !(1..=MAX_VERTICES).contains(&corners.len())
        || !(1..=MAX_TRIANGLES).contains(&indices.len())
        || !(1..=corners.len()).contains(&receivers)
    {
        return Err("invalid recess vertex, triangle or receiver count".into());
    }
    if !(0.005..=2.).contains(&radius)
        || !(8..=256).contains(&samples)
        || !(1..=32).contains(&jobs)
        || receivers * samples > 128_000_000
    {
        return Err("recess needs a radius of 0.005 to 2 metres, 8 to 256 samples, 1 to 32 jobs and at most 128 million rays".into());
    }
    for &[x, y, z, a, b, c] in corners {
        let p = Vec3::new(x, y, z);
        let n = Vec3::new(a, b, c);
        if !p.is_finite()
            || p.abs().max_element() > 10000.
            || !(0.999..=1.001).contains(&n.length_squared())
        {
            return Err(
                "recess needs finite local positions within 10000 m and unit normals".into(),
            );
        }
    }
    let mut faces = Vec::with_capacity(indices.len());
    for (serial, triangle) in indices.iter().enumerate() {
        if triangle.iter().any(|&v| v as usize >= corners.len()) {
            return Err("recess triangle index out of bounds".into());
        }
        let points = triangle.map(|index| {
            let [x, y, z, ..] = corners[index as usize];
            Vec3::new(x, y, z)
        });
        faces.push(
            Face::new(points, [Vec2::ZERO; 3], 0, serial as u32)
                .ok_or("recess triangle has no area")?,
        );
    }
    let tree = Tree::new(faces);
    // Equal-area spiral on the unit disk projected up to the hemisphere.
    // The projected area already includes the cosine weight.
    let turns: Vec<_> = (0..samples)
        .map(|i| {
            let r2 = (i as f32 + 0.5) / samples as f32;
            let (s, c) = (i as f32 * 2.399_963_1).sin_cos();
            (c * r2.sqrt(), s * r2.sqrt(), (1. - r2).sqrt())
        })
        .collect();
    let at = |[x, y, z, a, b, c]: [f32; 6]| {
        // Canonicalise negative zero so mirrored UV seams choose the same basis.
        let normal = Vec3::new(a, b, c + 0.).normalize();
        let (u, v) = normal.any_orthonormal_pair();
        let origin = Vec3::new(x, y, z) + normal * (radius * 0.012).clamp(0.0002, 0.001);
        let mut sum = 0.;
        for &(du, dv, dn) in &turns {
            let direction = u * du + v * dv + normal * dn;
            if let Some(distance) = tree.distance(origin, direction, radius) {
                let t = 1. - distance / radius;
                sum += t * t * (3. - 2. * t);
            }
        }
        (sum / samples as f32).clamp(0., 1.)
    };
    let mut output = vec![0.; receivers];
    // No reduction across workers. An individual corner always sees the same
    // directions in the same order, independent of subdivision into batches.
    let span = receivers.div_ceil(jobs);
    thread::scope(|scope| {
        for (src, dst) in corners[..receivers]
            .chunks(span)
            .zip(output.chunks_mut(span))
        {
            let at = &at;
            scope.spawn(move || {
                for (vertex, slot) in src.iter().zip(dst) {
                    *slot = at(*vertex);
                }
            });
        }
    });
    Ok(output)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn canopy() -> [[f32; 6]; 7] {
        [
            [0., 0., 0., 0., 1., 0.],
            [0., 0., 0., 0., 1., -0.],
            [0., 0., 0., 0., -1., 0.],
            [0., -0.04, 0., 0., 1., 0.],
            [-1., 0.01, -1., 0., 1., 0.],
            [1., 0.01, -1., 0., 1., 0.],
            [0., 0.01, 1., 0., 1., 0.],
        ]
    }

    #[test]
    fn neighbouring_pieces_occlude_across_seams_without_a_back_facing_stain() {
        let points = canopy();
        let faces = [[4, 5, 6]];
        let closed = measure(&points, &faces, 4, 0.12, 64, 1).unwrap();
        assert_eq!(closed, measure(&points, &faces, 4, 0.12, 64, 3).unwrap());
        assert_eq!(
            closed,
            measure(&points, &[[6, 5, 4]], 4, 0.12, 64, 3).unwrap()
        );
        assert_eq!(closed[0], closed[1]);
        assert!(closed[0] > 0.8);
        assert_eq!(closed[2], 0.);
        assert!(closed[3] > 0.1 && closed[3] < 0.6);
        assert_eq!(measure(&points, &faces, 4, 0.005, 32, 1).unwrap(), [0.; 4]);
    }

    #[test]
    fn finite_inputs_and_real_triangles_are_required() {
        let points = canopy();
        for tri in [[0, 0, 0], [4, 6, 7], [1, u32::MAX, 0]] {
            assert!(measure(&points, &[tri], 1, 0.1, 32, 1).is_err());
        }
        let faces = [[4, 5, 6]];
        for (count, radius, samples, jobs) in [
            (0, 0.1, 32, 1),
            (8, 0.1, 32, 1),
            (1, f32::NAN, 32, 1),
            (1, 0., 32, 1),
            (1, 0.1, usize::MAX, 1),
            (1, 0.1, 32, 0),
        ] {
            assert!(measure(&points, &faces, count, radius, samples, jobs).is_err());
        }
        for (index, value) in [(0, f32::INFINITY), (1, f32::NAN), (5, 0.5), (4, 0.)] {
            let mut bad = points;
            bad[0][index] = value;
            assert!(measure(&bad, &faces, 1, 0.1, 32, 1).is_err());
        }
    }
}
