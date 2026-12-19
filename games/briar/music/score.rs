//! The Mother's interval is D to E flat, falling through the tritone to A.
//! The Regent enters from the other side of that D. The two forms only
//! sound together when the choice is made under the tree.

use crate::acoustic::*;
use crate::chamber::Bow::{self, *};

/// Time, note, duration and dynamic. A release gap is part of the phrase.
fn part(t: &mut Take, bow: Bow, pan: f64, notes: &[(f64, i32, f64, f64)]) {
    for &(at, pitch, len, level) in notes {
        t.bow(at, pitch as f64, len, level, pan, bow);
    }
}

fn wire(t: &mut Take, notes: &[(f64, i32, f64)]) {
    for &(at, pitch, gain) in notes {
        let pan = if pitch < 50 { -0.33 } else { 0.41 };
        t.pluck(at, pitch as f64, 1.8, gain, pan);
    }
}

pub fn line(t: &mut Take, start: f64, octave: f64, gain: f64, side: f64) {
    // The intake is just audible before the pitch comes into focus.
    let mut notes = [
        [0.00, 60.9, 0.12, 0.00],
        [0.23, 61.8, 0.28, 0.24],
        [0.48, 62.01, 0.39, 0.75],
        [1.18, 61.94, 0.63, 0.88],
        [1.41, 62.12, 0.61, 0.75],
        [1.74, 63.02, 0.78, 1.00],
        [2.57, 62.96, 0.86, 0.93],
        [2.96, 62.82, 0.63, 0.45],
        [3.19, 59.42, 0.34, 0.21],
        [3.43, 56.83, 0.21, 0.31],
        [3.69, 57.02, 0.09, 0.55],
        [4.57, 56.91, 0.14, 0.32],
        [4.99, 56.56, 0.18, 0.07],
        [5.20, 56.37, 0.21, 0.00],
    ];
    for p in &mut notes {
        p[1] += octave;
    }
    t.sing(start, &notes, gain, side, false);
}

fn stair(bank: &Bank) {
    let mut t = bank.take("stair", 72.0, true);
    // Air, then the open fifth. The third belongs to the answer up the stair.
    part(
        &mut t,
        Bass,
        -0.16,
        &[
            (1.84, 38, 5.9, 0.63),
            (7.32, 38, 4.7, 0.54),
            (12.64, 34, 4.2, 0.57),
            (16.71, 33, 4.4, 0.48),
            (31.29, 31, 5.4, 0.63),
            (36.55, 32, 3.8, 0.48),
            (40.04, 38, 7.1, 0.64),
            (54.87, 33, 6.1, 0.54),
            (60.32, 26, 6.8, 0.65),
        ],
    );
    part(
        &mut t,
        Cello,
        0.17,
        &[
            (3.53, 45, 5.6, 0.46),
            (9.05, 46, 3.8, 0.47),
            (12.72, 50, 5.3, 0.45),
            (17.82, 49, 3.9, 0.45),
            (21.64, 50, 2.1, 0.29),
            (31.08, 43, 4.3, 0.57),
            (35.16, 50, 1.8, 0.53),
            (36.82, 51, 2.6, 0.62),
            (39.28, 45, 4.1, 0.65),
            (43.24, 41, 4.5, 0.43),
            (47.57, 40, 2.4, 0.31),
            (57.78, 40, 2.8, 0.46),
            (60.48, 41, 2.2, 0.48),
            (62.58, 45, 4.1, 0.46),
        ],
    );
    part(
        &mut t,
        Viola,
        -0.42,
        &[
            (6.88, 62, 1.94, 0.49),
            (8.64, 63, 2.75, 0.61),
            (11.22, 57, 3.54, 0.43),
            (15.56, 65, 2.21, 0.41),
            (17.65, 64, 2.36, 0.37),
            (19.84, 61, 2.39, 0.30),
            (32.91, 58, 4.0, 0.29),
            (37.01, 56, 2.4, 0.34),
            (39.27, 57, 4.0, 0.45),
            (43.10, 62, 3.62, 0.49),
            (46.61, 63, 1.08, 0.34),
            (47.52, 62, 3.6, 0.29),
        ],
    );
    part(
        &mut t,
        Harmonic,
        0.56,
        &[
            (5.16, 81, 3.33, 0.10),
            (12.91, 74, 5.9, 0.16),
            (30.21, 77, 3.21, 0.13),
            (42.54, 75, 2.21, 0.14),
            (44.45, 74, 4.15, 0.17),
            (55.90, 76, 3.04, 0.12),
            (59.05, 77, 3.3, 0.14),
            (62.06, 69, 4.55, 0.18),
        ],
    );
    wire(
        &mut t,
        &[
            (2.82, 50, 0.34),
            (14.6, 53, 0.29),
            (29.27, 38, 0.48),
            (29.38, 57, 0.31),
            (39.34, 38, 0.46),
            (54.72, 45, 0.42),
            (55.67, 52, 0.26),
            (64.48, 41, 0.31),
        ],
    );
    t.chime(24.06, 50.0, 0.16, 0.34, 4.5);
    line(&mut t, 58.74, -0.07, 0.24, -0.30);
    t.save(3.41, 0.51, 0.043, 0.185, false);
}

