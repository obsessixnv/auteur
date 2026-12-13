//! A spun vacuum flask. The section, surface decoration and texel scale
//! use millimetres. glTF positions are in metres about the flask centre.
mod finish;
use super::{Recipe, gltf::base64};
use kernel::Result;
use rmcp::serde_json::{self, json};

const SIDES: usize = 48;
const HEIGHT: f32 = 320.;
const WIDTH: usize = 768;
const ROWS: usize = 1024;
// Reserve 256 rows for the two end faces. Leave a gutter at each edge.
const BASE_ROW: f32 = ROWS as f32 - 4.;
const DENSITY: f32 = (WIDTH - 8) as f32 / HEIGHT;
const DISC: f32 = 108.;
const DISC_ROW: f32 = (ROWS - WIDTH) as f32 * 0.5;
const DISC_V: f32 = DISC_ROW / ROWS as f32;

pub(super) fn build(spec: &Recipe) -> Result<Vec<u8>> {
    let mut words = spec.prompt.split_whitespace();
    let enamel = match (words.next(), words.next(), words.next()) {
        (Some("flask"), Some("juniper"), None) => [14, 72, 67],
        (Some("flask"), Some("ember"), None) => [148, 48, 34],
        (Some("flask"), Some("lagoon"), None) => [21, 64, 109],
        _ => {
            return Err(
                "enamel prompt needs `flask juniper`, `flask ember` or `flask lagoon`".into(),
            );
        }
    };
    let mesh = turn(spec.seed);
    let mut bytes = vec![];
    let mut min = [f32::INFINITY; 3];
    let mut max = [f32::NEG_INFINITY; 3];
    for v in &mesh.vertices {
        for i in 0..3 {
            min[i] = min[i].min(v[i]);
            max[i] = max[i].max(v[i]);
        }
        for f in v {
            bytes.extend_from_slice(&f.to_le_bytes());
        }
    }
    let split = bytes.len();
    for index in &mesh.indices {
        bytes.extend_from_slice(&index.to_le_bytes());
    }
    let maps = finish::maps(enamel, spec.seed)?;
    let count = mesh.vertices.len();
    let data = json!({
        "asset":{"version":"2.0","generator":"eng enamel 1"},
        "scene":0, "scenes":[{"nodes":[0]}], "nodes":[{"mesh":0}],
        "meshes":[{"primitives":[{"attributes":{"POSITION":0,"NORMAL":1,"TEXCOORD_0":2},
                                    "indices":3,"material":0}]}],
        "buffers":[{"uri":format!("data:application/octet-stream;base64,{}", base64(&bytes)),
                    "byteLength":bytes.len()}],
        "bufferViews":[
            {"buffer":0, "byteLength":split,"byteStride":32,"target":34962},
            {"buffer":0,"byteOffset":split,"byteLength":bytes.len()-split,"target":34963}
        ],
        "accessors":[
            {"bufferView":0,"componentType":5126,"count":count,"type":"VEC3","min":min,"max":max},
            {"bufferView":0,"componentType":5126,"count":count,"type":"VEC3","byteOffset":12},
            {"bufferView":0,"componentType":5126,"count":count,"type":"VEC2","byteOffset":24},
            {"bufferView":1,"componentType":5123,"count":mesh.indices.len(),"type":"SCALAR"}
        ],
        "materials":[{"pbrMetallicRoughness":{
            "baseColorTexture":{"index":0},"metallicRoughnessTexture":{"index":1}},
            "normalTexture":{"index":2}}],
        "textures":[{"source":0},{"source":1},{"source":2}],
        "images":maps.map(|png| json!({"uri":format!("data:image/png;base64,{}",base64(&png))}))
    });
    let mut text = serde_json::to_vec_pretty(&data)?;
    text.push(b'\n');
    Ok(text)
}

struct Mesh {
    // Interleaved position, unit normal and UV.
    vertices: Vec<[f32; 8]>,
    indices: Vec<u16>,
}

