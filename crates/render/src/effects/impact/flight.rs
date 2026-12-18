//! Analytic trajectories between contacts. The flight time to a wall or
//! floor is found once per launch, independent of render rate and seek.
use super::{
    Blood,
    deposits::Deposit,
    receivers::{Field, Hit},
    sample,
};
use bevy::{
    math::ops::{exp_m1, sin_cos},
    prelude::Vec3,
};
use kernel::{Effect, EffectKind, TICKS_PER_SECOND};

#[derive(Clone, Copy, Debug)]
pub(super) struct Path {
    origin: Vec3,
    velocity: Vec3,
    gravity: Vec3,
    drag: f32,
    pub end: f32,
    pub hit: Option<Hit>,
}

impl Path {
    /// Solve dv/dt = gravity - drag * velocity.
    fn travel(self, t: f32) -> f32 {
        -exp_m1(-self.drag * t) / self.drag
    }

    pub fn at(self, t: f32) -> Vec3 {
        self.position(t, self.travel(t))
    }

    fn position(self, t: f32, s: f32) -> Vec3 {
        self.origin + self.velocity * s + self.gravity * ((t - s) / self.drag)
    }

    pub fn speed(self, t: f32) -> Vec3 {
        self.derivative(self.travel(t))
    }

    fn derivative(self, s: f32) -> Vec3 {
        self.velocity + (self.gravity - self.drag * self.velocity) * s
    }

    pub fn ring(self, t: f32) -> (Vec3, Vec3) {
        let s = self.travel(t);
        (self.position(t, s), self.derivative(s))
    }

    fn trace(
        field: &Field,
        origin: Vec3,
        velocity: Vec3,
        gravity: Vec3,
        drag: f32,
        life: f32,
    ) -> Self {
        let mut path = Self {
            origin,
            velocity,
            gravity,
            drag,
            end: life,
            hit: None,
        };
        let mut p = origin;
        let mut start = 0.;
        // Sweep every chord. Fast fragments cannot step over thin geometry.
        // Refine the chord at the first contact to resolve grazing landings.
        while start < life {
            let mut end = (start + 1. / 30.).min(life);
            let mut q = path.at(end);
            if let Some(mut contact) = field.cast(p, q) {
                for _ in 0..2 {
                    let mid = 0.5 * (start + end);
                    let m = path.at(mid);
                    if let Some(early) = field.cast(p, m) {
                        contact = early;
                        q = m;
                        end = mid;
                    } else if let Some(late) = field.cast(m, q) {
                        contact = late;
                        p = m;
                        start = mid;
                    } else {
                        break;
                    }
                }
                path.end = start + (end - start) * contact.fraction;
                path.hit = Some(contact);
                break;
            }
            start = end;
            p = q;
        }
        path
    }
}

pub(super) struct Fragment {
    pub seed: u32,
    pub radius: f32,
    pub delay: f32,
    pub life: f32,
    pub path: Path,
    pub bounce: Option<Path>,
    pub deposit: Option<Deposit>,
    pub jet: bool,
}

pub(super) struct Flight {
    pub launch: Effect,
    pub fragments: Vec<Fragment>,
    pub reduced: bool,
}

