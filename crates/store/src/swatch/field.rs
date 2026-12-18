//! Continuous tile coordinates. A layer always wraps an integral number
//! of cells, so a warped site may cross either edge before sampling.
use super::recipe::{Axis, Recipe, Wear};

#[inline]
pub(super) fn mix(a: f32, b: f32, t: f32) -> f32 {
    a + (b - a) * t
}

#[inline]
pub(super) fn smooth(a: f32, b: f32, x: f32) -> f32 {
    let t = ((x - a) / (b - a)).clamp(0., 1.);
    t * t * (3. - 2. * t)
}

#[inline]
fn hash(seed: u32, x: i32, y: i32) -> u32 {
    let h = seed ^ (x as u32).wrapping_mul(0x9e3779b9) ^ (y as u32).wrapping_mul(0x85ebca77);
    let h = (h ^ h >> 16).wrapping_mul(0x7feb352d);
    let h = (h ^ h >> 15).wrapping_mul(0x846ca68b);
    h ^ h >> 16
}

#[derive(Clone, Copy)]
pub(super) struct Site {
    pub uv: [f32; 2],
    pub seed: u32,
    pub span: f32,
    pub pitch: f32,
}

pub(super) struct Cell {
    /// Nearest radius and half the distance gap to the next centre.
    pub radius: f32,
    pub edge: f32,
    pub tint: f32,
}

impl Site {
    pub fn new(s: &Recipe, i: usize) -> Self {
        let n = s.pixels;
        Self {
            uv: [i % n, i / n].map(|c| (c as f32 + 0.5) / n as f32),
            seed: s.seed,
            span: s.mm(),
            pitch: s.pitch(),
        }
    }

    pub fn pressure(self, wear: Option<&Wear>, mask: Option<u16>) -> f32 {
        match wear {
            None => 0.,
            Some(Wear::Exposed { amount }) => *amount,
            Some(Wear::Mask { amount, .. }) => amount * mask.unwrap() as f32 / 65535.,
            Some(Wear::Band {
                amount,
                centre,
                across,
                width_mm,
            }) => {
                let x = match across {
                    Axis::U => self.uv[0],
                    Axis::V => self.uv[1],
                };
                let delta = (x - centre).abs();
                let d = self.span * delta.min(1. - delta);
                amount * smooth(0.5 * width_mm, 0.1 * width_mm, d)
            }
        }
    }

    pub fn shifted(self, x_mm: f32, y_mm: f32) -> Self {
        let uv = [self.uv[0] + x_mm / self.span, self.uv[1] + y_mm / self.span];
        Self { uv, ..self }
    }

    /// Suppress features narrower than the pixel footprint. Reducing
    /// resolution should remove fine grains without inflating them.
    pub fn resolved(self, mm: f32) -> f32 {
        smooth(0.9, 2.25, mm / self.pitch)
    }

    pub fn noise(self, layer: u32, mm: f32) -> f32 {
        self.streak(layer, mm, mm)
    }

    pub fn streak(self, layer: u32, x_mm: f32, y_mm: f32) -> f32 {
        let amplitude = self.resolved(x_mm.min(y_mm));
        if amplitude == 0. {
            return 0.;
        }
        let [w, h] = [x_mm, y_mm].map(|size| (self.span / size).round().max(2.) as i32);
        let x = self.uv[0] * w as f32;
        let y = self.uv[1] * h as f32;
        let (ix, iy) = (x.floor() as i32, y.floor() as i32);
        let (a, b) = (smooth(0., 1., x - ix as f32), smooth(0., 1., y - iy as f32));
        let seed = self.seed.wrapping_add(layer.wrapping_mul(0xc2b2ae35));
        let at = |i: i32, j: i32| {
            let code = hash(seed, i.rem_euclid(w), j.rem_euclid(h));
            (code >> 8) as f32 * (1. / 8388608.) - 1.
        };
        let row = |j| mix(at(ix, j), at(ix + 1, j), a);
        amplitude * mix(row(iy), row(iy + 1), b)
    }

    /// One site per jittered cell. An independent tint gives mineral
    /// inclusions, pores and hammer strikes repeatable identities.
    pub fn cell(self, layer: u32, x_mm: f32, y_mm: f32) -> Cell {
        let [w, h] = [x_mm, y_mm].map(|size| (self.span / size).round().max(2.) as i32);
        let x = self.uv[0] * w as f32;
        let y = self.uv[1] * h as f32;
        let (ix, iy) = (x.round() as i32, y.round() as i32);
        let seed = self.seed.wrapping_add(layer.wrapping_mul(0xc2b2ae35));
        let mut nearest = f32::MAX;
        let mut next = f32::MAX;
        let mut tint = 0.;
        for j in iy - 2..iy + 2 {
            for i in ix - 2..ix + 2 {
                let code = hash(seed, i.rem_euclid(w), j.rem_euclid(h));
                let jitter = |shift| (code >> shift & 1023u32) as f32 * (0.78 / 1023.) + 0.11;
                let dx = x - i as f32 - jitter(0);
                let dy = y - j as f32 - jitter(10);
                let d = dx * dx + dy * dy;
                if d < nearest {
                    next = nearest;
                    nearest = d;
                    tint = (code >> 20) as f32 / 2047.5 - 1.;
                } else {
                    next = next.min(d);
                }
            }
        }
        let radius = libm::sqrtf(nearest);
        Cell {
            radius,
            edge: (libm::sqrtf(next) - radius) * 0.5,
            tint,
        }
    }
}
