//! Players for the chamber score. Note numbers are semitones, pressure and
//! articulation are continuous. Every bow and every breath gets its own take.

use crate::acoustic::*;

#[derive(Clone, Copy, PartialEq)]
pub enum Bow {
    Bass,
    Cello,
    Viola,
    Ponticello,
    Harmonic,
}

const TABLE: usize = 1024;
type Wave = [f64; TABLE];

#[inline]
fn lookup(table: &Wave, phase: f64) -> f64 {
    let p = phase * TABLE as f64;
    let j = p as usize;
    mix(table[j % TABLE], table[(j + 1) % TABLE], p - j as f64)
}

fn resonance(frequency: f64, centre: f64, width: f64) -> f64 {
    let x = (frequency - centre) / width;
    1.0 / (1.0 + x * x)
}

fn bow_table(bow: Bow, f: f64, rate: f64, rng: &mut Dice) -> [Wave; 2] {
    let mut table = [[0.0; TABLE]; 2];
    let length = match bow {
        Bow::Bass => 0.68,
        Bow::Cello => 1.0,
        _ => 1.74,
    };
    let bridge = match bow {
        Bow::Ponticello => 0.042,
        Bow::Harmonic => 0.19,
        _ => 0.124,
    };
    let position = rng.between(0.91, 1.08) * bridge;
    let roll = match bow {
        Bow::Ponticello => 0.83,
        Bow::Harmonic => 1.68,
        _ => 1.13,
    };
    let stiffness = rng.between(0.67, 1.3);
    for j in 1..=76 {
        let n = j as f64;
        let x = f * n;
        if x > rate * 0.428 {
            break;
        }
        // Bridge and body modes. The player's contact point attenuates
        // partials differently under a new stroke and a sustained note.
        let body = 0.30
            + 0.81 * resonance(x, 102.0 * length, 21.0 * length)
            + 1.12 * resonance(x, 184.0 * length, 33.0 * length)
            + 0.68 * resonance(x, 278.0 * length, 41.0 * length)
            + 1.29 * resonance(x, 453.0 * length, 57.0 * length)
            + 0.77 * resonance(x, 583.0 * length, 69.0 * length)
            + 0.85 * resonance(x, 888.0 * length, 134.0 * length)
            + 0.56 * resonance(x, 1360.0 * length, 211.0 * length)
            + 1.23 * resonance(x, 2580.0, 420.0)
            + 0.48 * resonance(x, 3550.0, 350.0);
        let width = (1.0 + (x / 5900.0).powi(4)).sqrt();
        let phase = rng.white() * 0.32 + ((x - 146.0 * length) / 119.0).atan();
        let (s, c) = (TAU * n / TABLE as f64).sin_cos();
        let (mut a, mut b) = phase.sin_cos();
        let strength = body * rng.between(0.77, 1.19) / (n.powf(roll) * width);
        let lo = strength * (0.25 + 0.75 * (PI * n * position).sin().abs())
            / (1.0 + (x / 2150.0).powi(2));
        let hi = strength * (0.31 + 0.83 * (PI * n * position * 0.73).sin().abs());
        for i in 0..TABLE {
            table[0][i] += a * lo;
            table[1][i] += a * hi * stiffness;
            (a, b) = (a * c + b * s, b * c - a * s);
        }
    }
    table
}

