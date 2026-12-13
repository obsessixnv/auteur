//! An octagonal cross section with shared corners. One skin, including
//! the openings for sleeves and trouser legs. Split at the very end for
//! flat normals and solid face colours, copying all weights bit for bit.
use bevy::{
    asset::RenderAssetUsages,
    color::ColorToComponents,
    mesh::{PrimitiveTopology, VertexAttributeValues},
    prelude::*,
};
use store::skin::Hiker;

type Paint = [f32; 3];
const INK: Paint = [0.060, 0.12, 0.21];
const DENIM: Paint = [0.115, 0.275, 0.39];
const CREAM: Paint = [0.99, 0.91, 0.72];
const GOLD: Paint = [1.0, 0.68, 0.10];
const VISOR: Paint = [0.025, 0.14, 0.24];
const LIGHT: Paint = [0.6, 1., 1.];
const TREAD: Paint = [0.1, 0.068, 0.155];

type Ring = [usize; 8];
#[derive(Clone, Copy)]
struct Blend(u16, u16, f32);
fn on(bone: u16) -> Blend {
    Blend(bone, bone, 0.)
}
#[derive(Default)]
pub(super) struct Suit {
    points: Vec<(Vec3, Blend)>,
    faces: Vec<([usize; 3], Paint)>,
}

impl Suit {
    fn add(&mut self, p: Vec3, b: Blend) -> usize {
        let i = self.points.len();
        self.points.push((p, b));
        i
    }
    // Looking from the front (+Z), index 0 is centre, 2 the positive
    // X side, 4 the back. A rising strip winds outwards.
    fn ring(&mut self, x: f32, y: f32, z: f32, rx: f32, rz: f32, b: Blend) -> Ring {
        let offsets = [
            (0., 1.),
            (0.75, 0.8),
            (1., 0.),
            (0.75, -0.8),
            (0., -1.),
            (-0.75, -0.8),
            (-1., 0.),
            (-0.75, 0.8),
        ];
        offsets.map(|(dx, dz)| self.add(Vec3::new(x + rx * dx, y, z + rz * dz), b))
    }
    fn quad(&mut self, [a, b, c, d]: [usize; 4], paint: Paint) {
        self.faces.push(([a, b, c], paint));
        self.faces.push(([a, c, d], paint));
    }
    fn strip(&mut self, lo: Ring, hi: Ring, i: usize, paint: Paint) {
        let j = (i + 1) % 8;
        self.quad([lo[i], lo[j], hi[j], hi[i]], paint);
    }
    fn link(&mut self, lo: Ring, hi: Ring, paint: Paint) {
        for i in 0..8 {
            self.strip(lo, hi, i, paint);
        }
    }
    fn cap(&mut self, r: Ring, top: bool, paint: Paint) {
        let (p, b) = self.points[r[0]];
        let c = self.add((p + self.points[r[4]].0) * 0.5, b);
        for i in 0..8 {
            let (a, d) = (r[i], r[(i + 1) % 8]);
            self.faces
                .push((if top { [a, d, c] } else { [d, a, c] }, paint));
        }
    }

