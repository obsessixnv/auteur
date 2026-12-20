//! Endpoint edge collapses. Never interpolate across a split in the original
//! glTF attributes. Keep the original bounds for scale and collider fitting.
use super::Model;
use kernel::Result;
use std::collections::BTreeMap;

type Point = [f64; 3];
type Triangle = [usize; 3];

fn sub(a: Point, b: Point) -> Point {
    std::array::from_fn(|i| a[i] - b[i])
}

fn dot(a: Point, b: Point) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}

fn point(m: &Model, i: usize) -> Point {
    m.positions[i].map(f64::from)
}

fn cross(m: &Model, [a, b, c]: Triangle) -> Point {
    let a = point(m, a);
    let [x, y, z] = sub(point(m, b), a);
    let [u, v, w] = sub(point(m, c), a);
    [y * w - z * v, z * u - x * w, x * v - y * u]
}

fn uv_area(m: &Model, [a, b, c]: Triangle) -> f64 {
    if m.uvs.is_empty() {
        return 0.;
    }
    let [[x, y], [u, v], [s, t]] = [a, b, c].map(|i| m.uvs[i].map(f64::from));
    (u - x) * (t - y) - (v - y) * (s - x)
}

// The ten coefficients of a sum of squared distances to the source planes.
// Adding quadrics on collapse retains the error from earlier passes.
#[derive(Clone, Copy, Default)]
struct Quadric([f64; 10]);

impl Quadric {
    fn plane([x, y, z]: Point, d: f64) -> Self {
        Self([
            x * x,
            y * y,
            z * z,
            d * d,
            2. * x * y,
            2. * y * z,
            2. * z * x,
            2. * x * d,
            2. * y * d,
            2. * z * d,
        ])
    }
    fn add(&mut self, other: Self) {
        for (v, w) in self.0.iter_mut().zip(other.0) {
            *v += w;
        }
    }
    fn cost(&self, [x, y, z]: Point) -> f64 {
        let terms = [x * x, y * y, z * z, 1., x * y, y * z, z * x, x, y, z];
        self.0
            .iter()
            .zip(terms)
            .map(|(a, b)| a * b)
            .sum::<f64>()
            .max(0.)
    }
}

struct Face {
    v: Triangle,
    // These describe the source, to bound cumulative changes.
    normal: Point,
    uv: f64,
}

struct Corner {
    next: usize,
    prev: usize,
    face: usize,
}

#[derive(Default)]
struct Vertex {
    area: f64,
    uv_sign: f64,
    fixed: bool,
    seam: bool,
    planes: Quadric,
    ring: Vec<Corner>,
}

// Only remove the centre of one consistently oriented, closed fan.
// Bound work on malformed files and leave high-valence poles intact.
const MAX_FAN: usize = 64;
fn closed(ring: &mut [Corner], weld: &[usize]) -> bool {
    if !(3..=MAX_FAN).contains(&ring.len()) {
        return false;
    }
    for i in 1..ring.len() {
        let v = ring[i - 1].prev;
        if ring[..i].iter().any(|e| weld[e.next] == weld[v]) {
            return false;
        }
        let Some(j) = ring[i..].iter().position(|e| e.next == v) else {
            return false;
        };
        ring.swap(i, i + j);
    }
    ring.last().unwrap().prev == ring[0].next
}

