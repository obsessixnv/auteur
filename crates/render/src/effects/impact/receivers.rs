//! Draw-time queries on the actual rigid, opaque render triangles. A model
//! can have a tiny proxy collider, or no collider at all. Never change which
//! bodies take part in simulation in order to receive a mark.
use crate::Looks;
use bevy::prelude::{Quat, Vec3};
use kernel::{BodyKind, BodyState, Scene, SceneBody, Shape};
use std::{
    collections::{BTreeMap, BTreeSet},
    sync::{Arc, OnceLock},
};
use store::model::Model;

const MAX_RECEIVERS: usize = 256;
const MAX_TRIANGLES: usize = 1_000_000;
// Direct transfer gets an independent budget. One elaborate prop must not
// displace the floor or force a scan of all its faces at every contact.
const LOCAL_TRIANGLES: usize = 262_144;
const LOCAL_RADIUS: f32 = 0.09;
const LOCAL_CANDIDATES: usize = 4096;

#[derive(Clone, Copy, Debug, PartialEq)]
pub(super) struct Face(pub [Vec3; 3]);

impl Face {
    pub fn normal(self) -> Vec3 {
        let [a, b, c] = self.0;
        (b - a).cross(c - a).normalize_or_zero()
    }

    fn bounds(self) -> Bounds {
        let [a, b, c] = self.0;
        Bounds(a.min(b).min(c), a.max(b).max(c))
    }

    pub(super) fn closest(self, p: Vec3, normal: Vec3) -> Vec3 {
        let [a, b, c] = self.0;
        let q = p - normal * normal.dot(p - a);
        let edges = [(a, b - a), (b, c - b), (c, a - c)];
        if edges.iter().all(|&(v, d)| d.cross(q - v).dot(normal) >= 0.) {
            return q;
        }
        edges
            .map(|(v, d)| v + d * ((p - v).dot(d) / d.length_squared()).clamp(0., 1.))
            .into_iter()
            .min_by(|a, b| p.distance_squared(*a).total_cmp(&p.distance_squared(*b)))
            .unwrap()
    }

    // One-sided segment/triangle test. Preserve hits at either endpoint.
    fn cast(self, p: Vec3, delta: Vec3) -> Option<f32> {
        let [a, b, c] = self.0;
        let edge = b - a;
        let side = c - a;
        let h = delta.cross(side);
        let det = edge.dot(h);
        if det <= 1e-10 {
            return None;
        }
        let rel = p - a;
        let u = rel.dot(h);
        let q = rel.cross(edge);
        let v = delta.dot(q);
        let epsilon = 1e-5 * det;
        if u < -epsilon || v < -epsilon || u + v > det + epsilon {
            return None;
        }
        let f = side.dot(q) / det;
        (-1e-5..=1.00001).contains(&f).then(|| f.clamp(0., 1.))
    }
}

#[derive(Clone, Copy)]
pub(super) struct Bounds(pub Vec3, pub Vec3);

impl Bounds {
    fn overlaps(self, other: Self) -> bool {
        self.0.cmple(other.1).all() && self.1.cmpge(other.0).all()
    }

    fn enclosing(self, other: Self) -> Self {
        Self(self.0.min(other.0), self.1.max(other.1))
    }

    fn segment(p: Vec3, q: Vec3) -> Self {
        let pad = Vec3::splat(1e-5);
        Self(p.min(q) - pad, p.max(q) + pad)
    }

    fn rotated(centre: Vec3, half: Vec3, rotation: Quat) -> Self {
        let extent = (rotation * Vec3::X).abs() * half.x
            + (rotation * Vec3::Y).abs() * half.y
            + (rotation * Vec3::Z).abs() * half.z;
        Self(centre - extent, centre + extent)
    }
}

// Depth-first bounding volume hierarchy. Skipping a subtree takes one
// index assignment. A leaf has at most eight triangles in source space.
struct Node {
    bounds: Bounds,
    first: usize,
    count: usize,
    next: usize,
}

/// Rigid queries need just positions. Weighted receivers also keep the
/// source triangle number through the same spatial partition.
pub(super) struct Index<T = Face> {
    nodes: Vec<Node>,
    faces: Vec<T>,
}