fn names(bank: &Bank) {
    let mut t = bank.take("names", 63.6, true);
    // Each plucked answer loses the initial note of the question.
    part(
        &mut t,
        Cello,
        -0.29,
        &[
            (0.28, 50, 6.5, 0.54),
            (6.37, 45, 5.8, 0.41),
            (12.08, 39, 4.3, 0.59),
            (16.06, 38, 4.8, 0.53),
            (20.46, 45, 3.1, 0.34),
            (28.51, 46, 5.12, 0.63),
            (33.55, 48, 1.21, 0.49),
            (34.58, 49, 1.54, 0.46),
            (36.01, 50, 5.92, 0.59),
            (41.74, 45, 2.33, 0.39),
            (43.84, 43, 4.72, 0.41),
            (52.11, 45, 5.71, 0.51),
            (57.52, 38, 2.59, 0.43),
        ],
    );
    t.pair(4.01, 57.0, 5.2, 0.41, 0.29, Viola);
    t.pair(15.85, 53.0, 4.3, 0.42, 0.29, Viola);
    t.pair(30.38, 62.0, 5.1, 0.54, 0.29, Viola);
    t.pair(35.24, 61.0, 2.8, 0.47, 0.24, Viola);
    t.pair(37.88, 63.0, 4.2, 0.39, 0.17, Viola);
    t.pair(41.92, 58.0, 5.21, 0.36, 0.17, Viola);
    t.pair(53.11, 50.0, 4.84, 0.4, 0.18, Viola);
    wire(
        &mut t,
        &[
            (2.24, 38, 0.56),
            (2.47, 53, 0.35),
            (2.88, 57, 0.29),
            (11.98, 39, 0.62),
            (12.14, 55, 0.41),
            (12.57, 58, 0.33),
            (18.48, 53, 0.26),
            (18.94, 57, 0.19),
            (24.36, 57, 0.21),
            (28.59, 34, 0.68),
            (33.57, 36, 0.41),
            (34.55, 37, 0.48),
            (35.98, 38, 0.67),
            (36.11, 57, 0.32),
            (36.41, 65, 0.23),
            (45.61, 55, 0.24),
            (46.82, 58, 0.21),
            (51.62, 45, 0.54),
        ],
    );
    line(&mut t, 6.73, 0.0, 0.43, -0.04);
    line(&mut t, 31.12, 0.08, 0.48, -0.14);
    line(&mut t, 37.18, -5.0, 0.32, 0.48);
    part(
        &mut t,
        Harmonic,
        -0.51,
        &[
            (14.74, 74, 3.52, 0.14),
            (28.51, 77, 3.71, 0.14),
            (37.23, 69, 5.83, 0.19),
            (54.52, 74, 6.07, 0.13),
        ],
    );
    t.chime(51.36, 62.0, 0.16, 0.42, 5.82);
    t.save(4.35, 0.63, 0.042, 0.181, false);
}

