//! Particle meshes rebuilt from launch data.
//! No render frame count, wall clock, alpha sorting or mutable RNG.
mod impact;
mod spray;
pub use impact::Blood;

use bevy::{
    asset::RenderAssetUsages, camera::visibility::NoFrustumCulling, light::NotShadowCaster,
    math::ops::sin_cos, prelude::*,
};
use kernel::{Effect, EffectKind, TICKS_PER_SECOND};

#[derive(Default)]
pub(super) struct Layer {
    pub(super) impact: impact::Layer,
    drawn: Option<(Entity, Handle<Mesh>)>,
    material: Option<Handle<StandardMaterial>>,
    soft: bool,
}

impl Layer {
    pub fn draw(&mut self, world: &mut World, bursts: &[Effect], tick: u64, eye: Option<Quat>) {
        if self.soft != eye.is_some() {
            if let Some((entity, _)) = self.drawn.take() {
                world.despawn(entity);
            }
            self.material = None;
            self.soft = eye.is_some();
        }
        let mut batch = Batch { eye, ..default() };
        for e in bursts {
            if !e.kind.uses_velocity()
                && let Some(age) = e.age(tick)
            {
                batch.add(e, age);
            }
        }
        // Request the transparent pipeline while the window holds its
        // opening pose. A triangle with no area writes no pixels. Keep
        // the mesh present until the material reaches the render app.
        if batch.xyz.is_empty()
            && self.soft
            && world
                .get_non_send::<crate::WindowInput>()
                .is_some_and(crate::WindowInput::preparing)
        {
            batch.face([Vec3::ZERO; 3], [[0.; 4]; 3]);
        }
        if batch.xyz.is_empty() {
            if let Some((entity, _)) = self.drawn.take() {
                world.despawn(entity);
            }
            return;
        }
        let count = batch.xyz.len();
        let mut data = Mesh::new(
            bevy::mesh::PrimitiveTopology::TriangleList,
            RenderAssetUsages::default(),
        )
        .with_inserted_attribute(Mesh::ATTRIBUTE_POSITION, batch.xyz)
        .with_inserted_attribute(Mesh::ATTRIBUTE_NORMAL, vec![[0., 1., 0.]; count])
        .with_inserted_attribute(Mesh::ATTRIBUTE_COLOR, batch.colours);
        if self.soft {
            data.insert_attribute(Mesh::ATTRIBUTE_UV_0, batch.uv);
        }
        if let Some((_, mesh)) = &self.drawn {
            *world.resource_mut::<Assets<Mesh>>().get_mut(mesh).unwrap() = data;
            return;
        }
        let mesh = world.resource_mut::<Assets<Mesh>>().add(data);
        let ink = self.material.get_or_insert_with(|| {
            let texture = self
                .soft
                .then(|| world.resource_mut::<Assets<Image>>().add(spray::brushes()));
            world
                .resource_mut::<Assets<StandardMaterial>>()
                .add(StandardMaterial {
                    unlit: true,
                    base_color_texture: texture,
                    alpha_mode: if self.soft {
                        AlphaMode::Blend
                    } else {
                        AlphaMode::Opaque
                    },
                    cull_mode: None,
                    ..default()
                })
        });
        // Bounds can move across the entire scene between ticks.
        let entity = world
            .spawn((
                Mesh3d(mesh.clone()),
                MeshMaterial3d(ink.clone()),
                NotShadowCaster,
                NoFrustumCulling,
            ))
            .id();
        self.drawn = Some((entity, mesh));
    }
}

type Ink = [f32; 4];

#[derive(Default)]
struct Batch {
    eye: Option<Quat>,
    xyz: Vec<[f32; 3]>,
    colours: Vec<Ink>,
    uv: Vec<[f32; 2]>,
}

// A separate deterministic sample for each property of each particle.
fn sample(seed: u32, lane: u32) -> f32 {
    let a = seed.wrapping_add(lane.wrapping_mul(0x9e3779b9));
    let b = (a ^ (a >> 16)).wrapping_mul(0x21f0aaad);
    let c = (b ^ (b >> 15)).wrapping_mul(0x735a2d97);
    ((c ^ (c >> 15)) >> 8) as f32 / 16777216.
}

