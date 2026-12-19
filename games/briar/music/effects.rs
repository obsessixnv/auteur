//! The stone, wood, wax and iron of Ilex. Beds are stereo so they can spread
//! beyond the picture. The direction of a local cry or creak belongs to the
//! listener's camera, so the game gets those as single-channel sources.

use crate::acoustic::*;
use crate::{chamber::Bow, score};

#[derive(PartialEq, Clone, Copy)]
enum Air {
    Pass,
    Hall,
    Cistern,
    Mill,
}

impl Take<'_> {
    /// Overlap an extra four seconds of uncorrelated pressure around the seam.
    /// The large swells are periodic, the individual gusts within them are not.
    fn wind(&mut self, location: Air, pan: f64, level: f64, phase: f64) {
        let span = self.duration;
        let rate = self.rate;
        let overlap = 4.0;
        let mut v = self.source(span + overlap);
        let mut ground = Band::new(rate, 64.0, 66.0);
        let mut air = Band::new(rate, 349.0, 383.0);
        let mut flakes = Band::new(rate, 2411.0, 3100.0);
        let mut arch = Band::new(rate, 584.0, 73.0);
        let mut low = 0.0;
        let mut pressure = 0.0;
        let mut breath = 0.0;
        let mut blanket = 0.0;
        let mut edge = 0.0;
        let mut taper = 0.0;
        let outside = location == Air::Pass;
        let height = match location {
            Air::Pass => 1.0,
            Air::Hall => 0.76,
            Air::Cistern => 0.54,
            Air::Mill => 0.67,
        };
        let air_weight = if outside { 0.32 } else { 0.13 };
        for (i, p) in v.data.iter_mut().enumerate() {
            let time = i as f64 / rate;
            let x = v.rng.white();
            pressure += 2.7 / rate * (x - pressure);
            breath += 18.0 / rate * (v.rng.white() - breath);
            if i % 48 == 0 {
                let t = TAU * (time - overlap) / span;
                let weather = 0.53
                    + 0.19 * (2.0 * t + phase).cos()
                    + 0.12 * (5.0 * t + phase * 1.52).sin()
                    + 0.09 * (11.0 * t + phase * 4.31).cos()
                    + 0.13 * (t - 0.8).cos();
                blanket = (weather + 3.1 * pressure).clamp(0.13, 1.0);
                let turbulence = blanket + 0.43 * breath;
                ground.tune(rate, height * (74.0 + 21.0 * blanket), 79.0);
                air.tune(rate, height * (152.0 + 394.0 * turbulence), 422.0);
                flakes.tune(rate, height * (1980.0 + 1150.0 * blanket), 2530.0);
                arch.tune(
                    rate,
                    height * (345.0 + 157.0 * turbulence),
                    if outside { 81.0 } else { 43.0 },
                );
                edge = 0.12 + 0.83 * blanket.powi(2);
                taper = (0.5 * PI * (time / overlap).min(1.0)).sin()
                    * (0.5 * PI * ((span + overlap - time) / overlap).min(1.0)).sin();
            }
            low += 0.08 * (x - low);
            let weight = (0.68 + 0.32 * blanket) * ground.run(low) * 2.1;
            let turbulence = air.run(x) * air_weight * edge;
            let riffle = flakes.run(v.rng.white()) * if outside { 0.052 } else { 0.011 };
            let whistle = arch.run(x) * if outside { 0.48 } else { 0.25 };
            *p = taper * (0.24 + blanket) * (weight + turbulence + edge * (riffle + whistle));
        }
        self.put(-overlap, pan, level, v);
    }

    fn gust(&mut self, at: f64, duration: f64, from: f64, level: f64) {
        let rate = self.rate;
        let mut v = self.source(duration);
        let mut lip = Band::new(rate, 600.0, 126.0);
        let mut roof = Band::new(rate, 1180.0, 1170.0);
        let mut ice = Band::new(rate, 3640.0, 3170.0);
        let mut turbulence = 0.0;
        let mut weight = 0.0;
        for (i, p) in v.data.iter_mut().enumerate() {
            let time = i as f64 / rate;
            let x = v.rng.white();
            turbulence += 19.0 / rate * (x - turbulence);
            if i % 24 == 0 {
                let speed = edge(time, duration, 0.28 * duration, 0.71 * duration);
                weight = speed
                    * (0.72
                        + 0.12 * (time * 8.4).sin()
                        + 0.16 * (time * 3.1).cos()
                        + 2.1 * turbulence);
                lip.tune(rate, 446.0 + 411.0 * weight + 99.0 * from, 113.0);
                roof.tune(rate, 870.0 + 831.0 * weight, 761.0);
            }
            *p = weight * (0.61 * lip.run(x) + 0.26 * roof.run(x) + 0.08 * ice.run(v.rng.white()));
        }
        self.put(at, from, level, v);
    }

    fn drops(&mut self, at: f64, pan: f64, level: f64, count: usize, base: f64) {
        let mut water = self.source(1.62);
        let mut time = 0.0;
        for i in 0..count {
            let f = base * water.rng.between(0.69, 1.49);
            let energy = 0.89 / (1.0 + 0.28 * i as f64);
            let tail = water.rng.between(0.012, 0.036);
            water.grit(time, f * 0.86, 1.18 * f, energy, 0.014, 0.0016);
            water.mode(time + 0.005, f, energy * 0.51, tail, -0.46, 0.0013);
            water.mode(
                time + 0.008,
                f * 2.7,
                energy * 0.18,
                tail * 0.89,
                -0.31,
                0.0022,
            );
            water.grit(time + 0.009, 2843.0, 3100.0, energy * 0.19, tail, 0.004);
            time += water.rng.between(0.026, 0.11);
        }
        self.put(at, pan, level, water);
    }

    /// The iron decides the resonances. The changing force of the link
    /// makes individual rubs alternate with short flights and impacts.
    fn chain(&mut self, at: f64, pan: f64, level: f64, weight: f64, span: f64) {
        let rate = self.rate;
        let mut s = self.source(span + 0.69);
        let mut ring = [
            (307.0, 19.0),
            (783.0, 26.0),
            (1291.0, 41.0),
            (2214.0, 47.0),
            (3290.0, 113.0),
        ]
        .map(|(f, w)| Band::new(rate, f * weight, w));
        let press = s.rng.between(0.56, 0.88);
        let mut shaft = Band::new(rate, 604.0 * weight, 145.0);
        let mut teeth = 0.0;
        let mut slip = 0.0;
        let mut ticks = 0.0;
        let mut held = 0.0;
        let mut strength = 0.0;
        for (i, p) in s.data.iter_mut().enumerate() {
            let t = i as f64 / rate;
            let x = s.rng.white();
            slip += 37.0 / rate * (x - slip);
            if i % 23 == 0 {
                let pressure = smooth(t / (span * 0.52)) * smooth((span - t) / (0.52 * span));
                let metre = pressure
                    * (0.67 + 0.22 * (t * TAU * 5.2).sin() + 0.11 * (t * TAU * 16.8).cos());
                strength = metre;
                let pitch =
                    weight * (233.0 + 338.0 * pressure + 51.0 * (t * 27.0).sin() + 410.0 * slip);
                shaft.tune(rate, pitch, 65.0 + 81.0 * pressure);
            }
            ticks += (18.0 + 47.0 * strength + 72.0 * slip) / rate;
            if ticks > 1.0 {
                ticks -= 1.0;
                held = s.rng.between(0.63, 1.16);
                teeth = 1.0;
            }
            teeth *= 1.0 - 344.0 / rate;
            let force = strength * held * x * (0.21 + teeth * press);
            let tone = ring[0].run(force)
                + 1.4 * ring[1].run(force)
                + 1.03 * ring[2].run(force)
                + 0.77 * ring[3].run(force)
                + 0.51 * ring[4].run(force);
            *p = tone + shaft.run(force) * 1.6;
        }
        for time in [span * 0.21, span * 0.97, span * 1.02] {
            let pressure = s.rng.between(0.06, 0.17);
            s.grit(time, 2191.0, 2308.0, 0.41 * pressure, 0.013, 0.001);
            for (f, l) in [
                (418.0, 0.68),
                (812.0, 0.82),
                (1229.0, 0.36),
                (1870.0, 0.31),
                (2657.0, 0.21),
                (3708.0, 0.18),
            ] {
                s.mode(time, f * weight, l * pressure, 0.063, 0.017, 0.0009);
            }
        }
        self.put(at, pan, level, s);
    }

    fn crack(&mut self, at: f64, pan: f64, level: f64, key: f64) {
        let mut twig = self.source(1.18);
        let mut time = 0.006;
        for j in 0..16 {
            let weight = if j == 5 {
                1.56
            } else if j == 9 {
                0.86
            } else {
                twig.rng.between(0.14, 0.51)
            };
            let pitch = twig.rng.between(0.82, 1.16) * key;
            twig.grit(time, 753.0 * pitch, 973.0, weight, 0.011, 0.0004);
            twig.grit(time + 0.001, 3513.0, 3810.0, weight * 0.79, 0.006, 0.0004);
            for (f, l) in [(146.0, 0.58), (304.0, 0.51), (681.0, 0.36), (1224.0, 0.17)] {
                twig.mode(time, f * pitch, weight * l, 0.036, -0.08, 0.0007);
            }
            time += if j == 5 {
                0.066
            } else {
                twig.rng.between(0.004, 0.029)
            };
        }
        twig.grit(0.127, 416.0, 521.0, 0.36, 0.13, 0.023);
        twig.grit(0.24, 2220.0, 2740.0, 0.19, 0.21, 0.17);
        self.put(at, pan, level, twig);
    }

    /// A frame of timber in torsion. Friction grips and releases, producing
    /// an irregular train of shocks at the frame's low bending modes.
    fn press(&mut self, at: f64, pan: f64, level: f64, tune: f64, span: f64) {
        let rate = self.rate;
        let mut screw = self.source(span + 0.42);
        let mut modes = [
            (71.0, 46.0),
            (143.0, 35.0),
            (224.0, 54.0),
            (399.0, 83.0),
            (848.0, 217.0),
            (1672.0, 664.0),
        ]
        .map(|(f, w)| Band::new(rate, f * tune, w));
        let mut hold = 0.0;
        let mut grain = 0.0;
        let mut change = 0.0;
        let mut knot = 0.0;
        let mut body = 0.0;
        let mut load = 0.0;
        let mut rate_of_slip = 0.0;
        for (i, p) in screw.data.iter_mut().enumerate() {
            let t = i as f64 / rate;
            grain += 242.0 / rate * (screw.rng.white() - grain);
            if i % 32 == 0 {
                let u = t / span;
                load = edge(t, span, span * 0.13, span * 0.28) * (0.52 + 0.48 * u);
                rate_of_slip = tune * (13.0 + 26.0 * u + 8.0 * (u * 11.0).sin());
            }
            change += (rate_of_slip + grain * 21.0) / rate;
            if change > 1.0 {
                change -= 1.0;
                knot = 1.0;
                hold = screw.rng.between(0.61, 1.22);
            }
            knot *= 1.0 - 255.0 / rate;
            let force = load * hold * (0.2 + 0.7 * knot) * screw.rng.white();
            body += 0.09 * (force - body);
            *p = modes[0].run(body) * 2.61
                + modes[1].run(body) * 2.22
                + modes[2].run(force) * 1.32
                + modes[3].run(force)
                + modes[4].run(force) * 0.43
                + modes[5].run(force) * 0.16;
        }
        screw.grit(span * 0.91, 167.0, 230.0, 0.16, 0.054, 0.0023);
        screw.mode(span * 0.92, 71.0 * tune, 0.18, 0.098, 0.27, 0.0021);
        screw.grit(span * 0.97, 1217.0, 1170.0, 0.058, 0.024, 0.0007);
        self.put(at, pan, level, screw);
    }

    fn cloth(&mut self, at: f64, pan: f64, level: f64, duration: f64) {
        let mut s = self.source(duration + 0.23);
        s.grit(0.0, 337.0, 484.0, 0.53, duration * 0.36, duration * 0.13);
        s.grit(
            0.014,
            1270.0,
            1270.0,
            0.34,
            duration * 0.37,
            duration * 0.08,
        );
        s.grit(
            0.123 * duration,
            2390.0,
            1871.0,
            0.27,
            duration * 0.31,
            duration * 0.13,
        );
        for j in 0..17 {
            let time = (j as f64 + 0.27) * duration / 17.0;
            let weight = s.rng.between(0.11, 0.61);
            s.grit(time, 4160.0, 2500.0, weight, 0.019, 0.0037);
        }
        self.put(at, pan, level, s);
    }
}