impl Take<'_> {
    pub fn bow(&mut self, at: f64, note: f64, duration: f64, gain: f64, pan: f64, bow: Bow) {
        let rate = self.rate;
        let f = hz(note + self.rng.between(-0.053, 0.053));
        let mut v = self.source(duration + 0.19);
        let [soft, hard] = bow_table(bow, f, rate, &mut v.rng);
        let mut phase = v.rng.unit();
        let vibrato = match bow {
            Bow::Bass => v.rng.between(3.43, 4.14),
            Bow::Cello => v.rng.between(4.44, 5.51),
            _ => v.rng.between(4.93, 6.12),
        };
        let depth = match bow {
            Bow::Bass => 0.0032,
            Bow::Harmonic => 0.0024,
            _ => 0.0076,
        };
        let bridge = match bow {
            Bow::Bass => 0.24,
            Bow::Cello => 0.35,
            Bow::Viola => 0.39,
            Bow::Ponticello => 0.74,
            Bow::Harmonic => 0.16,
        };
        let scrape = if bow == Bow::Ponticello { 0.037 } else { 0.014 };
        let seated = match bow {
            Bow::Bass => 0.186,
            Bow::Harmonic => 0.29,
            _ => 0.142,
        };
        let attack = (0.24 * duration).min(seated * v.rng.between(0.72, 1.23));
        let release = (duration * 0.27).min(0.39);
        let bend = v.rng.between(-0.018, 0.006);
        let slow = TAU * v.rng.unit();
        let speed = v.rng.between(0.31, 0.82);
        let phase_v = TAU * v.rng.unit();
        let mut body = Band::new(rate, if bow == Bow::Bass { 184.0 } else { 421.0 }, 94.0);
        let mut rosin = Band::new(rate, 2450.0, 2630.0);
        let mut wood = Band::new(rate, 810.0, 620.0);
        let mut jitter = 0.0;
        let mut pressure = 0.0;
        let mut breath = 0.0;
        let mut tail = 0.0;
        for (i, dst) in v.data.iter_mut().enumerate() {
            let t = i as f64 / rate;
            let load = v.rng.white();
            jitter += (1160.0 / rate) * (load - jitter);
            pressure += (28.0 / rate) * (load - pressure);
            breath += (5.0 / rate) * (v.rng.white() - breath);
            let arm = (TAU * speed * t + slow).sin();
            let wrist = (phase_v + TAU * vibrato * t + arm * 0.23 + breath * 1.6).sin();
            let grip = smooth(t / attack);
            let vib = depth * wrist * smooth((t - 0.049) / 0.38) * (1.0 + 0.17 * arm);
            let pitch = 1.0 + vib + 0.013 * jitter + 0.062 * breath + bend * (1.0 - grip);
            phase += f / rate * pitch;
            phase -= phase.floor();
            let seating = (1.0 - smooth(t / (attack * 2.7))).powi(2);
            let force = (bridge + 0.18 * arm + 0.58 * pressure + 0.33 * seating).clamp(0.04, 0.98);
            let tone = mix(lookup(&soft, phase), lookup(&hard, phase), force);
            let envelope = grip * smooth((duration - t) / release);
            let grit = rosin.run(load) + 0.87 * wood.run(load);
            let hair = grit * (scrape + seating * 0.075) * (0.84 + 0.16 * (TAU * phase).sin());
            let x =
                (tone + hair) * envelope * (0.88 + 0.14 * arm + 0.74 * pressure + 0.048 * wrist);
            let resonating = body.run(x);
            tail += 0.12 * (resonating - tail);
            *dst = x + 0.21 * tail + 0.11 * resonating;
        }
        // Dry bow contact just before the string speaks.
        v.grit(0.0, 1254.0, 1323.0, 0.029, 0.044, 0.013);
        self.put(at, pan, gain, v);
    }

    /// The two chairs do not attack or release at exactly the same instant.
    pub fn pair(&mut self, at: f64, note: f64, duration: f64, gain: f64, pan: f64, bow: Bow) {
        let late = self.rng.between(0.012, 0.047);
        let length = self.rng.between(0.90, 1.08);
        self.bow(at, note - 0.036, duration, gain * 0.78, pan - 0.067, bow);
        self.bow(
            at + late,
            note + 0.052,
            duration * length,
            gain * 0.59,
            pan + 0.14,
            bow,
        );
    }

    /// Irregular pluck position, dispersive losses at the bridge and a
    /// short finger noise at release. The fractional delay sets the pitch.
    pub fn pluck(&mut self, at: f64, note: f64, life: f64, gain: f64, pan: f64) {
        let rate = self.rate;
        let f = hz(note + self.rng.between(-0.038, 0.038));
        let period = rate / f - 0.34;
        let delay = period.floor() as usize;
        let frac = period - delay as f64;
        let mut v = self.source(life);
        let mut wire = vec![0.0; delay];
        let contact = v.rng.between(0.12, 0.32);
        for (j, x) in wire.iter_mut().enumerate() {
            let p = j as f64 / delay as f64;
            *x = if p < contact {
                p / contact
            } else {
                (1.0 - p) / (1.0 - contact)
            };
            *x += v.rng.white() * 0.25 - 0.5;
        }
        let mut air = Band::new(rate, 97.0, 36.0);
        let mut body = Band::new(rate, 223.0, 94.0);
        let mut wood = Band::new(rate, 478.0, 118.0);
        let mut last = 0.0;
        let mut previous = 0.0;
        let decay = (-4.4 / (life * f)).exp();
        for (i, p) in v.data.iter_mut().enumerate() {
            let index = i % delay;
            let raw = wire[index];
            let interp = mix(raw, previous, frac);
            let dull = mix(interp, last, 0.34);
            wire[index] = dull * decay;
            previous = raw;
            last = interp;
            let tone = dull + air.run(dull) * 0.66 + body.run(dull) * 0.81 + wood.run(dull) * 0.46;
            *p = tone * edge(i as f64 / rate, life, 0.0028, 0.091);
        }
        v.grit(0.0, 1960.0, 1730.0, 0.092, 0.019, 0.0016);
        v.mode(0.002, 136.0, 0.125, 0.036, 0.22, 0.0007);
        self.put(at, pan, gain, v);
    }

    /// A breath with no words. Each station supplies time, note, vowel
    /// opening and pressure. The pulse follows a smooth glottal opening
    /// and a shorter closure. The vocal tract moves independently of pitch.
    pub fn sing(&mut self, at: f64, arc: &[[f64; 4]], gain: f64, pan: f64, fragile: bool) {
        let rate = self.rate;
        let length = arc.last().unwrap()[0];
        let mut v = self.source(length);
        let mut tract: [Band; 5] = std::array::from_fn(|_| Band::default());
        let mut air = Band::new(rate, 2860.0, 2930.0);
        let mut lips = Band::new(rate, 790.0, 668.0);
        let mut phase = 0.0;
        let mut position = 0;
        let mut vibrato = TAU * v.rng.unit();
        let mut instab = 0.0;
        let mut grain = 0.0;
        let mut leak = 0.0;
        let mut f = 0.0;
        let mut open = 0.0;
        let mut volume = 0.0;
        let mut low = 0.0;
        let mut middle = 0.0;
        let drift = v.rng.between(0.95, 1.045);
        let throaty = if fragile { 0.34 } else { 0.18 };
        let rate_v = v.rng.between(4.81, 5.72);
        for (i, y) in v.data.iter_mut().enumerate() {
            let t = i as f64 / rate;
            let hiss = v.rng.white();
            instab += (12.0 / rate) * (hiss - instab);
            grain += (680.0 / rate) * (v.rng.white() - grain);
            leak += (3.6 / rate) * (grain - leak);
            if i % 24 == 0 {
                while position + 2 < arc.len() && arc[position + 1][0] < t {
                    position += 1;
                }
                let a = arc[position];
                let b = arc[position + 1];
                let u = smooth((t - a[0]) / (b[0] - a[0]));
                open = mix(a[2], b[2], u);
                f = hz(mix(a[1], b[1], u));
                volume = mix(a[3], b[3], u);
                let rounded = [382.0, 865.0, 2553.0, 3172.0, 3918.0];
                let open_mouth = [786.0, 1290.0, 2825.0, 3351.0, 4150.0];
                let width = [104.0, 148.0, 220.0, 281.0, 356.0];
                for j in 0..5 {
                    let centre =
                        mix(rounded[j], open_mouth[j], open) * drift * (1.0 + 0.05 * instab);
                    tract[j].tune(rate, centre, width[j]);
                }
            }
            vibrato += TAU / rate * rate_v * (1.0 + instab * 1.51);
            let quaver = if fragile { 0.017 } else { 0.0084 };
            let vibrate = quaver * vibrato.sin() * smooth(t / 0.53);
            phase += f / rate * (1.0 + vibrate + 0.012 * grain + 0.19 * leak);
            phase -= phase.floor();
            let rise = 0.485 + 0.062 * open;
            let fall = 0.234 - 0.102 * open;
            let pulse = if phase < rise {
                (PI * phase / rise).sin()
            } else if phase < rise + fall {
                -rise / fall * (PI * (phase - rise) / fall).sin()
            } else {
                0.0
            };
            let breath = air.run(hiss) * 0.64 + lips.run(hiss);
            let source = pulse + breath * throaty * (0.51 + 0.49 * phase);
            let vowel = tract[0].run(source)
                + 1.03 * tract[1].run(source)
                + 0.78 * tract[2].run(source)
                + 0.44 * tract[3].run(source)
                + 0.19 * tract[4].run(source);
            low += 0.56 * (vowel - low);
            middle += 0.60 * (low - middle);
            let halo = breath * (0.097 + 0.084 * (1.0 - open));
            *y = (middle * volume * (1.0 + 0.076 * vibrato.sin() + 0.95 * instab)
                + halo * (0.31 + volume))
                * edge(t, length, 0.12, 0.21);
        }
        self.put(at, pan, gain, v);
    }

    /// Skin, hoop, and a stopped edge played with the heel of a bow.
    pub fn drum(&mut self, at: f64, hz: f64, gain: f64, pan: f64, hard: bool) {
        let mut s = self.source(1.38);
        for (ratio, vol, t) in [
            (1.0, 0.91, 0.218),
            (1.49, 0.61, 0.143),
            (1.97, 0.39, 0.118),
            (2.31, 0.27, 0.076),
            (3.23, 0.22, 0.132),
            (4.12, 0.15, 0.063),
        ] {
            let variation = s.rng.between(0.981, 1.019);
            s.mode(0.003, hz * ratio * variation, vol, t, 0.29, 0.0019);
        }
        s.grit(0.0, 96.0, 120.0, 0.94, 0.089, 0.0043);
        s.grit(0.0, 584.0, 682.0, 0.61, 0.037, 0.0021);
        if hard {
            s.grit(0.001, 2540.0, 3100.0, 1.02, 0.019, 0.0006);
            s.mode(0.0, 489.0, 0.38, 0.062, 0.14, 0.0007);
        }
        self.put(at, pan, gain, s);
    }

    pub fn chime(&mut self, at: f64, note: f64, gain: f64, pan: f64, life: f64) {
        let mut s = self.source(life);
        let fundamental = hz(note);
        for (ratio, strength, decay) in [
            (1.0, 0.48, 0.258),
            (1.99, 0.61, 0.221),
            (2.671, 0.42, 0.19),
            (3.039, 0.24, 0.12),
            (4.124, 0.56, 0.089),
            (5.742, 0.13, 0.079),
            (7.13, 0.19, 0.059),
            (8.64, 0.063, 0.041),
        ] {
            let f = fundamental * ratio;
            s.mode(0.0, f, strength, life * decay, 0.009, 0.0012);
            let drift = s.rng.between(0.997, 1.003);
            s.mode(
                0.004,
                f * drift,
                strength * 0.69,
                life * decay * 0.95,
                0.001,
                0.0028,
            );
        }
        s.grit(0.0, 2130.0, 2710.0, 0.58, 0.008, 0.0006);
        self.put(at, pan, gain, s);
    }
}
