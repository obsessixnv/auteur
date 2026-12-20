//! Validate the mapped surface on both sides of reduction. MikkTSpace
//! produces one frame per corner, which can differ at a mirrored UV seam.
use super::Model;
use bevy_mikktspace::{Geometry, TangentSpace};
use kernel::Result;
use std::collections::BTreeMap;

pub(super) fn check(model: &Model) -> Result<()> {
    if model.uvs.len() != model.positions.len()
        || model
            .uvs
            .iter()
            .flatten()
            .any(|v| !v.is_finite() || v.abs() > 65536.)
    {
        return Err(
            "material needs one finite TEXCOORD_0 per vertex, magnitude at most 65536".into(),
        );
    }
    for (n, tri) in model.indices.as_chunks::<3>().0.iter().enumerate() {
        let [a, b, c] = tri.map(|i| model.uvs[i as usize].map(f64::from));
        let area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
        if area.abs() < 1e-14 {
            return Err(format!("triangle {n} has degenerate TEXCOORD_0 projection").into());
        }
    }
    Ok(())
}

struct Corners<'a> {
    mesh: &'a Model,
    values: Vec<Option<[f32; 4]>>,
}

impl Corners<'_> {
    fn index(&self, face: usize, vertex: usize) -> usize {
        self.mesh.indices[3 * face + vertex] as usize
    }
}

impl Geometry for Corners<'_> {
    fn num_faces(&self) -> usize {
        self.mesh.indices.len() / 3
    }
    fn num_vertices_of_face(&self, _: usize) -> usize {
        3
    }
    fn position(&self, f: usize, v: usize) -> [f32; 3] {
        self.mesh.positions[self.index(f, v)]
    }
    fn normal(&self, f: usize, v: usize) -> [f32; 3] {
        self.mesh.normals[self.index(f, v)]
    }
    fn tex_coord(&self, f: usize, v: usize) -> [f32; 2] {
        self.mesh.uvs[self.index(f, v)]
    }
    fn set_tangent(&mut self, frame: Option<TangentSpace>, f: usize, v: usize) {
        self.values[3 * f + v] = frame.map(|t| {
            let [x, y, z, sign] = t.tangent_encoded();
            // Match bevy_mesh 0.20.1's generate_tangents_for_mesh.
            [x, y, z, -sign]
        });
    }
}

/// Report the source vertex of each new seam copy, in append order.
/// Two vertices at the same position can have different skin weights.
pub(super) fn build(mesh: &mut Model, mut split: impl FnMut(usize)) -> Result<()> {
    let mut corners = Corners {
        mesh,
        values: vec![None; mesh.indices.len()],
    };
    bevy_mikktspace::generate_tangents(&mut corners)
        .map_err(|e| format!("normal map cannot generate tangent basis: {e:?}"))?;
    let frames = corners.values;
    let mut seams = BTreeMap::new();
    mesh.tangents = vec![[0.; 4]; mesh.positions.len()];
    for (index, tan) in mesh.indices.iter_mut().zip(frames) {
        let t = tan.ok_or("normal map has an undefined tangent")?;
        let i = *index as usize;
        let length = t[..3].iter().map(|x| x * x).sum::<f32>();
        let dot = t
            .iter()
            .zip(mesh.normals[i])
            .map(|(x, n)| x * n)
            .sum::<f32>();
        if !length.is_finite() || (length - 1.).abs() > 0.01 || dot.abs() > 0.01 || t[3].abs() != 1.
        {
            return Err(format!("normal map has an invalid tangent at vertex {i}").into());
        }
        let current = mesh.tangents[i];
        if current[3] == 0. || current == t {
            mesh.tangents[i] = t;
        } else {
            // The old vertex is still used on its original side of the
            // seam. A new basis must not overwrite previously visited faces.
            *index = *seams.entry((i, t.map(f32::to_bits))).or_insert_with(|| {
                let new = mesh.positions.len() as u32;
                mesh.positions.push(mesh.positions[i]);
                mesh.normals.push(mesh.normals[i]);
                mesh.uvs.push(mesh.uvs[i]);
                if !mesh.colours.is_empty() {
                    mesh.colours.push(mesh.colours[i]);
                }
                mesh.tangents.push(t);
                split(i);
                new
            });
        }
    }
    Ok(())
}