    fn leg(&mut self, pelvis: Ring, x: f32, bone: u16) {
        let mut upper = pelvis;
        for (height, depth, width, thick, blend, paint) in [
            (0.858, 0., 0.079, 0.098, Blend(2, bone, 0.76), DENIM),
            (0.774, 0., 0.078, 0.092, on(bone), DENIM),
            (0.58, 0., 0.065, 0.079, on(bone), DENIM),
            (0.54, 0., 0.064, 0.082, Blend(bone, bone + 1, 0.09), INK),
            (
                0.49,
                0.005,
                0.065,
                0.080,
                Blend(bone, bone + 1, 0.50),
                DENIM,
            ),
            (0.439, 0., 0.059, 0.073, Blend(bone, bone + 1, 0.93), INK),
            (0.328, -0.01, 0.066, 0.078, on(bone + 1), DENIM),
            (0.215, 0., 0.059, 0.067, on(bone + 1), DENIM),
            (0.185, 0., 0.068, 0.079, on(bone + 1), GOLD),
            (0.139, 0., 0.065, 0.074, Blend(bone + 1, bone + 2, 0.1), INK),
            (
                0.091,
                0.009,
                0.073,
                0.105,
                Blend(bone + 1, bone + 2, 0.62),
                TREAD,
            ),
            (0.065, 0.013, 0.074, 0.148, on(bone + 2), INK),
            (0.032, 0.013, 0.075, 0.151, on(bone + 2), INK),
            (0.019, 0.013, 0.076, 0.151, on(bone + 2), CREAM),
            (0., 0.013, 0.075, 0.146, on(bone + 2), TREAD),
        ] {
            let lower = self.ring(x, height, depth, width, thick, blend);
            self.link(lower, upper, paint);
            upper = lower;
        }
        self.cap(upper, false, TREAD);
    }
    fn sleeve(&mut self, hole: Ring, x: f32, bone: u16, coat: Paint) {
        let shoulder = self.ring(x * 0.945, 1.385, 0., 0.07, 0.108, Blend(0, bone, 0.61));
        for &i in &shoulder {
            let p = &mut self.points[i].0;
            p.y += 1.13 * (p.x.abs() - x.abs() * 0.945);
        }
        self.link(shoulder, hole, coat);
        let mut upper = shoulder;
        for (height, width, depth, blend, paint) in [
            (1.284, 0.081, 0.092, on(bone), coat),
            (1.258, 0.079, 0.091, on(bone), CREAM),
            (1.178, 0.072, 0.081, on(bone), coat),
            (1.105, 0.069, 0.074, Blend(bone, bone + 1, 0.5), INK),
            (1.045, 0.072, 0.078, on(bone + 1), coat),
            (0.94, 0.063, 0.069, on(bone + 1), coat),
            (0.906, 0.065, 0.070, on(bone + 1), GOLD),
            (0.878, 0.065, 0.068, on(bone + 1), INK),
            (0.84, 0.069, 0.076, on(bone + 1), CREAM),
            (0.791, 0.061, 0.071, on(bone + 1), CREAM),
            (0.763, 0.039, 0.051, on(bone + 1), DENIM),
        ] {
            let lower = self.ring(x, height, 0., width, depth, blend);
            self.link(lower, upper, paint);
            upper = lower;
        }
        self.cap(upper, false, INK);
    }

