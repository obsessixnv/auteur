//! A reversed patch disappears under back-face culling. Check the source
//! before simplification, then the actual mesh that will reach the renderer.
use kernel::Result;
use std::collections::HashMap;

struct Vertex {
    index: u32,
    supported: bool,
}

pub(super) struct Check {
    // Weld UV splits and unindexed copies, including signed zero. A hard
    // normal seam can separate two independently drawn sides of a sheet.
    vertices: HashMap<(u32, [u32; 3]), Vertex>,
    directed_edges: HashMap<(u32, u32), usize>,
}

impl Check {
    pub fn new(vertices: usize, corners: usize) -> Self {
        Self {
            vertices: HashMap::with_capacity(vertices),
            directed_edges: HashMap::with_capacity(corners),
        }
    }

    pub fn triangle(
        &mut self,
        face: usize,
        indices: [u32; 3],
        positions: [u32; 3],
        normals: &[[f32; 3]],
        cross: [f64; 3],
    ) -> Result<()> {
        // A smooth normal may be tangent to a cap or face away from one
        // neighbour at a fold. Allow 1e-6 in cosine for f32 rounding.
        let limit = -1e-6 * cross.iter().map(|x| x * x).sum::<f64>().sqrt();
        let mut sum = 0.;
        let mut corners = [0; 3];
        for (i, index) in indices.into_iter().enumerate() {
            let normal = normals[index as usize];
            let dot = cross
                .iter()
                .zip(normal)
                .map(|(x, n)| x * f64::from(n))
                .sum::<f64>();
            sum += dot;
            let key = normal.map(|v| if v == 0. { 0 } else { v.to_bits() });
            let vertex = self.vertices.entry((positions[i], key)).or_insert(Vertex {
                index,
                supported: false,
            });
            vertex.supported |= dot >= limit;
            corners[i] = vertex.index;
        }
        if sum < 3. * limit {
            return Err(
                format!("triangle {face} winding opposes its average vertex normal").into(),
            );
        }
        let [a, b, c] = corners;
        for edge in [(a, b), (b, c), (c, a)] {
            if let Some(other) = self.directed_edges.insert(edge, face) {
                return Err(format!(
                    "triangles {other} and {face} have inconsistent winding along shared edge {edge:?}"
                ).into());
            }
        }
        Ok(())
    }

    pub fn finish(self) -> Result<()> {
        // Keep the first unsupported normal in welded position and
        // normal-bit order, independent of the order of the lookup table.
        if let Some((_, v)) = self
            .vertices
            .iter()
            .filter(|(_, vertex)| !vertex.supported)
            .min_by_key(|(key, _)| *key)
        {
            return Err(format!(
                "normal at vertex {} opposes all adjacent triangles",
                v.index
            )
            .into());
        }
        Ok(())
    }
}

#[test]
fn winding_crosses_a_split_in_uvs_but_distinguishes_hard_normal_seams() {
    let q = std::f32::consts::FRAC_1_SQRT_2;
    let mut m = super::Model {
        positions: vec![
            [0., 0., 0.],
            [1., 0., 0.],
            [0., 1., 0.],
            [-0., 0., 0.],
            [1., 0., 0.],
            [0., 0., -1.],
        ],
        normals: vec![[0., q, q]; 6],
        indices: (0..6).collect(),
        uvs: vec![[0., 0.], [1., 0.], [0., 1.], [0., 1.], [1., 1.], [1., 0.]],
        ..Default::default()
    };
    // Both face normals agree with the shading. Only the repeated
    // direction of the shared edge exposes this reversed fold.
    m.normals[3][0] = -0.;
    let err = m.validate(2).unwrap_err().to_string();
    assert!(
        err.contains("triangles 0 and 1 have inconsistent winding"),
        "{err}"
    );
    m.normals[..3].fill([0., 0., 1.]);
    m.normals[3..].fill([0., 1., 0.]);
    m.validate(2).unwrap();
}

#[test]
fn the_lowest_welded_key_reports_an_unsupported_normal_in_any_order() {
    let normals = [
        [0., 0., 1.],
        [0., 0., 1.],
        [0., 0., -1.],
        [0., 0., 1.],
        [0., 0., 1.],
        [0., 0., -1.],
    ];
    for reverse in [false, true] {
        let mut check = Check::new(6, 6);
        for n in 0..2 {
            let k = if reverse { 1 - n } else { n };
            let triangle = [[0, 1, 2], [3, 4, 5]][k];
            check
                .triangle(n, triangle, triangle, &normals, [0., 0., 1.])
                .unwrap();
        }
        assert_eq!(
            check.finish().unwrap_err().to_string(),
            "normal at vertex 2 opposes all adjacent triangles"
        );
    }
}
