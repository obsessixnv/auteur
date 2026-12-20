//! Collect the explicitly selected, stationary, opaque scene. A colour
//! swatch on a mesh is not a collider and can bounce light without physics.
use super::{
    sky,
    tree::{Face, Tree},
};
use crate::{
    PartPose, colour,
    survey::{draw_transform, primitive_model},
};
use bevy::{
    color::Srgba,
    math::{Vec2, Vec3},
};
use kernel::{BodyKind, Fnv64, Kernel, Result};
use std::collections::BTreeSet;
use store::{
    irradiance::{Plan, selected, valid_selection},
    lighting::{Appearance, Finish},
    model::{Model, Surface, Texture},
};

pub(super) fn linear(c: [f32; 3]) -> Vec3 {
    Vec3::from_array(c.map(Srgba::gamma_function))
}

fn pixel(t: &Texture, uv: Vec2) -> [u8; 3] {
    // Match the native repeat convention. The integrator distributes
    // many samples over these charts; all filtering takes place in linear space.
    let x = ((uv.x.rem_euclid(1.) * t.width as f32) as u32).min(t.width - 1);
    let y = ((uv.y.rem_euclid(1.) * t.height as f32) as u32).min(t.height - 1);
    let i = ((y * t.width + x) * 4) as usize;
    [t.rgba[i], t.rgba[i + 1], t.rgba[i + 2]]
}

pub(super) struct Paint {
    tint: Vec3,
    // Faces retain their insertion serial when the tree partitions them.
    // Only painted meshes need a second array of corner data.
    first: usize,
    colours: Vec<[Vec3; 3]>,
    surface: Option<Surface>,
    finish: Finish,
    lamp: bool,
}

impl Paint {
    pub fn sample(&self, face: &Face, weights: Vec2, lookup: &[f32; 256]) -> (Vec3, Vec3) {
        let mut colour = self.tint;
        if !self.colours.is_empty() {
            let [a, b, c] = self.colours[face.serial as usize - self.first];
            colour *= a * (1. - weights.x - weights.y) + b * weights.x + c * weights.y;
        }
        let mut texture = Vec3::ONE;
        let mut metal = 0.;
        if let Some(s) = &self.surface {
            let uv = face.coord(weights);
            let base = pixel(&s.colour, uv);
            let finish = pixel(&s.roughness, uv);
            texture = Vec3::from_array(base.map(|v| lookup[v as usize]));
            colour *= texture * Vec3::from_array(s.tint);
            metal = finish[2] as f32 * (1. / 255.) * s.metallic_factor;
            if self.finish.masked {
                texture = Vec3::from_array(
                    base.map(|v| lookup[(v as usize * finish[0] as usize + 127) / 255]),
                );
            }
        }
        // Unlit graphics and fixtures already represented by a punctual
        // light contribute no second emitter. Opaque surfaces still occlude.
        if self.finish.unlit {
            return (Vec3::ZERO, Vec3::ZERO);
        }
        let emission = if self.lamp {
            Vec3::ZERO
        } else {
            Vec3::from_array(self.finish.emission.unwrap_or_default()) * texture * sky::brightness()
        };
        (colour * (1. - metal), emission)
    }
}

pub(super) struct Lamp {
    pub material: u32,
    pub centre: Vec3,
    pub colour: Vec3,
    pub range2: f32,
    pub near: f32,
    pub cone: Option<Cone>,
}

pub(super) struct Cone {
    pub axis: Vec3,
    pub scale: f32,
    pub offset: f32,
}

#[derive(Clone, Copy, PartialEq)]
enum Pass {
    Signature,
    Light,
    Clearance,
}

#[derive(Default)]
struct Collected {
    hash: Fnv64,
    faces: Vec<Face>,
    paints: Vec<Paint>,
    lamps: Vec<Lamp>,
    seen: Vec<u64>,
}

pub(super) struct Set {
    pub source: u64,
    pub tree: Tree,
    pub faces: usize,
    pub paints: Vec<Paint>,
    pub lamps: Vec<Lamp>,
}