impl Batch {
    fn face(&mut self, vertices: [Vec3; 3], colours: [Ink; 3]) {
        self.xyz.extend(vertices.map(|v| v.to_array()));
        self.colours.extend(colours);
        if self.eye.is_some() {
            self.uv.extend([[0.; 2]; 3]);
        }
    }

    fn add(&mut self, e: &Effect, age: u64) {
        let centre = Vec3::from_array(e.origin);
        let axis = Vec3::from_array(e.normal);
        let n = axis.normalize();
        let u = n.any_orthonormal_vector();
        let v = n.cross(u);
        let seed = e
            .origin
            .iter()
            .fold(e.tick as u32, |s, x| s.rotate_left(11) ^ x.to_bits());
        let t = age as f32 / TICKS_PER_SECOND as f32;
        let progress = age as f32 / e.kind.ticks() as f32;
        let count: u32 = match e.kind {
            EffectKind::Dust => 18,
            EffectKind::Sparks => 28,
            EffectKind::Spray => 12,
            _ => return,
        };
        for i in 0..count {
            let r = |index: u32| sample(seed, i * 6 + index);
            let life = 0.66 + 0.34 * r(0);
            let fade = (1. - progress / life).max(0.);
            if fade <= 0. {
                continue;
            }
            let angle = std::f32::consts::TAU * (i as f32 + 0.8 * r(1)) / count as f32;
            let (s, c) = sin_cos(angle);
            let out = u * c + v * s;
            let tangent = n.cross(out);
            match e.kind {
                EffectKind::Dust => {
                    // Fast spreading front with drag. Smaller puffs trail it.
                    let radius = (0.135 + 0.175 * r(2)) * (0.6 + 1.6 * progress) * fade;
                    let travel = 0.14 + (2.6 + 2.9 * r(3)) * t / (1. + 2.6 * t);
                    let p = centre + out * travel + n * (0.045 + t * (0.45 + 0.92 * r(4)));
                    if let Some(eye) = self.eye {
                        self.haze(p, eye, radius * 1.72, fade, r(5));
                    } else {
                        self.puff(p, n, out, tangent, radius);
                    }
                }
                EffectKind::Spray => {
                    let size = axis.length().clamp(0.125, 2.);
                    let jet = n * (2.55 + 3.28 * r(2)) + out * (1.75 + 3.1 * r(3));
                    self.spray(
                        centre,
                        jet * size,
                        size,
                        t,
                        fade,
                        seed.wrapping_add(i).rotate_left(17),
                    );
                }
                EffectKind::Sparks => {
                    // Shards trail their ballistic paths, with the brightest
                    // point at the leading end. Gravity is always world down.
                    let speed = 2.2 + 5.6 * r(2);
                    let velocity = n * (1.55 + 5.4 * r(3)) + out * speed;
                    let path = |a: f32| centre + velocity * a - Vec3::Y * (4.905 * a * a);
                    let tip = path(t);
                    let tail = path((t - 0.066 * fade).max(0.));
                    if let Some(eye) = self.eye {
                        let cross = (tip - tail).cross(eye * Vec3::Z).normalize_or_zero();
                        let w = cross * (0.0025 + 0.006 * r(4)) * fade;
                        let hot = [7., 1.45, 0.24, fade];
                        self.face([tail, tip + w, tip - w], [[1., 0.045, 0.003, 0.], hot, hot]);
                        continue;
                    }
                    let width = (0.018 + 0.041 * r(4)) * fade;
                    self.shard(
                        tail,
                        tip,
                        tangent * width,
                        (out * velocity.dot(n) - n * speed).normalize() * width,
                        fade,
                    );
                }
                _ => unreachable!(),
            }
        }
    }

