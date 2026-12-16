//! Offline instrument rack for Vesper Keep. Inputs are the events generated
//! by music.py. No soundfont, runtime synthesizer or audio device is required.
use std::f64::consts::TAU;
use std::fs::File;
use std::io::{self, Read, Write};
use std::path::Path;

const HZ: usize = 24000;
const RATE: f64 = HZ as f64;
const LUT: usize = 65536;
type Pair = [f64; 2];

struct Noise(u32);
impl Noise {
    fn sample(&mut self) -> f64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 17;
        self.0 ^= self.0 << 5;
        (self.0 as i32 as f64) / 2147483648.0
    }
}

fn table() -> Vec<f64> {
    (0..=LUT)
        .map(|i| (TAU * i as f64 / LUT as f64).sin())
        .collect()
}

fn wave(table: &[f64], phase: f64) -> f64 {
    let a = phase * LUT as f64;
    let base = a.floor();
    let i = base as i64 as usize & (LUT - 1);
    table[i] + (a - base) * (table[i + 1] - table[i])
}

fn slope(x: f64) -> f64 {
    let u = x.clamp(0.0, 1.0);
    u * u * (3.0 - 2.0 * u)
}

struct Hall {
    dry: Vec<Pair>,
    looping: bool,
    noise: Noise,
    table: Vec<f64>,
}

fn partials(kind: &str, hz: f64) -> Vec<(f64, f64, f64)> {
    let mut list = Vec::new();
    let mut add = |factor: f64, amplitude: f64, fall: f64| {
        if factor * hz < 10450.0 && amplitude > 0.001 {
            list.push((factor, amplitude, fall));
        }
    };
    match kind {
        "whistle" => {
            for (p, g) in [(1., 0.862), (2.003, 0.228), (3.001, 0.089), (4.1, 0.047)] {
                add(p, g, 0.);
            }
        }
        "bell" => {
            for (p, g, h) in [
                (0.502, 0.51, 1.3),
                (0.9988, 0.62, 2.4),
                (1.003, 0.57, 2.83),
                (1.187, 0.474, 2.8),
                (1.501, 0.206, 3.8),
                (2.003, 0.437, 4.2),
                (2.681, 0.17, 5.6),
                (3.041, 0.105, 6.1),
                (3.964, 0.117, 7.3),
                (5.352, 0.166, 12.0),
                (6.829, 0.061, 15.2),
                (8.64, 0.091, 20.0),
            ] {
                add(p, g, h);
            }
        }
        "glass" | "psaltery" => {
            for i in 1..=12 {
                let p = i as f64;
                let rate = if kind == "glass" { 0.000024 } else { 0.000083 };
                add(
                    p * (1. + rate * p * p),
                    (0.32 + 0.68 * (p * 1.83).sin().abs()) / p.powf(1.37),
                    3.2 + p * 0.68,
                );
            }
        }
        "choir" | "breath" => {
            for i in 1..=20 {
                let p = i as f64;
                let f = p * hz;
                let formant = |centre: f64, width: f64| (-((f - centre) / width).powi(2)).exp();
                let mix = if kind == "choir" {
                    1.21 * formant(718., 175.)
                        + 0.76 * formant(1132., 198.)
                        + 0.22 * formant(2560., 244.)
                } else {
                    1.44 * formant(390., 106.)
                        + 0.88 * formant(788., 202.)
                        + 0.15 * formant(2220., 271.)
                };
                add(p, (0.201 + mix * 0.93) / p.powf(0.87), 0.);
            }
        }
        "organ" => {
            for (p, g) in [
                (0.5, 0.32),
                (1.0, 0.77),
                (1.997, 0.223),
                (2.001, 0.169),
                (3.001, 0.099),
                (4.003, 0.131),
                (6.01, 0.043),
                (8.001, 0.061),
            ] {
                add(p, g, 0.)
            }
        }
        "bow" | "reed" | "brass" => {
            for i in 1..=18 {
                let p = i as f64;
                let f = p * hz;
                let level = match kind {
                    "brass" => 1.08 / p.powf(0.96),
                    "reed" if i % 2 == 0 => 0.12 / p,
                    _ => (0.6 + 0.32 * (p * 1.3).sin().abs()) / p.powf(1.24),
                };
                add(
                    p * (1.0 + 0.000007 * p * p),
                    level * (1.0 + 0.81 * (-((f - 2030.) / 630.).powi(2)).exp()),
                    0.,
                );
            }
        }
        "drum" => {
            for (p, g) in [
                (1., 0.9),
                (1.43, 0.33),
                (1.967, 0.18),
                (2.411, 0.21),
                (3.157, 0.16),
                (4.012, 0.08),
            ] {
                add(p, g, 3.74 + 1.092 * p);
            }
        }
        "wind" | "grit" | "metal" | "air" => (),
        _ => panic!("unknown instrument {kind}"),
    }
    list
}