fn wax(bank: &Bank) {
    let mut t = bank.take("wax", 52.38, true);
    // The wax figure occupies the vocal register. Let the upper partials
    // and a low bowed double stop frame that space from opposite directions.
    part(
        &mut t,
        Bass,
        -0.09,
        &[
            (0.84, 31, 5.63, 0.63),
            (6.19, 32, 3.26, 0.52),
            (9.21, 26, 6.83, 0.67),
            (21.16, 33, 5.93, 0.56),
            (27.08, 34, 3.74, 0.58),
            (30.63, 32, 3.58, 0.46),
            (34.19, 31, 7.46, 0.48),
            (45.49, 26, 4.63, 0.52),
        ],
    );
    part(
        &mut t,
        Cello,
        0.28,
        &[
            (3.1, 43, 4.31, 0.26),
            (7.11, 44, 2.44, 0.33),
            (9.22, 38, 5.82, 0.36),
            (22.68, 40, 4.65, 0.39),
            (27.01, 41, 4.85, 0.33),
            (34.15, 39, 3.14, 0.31),
            (37.22, 38, 3.55, 0.34),
        ],
    );
    part(
        &mut t,
        Harmonic,
        -0.57,
        &[
            (2.15, 79, 5.05, 0.15),
            (7.59, 80, 3.58, 0.13),
            (13.71, 74, 3.73, 0.12),
            (22.54, 76, 2.27, 0.14),
            (25.07, 77, 2.16, 0.14),
            (27.08, 71, 4.53, 0.16),
            (36.56, 75, 2.79, 0.15),
            (40.04, 74, 3.27, 0.10),
        ],
    );
    t.pair(17.39, 57.0, 2.2, 0.18, 0.27, Ponticello);
    t.pair(43.19, 51.0, 3.6, 0.21, 0.43, Ponticello);
    wire(
        &mut t,
        &[
            (0.42, 38, 0.25),
            (18.51, 45, 0.28),
            (19.17, 46, 0.26),
            (30.68, 44, 0.24),
            (42.24, 50, 0.21),
            (44.38, 51, 0.23),
            (47.83, 45, 0.24),
        ],
    );
    t.save(5.47, 0.72, 0.038, 0.161, false);
}

fn fight(bank: &Bank) {
    let mut t = bank.take("fight", 43.68, true);
    // A clipped phrase for the Warden and cutters. The heel falls in
    // different places on each repeat of the five-beat figure.
    let pulse = 0.364;
    for (bar, root) in [38, 38, 39, 33, 38, 41, 40, 37, 38, 34, 33, 37]
        .into_iter()
        .enumerate()
    {
        let time = bar as f64 * pulse * 10.0;
        let base = root as f64;
        let loud = !matches!(bar, 3 | 7 | 9);
        let dy = if loud { 1.0 } else { 0.52 };
        t.bow(
            time,
            base,
            if loud { pulse * 2.9 } else { pulse * 7.7 },
            0.74 * dy,
            -0.2,
            Bass,
        );
        t.pluck(time + 0.03, base + 12.0, 1.1, 0.63 * dy, 0.12);
        if bar != 9 {
            t.drum(time + 0.016, 63.0, 0.82 * dy, -0.07, false);
        }
        if loud {
            let press = if bar % 2 == 0 { 3.0 } else { 4.0 };
            t.pluck(time + press * pulse, base + 7.0, 0.83, 0.46, -0.41);
            t.bow(time + 5.0 * pulse, base + 12.0, 0.38, 0.41, 0.32, Cello);
            t.bow(time + 6.92 * pulse, base + 1.0, 0.61, 0.52, -0.29, Cello);
            t.drum(time + 7.06 * pulse, 102.2, 0.34, 0.49, true);
            if bar % 3 == 1 {
                t.pluck(time + 8.54 * pulse, base + 18.0, 0.64, 0.29, 0.47);
            }
        }
    }
    part(
        &mut t,
        Viola,
        0.42,
        &[
            (1.1, 62, 3.42, 0.36),
            (4.45, 63, 2.1, 0.39),
            (6.42, 57, 3.84, 0.43),
            (15.42, 65, 2.76, 0.34),
            (18.11, 64, 3.33, 0.32),
            (21.28, 61, 3.84, 0.38),
            (29.11, 58, 4.03, 0.41),
            (33.01, 57, 4.15, 0.38),
            (37.04, 55, 3.7, 0.36),
        ],
    );
    part(
        &mut t,
        Ponticello,
        -0.47,
        &[
            (11.08, 51, 2.25, 0.19),
            (24.54, 49, 3.16, 0.26),
            (40.12, 50, 1.34, 0.26),
            (41.58, 49, 1.38, 0.31),
        ],
    );
    t.save(2.42, 0.39, 0.058, 0.214, false);
}

