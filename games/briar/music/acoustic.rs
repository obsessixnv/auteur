//! A stereo room and the small sound sources shared by orchestra and scenery.

pub use std::f64::consts::{PI, TAU};
use std::{fs, path::Path};

pub struct Bank<'a> {
    pub path: &'a Path,
    pub rate: usize,
}

pub struct Take<'a> {
    pub rate: f64,
    pub duration: f64,
    pub rng: Dice,
    pub looping: bool,
    name: &'a str,
    path: &'a Path,
    direct: Vec<[f64; 2]>,
}

impl Bank<'_> {
    pub fn take<'a>(&'a self, name: &'a str, duration: f64, looping: bool) -> Take<'a> {
        let n = (self.rate as f64 * duration).round() as usize;
        let seed = name
            .bytes()
            .fold(53_u64, |a, b| a.wrapping_mul(563) ^ u64::from(b));
        Take {
            name,
            path: self.path,
            duration: n as f64 / self.rate as f64,
            rate: self.rate as f64,
            rng: Dice(seed),
            looping,
            direct: vec![[0.0; 2]; n],
        }
    }
}

pub struct Dice(u64);
impl Dice {
    #[inline]
    pub fn unit(&mut self) -> f64 {
        let mut a = self.0;
        a ^= a << 13;
        a ^= a >> 7;
        a ^= a << 17;
        self.0 = a;
        (a >> 11) as f64 * (1.0 / 9007199254740992.0)
    }
    #[inline]
    pub fn white(&mut self) -> f64 {
        2.0 * self.unit() - 1.0
    }

    pub fn between(&mut self, a: f64, b: f64) -> f64 {
        a + (b - a) * self.unit()
    }
}

#[inline]
pub fn hz(midi: f64) -> f64 {
    438.0 * ((midi - 69.0) / 12.0).exp2()
}

#[inline]
pub fn smooth(t: f64) -> f64 {
    let x = t.clamp(0.0, 1.0);
    x * x * (3.0 - 2.0 * x)
}

#[inline]
pub fn edge(t: f64, total: f64, attack: f64, release: f64) -> f64 {
    smooth(t / attack) * smooth((total - t) / release)
}

#[inline]
pub fn mix(a: f64, b: f64, t: f64) -> f64 {
    a + t * (b - a)
}

/// A band-pass resonator whose centre can change between samples.
#[derive(Default)]
pub struct Band {
    a1: f64,
    a2: f64,
    a3: f64,
    k: f64,
    q1: f64,
    q2: f64,
}

impl Band {
    pub fn new(sr: f64, centre: f64, width: f64) -> Self {
        let mut filter = Self::default();
        filter.tune(sr, centre, width);
        filter
    }

    pub fn tune(&mut self, sr: f64, centre: f64, width: f64) {
        let f = centre.clamp(12.0, sr * 0.43);
        self.k = width / f;
        let g = (PI * f / sr).tan();
        self.a1 = 1.0 / (1.0 + g * (g + self.k));
        self.a2 = self.a1 * g;
        self.a3 = self.a2 * g;
    }

    #[inline]
    pub fn run(&mut self, x: f64) -> f64 {
        let v = x - self.q2;
        let b = self.a1 * self.q1 + self.a2 * v;
        let c = self.q2 + self.a2 * self.q1 + self.a3 * v;
        self.q1 = 2.0 * b - self.q1;
        self.q2 = 2.0 * c - self.q2;
        self.k * b
    }
}

pub struct Source {
    pub rate: f64,
    pub rng: Dice,
    pub data: Vec<f64>,
}

impl Source {
    /// A damped vibrational mode. The pitch initially bends in proportion
    /// to the deflection and then settles as pressure leaves the material.
    pub fn mode(
        &mut self,
        at: f64,
        frequency: f64,
        strength: f64,
        life: f64,
        bend: f64,
        onset: f64,
    ) {
        let rate = self.rate;
        if frequency > rate * 0.42 || at < 0.0 {
            return;
        }
        let start = (at * rate).round() as usize;
        let count = (life * 8.7 * rate) as usize;
        let mut phase = 0.0_f64;
        let mut level = strength;
        let mut attack = 1.0;
        let g = TAU * frequency / rate;
        let fade = (-1.0 / (life * rate)).exp();
        let rise = (-1.0 / (onset * rate)).exp();
        let mut slide = g * bend;
        let glide = (-1.0 / (rate * (life * 0.23).min(0.084))).exp();
        for x in self.data.iter_mut().skip(start).take(count) {
            *x += phase.sin() * level * (1.0 - attack);
            phase += g + slide;
            level *= fade;
            attack *= rise;
            slide *= glide;
        }
    }