    // Inlay two glowing-coloured panes into the faceplate. Each outer
    // edge retains its endpoints, so there are no T junctions.
    fn lens(&mut self, lo: Ring, hi: Ring, i: usize) {
        let j = (i + 1) % 8;
        let edge = [lo[i], lo[j], hi[j], hi[i]];
        let [a, b, c, d] = edge.map(|e| self.points[e].0);
        let inset = [(0.38, 0.25), (0.62, 0.25), (0.62, 0.78), (0.38, 0.78)]
            .map(|(x, y)| self.add(a.lerp(b, x).lerp(d.lerp(c, x), y), on(1)));
        for i in 0..4 {
            let j = (i + 1) % 4;
            self.quad([edge[i], edge[j], inset[j], inset[i]], VISOR);
        }
        self.quad(inset, LIGHT);
    }
    fn helmet(&mut self, neck: Ring, coat: Paint) {
        let mut previous = neck;
        for (h, z, w, d, b, c) in [
            (1.49, 0., 0.156, 0.15, Blend(0, 1, 0.2), GOLD),
            (1.51, 0., 0.136, 0.132, Blend(0, 1, 0.65), INK),
            (1.525, 0., 0.111, 0.126, on(1), DENIM),
            (1.556, 0., 0.157, 0.157, on(1), CREAM),
            (1.587, 0.011, 0.167, 0.167, on(1), INK),
            (1.699, 0.011, 0.175, 0.17, on(1), coat),
            (1.707, 0.021, 0.184, 0.191, on(1), INK),
            (1.73, 0.02, 0.185, 0.188, on(1), GOLD),
            (1.744, 0., 0.171, 0.154, on(1), coat),
            (1.801, 0., 0.127, 0.117, on(1), coat),
            (1.827, 0., 0.073, 0.068, on(1), coat),
        ] {
            let r = self.ring(0., h, z, w, d, b);
            for i in 0..8 {
                if h == 1.699 && (i == 0 || i == 7) {
                    self.lens(previous, r, i);
                } else {
                    let paint = if h == 1.699 && (i == 1 || i == 6) {
                        INK
                    } else {
                        c
                    };
                    self.strip(previous, r, i, paint);
                }
            }
            previous = r;
        }
        self.cap(previous, true, coat);
    }
    pub(super) fn sew(h: &Hiker, coat: Paint) -> Self {
        let mut s = Self::default();
        let width = (h.rest[8][0] - h.rest[3][0]) * 0.5;
        let hip = s.ring(0., 0.933, 0., 0.128 + 0.69 * width, 0.135, on(2));
        let [a, b, c] = [0.063, 0., -0.063].map(|z| s.add(Vec3::new(0., 0.887, z), on(2)));
        let [f, r1, r2, r3, back, l1, l2, l3] = hip;
        s.leg([f, a, b, c, back, l1, l2, l3], h.rest[3][0], 3);
        s.leg([f, r1, r2, r3, back, c, b, a], h.rest[8][0], 8);

        let mut previous = hip;
        for (height, rx, rz, blend, paint) in [
            (0.984, 0.20 + 0.12 * width, 0.138, on(2), DENIM),
            (1.009, 0.206, 0.142, on(2), INK),
            (1.045, 0.212, 0.141, Blend(2, 0, 0.32), INK),
            (1.079, 0.225, 0.152, Blend(2, 0, 0.60), GOLD),
            (1.166, 0.217, 0.147, on(0), coat),
            (1.276, 0.234, 0.157, on(0), coat),
            (1.309, 0.235, 0.157, on(0), CREAM),
        ] {
            let r = s.ring(0., height, 0., rx, rz, blend);
            s.link(previous, r, paint);
            previous = r;
        }
        let lo = previous;
        let mid = s.ring(0., 1.409, 0., 0.243, 0.15, on(0));
        let hi = s.ring(0., 1.464, 0., 0.236, 0.128, on(0));
        for i in [0, 3, 4, 7] {
            s.strip(lo, mid, i, coat);
            s.strip(mid, hi, i, coat);
        }
        // Elbow rings point down. Each upper sleeve is sewn to a
        // complete loop of eight existing points on the chest.
        s.sleeve(
            [mid[7], lo[7], lo[6], lo[5], mid[5], hi[5], hi[6], hi[7]],
            h.rest[6][0],
            6,
            coat,
        );
        s.sleeve(
            [mid[1], hi[1], hi[2], hi[3], mid[3], lo[3], lo[2], lo[1]],
            h.rest[11][0],
            11,
            coat,
        );
        s.helmet(hi, coat);
        s
    }