impl<T: Copy + Into<Face>> Index<T> {
    pub(super) fn new(faces: Vec<T>) -> Self {
        let mut this = Self {
            nodes: Vec::new(),
            faces,
        };
        if !this.faces.is_empty() {
            this.divide(0, this.faces.len());
        }
        this
    }

    fn divide(&mut self, first: usize, count: usize) {
        let faces = &mut self.faces[first..first + count];
        let bounds = faces
            .iter()
            .map(|&f| f.into().bounds())
            .reduce(Bounds::enclosing)
            .unwrap();
        let id = self.nodes.len();
        self.nodes.push(Node {
            bounds,
            first,
            count,
            next: id + 1,
        });
        if count <= 8 {
            return;
        }
        let size = bounds.1 - bounds.0;
        let axis = if size.x >= size.y && size.x >= size.z {
            0
        } else if size.y >= size.z {
            1
        } else {
            2
        };
        let centre = |&item: &T| {
            let f = item.into();
            f.0[0][axis] + f.0[1][axis] + f.0[2][axis]
        };
        let half = count / 2;
        faces.select_nth_unstable_by(half, |a, b| centre(a).total_cmp(&centre(b)));
        self.divide(first, half);
        self.divide(first + half, count - half);
        self.nodes[id].count = 0;
        self.nodes[id].next = self.nodes.len();
    }