    /// Air through a small aperture, bow grit, impact noise or a moving scrape.
    pub fn grit(&mut self, at: f64, centre: f64, width: f64, level: f64, life: f64, onset: f64) {
        let mut band = Band::new(self.rate, centre, width);
        let mut amp = level * (self.rate / width).sqrt();
        let pre = (-1.0 / (self.rate * onset)).exp();
        let tail = (-1.0 / (self.rate * life)).exp();
        let mut hit = 1.0;
        let offset = (at * self.rate).round() as usize;
        for v in self
            .data
            .iter_mut()
            .skip(offset)
            .take((self.rate * life * 8.0) as usize)
        {
            *v += amp * (1.0 - hit) * band.run(self.rng.white());
            hit *= pre;
            amp *= tail;
        }
    }
}

impl Take<'_> {
    pub fn source(&mut self, duration: f64) -> Source {
        self.rng.unit();
        let seed = self.rng.0.wrapping_mul(0xda942042e4dd58b5);
        Source {
            rate: self.rate,
            rng: Dice(seed),
            data: vec![0.0; (self.rate * duration).round() as usize],
        }
    }

    /// Set note dynamics by short-term pressure. A long release does not
    /// make the next plucked note louder at its attack.
    pub fn put(&mut self, at: f64, pan: f64, gain: f64, sample: Source) {
        let n = self.direct.len() as i64;
        let start = (at * self.rate).round() as i64;
        let block = (self.rate * 0.072).round() as usize;
        let high = sample
            .data
            .chunks(block)
            .map(|p| p.iter().map(|x| x * x).sum::<f64>() / block as f64)
            .fold(0.0, f64::max)
            .sqrt();
        assert!(
            high.is_finite() && high > 1e-12,
            "invalid source for {}",
            self.name
        );
        let weight = gain / high;
        let pan = pan.clamp(-1.0, 1.0);
        let l = ((1.0 - pan) * 0.5).sqrt() * weight;
        let r = ((1.0 + pan) * 0.5).sqrt() * weight;
        let offset = (self.rate * 0.00036 * pan.abs()).round() as i64;
        let left = if pan > 0.0 { offset } else { 0 };
        let right = offset - left;
        let total = sample.data.len();
        let end = (self.rate * 0.0035) as usize;
        for (i, &sample) in sample.data.iter().enumerate() {
            let taper = smooth((total - 1 - i) as f64 / end as f64);
            let x = sample * taper;
            let position = start + i as i64;
            for (c, t, level) in [(0, position + left, l), (1, position + right, r)] {
                let t = if self.looping { t.rem_euclid(n) } else { t };
                if t >= 0 && t < n {
                    self.direct[t as usize][c] += x * level;
                }
            }
        }
    }

    /// Pre-roll circular sources through the room before printing the first
    /// sample. Both the performance and its reverberation then join at the wrap.
    pub fn save(mut self, rt: f64, wet: f64, target: f64, peak: f64, mono: bool) {
        let n = self.direct.len();
        let mut room = Room::new(self.rate, rt);
        let mut dc = [0.0; 2];
        let high = 1.0 - (-TAU * 22.0 / self.rate).exp();
        let roll = if self.looping {
            (self.rate * rt * 1.94).ceil() as usize
        } else {
            0
        };
        let mut pcm = Vec::<[f64; 2]>::with_capacity(n);
        for i in 0..roll + n {
            let k = (i + n - (roll % n)) % n;
            let mut raw = self.direct[k];
            let rv = room.run(raw);
            for c in 0..2 {
                let v = raw[c] + wet * rv[c];
                dc[c] += high * (v - dc[c]);
                raw[c] = v - dc[c];
            }
            if i >= roll {
                if mono {
                    raw = [(raw[0] + raw[1]) * 0.5; 2];
                }
                pcm.push(raw);
            }
        }
        let block = (self.rate * 0.24).round() as usize;
        let mut energies: Vec<f64> = pcm
            .chunks(block)
            .map(|part| {
                (part.iter().map(|[a, b]| a * a + b * b).sum::<f64>() / (2 * block) as f64).sqrt()
            })
            .collect();
        energies.sort_by(f64::total_cmp);
        let loud = energies.last().copied().unwrap();
        let middle = energies[(energies.len() - 1) * 4 / 5];
        let boost = target / (0.7 * middle + 0.3 * loud);
        assert!(
            boost.is_finite() && loud > 0.000001,
            "empty take {}",
            self.name
        );
        let channels = if mono { 1_u16 } else { 2 };
        let mut bytes = Vec::with_capacity(n * 4 + 44);
        let size = n as u32 * u32::from(channels) * 2;
        let rate = self.rate as u32;
        bytes.extend(b"RIFF");
        bytes.extend((36 + size).to_le_bytes());
        bytes.extend(b"WAVEfmt ");
        bytes.extend(16_u32.to_le_bytes());
        bytes.extend(1_u16.to_le_bytes());
        bytes.extend(channels.to_le_bytes());
        bytes.extend(rate.to_le_bytes());
        bytes.extend((rate * u32::from(channels) * 2).to_le_bytes());
        bytes.extend((channels * 2).to_le_bytes());
        bytes.extend(16_u16.to_le_bytes());
        bytes.extend(b"data");
        bytes.extend(size.to_le_bytes());
        for (i, frame) in pcm.into_iter().enumerate() {
            let level = if self.looping {
                1.0
            } else {
                edge(
                    i as f64 / self.rate,
                    (n - 1) as f64 / self.rate,
                    0.0014,
                    0.17,
                )
            };
            for x in frame.iter().take(usize::from(channels)) {
                let amp = x * boost;
                assert!(amp.is_finite(), "unstable sample in {}", self.name);
                let shoulder = (amp.abs() / peak - 0.68).max(0.0);
                let out = if shoulder > 0.0 {
                    peak * amp.signum() * (0.68 + 0.32 * (shoulder / 0.32).tanh())
                } else {
                    amp
                };
                let dither = (self.rng.unit() - self.rng.unit()) * 0.72;
                let sample = (level * (32767.0 * out + dither)).round() as i16;
                bytes.extend(sample.to_le_bytes());
            }
        }
        assert!(bytes.len() <= 16 * 1024 * 1024);
        fs::write(self.path.join(format!("{}.wav", self.name)), bytes).unwrap();
    }
}

