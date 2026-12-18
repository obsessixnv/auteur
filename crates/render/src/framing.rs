//! Windowless foreground checks for camera paths. Ray endpoints and hit
//! depths refer to one presentation snapshot, never to collision shapes.
mod mesh;
#[cfg(test)]
mod tests;

use bevy::{
    math::{Quat, Vec3},
    transform::components::Transform,
};
use kernel::{BodyState, View};
use mesh::{Mesh, Ray, Skin};
use std::{collections::BTreeMap, sync::Arc};
use store::{model::Model, mount::Mount};

/// First mesh crossing in front of one sample, in world metres from the eye.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Crossing {
    pub id: u64,
    pub distance: f32,
}

/// Five columns of three rays. The central ray is number 7. A bit of
/// `sampled` is set only when this ray falls on screen in front of the lens.
#[derive(Debug, PartialEq)]
pub struct Coverage {
    pub sampled: u16,
    pub hits: [Option<Crossing>; 15],
    pub screen: Option<[f32; 2]>,
    /// Camera-axis distance to the chosen point, before margin or ray limits.
    pub depth: Option<f32>,
}

struct Part {
    id: u64,
    model: usize,
    mount: Option<Arc<Mount>>,
    opacity: Option<String>,
}

struct Sight<'a> {
    rays: [Ray; 15],
    nearest: [f32; 15],
    hits: &'a mut [Option<Crossing>; 15],
}

impl Sight<'_> {
    fn record(&mut self, i: usize, id: u64, depth: f32) {
        // Rigid and deforming parts can arrive in either ID order.
        if depth < self.nearest[i]
            || (depth == self.nearest[i] && self.hits[i].is_none_or(|hit| id < hit.id))
        {
            self.nearest[i] = depth;
            self.hits[i] = Some(Crossing {
                id,
                distance: depth * self.rays[i].direction.length(),
            });
        }
    }
}

/// Full meshes of rigid bodies, visible mounts and `N.deform` bindings.
/// Excludes additive effects and fully uncovered parts. A partial mask
/// still counts as a blocker. Primitive shapes, standing rigs, lower detail
/// levels, screen overlays and particles are outside this measurement.
pub struct Framing {
    parts: Vec<Part>,
    models: Vec<Mesh>,
    skins: Vec<Skin>,
    lens: Option<[String; 2]>,
}

impl Framing {
    pub fn new(world: &store::World, include: impl Fn(u64) -> bool) -> Self {
        let mut parts = Vec::new();
        let mut models = Vec::new();
        // Pointer equality deduplicates shared allocations. Neither the
        // traversal order nor the reported owner depends on an address.
        let mut loaded = BTreeMap::new();
        let mut add = |id, asset: &Arc<Model>, mount| {
            if include(id) {
                let model = *loaded.entry(Arc::as_ptr(asset)).or_insert_with(|| {
                    models.push(Mesh::new(asset.clone()));
                    models.len() - 1
                });
                let opacity = world.lighting.opacities.get(&id).cloned();
                parts.push(Part {
                    id,
                    model,
                    mount,
                    opacity,
                });
            }
        };
        for (&id, model) in &world.models {
            if !world
                .lighting
                .bodies
                .get(&id)
                .is_some_and(|a| a.finish.additive)
            {
                add(id, model, None);
            }
        }
        for (&id, mount) in &world.lighting.mounts {
            if !mount.appearance.finish.additive {
                add(id, &mount.model, Some(mount.clone()));
            }
        }
        parts.sort_unstable_by_key(|p| p.id);
        Self {
            parts,
            models,
            skins: Skin::selected(&world.deforms, include),
            lens: world.lighting.focus.clone(),
        }
    }

    /// Authored focus distance, pupil diameter and nominal blur radius in
    /// pixels at the chosen point. A zero distance denotes an unbound lens.
    /// Does not measure motion, softness in a source image or occlusion.
    pub fn optics(
        &self,
        view: &View,
        values: &BTreeMap<String, f64>,
        coverage: &Coverage,
        height: u32,
    ) -> Option<[f32; 4]> {
        let depth = coverage.depth.filter(|_| coverage.sampled != 0)?;
        let Some((metres, pupil)) = crate::style::focus::controls(self.lens.as_ref(), values)
        else {
            return Some([depth, 0., 0., 0.]);
        };
        let scale = (view.fov.to_radians() * 0.5).tan().recip();
        let (far, limit) = crate::style::focus::radii(scale, height, metres, pupil);
        Some([
            depth,
            metres,
            pupil,
            (far * (1. - metres / depth)).abs().min(limit),
        ])
    }

    pub fn parts(&self) -> usize {
        self.parts.len() + self.skins.len()
    }