    pub(super) fn mesh(&self) -> Mesh {
        let mut pos = Vec::new();
        let mut ids = Vec::new();
        let mut weights = Vec::new();
        let mut colours = Vec::new();
        for &(corners, [r, g, b]) in &self.faces {
            let colour = Color::srgb(r, g, b).to_linear().to_f32_array();
            for i in corners {
                let (p, Blend(a, b, t)) = self.points[i];
                pos.push(p.to_array());
                ids.push([a, b, 0, 0]);
                weights.push([1. - t, t, 0., 0.]);
                colours.push(colour);
            }
        }
        Mesh::new(
            PrimitiveTopology::TriangleList,
            RenderAssetUsages::default(),
        )
        .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, pos)
        .with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, colours)
        .with_inserted_attribute(
            Mesh::ATTRIBUTE_JOINT_INDEX,
            VertexAttributeValues::Uint16x4(ids),
        )
        .with_inserted_attribute(Mesh::ATTRIBUTE_JOINT_WEIGHT, weights)
        .with_computed_flat_normals()
        .with_generated_skinned_mesh_bounds()
        .expect("hiker weights")
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{
        collections::{BTreeMap, BTreeSet},
        path::Path,
    };

    #[test]
    fn one_closed_surface_with_identical_weights_across_every_seam() {
        for name in ["brace", "walk", "trail"] {
            let world =
                store::load(&Path::new("../../scenes/body").join(format!("{name}.world"))).unwrap();
            let mesh = Suit::sew(&world.skins[&10], CREAM).mesh();
            let Some(VertexAttributeValues::Float32x3(pos)) =
                mesh.attribute(Mesh::ATTRIBUTE_POSITION)
            else {
                panic!("positions")
            };
            let Some(VertexAttributeValues::Uint16x4(joint)) =
                mesh.attribute(Mesh::ATTRIBUTE_JOINT_INDEX)
            else {
                panic!("indices")
            };
            let Some(VertexAttributeValues::Float32x4(weight)) =
                mesh.attribute(Mesh::ATTRIBUTE_JOINT_WEIGHT)
            else {
                panic!("weights")
            };
            let Some(VertexAttributeValues::Float32x3(normal)) =
                mesh.attribute(Mesh::ATTRIBUTE_NORMAL)
            else {
                panic!("normals")
            };
            assert!(mesh.skinned_mesh_bounds().is_some());
            assert!(pos.len() / 3 < 1500);
            let mut corners = BTreeMap::new();
            let mut edges = BTreeSet::new();
            let mut pairs = BTreeSet::new();
            let mut volume = 0.;
            for (i, p) in pos.iter().enumerate() {
                assert!(normal[i].iter().all(|n| n.is_finite()));
                let key = p.map(f32::to_bits);
                let binding = (joint[i], weight[i]);
                assert!((weight[i].iter().sum::<f32>() - 1.).abs() < 1e-6);
                assert!(weight[i].iter().all(|v| *v >= 0.));
                if weight[i][0] > 0. && weight[i][1] > 0. {
                    pairs.insert([joint[i][0], joint[i][1]]);
                }
                if let Some(first) = corners.insert(key, binding) {
                    // Two faces sharing a corner follow the same 3D
                    // point for every possible pose, including at a cut.
                    assert_eq!(first, binding, "different skinning at {p:?}");
                }
                let next = pos[i - i % 3 + (i + 1) % 3].map(f32::to_bits);
                assert!(edges.insert((key, next)), "duplicate edge at {p:?}");
            }
            for triangle in pos.chunks_exact(3) {
                let [a, b, c] = [0, 1, 2].map(|i| Vec3::from_array(triangle[i]));
                assert!(
                    (b - a).cross(c - a).length() > 1e-6,
                    "collapsed face {triangle:?}"
                );
                volume += a.dot(b.cross(c)) / 6.;
            }
            let mut neighbours = BTreeMap::<_, Vec<_>>::new();
            for &(a, b) in &edges {
                assert!(
                    edges.contains(&(b, a)),
                    "open edge at {:?}",
                    a.map(f32::from_bits)
                );
                neighbours.entry(a).or_default().push(b);
            }
            let mut todo = vec![*corners.keys().next().unwrap()];
            while let Some(p) = todo.pop() {
                if let Some(next) = neighbours.remove(&p) {
                    todo.extend(next);
                }
            }
            assert!(neighbours.is_empty(), "disconnected parts");
            assert_eq!(
                corners.len() + pos.len() / 3,
                edges.len() / 2 + 2,
                "handle or puncture"
            );
            assert!(volume > 0.04);
            assert_eq!(
                pairs,
                [
                    [2, 0],
                    [0, 1],
                    [2, 3],
                    [3, 4],
                    [4, 5],
                    [0, 6],
                    [6, 7],
                    [2, 8],
                    [8, 9],
                    [9, 10],
                    [0, 11],
                    [11, 12]
                ]
                .into()
            );
            println!(
                "{name} {} corners, {} triangles, {} edges, {} blended joints, {volume:.4} m³",
                corners.len(),
                pos.len() / 3,
                edges.len() / 2,
                pairs.len()
            );
        }
    }
}