fn regent(bank: &Bank, fury: bool) {
    // The bronze heel advances in 3+2+2, interrupted by longer steps.
    // In the second movement the metre contracts. High strings lean into
    // the empty eighths where the measured first march used to breathe.
    let metres = [7, 7, 8, 6, 7, 7, 6, 8, 5, 7, 9, 7, 8, 6, 7, 7];
    let bass = [
        38, 37, 43, 34, 38, 41, 40, 37, 38, 37, 43, 35, 34, 32, 33, 37,
    ];
    let answer = [
        57, 55, 58, 53, 53, 57, 55, 58, 57, 61, 62, 63, 65, 62, 64, 61,
    ];
    let step = if fury { 0.336 } else { 0.476 };
    let mut t = bank.take(if fury { "fury" } else { "march" }, 112.0 * step, true);
    let mut bar = 0.0;
    for (i, pulses) in metres.into_iter().enumerate() {
        let d = pulses as f64 * step;
        let f = bass[i] as f64;
        let reply = answer[i] as f64;
        let loud = if matches!(i, 3 | 7 | 12) { 0.63 } else { 1.0 };
        let last = bar + d - 2.0 * step;
        t.drum(
            bar + 0.024,
            if fury { 54.8 } else { 57.6 },
            1.0 * loud,
            0.01,
            fury || i % 4 == 0,
        );
        t.pair(bar, f, step * 2.65, 0.89 * loud, -0.19, Bass);
        t.bow(bar + 0.028, f + 12.0, step * 1.76, 0.67, 0.14, Cello);
        t.pluck(bar + 0.037, f + 7.0, 1.28, 0.64, -0.39);
        if !matches!(i, 3 | 8 | 15) {
            t.bow(last, f + 7.0, step * 1.52, 0.59 * loud, -0.39, Cello);
            t.drum(last + 0.022, 91.0, 0.46, 0.38, false);
        }
        let accent = bar + step * if i % 3 == 2 { 2.0 } else { 3.0 };
        if i != 7 {
            t.pluck(accent, f + 12.0, 1.16, 0.63 * loud, 0.41);
            t.bow(
                accent - 0.032,
                reply - 12.0,
                step * 1.32,
                0.52,
                -0.37,
                Cello,
            );
        }
        if i == 0 || i == 4 || i == 10 {
            t.chime(bar + 0.081, f, 0.45, 0.41, 4.11);
        }
        if i != 7 && (i != 12 || fury) {
            t.pair(bar + 0.13, reply, d * 0.91, 0.45 * loud, 0.3, Viola);
        }
        if fury {
            for j in 0..pulses {
                let on = bar + step * (j as f64 + 0.49);
                if (i + j) % 4 == 3 {
                    continue;
                }
                let pitch = reply
                    + if j % 3 == 2 {
                        1.0
                    } else if j % 3 == 1 {
                        -5.0
                    } else {
                        0.0
                    };
                let adv = t.rng.between(-0.027, 0.019);
                t.bow(on + adv, pitch, step * 0.68, 0.31 * loud, -0.53, Ponticello);
                if j % 3 == 2 && i % 4 != 3 {
                    t.pluck(on + 0.021, pitch - 12.0, 0.48, 0.39 * loud, 0.47);
                }
            }
            if matches!(i, 1 | 5 | 9 | 13 | 14) {
                for j in 0..3 {
                    t.drum(
                        bar + d - step + j as f64 * (step / 3.0),
                        122.0,
                        0.23 + 0.12 * j as f64,
                        -0.45,
                        true,
                    );
                }
            }
            if i >= 6 {
                t.bow(
                    bar + d * 0.37,
                    reply + 12.0,
                    d * 0.62,
                    0.19,
                    -0.11,
                    Harmonic,
                );
            }
        } else if matches!(i, 1 | 5 | 9 | 13) {
            t.bow(
                accent - 0.14,
                reply + 12.0,
                step * 3.1,
                0.19,
                -0.51,
                Harmonic,
            );
        }
        bar += d;
    }
    // A reminder of whose names the Regent once kept.
    if fury {
        line(&mut t, 14.2, 0.0, 0.34, -0.22);
        line(&mut t, 14.69, -7.0, 0.29, 0.31);
        t.pair(31.37, 63.0, 3.83, 0.39, 0.34, Ponticello);
    } else {
        line(&mut t, 20.13, -5.0, 0.31, 0.42);
        line(&mut t, 39.58, 0.0, 0.36, -0.39);
    }
    t.save(3.19, 0.44, if fury { 0.087 } else { 0.078 }, 0.27, false);
}

pub fn music(bank: &Bank) {
    stair(bank);
    names(bank);
    wax(bank);
    fight(bank);
    regent(bank, false);
    regent(bank, true);
}