impl Flight {
    pub fn new(launch: Effect, field: &Field, gravity: Vec3, blood: Blood) -> Self {
        let origin = Vec3::from_array(launch.origin);
        let velocity = Vec3::from_array(launch.normal);
        let speed = velocity.length().clamp(0.35, 18.);
        let axis = velocity.normalize();
        let size = (speed / 7.).sqrt().clamp(0.38, 1.3);
        let u = axis.any_orthonormal_vector();
        let v = axis.cross(u);
        let seed = launch
            .origin
            .into_iter()
            .chain(launch.normal)
            .fold(launch.tick as u32 ^ (launch.tick >> 32) as u32, |s, q| {
                s.rotate_left(11) ^ q.to_bits()
            });
        let reduced = blood == Blood::Reduced && launch.kind == EffectKind::Pigment;
        let count = match launch.kind {
            EffectKind::Pigment if reduced => 8,
            EffectKind::Pigment => 84,
            EffectKind::Water => 29,
            EffectKind::Chips => 16,
            EffectKind::HotMetal => 54,
            _ => unreachable!(),
        };
        let mut fragments = Vec::with_capacity(count);
        for id in 0..count {
            let seed = seed.wrapping_add((id as u32).wrapping_mul(0x5d588b65));
            let r = |i| sample(seed, i);
            let (s, c) = sin_cos(id as f32 * 2.3999631 + r(0) * 0.7);
            let side = u * c + v * s;
            let jet = !reduced
                && id < 6
                && matches!(launch.kind, EffectKind::Pigment | EffectKind::Water);
            // The first coherent strands form a fan. Smaller droplets and
            // fine spray have a larger spread and higher area per unit mass.
            let (radius, spread, fraction, drag, life, delay) = match launch.kind {
                EffectKind::Pigment if reduced && id < 2 => (
                    0.005 + 0.0015 * r(1),
                    0.093 + 0.13 * r(2),
                    0.54 + 0.12 * r(3),
                    1.36 + 0.35 * r(4),
                    0.48 + 0.071 * r(5),
                    0.012 * r(6),
                ),
                EffectKind::Pigment if reduced => (
                    0.003 + 0.0035 * r(1),
                    0.08 + 0.46 * r(2),
                    0.22 + 0.32 * r(3),
                    1.8 + r(4),
                    0.28 + 0.27 * r(5),
                    0.026 * r(6),
                ),
                EffectKind::Pigment | EffectKind::Water => {
                    let water = launch.kind == EffectKind::Water;
                    let wet = if water { 0.72 } else { 1. };
                    let end = if water { 1.53 } else { 2. };
                    if jet {
                        (
                            (0.016 + 0.017 * r(1)) * wet,
                            0.024 + id as f32 * 0.068,
                            0.64 + 0.44 * r(2),
                            0.28 + r(3) * 0.34,
                            end,
                            id as f32 * 0.006,
                        )
                    } else if id < 24 {
                        (
                            (0.004 + 0.012 * r(1)) * wet,
                            0.125 + 0.76 * r(2),
                            0.28 + 0.89 * r(3),
                            0.52 + r(4) * 1.03,
                            end,
                            0.05 * r(5),
                        )
                    } else if id < 48 {
                        (
                            (0.0019 + 0.005 * r(1)) * wet,
                            0.35 + 1.65 * r(2),
                            0.18 + 1.18 * r(3),
                            1.15 + r(4) * 2.2,
                            0.51 + 0.6 * r(5),
                            0.083 * r(6),
                        )
                    } else {
                        // The finest mist loses its speed close to the source.
                        (
                            0.0013 + 0.0028 * r(1),
                            0.17 + 2.5 * r(2),
                            0.39 + 0.89 * r(3),
                            3.9 + 5.1 * r(4),
                            0.13 + 0.24 * r(5),
                            0.091 * r(6),
                        )
                    }
                }
                EffectKind::Chips => (
                    0.008 + 0.026 * r(1),
                    0.28 + 2.55 * r(2),
                    0.28 + 0.94 * r(3),
                    0.18 + 0.77 * r(4),
                    1.21,
                    0.03 * r(5),
                ),
                EffectKind::HotMetal => (
                    0.00125 + 0.00274 * r(1),
                    0.12 + 2.18 * r(2),
                    0.24 + 1.16 * r(3),
                    0.62 + 1.77 * r(4),
                    0.21 + 0.50 * r(5),
                    0.026 * r(6),
                ),
                _ => unreachable!(),
            };
            let velocity = (axis + side * spread).normalize() * (speed * fraction);
            let path = Path::trace(field, origin, velocity, gravity, drag, life);
            let mut bounce = None;
            let mut deposit = None;
            if let Some(hit) = path.hit
                && (!reduced || id < 2)
            {
                let incoming = path.speed(path.end);
                if matches!(launch.kind, EffectKind::Pigment | EffectKind::Water) {
                    deposit = Some(Deposit::new(
                        field,
                        hit,
                        incoming,
                        gravity,
                        radius * size,
                        seed,
                        launch.kind,
                    ));
                } else {
                    let restitution = if launch.kind == EffectKind::Chips {
                        0.31
                    } else {
                        0.53
                    };
                    let tangent = incoming.reject_from_normalized(hit.normal);
                    let velocity = tangent * 0.72 - (incoming - tangent) * restitution;
                    bounce = Some(Path::trace(
                        field,
                        hit.point + 0.001 * hit.normal,
                        velocity,
                        gravity,
                        drag,
                        life - path.end,
                    ));
                }
            }
            fragments.push(Fragment {
                radius: radius * size,
                delay,
                life,
                seed,
                path,
                bounce,
                deposit,
                jet,
            });
        }
        Self {
            launch,
            fragments,
            reduced,
        }
    }

    pub fn time(&self, tick: u64) -> f32 {
        (tick - self.launch.tick) as f32 / TICKS_PER_SECOND as f32
    }
}