pub fn places(bank: &Bank) {
    for &(name, room, duration, rt, pressure) in &[
        ("wind", Air::Pass, 34.67, 1.46, 0.027),
        ("vault", Air::Hall, 31.29, 4.87, 0.017),
        ("spindle", Air::Mill, 23.27, 2.77, 0.034),
        ("under", Air::Cistern, 28.76, 4.32, 0.024),
    ] {
        let mut t = bank.take(name, duration, true);
        t.wind(room, -0.74, 0.83, 0.0);
        t.wind(room, 0.67, 0.83, 1.44);
        t.wind(room, -0.06, 0.75, 0.31);
        match room {
            Air::Pass => {
                t.gust(6.77, 3.98, 0.73, 0.18);
                t.gust(7.46, 4.76, -0.62, 0.11);
                t.gust(22.94, 3.93, -0.39, 0.19);
                t.cloth(3.83, -0.71, 0.083, 1.31);
                t.cloth(19.62, 0.59, 0.064, 1.43);
                t.crack(12.65, -0.58, 0.129, 0.59);
                t.chain(29.63, 0.43, 0.081, 0.54, 1.36);
            }
            Air::Hall => {
                t.drops(3.86, 0.43, 0.27, 2, 1364.0);
                t.drops(5.52, 0.46, 0.17, 1, 1522.0);
                t.press(12.41, -0.67, 0.29, 0.59, 1.47);
                t.drops(20.64, -0.31, 0.24, 3, 1111.0);
                t.chain(26.02, 0.62, 0.068, 0.48, 1.63);
            }
            Air::Cistern => {
                for &(at, pan, number) in &[
                    (1.61, -0.41, 3),
                    (4.33, 0.23, 1),
                    (12.47, 0.45, 4),
                    (15.34, -0.38, 1),
                    (17.12, -0.46, 2),
                    (24.65, 0.36, 4),
                ] {
                    t.drops(at, pan, 0.23, number, 847.0);
                }
                t.crack(5.58, -0.72, 0.44, 0.43);
                t.press(8.13, 0.25, 0.53, 0.42, 2.41);
                t.press(21.83, -0.21, 0.36, 0.54, 1.59);
            }
            Air::Mill => {
                // Alternating loads on each side of the press, with one
                // nearly silent stroke as the nut clears the screw.
                for (i, start) in [0.12, 2.73, 5.46, 8.52, 11.44, 14.01, 17.34, 20.44]
                    .into_iter()
                    .enumerate()
                {
                    let side = if i % 2 == 0 { -0.42 } else { 0.36 };
                    let pressure = if i == 5 { 0.28 } else { 1.0 };
                    let pitch = t.rng.between(0.82, 1.13);
                    let duration = t.rng.between(1.74, 2.32);
                    t.press(start, side, 1.23 * pressure, pitch, duration);
                    if i % 2 != 0 {
                        t.chain(start + 1.16, -side, 0.36 * pressure, 0.48, 0.67);
                    }
                    if i == 4 || i == 7 {
                        t.drops(start + 1.68, side, 0.31, 7, 631.0);
                    }
                }
            }
        }
        t.save(
            rt,
            if room == Air::Pass { 0.23 } else { 0.67 },
            pressure,
            0.138,
            false,
        );
    }
}