    // Camera-facing radial gradients in stable simulation order. Vary the
    // perimeter per puff, keeping the outer vertices fully transparent.
    fn haze(&mut self, p: Vec3, eye: Quat, r: f32, fade: f32, phase: f32) {
        let ring = |i: u32| {
            let a = std::f32::consts::TAU * ((i % 12) as f32 / 12. + phase);
            let (s, c) = sin_cos(a);
            let ripple = 1. + 0.14 * sin_cos(3. * a + phase).0;
            eye * Vec3::new(c, s * 0.83, 0.) * (r * ripple)
        };
        let ink = |alpha| [0.52, 0.37, 0.25, alpha * fade];
        for i in 0..12 {
            let (a, b) = (ring(i), ring(i + 1));
            let (u, v) = (p + a * 0.48, p + b * 0.48);
            self.face([p, u, v], [ink(0.32), ink(0.115), ink(0.115)]);
            self.face([u, p + a, v], [ink(0.115), ink(0.), ink(0.115)]);
            self.face([v, p + a, p + b], [ink(0.115), ink(0.), ink(0.)]);
        }
    }

    fn puff(&mut self, p: Vec3, n: Vec3, out: Vec3, tangent: Vec3, r: f32) {
        let sun = [1., 0.91, 0.65, 1.];
        let middle = [0.89, 0.67, 0.43, 1.];
        let base = [0.52, 0.32, 0.21, 1.];
        let ring = |i: u32| {
            let (s, c) = sin_cos(std::f32::consts::TAU * (i % 7) as f32 / 7.);
            p + (out * c + tangent * (1.25 * s)) * r
        };
        for i in 0..7 {
            let (a, b) = (ring(i), ring(i + 1));
            let high = |q: Vec3| p + (q - p) * 0.69 + n * r * 0.76;
            let low = |q: Vec3| p + (q - p) * 0.76 - n * r * 0.54;
            let (ah, bh, al, bl) = (high(a), high(b), low(a), low(b));
            self.face([p + n * r, ah, bh], [sun; 3]);
            self.face([ah, a, b], [sun, middle, middle]);
            self.face([ah, b, bh], [sun, middle, sun]);
            self.face([al, b, a], [base, middle, middle]);
            self.face([al, bl, b], [base, base, middle]);
            self.face([p - n * r * 0.79, bl, al], [base; 3]);
        }
    }

