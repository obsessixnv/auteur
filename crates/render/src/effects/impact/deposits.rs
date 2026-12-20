//! Project a finite, shallow patch onto the triangles that received a drop.
//! Geometry is clipped against all six sides, before drawing any pixels.
use super::{
    atlas,
    mesh::Batch,
    receivers::{Field, Hit},
    sample,
};
use bevy::prelude::Vec3;
use kernel::EffectKind;

const MAX_FACES: usize = 32;
// A direct smear can cross several bands of a weapon or armour inlay.
// Only one patch is emitted per contact, versus many ballistic drops.
pub(super) const CONTACT_FACES: usize = 160;
pub(super) const MAX_VERTICES: usize = 98_304;

pub(super) struct Polygon {
    points: [Vec3; 16],
    count: usize,
}

impl Polygon {
    pub(super) fn new(points: &[Vec3]) -> Self {
        let mut p = Self {
            points: [Vec3::ZERO; 16],
            count: points.len(),
        };
        p.points[..points.len()].copy_from_slice(points);
        p
    }

    pub(super) fn slice(&self) -> &[Vec3] {
        &self.points[..self.count]
    }

    fn plane(&mut self, axis: usize, edge: f32, sign: f32) {
        if self.count < 3 {
            return;
        }
        let mut output = [Vec3::ZERO; 16];
        let mut n = 0;
        let mut a = self.points[self.count - 1];
        let mut da = (edge - a[axis]) * sign;
        for &b in self.slice() {
            let db = (edge - b[axis]) * sign;
            if da * db < 0. {
                output[n] = a.lerp(b, da / (da - db));
                n += 1;
            }
            if db >= 0. {
                output[n] = b;
                n += 1;
            }
            a = b;
            da = db;
        }
        self.points = output;
        self.count = n;
    }

    pub(super) fn interval(&mut self, axis: usize, low: f32, high: f32) {
        self.plane(axis, low, -1.);
        self.plane(axis, high, 1.);
    }
}

