//! Offline measurements of the surfaces presented to one camera.
//!
//! This is an independent opaque-geometry measurement. It does not alter
//! the simulation or draw an overlay on the frame. Fog, a HUD and a stain
//! can all change the sampled colour without changing the owner underneath.
mod raster;
#[cfg(test)]
mod tests;

use crate::{Model, PartPose, RenderMode, Result, Size, View, detail, surfaces};
use bevy::{
    camera::PerspectiveProjection,
    math::{Mat4, Quat, Vec2, Vec3},
    mesh::{Mesh, VertexAttributeValues},
    transform::components::Transform,
};
use kernel::{BodyState, Scene};
use raster::{Layer, Target, Vertex};
use std::collections::{BTreeMap, BTreeSet};
use store::model::{Occlusion, Texture};

/// A union of inclusive stable-ID intervals. Each subject owns one bit
/// of a sample's projected mask. Overlapping subjects are allowed.
pub type Subject = Vec<[u64; 2]>;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Grid {
    pub size: Size,
    pub step: u32,
    pub columns: u32,
    pub rows: u32,
}

impl Grid {
    pub fn new(size: Size, step: u32) -> Result<Self> {
        // An odd stride visits every phase of a four-by-four opacity mask.
        if !(1..=15).contains(&step) || step.is_multiple_of(2) {
            return Err("survey step must be odd from 1 through 15".into());
        }
        let Size { width, height } = size;
        if width == 0 || height == 0 || width > 8192 || height > 8192 || width * height > 8_388_608
        {
            return Err(
                "survey needs a positive picture up to 8192 per side and 8388608 pixels".into(),
            );
        }
        let (columns, rows) = (width.div_ceil(step), height.div_ceil(step));
        if columns * rows > 524_288 {
            return Err("survey exceeds 524288 samples, increase the grid step".into());
        }
        Ok(Self {
            size,
            step,
            columns,
            rows,
        })
    }

    pub fn x(&self, column: u32) -> u32 {
        (column * self.step + self.step / 2).min(self.size.width - 1)
    }

    pub fn y(&self, row: u32) -> u32 {
        (row * self.step + self.step / 2).min(self.size.height - 1)
    }
}

/// Index zero denotes no opaque surface. A projected bit means that
/// subject reached the sample even if a different object was closer.
#[derive(Clone, Copy, Default, Debug, PartialEq)]
pub struct Sample {
    pub slot: u32,
    pub projected: u32,
    /// Zero-based index in this owner's triangle list before near clipping.
    /// Meaningful only for a nonzero slot. A reduced mesh has its own list.
    pub triangle: u32,
    pub depth_m: f32,
    /// (dU/dx, dV/dx, dU/dy, dV/dy) per pixel at delivery resolution.
    pub duv: [f32; 4],
    id: u64,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Owner {
    pub id: u64,
    pub kind: &'static str,
    pub source: String,
    pub revision: u64,
    pub triangles: u32,
    pub groups: u32,
    pub coverage: u8,
    pub reduced: bool,
    /// Width and height of albedo, normal, finish and authored occlusion.
    /// A zero pair means this mesh has no such map.
    pub maps: [[u32; 2]; 4],
}

#[derive(Debug, PartialEq)]
pub struct Survey {
    pub grid: Grid,
    /// The sample slot for an owner is one more than its vector index.
    pub owners: Vec<Owner>,
    /// Samples are in row-major order starting at the upper left.
    pub samples: Vec<Sample>,
}

struct Painter<'a> {
    camera: Transform,
    target: Target,
    groups: &'a [Subject],
    owners: Vec<Owner>,
    scratch: Vec<Vertex>,
}

pub(crate) fn draw_transform(p: PartPose) -> Transform {
    Transform {
        translation: Vec3::from_array(p.position),
        rotation: Quat::from_array(p.rotation),
        scale: Vec3::new(1., 1., p.scale_z),
    }
}

fn mesh_positions(mesh: &Mesh) -> &[[f32; 3]] {
    let Some(VertexAttributeValues::Float32x3(p)) = mesh.attribute(Mesh::ATTRIBUTE_POSITION) else {
        unreachable!("renderer geometry supplies float positions")
    };
    p
}

pub(crate) fn primitive_model(shape: kernel::Shape) -> Model {
    let mesh = surfaces::primitive(shape);
    let positions = mesh_positions(&mesh).to_vec();
    let indices = mesh.indices().map_or_else(
        || (0..positions.len() as u32).collect(),
        |list| list.iter().map(|i| i as u32).collect(),
    );
    Model {
        positions,
        indices,
        ..Default::default()
    }
}

fn dimensions(t: &Texture) -> [u32; 2] {
    [t.width, t.height]
}