impl Collected {
    fn add(
        &mut self,
        id: u64,
        pose: PartPose,
        mesh: &Model,
        tint: [f32; 3],
        paint: Appearance,
        pass: Pass,
    ) -> Result<()> {
        if self.seen.len() >= 32_768 || self.faces.len() + mesh.indices.len() / 3 > 2_000_000 {
            return Err("bake supports up to 32768 objects and 2000000 triangles".into());
        }
        let transform = draw_transform(pose);
        let material = self.paints.len() as u32;
        let f = paint.finish;
        let h = &mut self.hash;
        h.write_u64(id);
        h.write_u64(mesh.revision);
        h.write_f32s(&pose.position);
        h.write_f32s(&pose.rotation);
        h.write_f32s(&[pose.scale_z]);
        h.write_f32s(&tint);
        h.write(&[
            f.unlit as u8,
            f.masked as u8,
            f.additive as u8,
            paint.light.is_some() as u8,
        ]);
        h.write_f32s(&f.emission.unwrap_or_default());
        h.write_f32s(&paint.light.unwrap_or_default());
        h.write_f32s(&[paint.shadow_near.unwrap_or_default()]);
        self.seen.push(id);
        if pass != Pass::Clearance
            && let Some([r, g, b, lumens, range]) = paint.light
        {
            if self.lamps.len() >= 64 {
                return Err("select at most 64 static light sources for an irradiance bake".into());
            }
            let intensity = lumens / (4. * std::f32::consts::PI);
            self.lamps.push(Lamp {
                material,
                centre: transform.translation,
                colour: linear([r, g, b]) * intensity,
                range2: range * range,
                near: paint.shadow_near.unwrap_or(0.01),
                cone: None,
            });
        }
        self.paints.push(Paint {
            tint: linear(tint),
            first: self.faces.len(),
            colours: Vec::new(),
            surface: mesh.material.clone(),
            finish: f,
            lamp: paint.light.is_some(),
        });
        if pass == Pass::Signature || f.additive {
            return Ok(());
        }
        for tri in mesh.indices.as_chunks::<3>().0 {
            let points = tri
                .map(|k| transform.transform_point(Vec3::from_array(mesh.positions[k as usize])));
            if points
                .iter()
                .any(|v| !v.is_finite() || v.abs().max_element() > 1_000_000.)
            {
                return Err(format!("invalid static surface coordinates on {id}").into());
            }
            let uv = tri.map(|k| {
                mesh.uvs
                    .get(k as usize)
                    .copied()
                    .map_or(Vec2::ZERO, Vec2::from_array)
            });
            if let Some(face) = Face::new(points, uv, material, self.faces.len() as u32) {
                if pass == Pass::Light && !mesh.colours.is_empty() {
                    self.paints[material as usize]
                        .colours
                        .push(tri.map(|k| Vec3::from_array(mesh.colours[k as usize])));
                }
                self.faces.push(face);
            }
        }
        Ok(())
    }
}

