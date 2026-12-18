//! Material-specific, periodic height and reflectance fields. The layers
//! use millimetres. Colour is mixed in linear light and contains no AO.
use super::{
    field::{Site, mix, smooth},
    recipe::{Dye, Recipe, Surface},
};
use std::f32::consts::PI;

pub(super) struct Sample {
    pub rgb: [f32; 3],
    pub height: f32,
    pub roughness: f32,
    pub metal: f32,
}

fn colour(a: Dye, b: Dye, t: f32, gain: f32) -> [f32; 3] {
    std::array::from_fn(|c| mix(a.0[c], b.0[c], t.clamp(0., 1.)) * gain.max(0.))
}

struct Layer {
    p: Site,
    pressure: f32,
    fine: f32,
}

pub(super) fn sample(recipe: &Recipe, site: Site, pressure: f32) -> Sample {
    let l = Layer {
        p: site,
        pressure,
        fine: recipe.detail.unwrap_or(1.),
    };
    let mut surface = match recipe.surface {
        Surface::Stone {
            base,
            vein,
            bed_mm,
            porosity,
        } => l.stone(base, vein, bed_mm, porosity),
        Surface::Bronze {
            base,
            patina,
            hammer_mm,
            oxidation,
        } => l.bronze(base, patina, hammer_mm, oxidation),
        Surface::Leather {
            base,
            rub,
            grain_mm,
        } => l.leather(base, rub, grain_mm),
        Surface::Cloth {
            warp,
            weft,
            threads,
            twill,
        } => l.cloth(warp, weft, threads, twill),
        Surface::Scan { .. } => unreachable!(),
    };
    surface.height = surface.height.clamp(0., 1.);
    surface.roughness = surface.roughness.clamp(0.24, 0.96);
    surface
}

impl Layer {
    fn stone(&self, base: Dye, vein: Dye, bed: f32, porosity: f32) -> Sample {
        let p = self.p;
        // A vein weaves through successive bedding planes. Fracture
        // width and the crystalline inclusions have independent scales.
        let q = p.shifted(
            bed * (0.32 * p.noise(1, bed * 1.8) + 0.065 * p.noise(2, 8.)),
            bed * (0.43 * p.noise(3, bed * 2.4) + 0.08 * p.noise(4, bed * 0.4)),
        );
        let bedrock = q.streak(5, bed * 3.5, bed);
        let lamina = q.streak(6, bed * 1.5, bed * 0.15);
        let inclusion = q.streak(7, bed * 3., bed * 0.48);
        let grain = self.fine
            * (0.46 * q.noise(8, 6.3)
                + 0.35 * p.noise(9, 2.8)
                + 0.31 * p.noise(10, 1.45)
                + 0.18 * p.noise(11, 0.54));
        let vein_width = 0.027 + 0.038 * (1. + lamina);
        let seam = smooth(vein_width + 0.05, 0., (inclusion + 0.12 * grain).abs())
            * smooth(-0.15, 0.45, bedrock + grain * 0.3);
        let crack = q.cell(12, bed * 2.5, bed * 1.2);
        let broken = smooth(-0.1, 0.32, q.noise(13, bed * 0.8) + grain * 0.4);
        let fissure = smooth(0.023 + 0.015 * broken, 0., crack.edge) * broken;
        let grit = p.cell(14, 3.6, 2.8);
        let pits = self.fine
            * p.resolved(2.8)
            * smooth(0.56, 1., grit.tint + 0.7 * porosity)
            * smooth(0.12 + 0.22 * porosity, 0., grit.radius)
            * smooth(-0.36, 0.28, 0.6 * lamina - grain + porosity - 0.4);
        let quartz = self.fine * p.resolved(2.8) * grit.tint * smooth(0., 0.1, grit.edge);
        let high = 0.58 + 0.17 * bedrock + 0.085 * lamina + 0.06 * seam - 0.29 * fissure;
        let polish = self.pressure * smooth(0.22, 0.71, high + 0.15 * grain);
        Sample {
            height: high + (0.13 * grain + 0.017 * quartz) * (1. - 0.72 * polish) - 0.29 * pits,
            rgb: colour(
                base,
                vein,
                0.11 + 0.14 * inclusion + 0.63 * seam + 0.04 * quartz,
                0.93 + 0.31 * bedrock + 0.17 * lamina + 0.54 * grain + 0.12 * quartz
                    - 0.22 * pits
                    - 0.18 * fissure
                    + 0.1 * polish,
            ),
            roughness: 0.67 + 0.09 * porosity - 0.09 * seam + 0.13 * grain + 0.1 * pits
                - 0.3 * polish,
            metal: 0.,
        }
    }