impl Painter<'_> {
    fn owner(
        &mut self,
        id: u64,
        kind: &'static str,
        coverage: u8,
        m: &Model,
        reduced: bool,
    ) -> Layer {
        let groups = self.groups.iter().enumerate().fold(0, |mask, (i, group)| {
            if group.iter().any(|&[a, b]| (a..=b).contains(&id)) {
                mask | (1 << i)
            } else {
                mask
            }
        });
        let maps = m.material.as_ref().map_or([[0; 2]; 4], |s| {
            let ao = match &s.occlusion {
                Some(Occlusion::Packed) => dimensions(&s.roughness),
                Some(Occlusion::Separate(t)) => dimensions(t),
                None => [0, 0],
            };
            [
                dimensions(&s.colour),
                dimensions(&s.normal),
                dimensions(&s.roughness),
                ao,
            ]
        });
        self.owners.push(Owner {
            id,
            kind,
            source: m.file.clone(),
            revision: m.revision,
            triangles: (m.indices.len() / 3) as u32,
            groups,
            coverage,
            reduced,
            maps,
        });
        Layer {
            slot: self.owners.len() as u32,
            id,
            group: groups,
            coverage,
        }
    }

    fn rasterize(
        &mut self,
        layer: Layer,
        m: &Model,
        points: impl Iterator<Item = Vec3>,
    ) -> Result<()> {
        if layer.coverage == 0 {
            return Ok(());
        }
        let eye = self.camera.translation;
        let inverse = self.camera.rotation.inverse();
        self.scratch.clear();
        self.scratch.extend(points.enumerate().map(|(i, p)| {
            let local = inverse * (p - eye);
            Vertex {
                point: Vec3::new(local.x, local.y, -local.z),
                uv: m.uvs.get(i).copied().map_or(Vec2::ZERO, Vec2::from_array),
            }
        }));
        self.target.draw(&self.scratch, &m.indices, layer)
    }

    fn rigid(
        &mut self,
        id: u64,
        kind: &'static str,
        coverage: u8,
        m: &Model,
        pose: PartPose,
    ) -> Result<()> {
        let body = draw_transform(pose);
        let reduced = m.detail.as_ref().filter(|d| {
            detail::use_reduced(
                &detail::corners(m),
                d.pixels,
                &self.camera,
                &body,
                self.target.focal,
                self.target.near,
            )
        });
        let mesh = reduced.map_or(m, |d| &d.reduced);
        let layer = self.owner(id, kind, coverage, m, reduced.is_some());
        self.owners.last_mut().unwrap().triangles = (mesh.indices.len() / 3) as u32;
        self.rasterize(
            layer,
            mesh,
            mesh.positions
                .iter()
                .map(|&p| body.transform_point(Vec3::from_array(p))),
        )
    }

    fn skinned(&mut self, id: u64, binding: Weighted<'_>, palette: &[Mat4]) -> Result<()> {
        let layer = self.owner(id, binding.kind, 16, binding.mesh, false);
        let points = binding
            .positions
            .iter()
            .zip(binding.joints)
            .zip(binding.weights)
            .map(|((&p, joints), weights)| {
                let mut out = Vec3::ZERO;
                for (&index, &weight) in joints.iter().zip(weights) {
                    if weight > 0. {
                        out += weight
                            * palette[usize::from(index)].transform_point3(Vec3::from_array(p));
                    }
                }
                out
            });
        self.rasterize(layer, binding.mesh, points)
    }
}

struct Weighted<'a> {
    kind: &'static str,
    mesh: &'a Model,
    positions: &'a [[f32; 3]],
    joints: &'a [[u16; 4]],
    weights: &'a [[f32; 4]],
}

fn matrix(p: &BodyState) -> Mat4 {
    Mat4::from_rotation_translation(Quat::from_array(p.rotation), Vec3::from_array(p.position))
}