pub fn stings(bank: &Bank) {
    let mut t = bank.take("arrival", 8.84, false);
    t.chime(0.06, 38.0, 0.72, -0.24, 6.8);
    t.pair(0.36, 38.0, 4.62, 0.74, 0.17, Cello);
    part(
        &mut t,
        Viola,
        -0.36,
        &[
            (0.39, 62, 1.42, 0.37),
            (1.60, 63, 1.73, 0.46),
            (3.17, 57, 2.82, 0.29),
        ],
    );
    t.save(4.1, 0.68, 0.054, 0.204, false);

    let mut t = bank.take("graft", 6.73, false);
    t.pluck(0.03, 38.0, 1.93, 0.73, -0.21);
    t.chime(0.08, 62.0, 0.46, 0.26, 4.83);
    part(
        &mut t,
        Harmonic,
        0.26,
        &[
            (0.37, 74, 1.27, 0.32),
            (1.44, 75, 1.12, 0.43),
            (2.44, 69, 2.11, 0.26),
        ],
    );
    t.pair(0.19, 50.0, 3.58, 0.42, -0.22, Cello);
    t.save(3.42, 0.72, 0.061, 0.215, false);

    let mut t = bank.take("regent", 7.36, false);
    t.drum(0.12, 48.2, 1.0, 0.0, false);
    t.chime(0.17, 38.0, 0.62, -0.31, 6.62);
    t.pair(0.09, 38.0, 1.82, 0.58, 0.14, Bass);
    t.pair(1.71, 37.0, 1.06, 0.66, -0.32, Bass);
    t.drum(2.77, 61.3, 0.71, 0.18, true);
    t.pair(2.74, 43.0, 2.37, 0.61, 0.11, Cello);
    t.bow(2.81, 61.0, 2.4, 0.38, 0.39, Ponticello);
    t.save(3.91, 0.54, 0.074, 0.249, false);

    let mut t = bank.take("break", 4.23, false);
    t.drum(0.01, 53.1, 0.81, 0.07, true);
    for &(pan, note) in &[(-0.61, 50.0), (-0.31, 56.0), (0.14, 61.0), (0.46, 63.0)] {
        t.bow(0.06 + 0.03 * pan, note, 1.28, 0.43, pan, Ponticello);
    }
    t.chime(1.21, 37.0, 0.59, 0.16, 2.75);
    t.save(2.42, 0.46, 0.067, 0.232, false);

    let mut t = bank.take("death", 4.64, false);
    t.pluck(0.18, 38.0, 1.28, 0.45, -0.26);
    t.bow(0.12, 38.0, 1.07, 0.48, -0.17, Cello);
    t.bow(1.04, 37.0, 1.81, 0.38, 0.16, Bass);
    t.save(2.93, 0.56, 0.038, 0.163, false);

    // Cut the root. The tritone finally opens onto a bare fifth.
    let mut t = bank.take("cut", 14.75, false);
    t.pluck(0.04, 26.0, 1.61, 0.82, -0.18);
    t.bow(0.09, 39.0, 1.28, 0.46, -0.23, Ponticello);
    t.pair(1.37, 38.0, 6.11, 0.54, -0.16, Cello);
    line(&mut t, 1.61, 0.0, 0.72, 0.12);
    t.pair(4.81, 57.0, 5.81, 0.36, 0.43, Viola);
    t.bow(6.41, 50.0, 4.18, 0.31, -0.38, Cello);
    t.chime(7.43, 62.0, 0.23, -0.27, 5.06);
    t.bow(7.84, 74.0, 3.51, 0.16, -0.47, Harmonic);
    t.save(4.46, 0.69, 0.055, 0.221, false);

    // Wear the other blade. The two calls stay a semitone apart.
    let mut t = bank.take("keep", 15.64, false);
    t.chime(0.13, 37.0, 0.51, 0.24, 7.84);
    t.drum(0.04, 53.0, 0.73, -0.07, false);
    part(
        &mut t,
        Bass,
        -0.29,
        &[
            (0.19, 38, 1.72, 0.54),
            (1.84, 37, 1.47, 0.57),
            (3.21, 43, 3.62, 0.6),
            (6.82, 37, 4.81, 0.45),
        ],
    );
    line(&mut t, 2.31, 0.0, 0.48, -0.32);
    line(&mut t, 4.32, -1.0, 0.45, 0.39);
    t.pair(3.3, 50.0, 4.1, 0.41, 0.23, Cello);
    t.pair(7.22, 49.0, 4.79, 0.41, -0.24, Cello);
    t.chime(9.21, 50.0, 0.23, -0.31, 5.46);
    t.save(5.11, 0.78, 0.058, 0.225, false);
}