    fn bronze(&self, base: Dye, patina: Dye, hammer: f32, oxidation: f32) -> Sample {
        let p = self.p;
        let q = p.shifted(1.7 * p.noise(1, 19.), 0.66 * p.noise(2, 13.));
        let dent = q.cell(3, hammer, hammer * 0.83);
        let bowl = smooth(0.68, 0., dent.radius) * (0.81 + 0.19 * dent.tint);
        let stock = 0.65 + 0.17 * p.noise(4, hammer * 3.6) - 0.31 * bowl;
        let damp = 0.46 * q.noise(5, 37.) + 0.43 * q.streak(6, 8., 23.) + 0.29 * q.noise(7, 4.7);
        let crust = self.fine
            * (0.46 * q.noise(8, 2.1) + 0.42 * p.noise(9, 0.86) + 0.29 * p.noise(10, 0.39));
        // Directional burnishing follows the long axis. Fine, broken
        // scratches strip verdigris from the peaks of a casting.
        let brush = self.fine * q.streak(11, 7.3, 0.48);
        let scratch = smooth(0.62, 0.91, brush + 0.19 * q.streak(12, 19., 2.));
        let rub = self.pressure * smooth(0.25, 0.71, stock + 0.15 * crust + 0.06 * brush);
        let deposit = (oxidation - 0.5) * 2.6 + damp + 0.45 * crust + 0.41 * (bowl - 0.4)
            - 0.74 * rub
            - 0.42 * scratch;
        // A darker tarnished margin separates the metal and the raised
        // carbonate bloom. It follows exposure and the existing pits.
        let corrosion = smooth(0., 0.07, oxidation);
        let tarnish = smooth(-0.33, 0.12, deposit) * corrosion;
        let oxide = smooth(-0.01, 0.32, deposit) * corrosion;
        let bloom = smooth(-0.19, 0.59, deposit + 0.48 * crust);
        let etch = smooth(0.43, 0.74, crust + 0.21 * damp);
        let metal_lustre = (0.65 + 0.24 * rub + 0.072 * brush + 0.082 * crust + 0.16 * scratch)
            * (1. - 0.72 * tarnish);
        let verdigris = 0.41 + 0.86 * bloom + 0.36 * crust + 0.16 * self.fine * q.noise(13, 3.1);
        Sample {
            height: stock + 0.011 * brush + 0.047 * crust - 0.086 * scratch
                + (0.09 + 0.18 * crust) * oxide
                - 0.22 * etch,
            rgb: colour(base, patina, oxide, mix(metal_lustre, verdigris, oxide)),
            roughness: mix(
                (0.448 - 0.157 * rub + 0.061 * brush + 0.107 * crust + 0.12 * tarnish).max(0.285),
                0.72 + 0.12 * crust + 0.06 * bloom,
                oxide,
            ),
            metal: 0.96 * (1. - oxide) * (1. - 0.28 * tarnish),
        }
    }