fn safe(
    m: &Model,
    faces: &[Face],
    vertices: &[Vertex],
    weld: &[usize],
    from: usize,
    edge: usize,
    tolerance2: f64,
) -> bool {
    let ring = &vertices[from].ring;
    let to = ring[edge].next;
    let left = weld[ring[edge].prev];
    let right = weld[ring[(edge + ring.len() - 1) % ring.len()].next];
    // The endpoints must only share the two neighbours on the collapsed
    // faces. Check welded positions even when a neighbour is a UV seam.
    for e in &vertices[to].ring {
        let [a, b] = [weld[e.next], weld[e.prev]];
        if ring.len() == 3 && ((a == left && b == right) || (a == right && b == left)) {
            return false; // tetrahedron would become two coincident triangles
        }
        for other in [a, b] {
            if other != left && other != right && ring.iter().any(|p| weld[p.next] == other) {
                return false;
            }
        }
    }
    for e in ring {
        if e.next == to || e.prev == to {
            continue;
        }
        let f = &faces[e.face];
        let tri = [to, e.next, e.prev];
        let n = cross(m, tri);
        let d = dot(n, f.normal);
        let before = dot(f.normal, f.normal);
        let after = dot(n, n);
        // Preserve winding, at most 30 degrees from the original plane.
        if d <= 0. || d * d < 0.75 * before * after || dot(n, cross(m, f.v)) <= 0. {
            return false;
        }
        let uv = uv_area(m, tri);
        // Preserve handedness, including mirrored charts. Do not allow
        // more than a factor of two change in texel area per square metre.
        if !m.uvs.is_empty() && !(0.5..=2.).contains(&(uv / f.uv * (before / after).sqrt())) {
            return false;
        }
        // Sample at the old UV to protect thin ridges. For untextured
        // meshes project the original point onto the replacement triangle.
        let weights = [
            [from, e.next, e.prev],
            [to, from, e.prev],
            [to, e.next, from],
        ]
        .map(|t| {
            if m.uvs.is_empty() {
                dot(cross(m, t), n) / after
            } else {
                uv_area(m, t) / uv
            }
        });
        if weights.iter().all(|&w| w >= -1e-10) {
            let error2 = |values: &[[f32; 3]]| {
                let p: Point = std::array::from_fn(|i| {
                    tri.iter()
                        .zip(weights)
                        .map(|(&j, w)| values[j][i] as f64 * w)
                        .sum::<f64>()
                        - values[from][i] as f64
                });
                dot(p, p)
            };
            // 0.035 in unit normals corresponds to about two degrees.
            if error2(&m.positions) > tolerance2 || error2(&m.normals) > 0.035 * 0.035 {
                return false;
            }
        }
    }
    true
}

fn rank(
    model: &Model,
    faces: &[Face],
    vertices: &mut [Vertex],
    weld: &[usize],
    choices: &mut Vec<(u64, usize, usize)>,
) {
    for vertex in vertices.iter_mut() {
        vertex.ring.clear();
    }
    for (face, f) in faces.iter().enumerate() {
        for j in 0..3 {
            vertices[f.v[j]].ring.push(Corner {
                next: f.v[(j + 1) % 3],
                prev: f.v[(j + 2) % 3],
                face,
            });
        }
    }
    choices.clear();
    for from in 0..vertices.len() {
        if vertices[from].fixed || vertices[from].seam || !closed(&mut vertices[from].ring, weld) {
            continue;
        }
        for (edge, e) in vertices[from].ring.iter().enumerate() {
            let to = e.next;
            if vertices[to].seam || vertices[to].ring.len() > MAX_FAN {
                continue;
            }
            let delta = sub(point(model, from), point(model, to));
            let normals = sub(
                model.normals[from].map(f64::from),
                model.normals[to].map(f64::from),
            );
            let bend = dot(normals, normals);
            // Unit normals more than 37 degrees apart mark a sharp feature.
            if bend > 0.4 {
                continue;
            }
            // On flat patches favour short edges. Penalise changes in
            // shading even when positions alone would give a low cost.
            let cost =
                vertices[from].planes.cost(point(model, to)) + dot(delta, delta) * (0.001 + bend);
            // Prefer keeping detail on broad, visible patches. All
            // costs are nonnegative, so bits sort in numeric order.
            choices.push(((cost * vertices[from].area).to_bits(), from, edge));
        }
    }
    choices.sort_unstable();
}

fn compact<T: Copy>(values: &mut Vec<T>, keep: &[usize]) {
    for (i, &old) in keep.iter().enumerate() {
        values[i] = values[old];
    }
    values.truncate(keep.len());
}

