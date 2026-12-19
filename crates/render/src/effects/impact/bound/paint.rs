//! Clip once in the bind pose. During playback only the source corners
//! move. Interpolating skin weights on each new polygon vertex instead
//! would curve flat triangles and let a wet highlight leave the surface.
use super::{EDGE, Surface};
use crate::effects::impact::{
    atlas,
    deposits::{CONTACT_FACES, Film, MAX_VERTICES, Polygon, Stroke},
    mesh::Batch,
};
use bevy::prelude::{Mat3, Vec3};
use std::collections::{BTreeMap, BTreeSet, VecDeque};

struct Piece {
    vertices: [u32; 3],
    // Coordinates in a unit cube aligned with the incoming stroke.
    points: Vec<Vec3>,
    // Map that cube to weights of the second and third source corners.
    origin: Vec3,
    axes: Mat3,
}

struct Corner {
    vertex: u32,
    posed: (Vec3, Vec3),
}

pub(in crate::effects::impact) struct Paint {
    tile: usize,
    film: Film,
    corners: Vec<Corner>,
    pieces: Vec<Piece>,
}

// On a tight bend the depth plane can cross the interior of a brush,
// leaving a straight line down a sleeve. Ease the impression back to
// its empty outer edge as the surface curls away from the contact plane.
fn texture(tile: usize, q: Vec3, spread: f32) -> [f32; 2] {
    let rim = q.x.abs().max(q.y.abs());
    let t = ((q.z.abs() - 0.32) / 0.64).clamp(0., 1.);
    let scale = (spread + (rim - spread) * t * t * (3. - 2. * t)).max(rim);
    if scale > 1e-6 {
        atlas::uv(tile, q.x / scale, q.y / scale)
    } else {
        atlas::uv(tile, 1., 1.)
    }
}

impl Surface {
    pub fn paint(&self, point: Vec3, velocity: Vec3, radius: f32, seed: u32) -> Option<Paint> {
        let (first, p) = self.anchor(point, velocity)?;
        let n = self.face(first).normal();
        let stroke = Stroke::new(p, n, velocity, radius, seed);
        let u = stroke.half[0] * stroke.along;
        let v = stroke.half[1] * n.cross(stroke.along);
        let axes = Mat3::from_cols(u, v, n * (0.012 + stroke.half[1] * 0.045));
        let project = axes.inverse_or_zero();
        let mut pieces = Vec::new();
        let mut corners = Vec::new();
        let mut slots = BTreeMap::new();
        let mut visited = BTreeSet::from([first]);
        let mut queue = VecDeque::from([first]);
        // Walk only correctly joined edges within the brush. Nearby folds,
        // backs of thin sheets and loose accessories are separate surfaces.
        while let Some(id) = queue.pop_front() {
            let face = self.face(id);
            let normal = face.normal();
            if normal.dot(n) < 0.54 {
                continue;
            }
            let mut poly = Polygon::new(&face.0.map(|p| project * (p - stroke.centre)));
            for axis in 0..3 {
                poly.interval(axis, -1., 1.);
            }
            if poly.slice().len() < 3 {
                continue;
            }
            let [a, b, c] = face.0;
            let bary = Mat3::from_cols(b - a, c - a, normal).inverse_or_zero();
            let triangle = &self.triangles[id as usize];
            pieces.push(Piece {
                vertices: triangle.vertices.map(|vertex| {
                    *slots.entry(vertex).or_insert_with(|| {
                        let slot = corners.len() as u32;
                        corners.push(Corner {
                            vertex,
                            posed: (Vec3::ZERO, Vec3::ZERO),
                        });
                        slot
                    })
                }),
                points: poly.slice().to_vec(),
                origin: bary * (stroke.centre - a),
                axes: bary * axes,
            });
            if pieces.len() == CONTACT_FACES {
                break;
            }
            for &next in &triangle.adjacent {
                if next != EDGE && visited.insert(next) {
                    queue.push_back(next);
                }
            }
        }
        (!pieces.is_empty()).then_some(Paint {
            tile: stroke.tile,
            film: Film::new(seed, radius, false),
            corners,
            pieces,
        })
    }

    pub fn draw(&self, paint: &mut Paint, batch: &mut Batch, age: f32, left: f32) {
        if self.palette.len() != self.parts.len() || batch.xyz.len() >= MAX_VERTICES {
            return;
        }
        let finish = paint.film.finish(age, left);
        let (_, spread) = Film::spread(age, left);
        if spread < 0.001 {
            return;
        }
        // Most corners in the middle of a patch belong to six faces.
        // Transform each once per draw. Overwrite all scratch values on
        // every visit, including when a camera repeats the same tick.
        for corner in &mut paint.corners {
            corner.posed = self.vertices[corner.vertex as usize].pose(&self.palette);
        }
        for piece in &paint.pieces {
            let mut clipped;
            let points = if spread < 1. {
                clipped = Polygon::new(&piece.points);
                clipped.interval(0, -spread, spread);
                clipped.interval(1, -spread, spread);
                clipped.slice()
            } else {
                &piece.points
            };
            if points.len() < 3 || batch.xyz.len() + points.len() > MAX_VERTICES {
                continue;
            }
            let [(a, na), (b, nb), (c, nc)] =
                piece.vertices.map(|i| paint.corners[i as usize].posed);
            let (ab, ac) = (b - a, c - a);
            let Some(flat) = ab.cross(ac).try_normalize() else {
                continue;
            };
            let dx = piece.axes.x_axis;
            let along = (ab * dx.x + ac * dx.y).normalize_or(flat.any_orthonormal_vector());
            let base = batch.first();
            for &q in points {
                let w = piece.origin + piece.axes * q;
                let p = a + ab * w.x + ac * w.y;
                let smooth = na + (nb - na) * w.x + (nc - na) * w.y;
                let n = if smooth.dot(flat) > 0.2 {
                    smooth.normalize_or(flat)
                } else {
                    flat
                };
                let t = along
                    .reject_from_normalized(n)
                    .normalize_or(n.any_orthonormal_vector());
                batch.mark(
                    p + n * (0.42 * finish.lift),
                    n,
                    [t.x, t.y, t.z, 1.],
                    finish.colour,
                    texture(paint.tile, q, spread),
                    finish.roughness,
                );
            }
            for i in 1..points.len() as u32 - 1 {
                batch.indices.extend([base, base + i, base + i + 1]);
            }
        }
    }
}
