//! World-space static acceleration for millions of diffuse and visibility rays.
//! Prefer a short traversal near large walls over a balanced triangle count.
use bevy::math::{Vec2, Vec3};

#[derive(Clone, Copy, Debug)]
pub(super) struct Face {
    a: Vec3,
    e: Vec3,
    f: Vec3,
    pub normal: Vec3,
    pub material: u32,
    pub(super) serial: u32,
    uv: [Vec2; 3],
}

impl Face {
    pub fn new(p: [Vec3; 3], uv: [Vec2; 3], material: u32, serial: u32) -> Option<Self> {
        let [a, b, c] = p;
        let (e, f) = (b - a, c - a);
        let normal = e.cross(f).try_normalize()?;
        Some(Self {
            a,
            e,
            f,
            normal,
            material,
            serial,
            uv,
        })
    }
    pub fn coord(&self, uv: Vec2) -> Vec2 {
        self.uv[0] * (1. - uv.x - uv.y) + self.uv[1] * uv.x + self.uv[2] * uv.y
    }
    pub fn corners(&self) -> [[f32; 3]; 3] {
        [self.a, self.a + self.e, self.a + self.f].map(|p| p.to_array())
    }
    fn centre(&self) -> Vec3 {
        self.a + (self.e + self.f) * (1. / 3.)
    }
    fn bounds(&self) -> Bounds {
        let [a, b, c] = [self.a, self.a + self.e, self.a + self.f];
        Bounds(a.min(b).min(c), a.max(b).max(c))
    }
    // Both sides occlude. A hit from the back carries no outgoing light.
    #[inline]
    fn intersect(&self, eye: Vec3, dir: Vec3, stop: f32) -> Option<(f32, Vec2)> {
        let h = dir.cross(self.f);
        let det = self.e.dot(h);
        if det.abs() < 1e-12 {
            return None;
        }
        let inv = det.recip();
        let delta = eye - self.a;
        let u = inv * delta.dot(h);
        if !(-1e-6..=1.000001).contains(&u) {
            return None;
        }
        let q = delta.cross(self.e);
        let v = inv * dir.dot(q);
        if v < -1e-6 || u + v > 1.000001 {
            return None;
        }
        let t = inv * self.f.dot(q);
        (t >= 0.0001 && t <= stop).then_some((t, Vec2::new(u, v)))
    }
}

#[derive(Clone, Copy)]
struct Bounds(Vec3, Vec3);
impl Bounds {
    const EMPTY: Self = Self(Vec3::INFINITY, Vec3::NEG_INFINITY);
    fn join(self, other: Self) -> Self {
        Self(self.0.min(other.0), self.1.max(other.1))
    }
    fn area(self) -> f32 {
        let v = (self.1 - self.0).max(Vec3::ZERO);
        v.x * v.y + v.y * v.z + v.z * v.x
    }
    #[inline]
    fn hit(self, eye: Vec3, inv: Vec3, stop: f32) -> bool {
        let a = (self.0 - eye) * inv;
        let b = (self.1 - eye) * inv;
        let closest = a.min(b).max_element().max(0.);
        let farthest = a.max(b).min_element().min(stop);
        closest <= farthest
    }
}

struct Node {
    bounds: Bounds,
    first: u32,
    right: u32,
    count: u32,
    axis: u8,
}

pub(super) struct Hit<'a> {
    pub face: &'a Face,
    pub distance: f32,
    pub uv: Vec2,
}

pub(super) struct Tree {
    faces: Vec<Face>,
    nodes: Vec<Node>,
}

const BINS: usize = 12;
#[derive(Clone, Copy)]
struct Split {
    lo: f32,
    scale: f32,
    axis: usize,
    last: usize,
}
impl Split {
    fn bin(&self, face: &Face) -> usize {
        (((face.centre()[self.axis] - self.lo) * self.scale) as usize).min(BINS - 1)
    }
}

