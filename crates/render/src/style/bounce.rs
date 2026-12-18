//! Bake the scene's measured sky visibility, glowing surfaces and one
//! diffuse reflection into a portable six-direction irradiance grid.
pub mod clearance;
mod scene;
mod tree;

use super::sky;
use bevy::{color::Srgba, math::Vec3};
use kernel::Result;
use std::{
    f32::consts::PI,
    sync::atomic::{AtomicUsize, Ordering},
    thread,
};
use store::{
    World,
    irradiance::{Cube, Field, Plan},
};

/// Record the scale of the work, including any probes inside solid walls.
#[derive(Debug)]
pub struct Bake {
    pub field: Field,
    pub surfaces: usize,
    pub triangles: usize,
    pub lights: usize,
    pub embedded: usize,
    pub filled: usize,
    pub clipped: usize,
    pub peak: f32,
}

pub fn signature(world: &World, plan: &Plan) -> Result<u64> {
    scene::signature(world, plan)
}

struct Sample {
    direction: Vec3,
    sky: Vec3,
    // Cosine-weighted hemisphere, positive local Z.
    next: Vec3,
}

struct Integrator<'a> {
    scene: scene::Set,
    sky: Option<sky::Panorama<'a>>,
    power: f32,
    solar: Vec3,
    sun: Vec3,
    linear: [f32; 256],
    rays: Vec<Sample>,
}

impl<'a> Integrator<'a> {
    fn new(world: &'a World, plan: &Plan) -> Result<Self> {
        let scene = scene::scene(world, plan)?;
        let env = world.lighting.environment;
        let sky = world.lighting.horizon.as_ref().map(sky::Panorama::new);
        let power = sky::brightness() * env.skylight.unwrap_or(1.);
        let (light, view) = super::sun(true, env.sun);
        let sun = view.rotation * Vec3::Z;
        let rgb = light.color.to_linear();
        let solar = Vec3::new(rgb.red, rgb.green, rgb.blue) * (light.illuminance / PI);
        let linear = std::array::from_fn(|i| Srgba::gamma_function(i as f32 / 255.));
        let mut this = Self {
            scene,
            sky,
            power,
            sun,
            solar,
            linear,
            rays: Vec::new(),
        };
        for i in 0..plan.samples {
            // Equal-area spiral. Use a decorrelated cosine sequence for
            // the sky ray so primary and reflected azimuth cannot lock.
            let y = 1. - (2 * i + 1) as f32 / plan.samples as f32;
            let r = (1. - y * y).sqrt();
            let (s, c) = (i as f32 * 2.399_963_1).sin_cos();
            let direction = Vec3::new(c * r, y, s * r);
            let u = i
                .wrapping_mul(0x9e3779b9)
                .reverse_bits()
                .wrapping_add(0x289a73a5);
            let v = i
                .wrapping_mul(0xb5297a4d)
                .rotate_right(16)
                .wrapping_add(0x74e93b91);
            let x = (u >> 8) as f32 / 16_777_216.;
            let angle = (v >> 8) as f32 * (2. * PI / 16_777_216.);
            let (sa, ca) = angle.sin_cos();
            let next = Vec3::new(ca * x.sqrt(), sa * x.sqrt(), (1. - x).sqrt());
            this.rays.push(Sample {
                direction,
                sky: this.sky_at(direction),
                next,
            });
        }
        Ok(this)
    }

    fn sky_at(&self, dir: Vec3) -> Vec3 {
        if self.power == 0. {
            return Vec3::ZERO;
        }
        let rgb = match &self.sky {
            Some(image) => image.sample(dir),
            None => sky::paint(dir),
        };
        Vec3::from_array(rgb.map(|c| self.linear[c as usize])) * self.power
    }

    fn reflected(&self, p: Vec3, n: Vec3, hemi: Vec3) -> Vec3 {
        let scene = &self.scene;
        let mut light = Vec3::ZERO;
        let cosine = n.dot(self.sun);
        if cosine > 0.
            && self.solar != Vec3::ZERO
            && !scene.tree.blocked(p, self.sun, f32::INFINITY, u32::MAX)
        {
            light += self.solar * cosine;
        }
        if self.power > 0. {
            let (a, b) = n.any_orthonormal_pair();
            let next = a * hemi.x + b * hemi.y + n * hemi.z;
            if !scene.tree.blocked(p, next, f32::INFINITY, u32::MAX) {
                light += self.sky_at(next);
            }
        }
        for lamp in &scene.lamps {
            let d = lamp.centre - p;
            let d2 = d.length_squared();
            if d2 >= lamp.range2 || d2 < 1e-8 || d.dot(n) <= 0. {
                continue;
            }
            let distance = d2.sqrt();
            let dir = d / distance;
            let weight = lamp.cone.as_ref().map_or(1., |c| {
                (c.axis.dot(-dir) * c.scale + c.offset).clamp(0., 1.)
            });
            if weight <= 0. {
                continue;
            }
            if scene
                .tree
                .blocked(p, dir, distance - lamp.near, lamp.material)
            {
                continue;
            }
            let fraction = d2 / lamp.range2;
            let falloff = weight * (1. - fraction * fraction);
            light += lamp.colour * (falloff * falloff * dir.dot(n) / (PI * d2.max(0.01)));
        }
        light
    }

