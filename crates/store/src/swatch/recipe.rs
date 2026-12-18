use kernel::Result;
use rmcp::{serde::Deserialize, serde_json};

#[derive(Deserialize)]
#[serde(crate = "rmcp::serde", deny_unknown_fields)]
pub(super) struct Recipe {
    pub pixels: usize,
    pub tile_m: f32,
    pub relief_mm: f32,
    #[serde(default)]
    pub seed: u32,
    pub surface: Surface,
    pub wear: Option<Wear>,
    #[serde(default)]
    pub dampness: f32,
    pub detail: Option<f32>,
}

#[derive(Deserialize)]
#[serde(
    crate = "rmcp::serde",
    tag = "kind",
    rename_all = "snake_case",
    deny_unknown_fields
)]
pub(super) enum Surface {
    Stone {
        base: Dye,
        vein: Dye,
        bed_mm: f32,
        porosity: f32,
    },
    Bronze {
        base: Dye,
        patina: Dye,
        hammer_mm: f32,
        oxidation: f32,
    },
    Leather {
        base: Dye,
        rub: Dye,
        grain_mm: f32,
    },
    Cloth {
        warp: Dye,
        weft: Dye,
        threads: u32,
        twill: bool,
    },
    Scan {
        base: String,
        normal_gl: String,
        height: String,
        arm: String,
        normal_scale: f64,
    },
}

#[derive(Deserialize)]
#[serde(
    crate = "rmcp::serde",
    tag = "pattern",
    rename_all = "snake_case",
    deny_unknown_fields
)]
pub(super) enum Wear {
    Exposed {
        amount: f32,
    },
    Band {
        amount: f32,
        across: Axis,
        centre: f32,
        width_mm: f32,
    },
    Mask {
        amount: f32,
        file: String,
    },
}

#[derive(Clone, Copy, Deserialize)]
#[serde(crate = "rmcp::serde", rename_all = "lowercase")]
pub(super) enum Axis {
    U,
    V,
}

#[derive(Clone, Copy, Deserialize)]
#[serde(crate = "rmcp::serde", try_from = "String")]
pub(super) struct Dye(pub [f32; 3]);

impl TryFrom<String> for Dye {
    type Error = &'static str;

    fn try_from(s: String) -> std::result::Result<Self, Self::Error> {
        if s.len() != 6 || !s.bytes().all(|c| c.is_ascii_hexdigit()) {
            return Err("expected six sRGB hex digits");
        }
        let rgb = u32::from_str_radix(&s, 16).unwrap().to_be_bytes();
        Ok(Self([rgb[1], rgb[2], rgb[3]].map(super::maps::linear)))
    }
}

fn range(name: &str, x: f32, low: f32, high: f32) -> Result<()> {
    if !(low..=high).contains(&x) {
        return Err(format!("expected {name} in {low}..={high}, got {x}").into());
    }
    Ok(())
}

impl Recipe {
    pub fn parse(bytes: &[u8]) -> Result<Self> {
        let s: Self = serde_json::from_slice(bytes)?;
        if !(128..=2048).contains(&s.pixels) || !s.pixels.is_power_of_two() {
            return Err("pixels must be a power of two in 128..=2048".into());
        }
        range("tile_m", s.tile_m, 0.02, 10.)?;
        range("relief_mm", s.relief_mm, s.mm() * 0.0001, s.mm() * 0.05)?;
        range("detail", s.detail.unwrap_or(1.), 0., 1.)?;
        range("dampness", s.dampness, 0., 1.)?;
        let pitch = s.pitch();
        if let Some(wear) = &s.wear {
            let amount = match wear {
                Wear::Band {
                    amount,
                    centre,
                    width_mm,
                    ..
                } => {
                    range("centre", *centre, 0., 1.)?;
                    range("width_mm", *width_mm, 4. * pitch, s.mm())?;
                    amount
                }
                Wear::Exposed { amount } | Wear::Mask { amount, .. } => amount,
            };
            range("amount", *amount, 0., 1.)?;
        }
        match &s.surface {
            Surface::Stone {
                bed_mm, porosity, ..
            } => {
                range("bed_mm", *bed_mm, 8. * pitch, s.mm() * 0.5)?;
                range("porosity", *porosity, 0., 1.)?;
            }
            Surface::Bronze {
                hammer_mm,
                oxidation,
                ..
            } => {
                range("hammer_mm", *hammer_mm, 6. * pitch, s.mm() * 0.5)?;
                range("oxidation", *oxidation, 0., 1.)?;
            }
            Surface::Leather { grain_mm, .. } => {
                range("grain_mm", *grain_mm, 4. * pitch, s.mm() / 8.)?;
            }
            Surface::Cloth { threads, .. } => {
                if *threads < 8 || *threads % 4 != 0 || *threads > s.pixels as u32 / 5 {
                    return Err("threads must be a multiple of four with at least eight yarns and five texels per yarn".into());
                }
            }
            Surface::Scan { normal_scale, .. } => {
                if !(0.01..=4.).contains(normal_scale) || s.detail.is_some() || s.seed != 0 {
                    return Err(
                        "scan needs normal_scale in 0.01..=4 and no generated detail or seed"
                            .into(),
                    );
                }
            }
        }
        Ok(s)
    }

    pub fn mm(&self) -> f32 {
        self.tile_m * 1000.
    }

    pub fn pitch(&self) -> f32 {
        self.mm() / self.pixels as f32
    }

    pub fn relief(&self) -> f32 {
        self.relief_mm / self.mm()
    }
}