fn turn(seed: u64) -> Mesh {
    let taper = (seed % 401) as f32 * 0.01 - 2.;
    // (height above the base, radius). Round the heel and shoulder,
    // pinch the neck under its gasket, then roll both edges of the cup.
    let section = [
        (0., 49.),
        (1.5, 52.5),
        (4., 54.),
        (12., 54.),
        (13.5, 52.),
        (15., 52.),
        (16.5, 54.),
        (20., 54.),
        (22., 52.5),
        (24., 51.),
        (28., 51.),
        (206., 51.),
        (211., 51.),
        (215., 50.),
        (220., 46.),
        (226., 36.),
        (229., 34.),
        (234., 34.),
        (235., 36.),
        (237., 36.),
        (238., 33.),
        (243., 33.),
        (244., 42.),
        (245.5, 45.),
        (248., 46.),
        (253., 46.),
        (254., 44.5),
        (256., 44.5),
        (257., 45.5),
        (260., 45.5),
        (307., 42.5 + taper),
        (310., 42.5 + taper),
        (312., 43.5 + taper),
        (315., 43.5 + taper),
        (318., 42. + taper),
        (HEIGHT, 39. + taper),
    ];
    let circle: [[f32; 2]; SIDES] = std::array::from_fn(|i| {
        let angle = std::f64::consts::TAU * (i as f64 / SIDES as f64 - 0.5);
        [libm::sin(angle) as f32, libm::cos(angle) as f32]
    });
    let mut vertices = Vec::new();
    let mut indices = Vec::new();
    for (j, &(h, r)) in section.iter().enumerate() {
        // Bisect the two unit normals in section. A long straight face
        // should carry no more weight than the neighbouring short bevel.
        let (mut radial, mut vertical) = (0., 0.);
        for i in j.saturating_sub(1)..(j + 1).min(section.len() - 1) {
            let dh = section[i + 1].0 - section[i].0;
            let dr = section[i + 1].1 - section[i].1;
            let l = libm::sqrtf(dh * dh + dr * dr);
            radial += dh / l;
            vertical -= dr / l;
        }
        let length = libm::sqrtf(radial * radial + vertical * vertical);
        for i in 0..=SIDES {
            // Reuse the first direction to close the seam exactly.
            let [x, z] = circle[i % SIDES];
            let u = i as f32 / SIDES as f32;
            let v = (BASE_ROW - h * DENSITY) / ROWS as f32;
            let b = vertices.len() as u16;
            vertices.push([
                r * x / 1000.,
                (h - HEIGHT / 2.) / 1000.,
                r * z / 1000.,
                radial * x / length,
                vertical / length,
                radial * z / length,
                u,
                v,
            ]);
            if j > 0 && i < SIDES {
                let a = b - (SIDES + 1) as u16;
                indices.extend([a, a + 1, b, b, a + 1, b + 1]);
            }
        }
    }
    // Flat end faces have their own planar UVs and hard normal seams.
    for (ring, sign, u) in [(0, -1., 0.25), (section.len() - 1, 1., 0.75)] {
        let from = ring * (SIDES + 1);
        let y = vertices[from][1];
        let centre = vertices.len() as u16;
        vertices.push([0., y, 0., 0., sign, 0., u, DISC_V]);
        for (i, [x, z]) in circle.into_iter().enumerate() {
            let [px, _, pz, ..] = vertices[from + i];
            vertices.push([
                px,
                y,
                pz,
                0.,
                sign,
                0.,
                u + x * DISC / WIDTH as f32,
                DISC_V + sign * z * DISC / ROWS as f32,
            ]);
            let a = centre + 1 + i as u16;
            let b = centre + 1 + ((i + 1) % SIDES) as u16;
            indices.extend(if sign > 0. {
                [centre, a, b]
            } else {
                [centre, b, a]
            });
        }
    }
    Mesh { vertices, indices }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::model::checked;
    use kernel::Fnv64;
    use std::{collections::BTreeSet, path::Path};

    const EXAMPLE: &str = include_str!("../../../../scenes/enamel/flask.recipe");

    #[test]
    fn twenty_seeds_rebuild_and_survive_import() -> Result<()> {
        let mut recipe = Recipe::parse(EXAMPLE)?;
        let mut shapes = BTreeSet::new();
        let mut prints = BTreeSet::new();
        // Span the taper range and exercise both unsigned limits.
        for seed in [recipe.seed, u64::MAX]
            .into_iter()
            .chain((0..18).map(|i| i * 23))
        {
            recipe.seed = seed;
            let file = build(&recipe)?;
            assert!(file == build(&recipe)?, "different rebuild at seed {seed}");
            let mesh = checked(
                Path::new("."),
                Path::new("flask.gltf"),
                &recipe,
                &file,
                &mut Fnv64::new(),
            )?;
            assert!(mesh.source_triangles > recipe.triangles);
            assert_eq!(mesh.indices.len() / 3, recipe.triangles);
            assert_eq!(mesh.size()[1], recipe.longest.unwrap());
            assert_eq!(mesh.tangents.len(), mesh.positions.len());
            let mut shape = Fnv64::new();
            for p in mesh.positions {
                shape.write_f32s(&p);
            }
            assert!(
                shapes.insert(shape.finish()),
                "repeated shape at seed {seed}"
            );
            let material = mesh.material.unwrap();
            let mut print = Fnv64::new();
            print.write(&material.colour.rgba);
            assert!(
                prints.insert(print.finish()),
                "repeated print at seed {seed}"
            );
            // Check the three maps have distinct jobs after decoding.
            let mut metal = material.roughness.rgba.as_chunks::<4>().0.iter();
            assert!(metal.clone().any(|p| p[2] > 180 && p[1] < 100));
            assert!(metal.any(|p| p[2] == 0 && p[1] > 150));
            let mut normals = material.normal.rgba.as_chunks::<4>().0.iter();
            assert!(normals.clone().any(|p| p[0] < 72));
            assert!(normals.any(|p| p[1] > 180));
        }
        Ok(())
    }

    #[test]
    fn prompt_selects_the_enamel_and_rejects_extra_words() -> Result<()> {
        let mut recipe = Recipe::parse(EXAMPLE)?;
        let mut outputs = BTreeSet::new();
        for name in ["juniper", "lagoon", "ember"] {
            recipe.prompt = format!("flask {name}");
            assert!(outputs.insert(build(&recipe)?));
        }
        for bad in ["flask", "flask other", "mug ember", "flask ember extra"] {
            recipe.prompt = bad.to_owned();
            assert!(build(&recipe).is_err());
        }
        Ok(())
    }
}