    /// Omit the tested body's mesh, including a skin it helps pose.
    /// Separate attachments and other subjects may still occlude it.
    pub fn parts_except(&self, subject: Option<u64>) -> usize {
        let Some(id) = subject else {
            return self.parts();
        };
        let rigid = self.parts.binary_search_by_key(&id, |p| p.id).is_ok();
        let skins = self.skins.iter().filter(|s| s.contains(id)).count();
        self.parts() - usize::from(rigid) - skins
    }

    /// Sample a central patch of the 16:9 picture around the target. Stop
    /// short of its forward depth by `margin` and never beyond `reach`.
    /// As in a frame draw, poses must be sorted by body ID.
    pub fn sample(
        &self,
        view: &View,
        bodies: &[BodyState],
        values: &BTreeMap<String, f64>,
        target: [f32; 3],
        reach: f32,
        margin: f32,
    ) -> Coverage {
        self.subject(view, bodies, values, (target, None), reach, margin)
    }

    /// Trace one subject of a group at a common pose. Reuse the same
    /// scene index while excluding the tested body's own mesh.
    pub fn subject(
        &self,
        view: &View,
        bodies: &[BodyState],
        values: &BTreeMap<String, f64>,
        (target, subject): ([f32; 3], Option<u64>),
        reach: f32,
        margin: f32,
    ) -> Coverage {
        let mut out = Coverage {
            sampled: 0,
            hits: [None; 15],
            screen: None,
            depth: None,
        };
        let eye = Vec3::from_array(view.position);
        let camera =
            Transform::from_translation(eye).looking_at(Vec3::from_array(view.target), Vec3::Y);
        let offset = Vec3::from_array(target) - eye;
        let local = camera.rotation.conjugate() * offset;
        let depth = -local.z;
        let half = (view.fov.to_radians() * 0.5).tan();
        let stop = reach.min(depth - margin);
        const NEAR: f32 = 0.1;
        if depth < NEAR || !local.is_finite() || !(half > 0. && half.is_finite()) {
            return out;
        }
        let x = local.x / (depth * half);
        // A look-at rotation can introduce a tiny nonzero blur on an
        // exactly aligned subject. Measure depth along the original axis.
        out.depth = Some(offset.dot((Vec3::from_array(view.target) - eye).normalize()));
        let y = local.y / (depth * half);
        out.screen = Some([0.5 + 0.5 * x * 9. / 16., 0.5 - 0.5 * y]);
        if stop < NEAR || x.abs() > 16. / 9. || y.abs() > 1. {
            return out;
        }
        let mut sight = Sight {
            rays: [Ray {
                eye,
                direction: Vec3::ZERO,
                start: NEAR,
            }; 15],
            nearest: [stop; 15],
            hits: &mut out.hits,
        };
        let mut far = 0_f32;
        for (i, ray) in sight.rays.iter_mut().enumerate() {
            let u = x + (i / 3) as f32 * 0.325 - 0.65;
            let v = y + (i % 3) as f32 * 0.28 - 0.28;
            if u.abs() > 16. / 9. || v.abs() > 1. {
                continue;
            }
            out.sampled |= 1 << i;
            ray.direction = camera.rotation * Vec3::new(u * half, v * half, -1.);
            far = far.max(ray.direction.length() * stop);
        }
        for part in &self.parts {
            if Some(part.id) == subject
                || part
                    .opacity
                    .as_ref()
                    .is_some_and(|key| crate::surfaces::opacity::coverage(values, key) == 0)
            {
                continue;
            }
            let pose = if let Some(mount) = &part.mount {
                let Some(pose) = super::part_pose(mount, bodies, values) else {
                    continue;
                };
                pose
            } else {
                let Ok(i) = bodies.binary_search_by_key(&part.id, |b| b.id) else {
                    continue;
                };
                super::PartPose {
                    position: bodies[i].position,
                    rotation: bodies[i].rotation,
                    scale_z: 1.,
                }
            };
            let mesh = &self.models[part.model];
            let from = eye - Vec3::from_array(pose.position);
            let limit = far + mesh.radius * pose.scale_z.max(1.);
            if from.length_squared() > limit * limit || pose.scale_z <= 0. {
                continue;
            }
            let rotation = Quat::from_array(pose.rotation).conjugate();
            let inverse = |p: Vec3| {
                let mut v: Vec3 = rotation * p;
                v.z /= pose.scale_z;
                v
            };
            let origin = inverse(from);
            for i in 0..sight.rays.len() {
                if out.sampled & (1 << i) == 0 {
                    continue;
                }
                let ray = Ray {
                    eye: origin,
                    direction: inverse(sight.rays[i].direction),
                    start: NEAR,
                };
                if let Some(depth) = mesh.hit(&ray, sight.nearest[i]) {
                    sight.record(i, part.id, depth);
                }
            }
        }
        for skin in &self.skins {
            if subject.is_none_or(|id| !skin.contains(id)) {
                skin.trace(bodies, &mut sight, out.sampled);
            }
        }
        out
    }
}