fn human(bank: &Bank) {
    for (name, pitch) in [("mother_1", 0.0), ("mother_2", -5.0)] {
        let mut t = bank.take(name, 8.17, false);
        score::line(&mut t, 0.13, pitch, 0.94, 0.0);
        t.bow(0.54, 74.0 + pitch, 1.4, 0.17, -0.26, Bow::Harmonic);
        t.bow(1.81, 75.0 + pitch, 1.47, 0.16, 0.26, Bow::Harmonic);
        t.bow(3.52, 69.0 + pitch, 2.19, 0.12, 0.0, Bow::Harmonic);
        t.save(5.76, 0.91, 0.089, 0.286, true);
    }
    for (name, key, space) in [
        ("weep_1", 0.0, 0.0),
        ("weep_2", -2.0, 0.42),
        ("weep_3", 3.0, 0.13),
    ] {
        let mut t = bank.take(name, 4.73, false);
        let mut notes = [
            [0.0, 60.9, 0.11, 0.0],
            [0.12, 61.78, 0.14, 0.24],
            [0.31, 62.12, 0.35, 0.51],
            [0.45, 61.94, 0.44, 0.74],
            [0.62, 62.01, 0.24, 0.47],
            [0.71, 62.2, 0.23, 0.24],
            [0.83, 63.14, 0.44, 0.61],
            [0.91, 63.24, 0.63, 1.0],
            [1.16, 62.87, 0.43, 0.51],
            [1.32, 60.01, 0.29, 0.24],
            [1.51, 57.04, 0.18, 0.45],
            [1.64, 56.92, 0.23, 0.29],
            [1.72, 56.81, 0.14, 0.12],
            [1.84, 56.44, 0.13, 0.23],
            [2.12, 55.71, 0.11, 0.0],
        ];
        for station in &mut notes {
            station[1] += key;
            if station[0] > 0.75 {
                station[0] += space;
            }
        }
        t.sing(0.07, &notes, 0.87, 0.0, true);
        let mut sob = t.source(0.68);
        sob.grit(0.0, 1290.0, 850.0, 0.34, 0.14, 0.066);
        sob.grit(0.11, 2761.0, 2240.0, 0.27, 0.17, 0.11);
        t.put(2.07 + space, 0.0, 0.21, sob);
        t.save(4.09, 0.64, 0.083, 0.277, true);
    }
}