    pub(super) fn visit(&self, query: Bounds, mut accept: impl FnMut(T) -> bool) {
        let mut i = 0;
        while i < self.nodes.len() {
            let node = &self.nodes[i];
            if !node.bounds.overlaps(query) {
                i = node.next;
                continue;
            }
            for &f in &self.faces[node.first..node.first + node.count] {
                if f.into().bounds().overlaps(query) && !accept(f) {
                    return;
                }
            }
            i += 1;
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
enum Source {
    Model(u64),
    Box([u32; 3]),
}

/// Instances share the same index, but a clip in the parent's frame also
/// depends on the fixed offset of the receiving surface.
#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) struct ContactSource(Source, [u32; 3]);

struct Geometry {
    source: Source,
    local: Bounds,
    model: Option<Arc<Model>>,
    index: OnceLock<Index>,
}

impl Geometry {
    fn new(source: Source, model: Option<&Arc<Model>>) -> Self {
        let local = match source {
            Source::Model(_) => {
                let (min, max) = model.unwrap().bounds();
                Bounds(Vec3::from_array(min), Vec3::from_array(max))
            }
            Source::Box(size) => {
                let half = Vec3::from_array(size.map(f32::from_bits)) * 0.5;
                Bounds(-half, half)
            }
        };
        Self {
            source,
            local,
            model: model.cloned(),
            index: OnceLock::new(),
        }
    }

    fn triangles(&self) -> usize {
        self.model.as_ref().map_or(12, |m| m.indices.len() / 3)
    }

    fn index(&self) -> &Index {
        self.index.get_or_init(|| {
            let mut faces = Vec::with_capacity(self.triangles());
            if let Some(model) = &self.model {
                for indices in model.indices.as_chunks::<3>().0 {
                    faces.push(Face(
                        indices.map(|i| Vec3::from_array(model.positions[i as usize])),
                    ));
                }
            } else {
                let axes = Vec3::AXES.map(|axis| self.local.1 * axis);
                for i in 0..3 {
                    for sign in [-1., 1.] {
                        let p = axes[i] * sign;
                        let a = axes[(i + 1) % 3];
                        let b = axes[(i + 2) % 3] * sign;
                        let [u, v, w, x] = [p - a - b, p + a - b, p + a + b, p - a + b];
                        faces.extend([Face([u, v, w]), Face([u, w, x])]);
                    }
                }
            }
            Index::new(faces)
        })
    }
}

struct Receiver {
    id: u64,
    geometry: Arc<Geometry>,
    position: Vec3,
    rotation: Quat,
    bounds: Bounds,
}

impl Receiver {
    fn local(&self, p: Vec3) -> Vec3 {
        self.rotation.conjugate() * (p - self.position)
    }
    fn world(&self, face: Face) -> Face {
        Face(face.0.map(|p| self.position + self.rotation * p))
    }
}

#[derive(Clone, Copy, Debug)]
pub(super) struct Hit {
    pub fraction: f32,
    pub point: Vec3,
    pub normal: Vec3,
    receiver: usize,
    face: Face,
}

#[derive(Default)]
pub(super) struct Field {
    sources: BTreeMap<Source, Arc<Geometry>>,
    bodies: Vec<Receiver>,
}

impl Field {
    pub fn warm(&self) {
        for body in &self.bodies {
            body.geometry.index();
        }
    }

    /// Return true if any derived flight needs rebuilding. Mesh revisions
    /// already change on replacement, fitting and rescaling of a model.
    pub fn update(
        &mut self,
        scene: &Scene,
        states: &[BodyState],
        looks: &Looks<'_>,
        covered: &BTreeSet<u64>,
    ) -> bool {
        self.collect(scene.bodies.iter().zip(states), looks, covered, false)
    }

    /// Only the named rigid receivers, with no world transform. An owner's
    /// motion cannot invalidate its index or the clipped local polygons.
    pub fn select(
        &mut self,
        scene: &Scene,
        states: &[BodyState],
        looks: &Looks<'_>,
        covered: &BTreeSet<u64>,
        ids: &BTreeSet<u64>,
    ) {
        let parts = ids.iter().filter_map(|id| {
            let i = scene.bodies.binary_search_by_key(id, |b| b.id).ok()?;
            Some((&scene.bodies[i], states.get(i)?))
        });
        self.collect(parts, looks, covered, true);
    }

    fn collect<'a>(
        &mut self,
        parts: impl Iterator<Item = (&'a SceneBody, &'a BodyState)>,
        looks: &Looks<'_>,
        covered: &BTreeSet<u64>,
        local: bool,
    ) -> bool {
        let mut count = 0;
        let mut total = 0;
        let mut used = BTreeSet::new();
        let mut changed = false;
        for (body, state) in parts {
            if count == MAX_RECEIVERS {
                break;
            }
            let id = body.id;
            if !local && body.kind != BodyKind::Static {
                continue;
            }
            // A covered joint may still carry visible gear. Explicit
            // routing affects direct contacts only, never free droplets.
            let (model, offset) = if local
                && let Some(light) = looks.lighting
                && let Some(part) = light.stain_mounts.get(&id)
            {
                let Some(mount) = light.mounts.get(part).filter(|m| m.parent == id) else {
                    continue;
                };
                (Some(&mount.model), Vec3::from_array(mount.position))
            } else {
                if covered.contains(&id) {
                    continue;
                }
                if let Some(light) = looks.lighting {
                    let finish = light.bodies.get(&id).map(|a| a.finish).unwrap_or_default();
                    if finish.unlit
                        || finish.masked
                        || finish.additive
                        || light.opacities.contains_key(&id)
                    {
                        continue;
                    }
                }
                (looks.models.and_then(|m| m.get(&id)), Vec3::ZERO)
            };
            if local {
                let triangles = model.map_or(12, |m| m.indices.len() / 3);
                if triangles > store::mount::STAIN_TRIANGLES || total + triangles > LOCAL_TRIANGLES
                {
                    continue;
                }
            }
            let source = if let Some(m) = model {
                Source::Model(m.revision)
            } else if let Shape::Box(d) = body.shape {
                Source::Box(d.map(f32::to_bits))
            } else {
                continue;
            };
            used.insert(source);
            let geometry = self
                .sources
                .entry(source)
                .or_insert_with(|| Arc::new(Geometry::new(source, model)));
            let Bounds(low, high) = geometry.local;
            let size = high - low;
            // Small, non-colliding rigid parts commonly form animated props.
            // Include architectural meshes even with collision switched off.
            if !local
                && !body.collision
                && (size.max_element() < 1.
                    || size.to_array().iter().filter(|&&a| a >= 0.35).count() < 2)
            {
                continue;
            }
            if !local && total + geometry.triangles() > MAX_TRIANGLES {
                continue;
            }
            total += geometry.triangles();
            let (position, rotation) = if local {
                (offset, Quat::IDENTITY)
            } else {
                (
                    Vec3::from_array(state.position),
                    Quat::from_array(state.rotation).normalize(),
                )
            };
            let same = self.bodies.get(count).is_some_and(|r| {
                r.id == id
                    && Arc::ptr_eq(&r.geometry, geometry)
                    && r.position == position
                    && r.rotation == rotation
            });
            if !same {
                self.bodies.truncate(count);
                let centre = position + rotation * ((low + high) * 0.5);
                self.bodies.push(Receiver {
                    id,
                    geometry: geometry.clone(),
                    position,
                    rotation,
                    bounds: Bounds::rotated(centre, size * 0.5, rotation),
                });
                changed = true;
            }
            count += 1;
        }
        if self.bodies.len() > count {
            self.bodies.truncate(count);
            changed = true;
        }
        self.sources.retain(|source, _| used.contains(source));
        changed
    }

    fn receiver(&self, id: u64) -> Option<usize> {
        self.bodies.binary_search_by_key(&id, |r| r.id).ok()
    }

    pub fn source(&self, id: u64) -> Option<ContactSource> {
        let body = &self.bodies[self.receiver(id)?];
        Some(ContactSource(
            body.geometry.source,
            body.position.to_array().map(f32::to_bits),
        ))
    }

    /// A direct contact can be reported on a proxy capsule. Snap only a
    /// short distance to real geometry on this body. Prefer the incoming
    /// side of a blade when two faces are exactly equidistant.
    pub fn nearest(&self, id: u64, p: Vec3, velocity: Vec3) -> Option<Hit> {
        let receiver = self.receiver(id)?;
        // The fixed mount axes coincide with the parent's. Search in
        // model metres and return the contact in parent-local metres.
        let body = &self.bodies[receiver];
        let p = p - body.position;
        let geometry = &body.geometry;
        let pad = Vec3::splat(LOCAL_RADIUS);
        let query = Bounds(p - pad, p + pad);
        if !query.overlaps(geometry.local) {
            return None;
        }
        let mut nearest = None::<Hit>;
        let mut best = LOCAL_RADIUS * LOCAL_RADIUS;
        let mut tested = 0;
        geometry.index().visit(query, |face| {
            tested += 1;
            if tested > LOCAL_CANDIDATES {
                // A partial nearest-face query could choose the wrong side.
                nearest = None;
                return false;
            }
            let normal = face.normal();
            if normal != Vec3::ZERO {
                let point = face.closest(p, normal);
                let d = p.distance_squared(point);
                if d < best
                    || (d == best
                        && nearest.is_none_or(|h| velocity.dot(normal) < velocity.dot(h.normal)))
                {
                    nearest = Some(Hit {
                        fraction: 0.,
                        point: point + body.position,
                        normal,
                        receiver,
                        face,
                    });
                    best = d;
                }
            }
            true
        });
        nearest
    }

    pub fn cast(&self, p: Vec3, q: Vec3) -> Option<Hit> {
        let bounds = Bounds::segment(p, q);
        let mut nearest = None::<Hit>;
        for (receiver, body) in self.bodies.iter().enumerate() {
            if !body.bounds.overlaps(bounds) {
                continue;
            }
            let a = body.local(p);
            let b = body.local(q);
            body.geometry.index().visit(Bounds::segment(a, b), |face| {
                if let Some(fraction) = face.cast(a, b - a)
                    && nearest.is_none_or(|hit| fraction < hit.fraction)
                {
                    nearest = Some(Hit {
                        fraction,
                        point: p.lerp(q, fraction),
                        normal: body.rotation * face.normal(),
                        receiver,
                        face,
                    });
                }
                true
            });
        }
        nearest
    }

    /// The exact face is always first. Include adjacent triangles for a
    /// projection across a triangulation seam in the receiving mesh.
    pub fn nearby(&self, hit: Hit, centre: Vec3, half: Vec3, mut accept: impl FnMut(Face) -> bool) {
        let body = &self.bodies[hit.receiver];
        if !accept(body.world(hit.face)) {
            return;
        }
        let region = Bounds::rotated(body.local(centre), half, body.rotation.conjugate());
        body.geometry
            .index()
            .visit(region, |face| face == hit.face || accept(body.world(face)));
    }
}
