//! Partition full-resolution glTF triangles once in model space. Rigid
//! placements and skins can each reuse their index across poses.
mod deform;
use bevy::math::Vec3;
pub(super) use deform::Skin;
use std::sync::{Arc, OnceLock};
use store::model::Model;

#[derive(Clone, Copy)]
struct Bounds {
    low: Vec3,
    high: Vec3,
}

impl Bounds {
    const EMPTY: Self = Self {
        low: Vec3::INFINITY,
        high: Vec3::NEG_INFINITY,
    };
    fn include(&mut self, p: Vec3) {
        self.low = self.low.min(p);
        self.high = self.high.max(p);
    }

    fn meets(self, ray: &Ray, mut stop: f32) -> bool {
        let mut start = ray.start;
        for i in 0..3 {
            let from = ray.eye[i];
            let d = ray.direction[i];
            if d == 0. {
                if from < self.low[i] || from > self.high[i] {
                    return false;
                }
                continue;
            }
            let a = (self.low[i] - from) / d;
            let b = (self.high[i] - from) / d;
            start = start.max(a.min(b));
            stop = stop.min(a.max(b));
            if start > stop {
                return false;
            }
        }
        true
    }
}

#[derive(Clone, Copy)]
pub(super) struct Ray {
    pub eye: Vec3,
    // Length in a local frame can differ from one. The parameter is
    // always measured along the camera's forward axis in world metres.
    pub direction: Vec3,
    pub start: f32,
}

impl Ray {
    fn triangle(&self, points: [Vec3; 3], stop: f32) -> Option<f32> {
        // Project perpendicular to the ray, always evaluating a shared
        // edge from the same two vertices in either order. Independently
        // rounding two sets of barycentrics can let a ray through a seam.
        let d = self.direction.as_dvec3();
        let k = d.abs().max_position();
        if d[k] == 0. {
            return None;
        }
        let i = (k + 1) % 3;
        let j = (k + 2) % 3;
        let [a, b, c] = points.map(|p| {
            let v = p.as_dvec3() - self.eye.as_dvec3();
            let at = v[k] / d[k];
            [v[i] - d[i] * at, v[j] - d[j] * at, at]
        });
        let edge = |p: [f64; 3], q: [f64; 3]| p[0] * q[1] - p[1] * q[0];
        let (u, v, w) = (edge(b, c), edge(c, a), edge(a, b));
        if (u < 0. || v < 0. || w < 0.) && (u > 0. || v > 0. || w > 0.) {
            return None;
        }
        // Both sides count. Thin cloth drawn from either side can hide
        // the subject, and a camera inside a wall needs attention too.
        let det = u + v + w;
        if det == 0. {
            return None;
        }
        let at = ((u * a[2] + v * b[2] + w * c[2]) / det) as f32;
        (at >= self.start && at <= stop).then_some(at)
    }
}

fn corners(model: &Model, i: u32) -> [usize; 3] {
    let n = i as usize * 3;
    std::array::from_fn(|j| model.indices[n + j] as usize)
}

fn triangle(model: &Model, i: u32) -> [Vec3; 3] {
    corners(model, i).map(|k| Vec3::from_array(model.positions[k]))
}

struct Node<B> {
    bounds: B,
    first: usize,
    count: usize,
    right: usize,
}

struct Index<B = Bounds> {
    nodes: Vec<Node<B>>,
    order: Vec<u32>,
}

impl<B> Index<B> {
    fn new(model: &Model, capture: impl Fn(Bounds, &[u32]) -> B) -> Self {
        let mut tree = Self {
            nodes: Vec::new(),
            order: Vec::new(),
        };
        let indices = &mut (0..(model.indices.len() / 3) as u32).collect::<Vec<_>>();
        tree.split(model, indices, &capture);
        tree
    }

    // Children of an internal node are immediately next and at 'right'.
    // Median partition bounds recursion even with coincident triangles.
    fn split(
        &mut self,
        model: &Model,
        indices: &mut [u32],
        capture: &impl Fn(Bounds, &[u32]) -> B,
    ) {
        let mut bounds = Bounds::EMPTY;
        for &i in indices.iter() {
            for p in triangle(model, i) {
                bounds.include(p);
            }
        }
        let here = self.nodes.len();
        self.nodes.push(Node {
            bounds: capture(bounds, indices),
            first: self.order.len(),
            count: 0,
            right: 0,
        });
        if indices.len() <= 16 {
            self.nodes[here].count = indices.len();
            self.order.extend_from_slice(indices);
            return;
        }
        let size = bounds.high - bounds.low;
        let axis = if size.x >= size.y && size.x >= size.z {
            0
        } else if size.y >= size.z {
            1
        } else {
            2
        };
        let middle = indices.len() / 2;
        let centre = |i| {
            let [a, b, c] = triangle(model, i);
            a[axis] + b[axis] + c[axis]
        };
        indices.select_nth_unstable_by(middle, |&a, &b| {
            centre(a).total_cmp(&centre(b)).then(a.cmp(&b))
        });
        let (left, right) = indices.split_at_mut(middle);
        self.split(model, left, capture);
        self.nodes[here].right = self.nodes.len();
        self.split(model, right, capture);
    }
}

impl Index {
    fn visit(&self, node: usize, model: &Model, ray: &Ray, hit: &mut Option<f32>, stop: f32) {
        let n = &self.nodes[node];
        if !n.bounds.meets(ray, hit.unwrap_or(stop)) {
            return;
        }
        if n.right != 0 {
            self.visit(node + 1, model, ray, hit, stop);
            self.visit(n.right, model, ray, hit, stop);
        } else {
            for &i in &self.order[n.first..n.first + n.count] {
                if let Some(depth) = ray.triangle(triangle(model, i), hit.unwrap_or(stop)) {
                    *hit = Some(depth);
                }
            }
        }
    }
}

pub(super) struct Mesh {
    model: Arc<Model>,
    bounds: Bounds,
    index: OnceLock<Index>,
    pub radius: f32,
}

impl Mesh {
    pub fn new(model: Arc<Model>) -> Self {
        let mut bounds = Bounds::EMPTY;
        let mut radius = 0_f32;
        for p in &model.positions {
            let p = Vec3::from_array(*p);
            bounds.include(p);
            radius = radius.max(p.length_squared());
        }
        Self {
            model,
            bounds,
            index: OnceLock::new(),
            radius: radius.sqrt(),
        }
    }
    pub fn hit(&self, ray: &Ray, stop: f32) -> Option<f32> {
        if !self.bounds.meets(ray, stop) {
            return None;
        }
        let tree = self.index.get_or_init(|| Index::new(&self.model, |b, _| b));
        let mut hit = None;
        tree.visit(0, &self.model, ray, &mut hit, stop);
        hit
    }
}