/// Measure a complete frame. Pass the running scene for driven values,
/// including visibility and mount motion, and the level for presentation.
pub fn measure(
    world: &store::World,
    scene: &Scene,
    bodies: &[BodyState],
    view: &View,
    grid: Grid,
    groups: &[Subject],
    mode: RenderMode,
) -> Result<Survey> {
    if Grid::new(grid.size, grid.step)? != grid {
        return Err("inconsistent survey dimensions".into());
    }
    if groups.len() > 32
        || groups
            .iter()
            .any(|g| g.is_empty() || g.iter().any(|[a, b]| b < a))
        || groups.iter().map(Vec::len).sum::<usize>() > 256
    {
        return Err("survey needs up to 32 subjects with at most 256 ordered ID intervals".into());
    }
    if bodies.len() != scene.bodies.len()
        || !bodies.iter().zip(&scene.bodies).all(|(p, b)| p.id == b.id)
        || !bodies.windows(2).all(|a| a[0].id < a[1].id)
    {
        return Err("survey needs all body poses in stable ID order".into());
    }
    let camera = Transform::from_translation(Vec3::from_array(view.position))
        .looking_at(Vec3::from_array(view.target), Vec3::Y);
    let centre = Vec2::new(grid.size.width as f32, grid.size.height as f32) * 0.5;
    let focal = centre.y / (view.fov.to_radians() * 0.5).tan();
    if !focal.is_finite()
        || focal <= 0.
        || !camera.translation.is_finite()
        || !Vec3::from_array(view.target).is_finite()
        || view.target == view.position
    {
        return Err("invalid survey camera".into());
    }
    let mut p = Painter {
        camera,
        groups,
        owners: Vec::new(),
        scratch: Vec::new(),
        target: Target {
            grid,
            centre,
            focal,
            near: PerspectiveProjection::default().near,
            samples: vec![Sample::default(); (grid.columns * grid.rows) as usize],
            triangles: 12_000_000,
            visits: 120_000_000,
        },
    };
    let mut covered = BTreeSet::new();
    let locate = |id: &u64| {
        bodies
            .binary_search_by_key(id, |p| p.id)
            .map(|i| &bodies[i])
            .map_err(|_| format!("missing survey joint {id}"))
    };
    for (&id, hiker) in &world.skins {
        let rig = world.rigs.get(&id).ok_or("missing survey rig")?;
        let mut palette = Vec::with_capacity(hiker.parts.len());
        for (part, &rest) in hiker.parts.iter().zip(&hiker.rest) {
            palette.push(matrix(locate(part)?) * Mat4::from_translation(-Vec3::from_array(rest)));
            covered.insert(*part);
        }
        let hips = [3, 8].map(|i| hiker.rest[i][0] - hiker.rest[2][0]);
        let mesh = crate::skin::bound_mesh(rig, hips);
        p.skinned(
            id,
            Weighted {
                kind: "skin",
                mesh: &rig.mesh,
                positions: mesh_positions(&mesh),
                joints: &rig.joints,
                weights: &rig.weights,
            },
            &palette,
        )?;
    }
    for (&id, binding) in &world.deforms {
        let asset = &binding.asset;
        let mut palette = Vec::with_capacity(binding.parts.len());
        for (part, inverse) in binding.parts.iter().zip(&asset.inverse) {
            palette.push(matrix(locate(part)?) * Mat4::from_cols_array(inverse));
            covered.insert(*part);
        }
        p.skinned(
            id,
            Weighted {
                kind: "deform",
                mesh: &asset.mesh,
                positions: &asset.mesh.positions,
                joints: &asset.joints,
                weights: &asset.weights,
            },
            &palette,
        )?;
    }
    let physical = mode != RenderMode::Judge;
    let coverage_of = |id| {
        world
            .lighting
            .opacities
            .get(&id)
            .filter(|_| physical)
            .map_or(16, |name| surfaces::opacity::coverage(&scene.values, name))
    };
    let mut primitives = BTreeMap::new();
    for (body, state) in scene.bodies.iter().zip(bodies) {
        let id = body.id;
        if covered.contains(&id)
            || (physical
                && world
                    .lighting
                    .bodies
                    .get(&id)
                    .is_some_and(|a| a.finish.additive))
        {
            continue;
        }
        let coverage = coverage_of(id);
        let pose = PartPose {
            position: state.position,
            rotation: state.rotation,
            scale_z: 1.,
        };
        if let Some(model) = world.models.get(&id) {
            p.rigid(id, "model", coverage, model, pose)?;
        } else {
            let (kind, key) = match body.shape {
                kernel::Shape::Box(s) => ("box", s.map(f32::to_bits)),
                kernel::Shape::Ball(r) => ("sphere", [r.to_bits(), 0, 0]),
                kernel::Shape::Capsule { radius, length } => {
                    ("capsule", [radius.to_bits(), length.to_bits(), 0])
                }
            };
            let mesh = primitives
                .entry((kind, key))
                .or_insert_with(|| primitive_model(body.shape));
            p.rigid(id, kind, coverage, mesh, pose)?;
        }
    }
    for (&id, mount) in &world.lighting.mounts {
        if physical && mount.appearance.finish.additive {
            continue;
        }
        if let Some(pose) = crate::part_pose(mount, bodies, &scene.values) {
            p.rigid(id, "mount", coverage_of(id), &mount.model, pose)?;
        }
    }
    Ok(Survey {
        grid,
        owners: p.owners,
        samples: p.target.samples,
    })
}