    fn sample(&self, eye: Vec3) -> Option<Cube> {
        let mut sum = [Vec3::ZERO; 6];
        let mut total = [0.; 6];
        let mut back = 0;
        for ray in &self.rays {
            let dir = ray.direction;
            let radiance = if let Some(hit) = self.scene.tree.first(eye, dir) {
                let n = hit.face.normal;
                if n.dot(dir) >= 0. {
                    back += 1;
                    Vec3::ZERO
                } else {
                    let uv = hit.face.coord(hit.uv);
                    let surface = &self.scene.paints[hit.face.material as usize];
                    let (diffuse, emitter) = surface.sample(uv, &self.linear);
                    let p = eye + dir * hit.distance + n * 0.001;
                    if diffuse == Vec3::ZERO {
                        emitter
                    } else {
                        emitter + diffuse * self.reflected(p, n, ray.next)
                    }
                }
            } else {
                ray.sky
            };
            for axis in 0..3 {
                let face = 2 * axis + usize::from(dir[axis] < 0.);
                let weight = dir[axis].abs();
                sum[face] += radiance * weight;
                total[face] += weight;
            }
        }
        // A cell surrounded by outward-facing triangles would make a
        // black seam across a wall. Borrow once from the open cells.
        if back * 2 > self.rays.len() {
            return None;
        }
        Some(std::array::from_fn(|face| {
            (sum[face] / total[face]).to_array()
        }))
    }
}

fn origin(plan: &Plan, i: usize) -> Vec3 {
    let [nx, ny, _] = plan.size;
    let i = i as u32;
    let cell = [i % nx, i / nx % ny, i / (nx * ny)];
    Vec3::from_array(std::array::from_fn(|a| {
        plan.min[a] + (cell[a] as f32 + 0.5) * (plan.max[a] - plan.min[a]) / plan.size[a] as f32
    }))
}

fn fill(cells: &[Option<Cube>], i: usize, size: [u32; 3]) -> Option<Cube> {
    let mut total = 0.;
    let mut sum = [[0.; 3]; 6];
    let mut stride = 1;
    for n in size {
        let n = n as usize;
        let p = (i / stride) % n;
        for other in [
            if p > 0 { Some(i - stride) } else { None },
            (p + 1 < n).then_some(i + stride),
        ]
        .into_iter()
        .flatten()
        {
            if let Some(cube) = &cells[other] {
                for (out, x) in sum.iter_mut().flatten().zip(cube.iter().flatten()) {
                    *out += x
                }
                total += 1.;
            }
        }
        stride *= n;
    }
    (total > 0.).then(|| sum.map(|rgb| rgb.map(|c| c / total)))
}

/// CPU-only and schedule independent. Every cell integrates the same rays
/// in the same order, regardless of which worker owned its block.
pub fn bake(world: &World, plan: Plan, jobs: usize) -> Result<Bake> {
    let n = plan.cells()?;
    if !(1..=32).contains(&jobs) {
        return Err("use 1–32 light bake workers".into());
    }
    let engine = Integrator::new(world, &plan)?;
    let next = AtomicUsize::new(0);
    let mut cells = vec![None; n];
    thread::scope(|scope| -> Result<()> {
        let mut handles = Vec::new();
        for _ in 0..jobs.min(n) {
            handles.push(thread::Builder::new().spawn_scoped(scope, || {
                let mut blocks = Vec::new();
                loop {
                    let base = next.fetch_add(16, Ordering::Relaxed);
                    if base >= n {
                        break;
                    }
                    let chunk = (base..(base + 16).min(n))
                        .map(|k| engine.sample(origin(&plan, k)))
                        .collect::<Vec<_>>();
                    blocks.push((base, chunk));
                }
                blocks
            })?);
        }
        for handle in handles {
            for (base, chunk) in handle.join().map_err(|_| "irradiance bake worker failed")? {
                cells[base..base + chunk.len()].copy_from_slice(&chunk);
            }
        }
        Ok(())
    })?;
    let embedded = cells.iter().filter(|c| c.is_none()).count();
    if embedded == n {
        return Err("all irradiance probes lie inside geometry, move the bounds".into());
    }
    let (mut filled, mut clipped, mut peak) = (0, 0, 0f32);
    let mut cubes = Vec::with_capacity(n);
    for (i, c) in cells.iter().enumerate() {
        let mut cube = c.unwrap_or_else(|| {
            let value = fill(&cells, i, plan.size);
            filled += usize::from(value.is_some());
            value.unwrap_or_default()
        });
        for v in cube.iter_mut().flatten() {
            if !v.is_finite() || *v < 0. {
                return Err("invalid diffuse light response".into());
            }
            peak = peak.max(*v);
            if *v > 65_504. {
                clipped += 1;
                *v = 65_504.;
            }
        }
        cubes.push(cube);
    }
    let scene = &engine.scene;
    Ok(Bake {
        field: Field {
            plan,
            source: scene.source,
            cubes,
        },
        surfaces: scene.paints.len(),
        triangles: scene.faces,
        lights: scene.lamps.len(),
        embedded,
        filled,
        clipped,
        peak,
    })
}

#[cfg(test)]
mod tests;