    fn leather(&self, base: Dye, rub: Dye, grain: f32) -> Sample {
        let p = self.p;
        let buckle = p.streak(1, 43., 19.);
        let bend = p.streak(2, 24., 5.4);
        let q = p.shifted(
            1.9 * buckle + 0.41 * p.noise(3, 3.1),
            1.4 * bend + 0.34 * p.noise(4, 2.6),
        );
        let fold = q.cell(5, 18., 7.);
        let crease =
            p.resolved(7.) * smooth(0.071, 0., fold.edge) * smooth(-0.32, 0.47, bend + buckle);
        let pores = q.cell(6, 1.53 * grain, grain);
        let grain_edge = smooth(0., 0.145, pores.edge);
        let pebble = grain_edge * (0.5 + 0.21 * pores.tint) + 0.45 * smooth(0.67, 0., pores.radius);
        let follicle = self.fine
            * smooth(0.18, 0., pores.radius)
            * smooth(0.27, 0.71, pores.tint + 0.22 * p.noise(7, 3.));
        let thread = self.fine
            * (0.45 * q.noise(8, 0.89) + 0.34 * p.noise(9, 0.49) + 0.31 * p.noise(10, 0.23));
        let high = 0.57 + 0.15 * buckle + 0.087 * bend - 0.32 * crease;
        let nap = self.fine * (pebble - 0.52) * (0.92 + 0.29 * p.noise(12, 4.8));
        let glaze = self.pressure * smooth(0.24, 0.81, high + 0.28 * nap + 0.14 * thread);
        let scuff = self.fine * smooth(0.64, 0.91, q.streak(11, 9.5, 0.4) + 0.25 * bend);
        Sample {
            height: high + (0.27 * nap + 0.104 * thread) * (1. - 0.46 * glaze)
                - 0.14 * follicle
                - 0.09 * scuff,
            rgb: colour(
                base,
                rub,
                0.029 + 0.26 * glaze + 0.078 * nap + 0.047 * bend + 0.31 * scuff,
                0.91 + 0.26 * buckle + 0.19 * bend + 0.14 * nap + 0.25 * thread
                    - 0.33 * crease
                    - 0.28 * follicle,
            ),
            roughness: 0.65 - 0.21 * glaze - 0.11 * nap + 0.17 * thread + 0.11 * crease,
            metal: 0.,
        }
    }

    fn cloth(&self, warp: Dye, weft: Dye, threads: u32, twill: bool) -> Sample {
        let p = self.p;
        let width = p.span / threads as f32;
        let warp_yarn = p.streak(1, width * 0.78, width * 7.);
        let weft_yarn = p.streak(2, width * 9., width * 0.7);
        let x = p.uv[0] * threads as f32 + 0.28 * p.streak(3, 8., 21.) + 0.15 * warp_yarn;
        let y = p.uv[1] * threads as f32 + 0.34 * p.streak(4, 17., 5.) + 0.16 * weft_yarn;
        let roll = p.streak(5, 15., 4.);
        // Integrate the crossing over four sub-pixel positions. The
        // rising yarn arches over its neighbour in 1/1 or 2/2 order.
        let mut warp_fraction = 0.;
        let mut height = 0.;
        let offset = 0.25 * p.pitch / width;
        for dy in [-offset, offset] {
            for dx in [-offset, offset] {
                let (u, v) = crossing(x + dx, y + dy, twill);
                height += 0.25 * u.max(v);
                warp_fraction += 0.25 * smooth(-0.15, 0.15, u - v);
            }
        }
        let nap = mix(weft_yarn, warp_yarn, warp_fraction);
        let fibre = mix(
            p.streak(6, width * 2.4, width * 0.3),
            p.streak(7, width * 0.32, width * 2.8),
            warp_fraction,
        );
        let lint = self.fine * (0.36 * fibre + 0.31 * p.noise(8, 0.36) + 0.23 * p.noise(9, 0.19));
        let abrasion = self.pressure
            * smooth(
                0.35,
                0.89,
                0.57 + self.fine * (height - 0.57) + 0.19 * roll + 0.24 * lint,
            )
            * (0.77 + 0.22 * p.noise(10, 7.8));
        let fine_height = self.fine * (height - 0.57 + 0.056 * nap + 0.08 * lint);
        let mut rgb = colour(
            weft,
            warp,
            mix(0.5, warp_fraction, self.fine),
            0.95 + 0.22 * roll + 0.24 * self.fine * nap + 0.48 * lint,
        );
        for c in &mut rgb {
            *c = mix(*c, 0.36, 0.098 * abrasion * (1. + lint));
        }
        Sample {
            height: 0.5 + 0.16 * roll + fine_height * (0.74 - 0.22 * abrasion),
            rgb,
            roughness: 0.78 + 0.1 * abrasion + 0.14 * lint - 0.11 * fine_height,
            metal: 0.,
        }
    }
}

fn crossing(x: f32, y: f32, twill: bool) -> (f32, f32) {
    let loft = |a: f32, b: f32, sign: f32| {
        let u = a.floor();
        let phase = if twill {
            (u + b - 1.) * 0.5
        } else {
            u + b - 0.5
        };
        let curve = 2. * (a - u) - 1.;
        let dome = libm::sqrtf((1. - curve * curve).max(0.));
        dome * (0.57 + sign * 0.35 * libm::cosf(PI * phase))
    };
    (loft(x, y, 1.), loft(y, x, -1.))
}