fn collect(w: &store::World, ids: &[[u64; 2]], pass: Pass) -> Result<Collected> {
    let mut target = Collected::default();
    let env = w.lighting.environment;
    target.hash.write(b"auteur/bounce/1");
    target.hash.write(&[env.sun.is_some() as u8]);
    target.hash.write_f32s(&env.sun.unwrap_or_default());
    target.hash.write_f32s(&[env.skylight.unwrap_or(1.)]);
    if let Some(h) = &w.lighting.horizon {
        target.hash.write_u64(h.revision);
        target.hash.write(&[h.full as u8]);
        target.hash.write_f32s(&[h.row, h.yaw, h.blend]);
        if let Some(detail) = &h.detail {
            target.hash.write(b"/sky-detail/1");
            target.hash.write_f32s(&detail.angles);
        }
    }
    let covered: BTreeSet<_> = w
        .skins
        .values()
        .flat_map(|s| &s.parts)
        .chain(w.deforms.values().flat_map(|d| &d.parts))
        .copied()
        .collect();
    let stationary: BTreeSet<_> = w
        .scene
        .bodies
        .iter()
        .filter(|b| b.kind == BodyKind::Static && !covered.contains(&b.id))
        .map(|b| b.id)
        .collect();
    let states = Kernel::new(&w.scene).bodies();
    for (body, p) in w.scene.bodies.iter().zip(&states) {
        let id = body.id;
        if !selected(ids, id) {
            continue;
        }
        if !stationary.contains(&id) || w.skins.contains_key(&id) || w.deforms.contains_key(&id) {
            return Err(
                format!("exclude non-stationary body or joint {id} from the static bake").into(),
            );
        }
        let pose = PartPose {
            position: p.position,
            rotation: p.rotation,
            scale_z: 1.,
        };
        let shape;
        let mesh = if let Some(source) = w.models.get(&id) {
            target.hash.write(&[0]);
            source.as_ref()
        } else {
            match body.shape {
                kernel::Shape::Ball(r) => {
                    target.hash.write(&[1]);
                    target.hash.write_f32s(&[r]);
                }
                kernel::Shape::Box(s) => {
                    target.hash.write(&[2]);
                    target.hash.write_f32s(&s);
                }
                kernel::Shape::Capsule { radius, length } => {
                    target.hash.write(&[3]);
                    target.hash.write_f32s(&[radius, length]);
                }
            }
            shape = if pass != Pass::Signature {
                primitive_model(body.shape)
            } else {
                Model::default()
            };
            &shape
        };
        let default = if mesh.material.is_some() {
            [1.; 3]
        } else {
            colour(body.kind, id)
        };
        let tint = w.colours.get(&id).copied().unwrap_or(default);
        let appearance = w.lighting.bodies.get(&id).copied().unwrap_or_default();
        target.add(id, pose, mesh, tint, appearance, pass)?;
    }
    for (&id, m) in &w.lighting.mounts {
        if !selected(ids, id) {
            continue;
        }
        if !stationary.contains(&m.parent)
            || m.show.is_some()
            || !m.slide.is_empty()
            || !m.rotate.is_empty()
            || m.span.as_ref().is_some_and(|s| {
                !stationary.contains(&s.target) || !s.slide.is_empty() || s.sag.is_some()
            })
        {
            return Err(format!("exclude moving or driven mount {id} from the static bake").into());
        }
        target.hash.write(&[4]);
        let pose = crate::part_pose(m, &states, &w.scene.values)
            .ok_or_else(|| format!("no static pose for mount {id}"))?;
        let tint = w.colours.get(&id).copied().unwrap_or([1.; 3]);
        target.add(id, pose, &m.model, tint, m.appearance, pass)?;
    }
    for (&id, s) in &w.lighting.spots {
        if pass == Pass::Clearance || !selected(ids, id) {
            continue;
        }
        if target.lamps.len() >= 64 {
            return Err("select at most 64 static light sources for an irradiance bake".into());
        }
        if target.seen.len() >= 32_768 {
            return Err("bake supports up to 32768 objects and 2000000 triangles".into());
        }
        // Write the authored cone, not a platform-dependent trigonometric
        // result. Older fields without spotlights keep their signature.
        target.seen.push(id);
        target.hash.write(&[5]);
        target.hash.write_u64(id);
        target.hash.write_f32s(&s.position);
        target.hash.write_f32s(&s.target);
        target.hash.write_f32s(&s.colour);
        target.hash.write_f32s(&[
            s.candela,
            s.range,
            s.inner,
            s.outer,
            s.radius,
            s.shadow_near.unwrap_or_default(),
        ]);
        // Use the same squared cone fade as Bevy 0.20.1 light.rs and
        // pbr_lighting.wesl. The authored peak is already in candela.
        let centre = Vec3::from_array(s.position);
        let cos = bevy::math::ops::cos;
        let outer = cos(s.outer.to_radians());
        let scale = (cos(s.inner.to_radians()) - outer).max(1e-4).recip();
        target.lamps.push(Lamp {
            material: u32::MAX,
            centre,
            colour: linear(s.colour) * s.candela,
            range2: s.range * s.range,
            near: s.shadow_near.unwrap_or(0.01),
            cone: Some(Cone {
                axis: (Vec3::from_array(s.target) - centre).normalize(),
                scale,
                offset: -outer * scale,
            }),
        });
    }
    target.seen.sort_unstable();
    for &[lo, hi] in ids {
        let at = target.seen.partition_point(|&v| v < lo);
        if target.seen.get(at).is_none_or(|&v| v > hi) {
            return Err(format!("empty static bake ID range {lo}:{hi}").into());
        }
    }
    Ok(target)
}

pub(super) fn surfaces(w: &store::World, ids: &[[u64; 2]]) -> Result<Vec<Face>> {
    if !valid_selection(ids) {
        return Err("select 1–128 increasing non-overlapping ID ranges".into());
    }
    if let Some(id) = w.lighting.opacities.keys().find(|&&id| selected(ids, id)) {
        return Err(format!("exclude opacity-controlled object {id} from clearance").into());
    }
    Ok(collect(w, ids, Pass::Clearance)?.faces)
}

pub(super) fn signature(w: &store::World, plan: &Plan) -> Result<u64> {
    plan.cells()?;
    Ok(collect(w, &plan.include, Pass::Signature)?.hash.finish())
}

pub(super) fn scene(w: &store::World, plan: &Plan) -> Result<Set> {
    plan.cells()?;
    let c = collect(w, &plan.include, Pass::Light)?;
    if c.faces.is_empty() {
        return Err("no opaque triangles selected for irradiance".into());
    }
    Ok(Set {
        source: c.hash.finish(),
        faces: c.faces.len(),
        tree: Tree::new(c.faces),
        paints: c.paints,
        lamps: c.lamps,
    })
}