// Compare coverage in the two coordinates of the brush. The stain is
// thick along its centre and tapers into scattered beads at the sides.
// Triangulate the convex polygon as in draw(), including clipped quads.
fn coverage(points: &[Vec3]) -> f32 {
    let a = points[0];
    points[1..]
        .windows(2)
        .map(|pair| {
            let b = pair[0];
            let c = pair[1];
            let twice_area = (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
            let middle = (a + b + c) / 3.;
            twice_area.abs() / (1. + middle.x * middle.x + 5. * middle.y * middle.y)
        })
        .sum()
}

struct Piece {
    points: Vec<Vec3>,
    normal: Vec3,
    tangent: [f32; 4],
}

struct Patch {
    centre: Vec3,
    u: Vec3,
    v: Vec3,
    depth: Vec3,
    tile: usize,
    pieces: Vec<Piece>,
}

#[derive(Clone, Copy)]
pub(super) struct Finish {
    pub colour: [f32; 4],
    pub roughness: f32,
    pub lift: f32,
}

impl Patch {
    fn new(
        field: &Field,
        hit: Hit,
        centre: Vec3,
        along: Vec3,
        half: [f32; 2],
        tile: usize,
        face_budget: usize,
    ) -> Self {
        let u = half[0] * along;
        let v = half[1] * hit.normal.cross(along);
        let depth = hit.normal * (0.012 + half[1] * 0.045);
        let local = |p: Vec3| {
            let a = p - centre;
            Vec3::new(
                a.dot(u) / u.length_squared(),
                a.dot(v) / v.length_squared(),
                a.dot(depth) / depth.length_squared(),
            )
        };
        let mut pieces = Vec::<Piece>::new();
        // Keep the first hit and the same output cap. On dense surfaces
        // narrow bevels can otherwise consume every slot on one side of
        // the impact. Only rank an overflowing ballistic patch. Named
        // transfers keep their independent contact budget and order.
        let mut scores = Vec::new();
        let mut remaining = if face_budget == MAX_FACES {
            MAX_FACES * 8
        } else {
            face_budget
        };
        field.nearby(hit, centre, u.abs() + v.abs() + depth.abs(), |face| {
            let normal = face.normal();
            if normal.dot(hit.normal) < 0.54 {
                return true;
            }
            let mut poly = Polygon::new(&face.0.map(local));
            for axis in 0..3 {
                poly.interval(axis, -1., 1.);
            }
            if poly.count < 3 {
                return true;
            }
            remaining -= 1;
            let make = || {
                let t = along.reject_from_normalized(normal).normalize_or_zero();
                Piece {
                    points: poly.slice().to_vec(),
                    normal,
                    tangent: [t.x, t.y, t.z, 1.],
                }
            };
            if pieces.len() < face_budget {
                pieces.push(make());
            } else {
                if scores.is_empty() {
                    scores.extend(pieces.iter().map(|p| coverage(&p.points)));
                }
                // The exact face is first. Break ties in receiver order.
                let (index, weakest) = scores
                    .iter_mut()
                    .enumerate()
                    .skip(1)
                    .min_by(|a, b| a.1.total_cmp(b.1))
                    .unwrap();
                let score = coverage(poly.slice());
                if score > *weakest {
                    *weakest = score;
                    pieces[index] = make();
                }
            }
            remaining > 0
        });
        Self {
            centre,
            u,
            v,
            depth,
            tile,
            pieces,
        }
    }

    fn draw(&self, batch: &mut Batch, finish: Finish, width: f32, height: f32, offset: f32) {
        if width < 0.001 || height < 0.001 {
            return;
        }
        for piece in &self.pieces {
            // After the deposit spreads, its receiver polygon is already
            // clipped. Only active edges need a scratch polygon.
            let mut poly;
            let points = if width < 1. || height < 1. {
                poly = Polygon::new(&piece.points);
                if width < 1. {
                    poly.interval(0, offset - width, offset + width);
                }
                if height < 1. {
                    poly.interval(1, -height, height);
                }
                poly.slice()
            } else {
                &piece.points
            };
            if points.len() < 3 || batch.xyz.len() + points.len() > MAX_VERTICES {
                continue;
            }
            let first = batch.first();
            let lift = piece.normal * finish.lift;
            for q in points {
                let p = self.centre + q.x * self.u + q.y * self.v + q.z * self.depth + lift;
                let uv = atlas::uv(self.tile, (q.x - offset) / width, q.y / height);
                batch.mark(
                    p,
                    piece.normal,
                    piece.tangent,
                    finish.colour,
                    uv,
                    finish.roughness,
                );
            }
            for i in 1..points.len() as u32 - 1 {
                batch.indices.extend([first, first + i, first + i + 1]);
            }
        }
    }
}

pub(super) struct Deposit {
    stain: Patch,
    drip: Option<Patch>,
    film: Film,
}

pub(super) struct Film {
    seed: u32,
    water: bool,
    dry_time: f32,
}

/// The same footprint is used on stationary, moving and weighted surfaces.
pub(super) struct Stroke {
    pub centre: Vec3,
    pub along: Vec3,
    pub half: [f32; 2],
    pub tile: usize,
}

impl Stroke {
    pub fn new(point: Vec3, n: Vec3, velocity: Vec3, radius: f32, seed: u32) -> Self {
        let r = |i| sample(seed, i);
        let sideways = velocity.reject_from_normalized(n);
        // A perpendicular strike can leave a rounding residual parallel
        // to the normal. Normalizing it would collapse the brush width.
        let incoming = if sideways.length_squared()
            <= velocity.length_squared() * (8. * f32::EPSILON).powi(2)
        {
            n.any_orthonormal_vector()
        } else {
            sideways.normalize_or(n.any_orthonormal_vector())
        };
        let incidence = (-velocity.normalize_or_zero().dot(n)).clamp(0., 1.);
        let tiny = radius < 0.009;
        let width =
            (radius * (2.9 + 0.38 * velocity.length()) * (0.69 + 0.52 * r(21))).clamp(0.008, 0.202);
        // Project a round drop onto the struck plane. The reciprocal
        // cosine is one at a direct hit. Surface tension and drag limit
        // the run-out near grazing incidence, especially for fine beads.
        let slant = (incidence.max(0.19).recip() - 1.) * (0.61 + 0.075 * r(28));
        let aspect = 1.07 + if tiny { 0.31 * slant } else { slant };
        let length = width * aspect;
        let tile = if tiny {
            10 + (2. * r(22)) as usize
        } else if aspect > 1.65 {
            6 + (4. * r(22)) as usize
        } else {
            (6. * r(22)) as usize
        };
        Self {
            centre: point + atlas::ADVANCE * length * incoming,
            along: incoming,
            half: [length, width],
            tile,
        }
    }
}

impl Deposit {
    pub fn new(
        field: &Field,
        hit: Hit,
        velocity: Vec3,
        gravity: Vec3,
        radius: f32,
        seed: u32,
        kind: EffectKind,
    ) -> Self {
        let r = |i| sample(seed, i);
        let water = kind == EffectKind::Water;
        let n = hit.normal;
        let stroke = Stroke::new(hit.point, n, velocity, radius, seed);
        let stain = Patch::new(
            field,
            hit,
            stroke.centre,
            stroke.along,
            stroke.half,
            stroke.tile,
            if matches!(kind, EffectKind::Stain(_)) {
                CONTACT_FACES
            } else {
                MAX_FACES
            },
        );
        let fall = gravity.reject_from_normalized(n);
        let drip = if !water && fall.length() > 5. && radius > 0.009 && r(23) > 0.18 {
            let distance = (radius * (5.5 + 13. * r(24))).min(0.46);
            let down = fall.normalize();
            let breadth = (radius * 1.6).clamp(0.01, 0.045);
            Some(Patch::new(
                field,
                hit,
                hit.point + down * (distance * 0.94),
                down,
                [distance, breadth],
                12 + (4. * r(25)) as usize,
                MAX_FACES,
            ))
        } else {
            None
        };
        Self {
            stain,
            drip,
            film: Film::new(seed, radius, water),
        }
    }
}

impl Film {
    pub fn new(seed: u32, radius: f32, water: bool) -> Self {
        Self {
            water,
            seed,
            dry_time: 5. + 15. * sample(seed, 26) + 580. * radius,
        }
    }

    pub fn finish(&self, age: f32, left: f32) -> Finish {
        let r = |i| sample(self.seed, i);
        let lift = 0.00072 + 0.00035 * r(31);
        if self.water {
            return Finish {
                colour: [0.18, 0.34, 0.42, 0.49 * (left / 0.85).clamp(0., 1.)],
                roughness: 0.108 + 0.09 * r(32),
                lift,
            };
        }
        let t = ((age - 0.8) / self.dry_time).clamp(0., 1.);
        let dry = t * t * (3. - 2. * t);
        let red = (0.181 - 0.128 * dry) * (0.72 + 0.53 * r(33));
        Finish {
            colour: [red, 0.0025 + 0.002 * dry, 0.0032 - 0.0016 * dry, 1.],
            roughness: 0.138 + 0.112 * r(32) + 0.552 * dry,
            lift: lift + (1. - dry) * 0.00034,
        }
    }

    pub fn spread(age: f32, left: f32) -> (f32, f32) {
        let fade = (left / 0.8).clamp(0., 1.);
        let spread = fade * (1. - 0.78 * (1. - age * 9.).clamp(0., 1.).powi(3));
        (fade, spread)
    }
}

impl Deposit {
    pub fn draw(&self, batch: &mut Batch, age: f32, left: f32) {
        if batch.xyz.len() >= MAX_VERTICES {
            return;
        }
        let finish = self.film.finish(age, left);
        let (fade, spread) = Film::spread(age, left);
        self.stain.draw(batch, finish, spread, spread, 0.);
        if let Some(drip) = &self.drip {
            let front = ((age - 0.09) / (0.8 + 5. * drip.u.length())).clamp(0., 1.);
            let length = front * (2. - front);
            drip.draw(batch, finish, length, fade, length - 1.);
        }
    }
}