struct Delay {
    samples: Vec<f64>,
    head: usize,
}
impl Delay {
    fn new(frames: usize) -> Self {
        Self {
            samples: vec![0.0; frames],
            head: 0,
        }
    }
    #[inline]
    fn read(&self) -> f64 {
        self.samples[self.head]
    }
    #[inline]
    fn write(&mut self, input: f64) {
        self.samples[self.head] = input;
        self.head += 1;
        if self.head == self.samples.len() {
            self.head = 0;
        }
    }
    #[inline]
    fn scatter(&mut self, input: f64, r: f64) -> f64 {
        let delayed = self.read();
        let current = input + r * delayed;
        self.write(current);
        delayed - r * current
    }
}

/// A vaulted space. Two pairs of early diffusers feed eight unequal paths.
/// A Householder reflection conserves energy at the junction. Wall absorption
/// and the high frequency loss of the air determine the decay per path.
struct Room {
    diffusion: [Delay; 4],
    lines: [Delay; 8],
    damp: [f64; 8],
    feedback: [f64; 8],
    air: f64,
}
impl Room {
    fn new(rate: f64, rt: f64) -> Self {
        let size = (rt / 3.2).sqrt().clamp(0.53, 1.24);
        let path = [
            0.0311, 0.0419, 0.0531, 0.0607, 0.0677, 0.0761, 0.0829, 0.0983,
        ];
        let frames = |s: f64| Delay::new((rate * s * size).round() as usize | 1);
        Self {
            diffusion: [0.00883, 0.01423, 0.02153, 0.01277].map(frames),
            lines: path.map(frames),
            damp: [0.0; 8],
            feedback: path.map(|s| (-6.907755 * s * size / rt).exp()),
            air: 1.0 - (-TAU * 6200.0 / rate).exp(),
        }
    }
    #[inline]
    fn run(&mut self, input: [f64; 2]) -> [f64; 2] {
        let a = self.diffusion[0].scatter(input[0], 0.56);
        let b = self.diffusion[1].scatter(input[1], 0.58);
        let l = self.diffusion[2].scatter(a, 0.44);
        let r = self.diffusion[3].scatter(b, 0.47);
        let w = [l, r, -l, r, l, -r, -l, -r];
        let mut mean = 0.0;
        for i in 0..8 {
            self.damp[i] += self.air * (self.lines[i].read() - self.damp[i]);
            mean += self.damp[i] * 0.25;
        }
        for (i, x) in w.into_iter().enumerate() {
            self.lines[i].write(0.36 * x + self.feedback[i] * (self.damp[i] - mean));
        }
        let [a, b, c, d, e, f, g, h] = self.damp;
        [
            0.61 * a + 0.55 * b - 0.44 * d + 0.41 * g + 0.13 * l,
            0.63 * c - 0.52 * e + 0.37 * f + 0.48 * h + 0.13 * r,
        ]
    }
}