impl Hall {
    fn new(seconds: f64, looping: bool, seed: u32) -> Self {
        Self {
            dry: vec![[0.; 2]; (seconds * RATE).round() as usize],
            looping,
            noise: Noise(seed.max(1)),
            table: table(),
        }
    }
    fn play(&mut self, kind: &str, specs: [f64; 7]) {
        let [on, hz, time, gain, pan, attack, bend] = specs;
        let mut partials = partials(kind, hz);
        for triple in &mut partials {
            triple.2 = (-triple.2 / (time * RATE)).exp();
        }
        let base = (on * RATE).round() as usize;
        let count = (time * RATE).round() as usize;
        let mut phase = self.noise.sample();
        let pan = pan.clamp(-1., 1.);
        let stereo = [gain * (1. - pan).sqrt(), gain * (1. + pan).sqrt()];
        let timbre = (self.noise.sample() + 1.) * 0.5;
        let whispered = kind == "breath" || kind == "choir";
        let noise = partials.is_empty();
        let depth = match kind {
            "whistle" => 0.0105,
            "bow" => 0.0039,
            "breath" => 0.003,
            "choir" => 0.0043,
            "brass" => 0.001,
            "reed" => 0.0026,
            _ => 0.,
        };
        let rate = 4.47 + 1.18 * timbre;
        let rate = if kind == "whistle" { rate * 2.7 } else { rate };
        let tone = |t: f64| wave(&self.table, t);
        let mut low = 0.;
        let mut high = 0.;
        let hi = (1.0
            - (-TAU * (hz * if kind == "wind" { 1.1 } else { 2.1 }).min(10100.) / RATE).exp())
        .min(1.);
        let lo = 1.0 - (-TAU * hz * if kind == "wind" { 0.37 } else { 0.6 } / RATE).exp();
        let mut filter = 0.;
        let mut vel = 0.;
        let mut drift = 0.;
        let mut step = 0.;
        let filter_rate = 2. * (std::f64::consts::PI * hz.min(3700.) / RATE).sin();
        for j in 0..count {
            let frame = base + j;
            if !self.looping && frame >= self.dry.len() {
                break;
            }
            let i = frame % self.dry.len();
            let t = j as f64 / RATE;
            let u = j as f64 / count as f64;
            let damp = slope(t / attack.max(0.00071))
                * slope(
                    (1. - u)
                        * if matches!(kind, "glass" | "bell" | "psaltery" | "drum" | "grit") {
                            4.71
                        } else {
                            3.71
                        },
                );
            let tremolo = tone(rate * t + timbre)
                + 0.4 * tone((rate - 0.8) * t)
                + 0.51 * tone(0.5 * t + 1.71 * timbre);
            if j % 192 == 0 {
                step = (self.noise.sample() - drift) / 192.;
            }
            drift += step;
            phase += hz / RATE * (1.0 + depth * (tremolo + 0.5 * drift) + bend * (1. - u).powi(3));
            let x = self.noise.sample();
            low += hi * (x - low);
            high += lo * (low - high);
            let band = low - high;
            let mut s = 0.;
            if noise {
                filter += filter_rate * vel;
                vel += filter_rate * (x - filter - 0.167 * vel);
                s = match kind {
                    "wind" => {
                        (0.84 + 0.27 * tone(t * 0.16) + 0.116 * tone(0.067 * t + timbre)) * band
                    }
                    "air" => band,
                    "grit" => band * (1. - u).powi(4),
                    "metal" => (band * 0.5 + filter * 0.11) * (1. - u).powi(3),
                    _ => 0.,
                };
            } else {
                for (p, amp, k) in &mut partials {
                    s += tone(*p * phase + 0.1239 * (*p) * (*p)) * (*amp);
                    *amp *= *k;
                }
                if whispered || kind == "bow" {
                    s = s * (0.937 + 0.049 * tremolo + 0.024 * drift) + band * 0.092;
                }
                if kind == "whistle" {
                    s = s * (0.937 + 0.052 * tremolo + 0.029 * drift) + band * 0.154;
                }
                if kind == "brass" {
                    s = (s * 1.13).tanh();
                }
                if kind == "drum" {
                    s += 0.52 * band * (1. - u).powi(20);
                }
            }
            for (channel, mix) in stereo.into_iter().enumerate() {
                self.dry[i][channel] += s * mix * damp;
            }
        }
    }