    fn shard(&mut self, tail: Vec3, tip: Vec3, u: Vec3, v: Vec3, fade: f32) {
        let head = [1., 0.55 + 0.45 * fade, 0.07 + 0.52 * fade, 1.];
        let flame = [1., 0.24 + 0.4 * fade, 0.014, 1.];
        let ember = [0.7, 0.042, 0.008, 1.];
        let p = tip * 0.78 + tail * 0.22;
        let ring = [p + u, p + v, p - u, p - v];
        for i in 0..4 {
            let (a, b) = (ring[i], ring[(i + 1) % 4]);
            self.face([tip, a, b], [head, flame, flame]);
            self.face([tail, b, a], [ember, flame, flame]);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_a_preparing_window_requests_an_empty_soft_particle_mesh() {
        let mut world = World::new();
        world.init_resource::<Assets<Mesh>>();
        world.init_resource::<Assets<Image>>();
        world.init_resource::<Assets<StandardMaterial>>();
        let mut layer = Layer::default();
        let eye = Some(Quat::IDENTITY);
        layer.draw(&mut world, &[], 80, eye);
        assert!(layer.drawn.is_none(), "offscreen frames need no warmup");

        let mut input = crate::WindowInput::default();
        input.preparing = true;
        world.insert_non_send(input);
        layer.draw(&mut world, &[], 80, None);
        assert!(layer.drawn.is_none());
        layer.draw(&mut world, &[], 80, eye);
        let mesh = &layer.drawn.as_ref().unwrap().1;
        let mesh = world.resource::<Assets<Mesh>>().get(mesh).unwrap();
        let positions = mesh
            .attribute(Mesh::ATTRIBUTE_POSITION)
            .unwrap()
            .as_float3()
            .unwrap();
        assert_eq!(positions, &[[0.; 3]; 3]);
        let material = layer.material.clone();

        world.non_send_mut::<crate::WindowInput>().preparing = false;
        layer.draw(&mut world, &[], 80, eye);
        assert!(layer.drawn.is_none());
        let dust = Effect {
            tick: 81,
            kind: EffectKind::Dust,
            origin: [0.; 3],
            normal: [0., 1., 0.],
        };
        layer.draw(&mut world, &[dust], 82, eye);
        let mesh = &layer.drawn.as_ref().unwrap().1;
        assert!(
            world
                .resource::<Assets<Mesh>>()
                .get(mesh)
                .unwrap()
                .count_vertices()
                > 3
        );
        assert_eq!(layer.material, material);
    }

    #[test]
    fn soft_dust_fades_to_a_transparent_edge_at_a_repeatable_position() {
        let dust = Effect {
            tick: 20,
            kind: EffectKind::Dust,
            origin: [0.; 3],
            normal: [0., 1., 0.],
        };
        let sample = |age| {
            let mut mesh = Batch {
                eye: Some(Quat::IDENTITY),
                ..default()
            };
            mesh.add(&dust, age);
            assert!(mesh.colours.iter().any(|rgba| rgba[3] == 0.));
            assert!(mesh.colours.iter().any(|rgba| rgba[3] > 0. && rgba[3] < 1.));
            (mesh.xyz, mesh.colours)
        };
        let first = sample(6);
        assert_ne!(first, sample(13));
        assert_eq!(first, sample(6));
    }

    #[test]
    fn spray_has_bounded_speed_gravity_and_repeatable_fading() {
        let draw = |eye, axis: f32, age| {
            let mut mesh = Batch { eye, ..default() };
            mesh.add(
                &Effect {
                    kind: EffectKind::Spray,
                    tick: 140,
                    origin: [0.; 3],
                    normal: [0., axis, 0.],
                },
                age,
            );
            let budget = if eye.is_some() { 456 } else { 720 };
            assert!(mesh.xyz.len() <= budget * 3);
            assert_eq!(
                mesh.uv.len(),
                if eye.is_some() { mesh.xyz.len() } else { 0 }
            );
            assert_eq!(mesh.xyz.len(), mesh.colours.len());
            assert!(mesh.xyz.iter().flatten().all(|n| n.is_finite()));
            assert!(mesh.colours.iter().all(|c| (0.0..=1.0).contains(&c[3])));
            (mesh.xyz, mesh.colours)
        };
        for eye in [
            None,
            Some(Quat::IDENTITY),
            Some(Quat::from_rotation_x(std::f32::consts::FRAC_PI_2)),
        ] {
            assert_eq!(draw(eye, 0.125, 3), draw(eye, 1. / 1024., 3));
            assert_eq!(draw(eye, 2., 3), draw(eye, 128., 3));
            let (early, colours) = draw(eye, 0.5, 6);
            let (late, _) = draw(eye, 0.5, 27);
            let mean_y = |v: &[[f32; 3]]| v.iter().map(|p| p[1]).sum::<f32>() / v.len() as f32;
            assert!(mean_y(&early) > 0.05 && mean_y(&late) < -0.1);
            if eye.is_some() {
                assert!(colours.iter().any(|c| c[3] > 0. && c[3] < 1.));
            }
            assert_eq!((early, colours), draw(eye, 0.5, 6));
            assert!(draw(eye, 1., 42).0.is_empty());
        }
    }

    #[test]
    fn emitters_follow_a_side_wall_and_leave_the_surface() {
        for kind in [EffectKind::Dust, EffectKind::Sparks, EffectKind::Spray] {
            let effect = Effect {
                tick: 67,
                kind,
                origin: [2., 0., 0.],
                normal: [-4., 0., 0.],
            };
            let model = |age| {
                let mut mesh = Batch::default();
                mesh.add(&effect, age);
                assert!(mesh.xyz.len() > 400);
                assert_eq!(mesh.xyz.len(), mesh.colours.len());
                assert!(mesh.xyz.iter().flatten().all(|v| v.is_finite()));
                let mean = mesh.xyz.iter().map(|p| p[0]).sum::<f32>() / (mesh.xyz.len() as f32);
                (mesh.xyz, mean)
            };
            let (before, x) = model(5);
            let (after, y) = model(13);
            assert!(x < 1.95 && y < x - 0.045, "{kind:?} at {x}, then {y}");
            assert_ne!(before, after);
            assert_eq!(before, model(5).0, "drawing backwards must be exact");
        }
    }
}