pub fn cues(bank: &Bank) {
    human(bank);
    for (name, tune, duration) in [
        ("creak_1", 1.14, 0.71),
        ("creak_2", 0.73, 1.56),
        ("creak_3", 0.89, 1.11),
    ] {
        let mut t = bank.take(name, 3.54, false);
        t.chain(0.06, 0.0, 1.0, tune, duration);
        if duration < 1.4 {
            t.chain(1.43, 0.0, 0.42, tune * 0.983, 0.61);
        }
        t.save(1.86, 0.33, 0.054, 0.207, true);
    }
    for (name, tune) in [("branch_1", 1.16), ("branch_2", 0.63), ("branch_3", 0.91)] {
        let mut t = bank.take(name, 2.38, false);
        t.crack(0.04, 0.0, 0.81, tune);
        if tune > 1.0 {
            t.drops(0.48, 0.0, 0.31, 5, 1218.0);
        }
        if tune < 1.0 {
            t.crack(0.72, 0.0, 0.35, tune * 1.41);
        }
        t.cloth(0.19, 0.0, 0.21, 0.73);
        t.save(1.62, 0.42, 0.062, 0.218, true);
    }
    for (name, tune) in [("press_1", 0.8), ("press_2", 1.06)] {
        let mut t = bank.take(name, 3.51, false);
        t.press(0.03, 0.0, 1.0, tune, 1.94);
        t.crack(0.92, 0.0, 0.63, tune * 0.56);
        t.drops(1.72, 0.0, 0.37, 7, 681.0);
        t.save(2.53, 0.43, 0.075, 0.244, true);
    }
    for (name, tune) in [("shrine_1", 62.0), ("shrine_2", 57.0)] {
        let mut t = bank.take(name, 5.84, false);
        t.chime(0.14, tune, 0.31, 0.0, 4.52);
        let mut wax = t.source(4.17);
        wax.grit(0.0, 2774.0, 2910.0, 0.029, 1.76, 0.31);
        for _ in 0..29 {
            let at = wax.rng.between(0.11, 4.01);
            let weight = wax.rng.between(0.047, 0.26);
            wax.grit(at, 2603.0, 3160.0, weight, 0.0032, 0.0007);
            wax.mode(at, 649.0, weight * 0.39, 0.014, -0.23, 0.0026);
        }
        t.put(0.0, 0.0, 0.086, wax);
        t.save(3.1, 0.62, 0.032, 0.13, true);
    }

    let mut t = bank.take("gate", 4.48, false);
    t.press(0.04, 0.0, 0.64, 0.57, 2.34);
    t.chain(0.08, -0.24, 0.34, 0.46, 1.95);
    t.drum(2.28, 62.1, 1.17, 0.11, true);
    t.crack(2.41, 0.0, 0.49, 0.39);
    t.save(3.32, 0.49, 0.068, 0.235, true);

    let mut t = bank.take("unlock", 2.84, false);
    t.chain(0.03, -0.18, 0.52, 0.79, 0.41);
    t.chain(0.43, 0.14, 0.71, 0.43, 0.27);
    t.drum(0.68, 134.0, 0.84, 0.0, true);
    t.pluck(0.74, 50.0, 1.41, 0.38, 0.19);
    t.save(2.86, 0.56, 0.061, 0.223, false);

    let mut t = bank.take("bind", 3.42, false);
    t.cloth(0.04, -0.32, 0.48, 0.63);
    t.crack(0.21, 0.13, 0.77, 0.97);
    t.drops(0.49, 0.21, 0.16, 4, 773.0);
    t.pluck(0.56, 50.0, 1.74, 0.71, -0.22);
    t.pluck(0.81, 57.0, 1.71, 0.46, 0.36);
    t.save(2.38, 0.45, 0.063, 0.227, false);

    let mut t = bank.take("heal", 1.69, false);
    t.cloth(0.01, -0.18, 0.37, 0.32);
    t.drops(0.08, 0.14, 0.47, 6, 475.0);
    t.pluck(0.17, 62.0, 1.07, 0.24, 0.14);
    t.chime(0.27, 69.0, 0.19, -0.19, 1.36);
    t.save(1.14, 0.34, 0.034, 0.168, false);

    let mut t = bank.take("bell", 6.73, false);
    t.chime(0.04, 38.0, 1.0, 0.0, 6.41);
    t.save(4.18, 0.72, 0.071, 0.239, true);

    let mut t = bank.take("fall", 2.31, false);
    t.cloth(0.0, 0.16, 0.46, 0.53);
    t.drum(0.04, 68.0, 1.04, -0.06, false);
    t.chain(0.05, 0.11, 0.53, 0.62, 0.36);
    t.drum(0.31, 153.0, 0.46, 0.17, true);
    t.save(1.86, 0.41, 0.054, 0.214, false);

    let mut t = bank.take("rise", 3.58, false);
    t.cloth(0.0, -0.21, 0.34, 0.82);
    t.chain(0.11, 0.08, 0.22, 0.61, 0.61);
    t.bow(0.08, 50.0, 1.92, 0.38, -0.27, Bow::Cello);
    t.pluck(0.21, 57.0, 1.68, 0.43, 0.31);
    t.save(2.82, 0.54, 0.044, 0.175, false);
}