pub(super) fn reduce(model: &mut Model, budget: usize) -> Result<()> {
    if model.indices.len() / 3 <= budget {
        return Ok(());
    }
    let n = model.positions.len();
    let mut vertices: Vec<_> = (0..n).map(|_| Vertex::default()).collect();
    let mut points = BTreeMap::new();
    let mut weld = Vec::with_capacity(n);
    let mut remap = Vec::with_capacity(n);
    for (i, p) in model.positions.iter().enumerate() {
        let key = p.map(|x| if x == 0. { 0 } else { x.to_bits() });
        let first = *points.entry(key).or_insert(i);
        weld.push(first);
        if model.normals[i] == model.normals[first]
            && model.uvs.get(i) == model.uvs.get(first)
            && model.colours.get(i) == model.colours.get(first)
        {
            remap.push(first); // repeated corners in an unindexed primitive
        } else {
            vertices[first].seam = true;
            vertices[i].seam = true;
            remap.push(i);
        }
    }
    let mut span = 0.0_f64;
    for axis in 0..3 {
        let mut lo = 0;
        let mut hi = 0;
        for (i, p) in model.positions.iter().enumerate() {
            if p[axis] < model.positions[lo][axis] {
                lo = i;
            }
            if p[axis] > model.positions[hi][axis] {
                hi = i;
            }
        }
        span = span.max((model.positions[hi][axis] - model.positions[lo][axis]) as f64);
        vertices[lo].fixed = true;
        vertices[hi].fixed = true;
    }
    let mut faces = Vec::with_capacity(model.indices.len() / 3);
    for &tri in model.indices.as_chunks::<3>().0 {
        let v = tri.map(|i| remap[i as usize]);
        let normal = cross(model, v);
        let area = dot(normal, normal).sqrt();
        if !area.is_finite() || area == 0. {
            return Err("cannot simplify a triangle with zero or invalid area".into());
        }
        let unit = normal.map(|x| x / area);
        let plane = Quadric::plane(unit, -dot(unit, point(model, v[0])));
        let uv = uv_area(model, v);
        for i in v {
            // Adjacent charts can share the same coordinates on a
            // mirrored boundary. Their winding still distinguishes them.
            vertices[i].seam |= vertices[i].uv_sign * uv < 0.;
            vertices[i].uv_sign = uv;
            vertices[i].area += area;
            vertices[i].planes.add(plane);
        }
        faces.push(Face { v, normal, uv });
    }

    // Limit local drift at the removed point to 0.3% of the longest side.
    let tolerance2 = (span * 0.003).powi(2);
    // Re-rank after each 1/24 of the input, so cheap edges that were
    // adjacent on one pass get a chance before expensive ones.
    let batch = faces.len() / 24;
    // Sort once per pass. Disjoint collapses can share the same adjacency.
    // The pass limit bounds work even if only one edge unlocks at a time.
    let mut choices = Vec::with_capacity(faces.len() * 3);
    let mut busy = vec![false; n];
    for _ in 0..32 {
        for (i, v) in remap.iter_mut().enumerate() {
            *v = i;
        }
        rank(model, &faces, &mut vertices, &weld, &mut choices);
        busy.fill(false);
        let mut count = faces.len();
        for &(_, from, edge) in &choices {
            let to = vertices[from].ring[edge].next;
            if busy[from]
                || busy[to]
                || !safe(model, &faces, &vertices, &weld, from, edge, tolerance2)
            {
                continue;
            }
            busy[from] = true;
            for e in &vertices[from].ring {
                busy[e.next] = true;
            }
            remap[from] = to;
            let planes = vertices[from].planes;
            vertices[to].area += vertices[from].area;
            vertices[to].planes.add(planes);
            count -= 2;
            if count <= budget || faces.len() - count > batch {
                break;
            }
        }
        if count == faces.len() {
            break;
        }
        faces.retain_mut(|f| {
            f.v = f.v.map(|i| remap[i]);
            let [a, b, c] = f.v;
            a != b && b != c && c != a
        });
        debug_assert_eq!(faces.len(), count);
        if count <= budget {
            break;
        }
    }
    if faces.len() > budget {
        return Err(format!(
            "cannot safely simplify to triangle budget {budget}, stopped at {} triangles",
            faces.len()
        )
        .into());
    }
    // Publish only after success, in original vertex and triangle order.
    busy.fill(false);
    for f in &faces {
        for i in f.v {
            busy[i] = true;
        }
    }
    let keep: Vec<_> = (0..n).filter(|&i| busy[i]).collect();
    for (i, &old) in keep.iter().enumerate() {
        remap[old] = i;
    }
    compact(&mut model.positions, &keep);
    compact(&mut model.normals, &keep);
    if !model.uvs.is_empty() {
        compact(&mut model.uvs, &keep);
    }
    if !model.colours.is_empty() {
        compact(&mut model.colours, &keep);
    }
    model.indices = faces
        .iter()
        .flat_map(|f| f.v.map(|i| remap[i] as u32))
        .collect();
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{
        collections::BTreeSet,
        time::{Duration, Instant},
    };

    // A unit sheet with analytic curvature, vertex normals and UVs. Both
    // diagonals occur. The rim must stay fixed even in the flat case.
    fn sheet(n: u32, bend: f32, mut seed: u32) -> Model {
        let mut m = Model::default();
        for j in 0..=n {
            for i in 0..=n {
                let x = i as f32 / n as f32;
                let y = j as f32 / n as f32;
                let u = bend * (2. * x - 1.);
                let v = bend * (2. * y - 1.);
                let len = (1. + u * u + v * v).sqrt();
                m.positions
                    .push([x, y, bend * (x * (1. - x) + y * (1. - y))]);
                m.normals.push([u / len, v / len, 1. / len]);
                m.uvs.push([x, y]);
                if i < n && j < n {
                    let a = j * (n + 1) + i;
                    let b = a + 1;
                    let c = a + n + 1;
                    let d = c + 1;
                    seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
                    m.indices.extend(if seed >> 31 == 0 {
                        [a, b, c, c, b, d]
                    } else {
                        [a, b, d, d, c, a]
                    });
                }
            }
        }
        m.source_triangles = m.indices.len() / 3;
        m
    }

    #[test]
    fn seeded_curved_sheets_keep_their_boundary_winding_and_charts() {
        let mut worst = 0.0_f64;
        for seed in 0..24 {
            let n = 16 + 2 * (seed * 7 % 5);
            let bend = (seed as f32 - 11.) / 40.;
            let mut source = sheet(n, bend, seed);
            match seed % 4 {
                0 => source.uvs.clear(),
                1 => {
                    for uv in &mut source.uvs {
                        uv[0] = 1. - uv[0];
                    }
                }
                2 => {
                    for uv in &mut source.uvs {
                        uv[0] = (2. * uv[0] - 1.).abs();
                    }
                }
                _ => {
                    // glTF with no index accessor
                    let corners = source.indices.iter().map(|&i| i as usize);
                    source.positions = corners.clone().map(|i| source.positions[i]).collect();
                    source.normals = corners.clone().map(|i| source.normals[i]).collect();
                    source.uvs = corners.map(|i| source.uvs[i]).collect();
                    source.indices = (0..source.positions.len() as u32).collect();
                }
            }
            source.validate(source.source_triangles).unwrap();
            let budget = source.source_triangles * (40 + seed as usize % 21) / 100;
            let mut m = source.clone();
            reduce(&mut m, budget).unwrap_or_else(|e| panic!("seed {seed}: {e}"));
            m.validate(budget).unwrap();
            assert_eq!(m.source_triangles, source.source_triangles);
            assert_eq!(m.bounds(), source.bounds());
            assert_eq!(m.indices.len() / 3, budget / 2 * 2);
            let mut repeat = source.clone();
            reduce(&mut repeat, budget).unwrap();
            assert!(repeat == m, "nondeterministic seed {seed}");
            let mut edges = BTreeSet::new();
            let mut area = 0.;
            let mut coverage = 0.;
            for tri in m.indices.as_chunks::<3>().0 {
                let t = tri.map(|i| i as usize);
                let normal = cross(&m, t);
                assert!(normal[2] > 0. && normal[2].is_finite());
                area += normal[2] * 0.5;
                let uv = uv_area(&m, t);
                coverage += uv.abs() * 0.5;
                let [x, y, z]: Point = std::array::from_fn(|k| {
                    t.iter().map(|&i| f64::from(m.positions[i][k])).sum::<f64>() / 3.
                });
                let expected = f64::from(bend) * (x * (1. - x) + y * (1. - y));
                worst = worst.max((z - expected).abs());
                match seed % 4 {
                    0 => assert!(m.uvs.is_empty()),
                    1 => assert!(uv < 0.),
                    2 => assert!(uv * (x - 0.5) > 0.),
                    _ => assert!(uv > 0.),
                }
                for i in 0..3 {
                    assert!(edges.insert((t[i], t[(i + 1) % 3])));
                    assert!(dot(normal, m.normals[t[i]].map(f64::from)) > 0.);
                }
            }
            assert!((area - 1.).abs() < 1e-8);
            // The folded sheet covers each texel once in each direction.
            let expected = match seed % 4 {
                0 => 0.,
                2 => 2.,
                _ => 1.,
            };
            assert!(
                (coverage - expected).abs() < 1e-8,
                "seed {seed}, UV area {coverage}"
            );
            let rim = edges
                .iter()
                .filter(|&&(a, b)| !edges.contains(&(b, a)))
                .count();
            assert_eq!(rim, 4 * n as usize);
            assert_eq!(
                m.positions.len() + m.indices.len() / 3,
                (edges.len() + rim) / 2 + 1
            );
        }
        println!("24/24 sheets, worst centroid error {worst:.7} m on a 1 m sheet");
        assert!(worst < 0.005);
    }

    #[test]
    fn split_normals_and_split_uvs_survive_at_signed_zero() {
        for split_uv in [false, true] {
            let n = 12;
            let mut m = sheet(n, 0., 0);
            let mut right = sheet(n, 0., 7);
            for p in &mut m.positions {
                p[0] -= 1.;
            }
            for p in &mut right.positions {
                if p[0] == 0. {
                    p[0] = -0.;
                }
            }
            if !split_uv {
                right.normals.fill([0.6, 0., 0.8]);
                for uv in &mut right.uvs {
                    uv[0] += 1.;
                }
            }
            let offset = m.positions.len() as u32;
            m.indices.extend(right.indices.iter().map(|i| i + offset));
            m.positions.extend(right.positions);
            m.normals.extend(right.normals);
            m.uvs.extend(right.uvs);
            let original = m.clone();
            let budget = m.indices.len() / 6;
            reduce(&mut m, budget).unwrap();
            m.validate(budget).unwrap();
            let seam = |m: &Model| {
                m.positions
                    .iter()
                    .enumerate()
                    .filter(|(_, p)| p[0] == 0.)
                    .map(|(i, p)| (p.map(f32::to_bits), m.uvs[i], m.normals[i]))
                    .collect::<Vec<_>>()
            };
            assert_eq!(seam(&original).len(), 2 * (n + 1) as usize);
            assert_eq!(seam(&original), seam(&m));
            for tri in m.indices.as_chunks::<3>().0 {
                let [a, b, c] = tri.map(|i| m.positions[i as usize][0]);
                assert!(a.min(b).min(c) >= 0. || a.max(b).max(c) <= 0.);
            }
        }
    }

    #[test]
    fn no_partial_result_when_the_budget_would_destroy_a_feature() {
        let mut plain = sheet(2, 0., 8);
        let source = plain.clone();
        reduce(&mut plain, 8).unwrap();
        assert_eq!(plain, source);
        reduce(&mut plain, 6).unwrap(); // control: the centre can collapse
        assert_eq!(plain.indices.len(), 18);
        // A seam can also live entirely in vertex paint. Duplicate one
        // corner of the centre with identical normal and UV coordinates.
        let mut painted = source.clone();
        painted.positions.push(source.positions[4]);
        painted.normals.push(source.normals[4]);
        painted.uvs.push(source.uvs[4]);
        *painted.indices.iter_mut().find(|i| **i == 4).unwrap() = 9;
        painted.colours = vec![[1.; 3]; 10];
        let mut equal = painted.clone();
        reduce(&mut equal, 6).unwrap();
        assert_eq!(equal.positions, plain.positions);
        painted.colours[9] = [1., 0., 0.];
        let mut uv = source.clone();
        uv.uvs[4][1] += 0.1;
        let mut shaded = source;
        shaded.normals[4] = [0.28, 0., 0.96];
        let mut bare = shaded.clone();
        bare.uvs.clear();
        for (mut m, budget) in [
            (bare, 6),
            (painted, 6),
            (uv, 6),
            (shaded, 6),
            (sheet(2, 0.2, 8), 6),
            (sheet(16, 0., 3), 1),
        ] {
            let original = m.clone();
            let err = reduce(&mut m, budget).unwrap_err().to_string();
            assert!(err.contains("triangle budget") && err.contains("stopped at"));
            assert!(m == original);
        }
    }

    #[test]
    fn no_collapse_to_duplicate_faces_or_from_an_invalid_plane() {
        // The extra reversed face closes the fan. Its removal would leave
        // a pair of triangles occupying exactly the same three positions.
        let mut tetra = Model {
            positions: vec![[0., 0., 0.], [1., 0., 0.], [0., 1., 0.], [0.25, 0.25, 0.]],
            normals: vec![[0., 0., 1.]; 4],
            indices: vec![0, 1, 3, 1, 2, 3, 2, 0, 3, 0, 2, 1],
            ..Default::default()
        };
        assert!(
            reduce(&mut tetra, 2)
                .unwrap_err()
                .to_string()
                .contains("triangle budget")
        );
        tetra.positions[3][1] = 0.;
        assert!(
            reduce(&mut tetra, 2)
                .unwrap_err()
                .to_string()
                .contains("area")
        );
    }

    #[test]
    fn full_source_budget_reduces_in_bounded_time() {
        let mut m = sheet(200, 0.25, 50501);
        assert_eq!(m.source_triangles, super::super::MAX_SOURCE_TRIANGLES);
        let budget = super::super::MAX_TRIANGLES;
        let started = Instant::now();
        reduce(&mut m, budget).unwrap();
        let elapsed = started.elapsed();
        m.validate(budget).unwrap();
        assert_eq!(m.indices.len() / 3, budget);
        println!(
            "{} to {budget} triangles in {elapsed:?}",
            m.source_triangles
        );
        assert!(elapsed < Duration::from_secs(10));
    }
}