    fn chamber(&mut self, wet: f64) {
        // Four staggered delay lengths with an orthogonal scatter. Feed the
        // tail back through the beginning of each continuously running stem.
        let mut lines = [1277, 1709, 2339, 2999].map(|n| vec![0.0; n]);
        let mut filtered = [0.0; 4];
        let length = self.dry.len();
        let pre = if self.looping {
            (4 * HZ).min(length)
        } else {
            0
        };
        let mut result = Vec::with_capacity(length);
        for i in 0..length + pre {
            let j = (i + length - pre) % length;
            let [l, r] = self.dry[j];
            let mut sum = 0.;
            for (k, line) in lines.iter().enumerate() {
                let v = line[i % line.len()];
                filtered[k] += 0.595 * (v - filtered[k]);
                sum += filtered[k];
            }
            for (k, line) in lines.iter_mut().enumerate() {
                let feed = [l, r, -r, l][k] + (sum * 0.5 - filtered[k]) * 0.795;
                let off = i % line.len();
                line[off] = feed;
            }
            if i >= pre {
                let [a, b, c, d] = filtered;
                result.push([
                    l + wet * (a - b + c + d) * 0.43,
                    r + wet * (a + b + c - d) * 0.43,
                ]);
            }
        }
        self.dry = result;
    }

    fn write(&self, file: &Path, rms: f64, ceiling: f64) -> io::Result<()> {
        let mut data = Vec::with_capacity(self.dry.len() * 4 + 44);
        let bytes = (self.dry.len() * 4) as u32;
        data.extend(b"RIFF");
        data.extend((36 + bytes).to_le_bytes());
        data.extend(b"WAVEfmt ");
        data.extend(16u32.to_le_bytes());
        for v in [1u16, 2] {
            data.extend(v.to_le_bytes());
        }
        for v in [HZ as u32, 4 * HZ as u32] {
            data.extend(v.to_le_bytes());
        }
        for v in [4u16, 16] {
            data.extend(v.to_le_bytes());
        }
        data.extend(b"data");
        data.extend(bytes.to_le_bytes());
        let power =
            self.dry.iter().flatten().map(|x| x * x).sum::<f64>() / (2 * self.dry.len()) as f64;
        assert!(power.is_finite() && power > 0.);
        let gain = rms / power.sqrt();
        for (i, pair) in self.dry.iter().enumerate() {
            let f = if self.looping {
                1.
            } else {
                slope((self.dry.len() - i) as f64 / 1800.) * slope(i as f64 / 23.)
            };
            for sample in pair {
                let value = (gain * sample / ceiling).tanh() * ceiling * f;
                data.extend(((value * 32766.).round() as i16).to_le_bytes());
            }
        }
        let mut out = File::create_new(file)?;
        out.write_all(&data)
    }
}

fn main() -> io::Result<()> {
    let target = std::env::args_os().nth(1).expect("one new .wav path");
    let mut input = String::new();
    io::stdin().read_to_string(&mut input)?;
    let mut lines = input.lines();
    let mut header = lines.next().unwrap().split_whitespace();
    let [duration, looping, seed, wet, level, ceiling]: [f64; 6] =
        std::array::from_fn(|_| header.next().unwrap().parse().unwrap());
    assert!(duration > 0. && duration < 170. && (0.0..=1.0).contains(&ceiling));
    let mut hall = Hall::new(duration, looping > 0., seed as u32);
    for line in lines {
        let mut words = line.split_whitespace();
        let kind = words.next().unwrap();
        let specs = std::array::from_fn(|_| words.next().unwrap().parse::<f64>().unwrap());
        hall.play(kind, specs);
    }
    hall.chamber(wet);
    hall.write(Path::new(&target), level, ceiling)
}