fn partition(faces: &mut [Face], centres: Bounds, depth: usize) -> (usize, usize) {
    let axis = (centres.1 - centres.0).max_position();
    let mut smallest = f32::INFINITY;
    let mut best = None;
    // At depth 32 force median splits so the fixed stack stays bounded.
    if depth < 32 {
        for k in 0..3 {
            let span = centres.1[k] - centres.0[k];
            if span < 0.0001 {
                continue;
            }
            let mut s = Split {
                lo: centres.0[k],
                scale: BINS as f32 / span,
                axis: k,
                last: 0,
            };
            let mut bins = [(Bounds::EMPTY, 0usize); BINS];
            for face in faces.iter() {
                let bin = &mut bins[s.bin(face)];
                bin.0 = bin.0.join(face.bounds());
                bin.1 += 1;
            }
            let mut cost = [0.; BINS - 1];
            let (mut front, mut n) = (Bounds::EMPTY, 0usize);
            for j in 0..BINS - 1 {
                front = front.join(bins[j].0);
                n += bins[j].1;
                cost[j] = front.area() * n as f32;
            }
            let (mut back, mut m) = (Bounds::EMPTY, 0usize);
            for j in (1..BINS).rev() {
                back = back.join(bins[j].0);
                m += bins[j].1;
                let here = cost[j - 1] + back.area() * m as f32;
                if here < smallest && m > 0 && m < faces.len() {
                    smallest = here;
                    s.last = j - 1;
                    best = Some(s);
                }
            }
        }
    }
    if let Some(s) = best {
        let mut i = 0;
        for j in 0..faces.len() {
            if s.bin(&faces[j]) <= s.last {
                faces.swap(i, j);
                i += 1;
            }
        }
        if i > 0 && i < faces.len() {
            return (s.axis, i);
        }
    }
    let half = faces.len() / 2;
    faces.select_nth_unstable_by(half, |a, b| {
        a.centre()[axis]
            .total_cmp(&b.centre()[axis])
            .then(a.serial.cmp(&b.serial))
    });
    (axis, half)
}

impl Tree {
    pub fn new(faces: Vec<Face>) -> Self {
        let mut tree = Self {
            nodes: Vec::with_capacity(faces.len() / 2),
            faces,
        };
        if !tree.faces.is_empty() {
            tree.build(0, tree.faces.len(), 0);
        }
        tree
    }
    fn build(&mut self, first: usize, len: usize, depth: usize) {
        let faces = &mut self.faces[first..first + len];
        let (mut bounds, mut centres) = (Bounds::EMPTY, Bounds::EMPTY);
        for f in faces.iter() {
            bounds = bounds.join(f.bounds());
            let c = f.centre();
            centres = centres.join(Bounds(c, c));
        }
        let here = self.nodes.len();
        self.nodes.push(Node {
            bounds,
            first: first as u32,
            count: len as u32,
            right: 0,
            axis: 0,
        });
        if len <= 6 {
            return;
        }
        let (axis, half) = partition(faces, centres, depth);
        self.build(first, half, depth + 1);
        self.nodes[here].axis = axis as u8;
        self.nodes[here].right = self.nodes.len() as u32;
        self.build(first + half, len - half, depth + 1);
    }

    pub fn first(&self, eye: Vec3, dir: Vec3) -> Option<Hit<'_>> {
        self.trace::<false>(eye, dir, f32::INFINITY, u32::MAX)
    }

    pub fn distance(&self, eye: Vec3, dir: Vec3, stop: f32) -> Option<f32> {
        self.trace::<false>(eye, dir, stop, u32::MAX)
            .map(|hit| hit.distance)
    }

    pub fn blocked(&self, eye: Vec3, dir: Vec3, stop: f32, ignore: u32) -> bool {
        self.trace::<true>(eye, dir, stop, ignore).is_some()
    }

    fn trace<const ANY: bool>(
        &self,
        eye: Vec3,
        dir: Vec3,
        mut stop: f32,
        ignore: u32,
    ) -> Option<Hit<'_>> {
        if self.nodes.is_empty() {
            return None;
        }
        let inv = Vec3::from_array(
            dir.to_array()
                .map(|d| if d == 0. { 1e30 } else { d.recip() }),
        );
        let mut stack = [0u32; 64];
        let mut count = 1;
        let mut best = None;
        let mut serial = u32::MAX;
        while count != 0 {
            count -= 1;
            let index = stack[count];
            let node = &self.nodes[index as usize];
            if !node.bounds.hit(eye, inv, stop) {
                continue;
            }
            if node.right != 0 {
                let near = usize::from(dir[node.axis as usize] < 0.);
                stack[count + near] = node.right;
                stack[count + 1 - near] = index + 1;
                count += 2;
                continue;
            }
            for face in &self.faces[node.first as usize..(node.first + node.count) as usize] {
                if ANY && face.material == ignore {
                    continue;
                }
                if let Some((distance, uv)) = face.intersect(eye, dir, stop)
                    && (distance < stop || face.serial < serial)
                {
                    let hit = Hit { face, distance, uv };
                    if ANY {
                        return Some(hit);
                    }
                    best = Some(hit);
                    stop = distance;
                    serial = face.serial;
                }
            }
        }
        best
    }
}
