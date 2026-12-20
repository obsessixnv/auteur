//! Optional, render-only properties. Keep them out of the kernel scene.
use crate::{
    asset,
    format::{Fields, nums},
    model,
};
use kernel::{Fnv64, Result};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};

mod mist_volume;
mod projector;
mod relight;
mod shelter;
mod spot;
pub use mist_volume::{MAX_MIST_VOLUMES, MistVolume};
pub use projector::{Decal, MAX_DECALS, MAX_PROJECTORS, Projector};
pub use shelter::{MAX_SHELTERS, Shelter};
pub use spot::{MAX_SHADOW_SPOTS, MAX_SPOTS, Spot};

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Precipitation {
    Rain,
    Ash,
}

/// A presentation field evaluated at the current local tick.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Weather {
    pub kind: Precipitation,
    pub intensity: f32,
    /// Horizontal drift along X and Z in metres per second.
    pub wind: [f32; 2],
}

/// Height-dependent extinction in world metres. Local drift follows the scene clock.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Mist {
    pub colour: [f32; 3],
    pub density: f32,
    pub base: f32,
    pub height: f32,
    pub wind: [f32; 2],
}

/// Still air with a linear taper above a horizontal plane, in world metres.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct GroundFog {
    pub colour: [f32; 3],
    pub density: f32,
    pub base: f32,
    pub thickness: f32,
}

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Environment {
    pub weather: Option<Weather>,
    pub mist: Option<Mist>,
    pub ground_fog: Option<GroundFog>,
    /// Scale of the visible scattering close to a local light.
    pub halos: Option<f32>,
    /// Fine detail and tonal contrast after mapping the scene to the display.
    pub clarity: Option<[f32; 2]>,
    pub soft_particles: bool,
    /// Prepare material impact meshes and shaders on the opening picture.
    pub impact_warmup: bool,
    pub reflections: bool,
    /// One coherent screen ray per pixel instead of stochastic sampling.
    pub stable_reflections: bool,
    /// Impact strength and upper perceptual roughness on wet surfaces.
    pub ripples: Option<[f32; 2]>,
    pub skylight: Option<f32>,
    /// Direction toward the light, sRGB, lux.
    pub sun: Option<[f32; 7]>,
    /// sRGB followed by brightness.
    pub ambient: Option<[f32; 4]>,
    /// sRGB followed by exponential-squared density.
    pub fog: Option<[f32; 4]>,
}

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Finish {
    pub unlit: bool,
    pub emission: Option<[f32; 3]>,
    pub masked: bool,
    /// Contribute emission only, without covering objects behind the part.
    pub additive: bool,
    pub flow: Option<[f32; 2]>,
    /// Depth as a fraction of a tile. The red finish channel stores depth.
    pub relief: Option<f32>,
}

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Appearance {
    pub finish: Finish,
    /// sRGB followed by luminous flux and range in metres.
    pub light: Option<[f32; 5]>,
    /// Near distance for the six faces of a local light's shadow map.
    pub shadow_near: Option<f32>,
}

/// Local-space volume for short-range occlusion on nearby visible surfaces.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct CapsuleShadow {
    pub radius: f32,
    pub opacity: f32,
    pub a: [f32; 3],
    pub b: [f32; 3],
}

impl CapsuleShadow {
    pub(crate) fn record(self) -> String {
        let [x, y, z] = self.a;
        let [u, v, w] = self.b;
        nums(&[self.radius, self.opacity, x, y, z, u, v, w])
    }
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Lighting {
    pub environment: Environment,
    pub horizon: Option<Horizon>,
    /// Precomputed diffuse lighting over a fixed region in world space.
    pub irradiance: Option<crate::irradiance::Irradiance>,
    /// Named focal distance (metres) and entrance pupil diameter (mm).
    pub focus: Option<[String; 2]>,
    /// Named exposure offset (stops) and post-tonemap saturation.
    pub grade: Option<[String; 2]>,
    pub atlas: Option<std::sync::Arc<crate::panel::Atlas>>,
    /// Full-colour patterns, independent of the screen interface.
    pub projections: Option<std::sync::Arc<crate::panel::Atlas>>,
    pub projectors: BTreeMap<u64, Projector>,
    pub spots: BTreeMap<u64, Spot>,
    pub shelters: BTreeMap<u64, Shelter>,
    /// Finite, locally lit ellipsoids. No scene body or effect on simulation.
    pub mist_volumes: BTreeMap<u64, MistVolume>,
    /// Roots of weighted receivers that accept direct marks in bind metres.
    pub stains: BTreeSet<u64>,
    /// Direct stains on the named fixed mount, in its parent body's frame.
    pub stain_mounts: BTreeMap<u64, u64>,
    /// Marks applied to visible surfaces before mist and translucent objects.
    pub decal_sheet: Option<std::sync::Arc<crate::panel::Atlas>>,
    pub decals: BTreeMap<u64, Decal>,
    pub panels: BTreeMap<u64, std::sync::Arc<crate::panel::Panel>>,
    pub mounts: BTreeMap<u64, std::sync::Arc<crate::mount::Mount>>,
    pub bodies: BTreeMap<u64, Appearance>,
    pub capsule_shadows: BTreeMap<u64, CapsuleShadow>,
    /// Per-part emission or decal coverage, clamped to 0..1 for display.
    pub fades: BTreeMap<u64, String>,
    /// Camera coverage of a rigid surface. Its light and shadows stay intact.
    pub opacities: BTreeMap<u64, String>,
}

/// A single rectilinear image laid on the sky in angular coordinates.
/// Heading is relative to the panorama, elevation is above the horizon,
/// and the last angle gives the horizontal field of view, all in degrees.
#[derive(Clone, Debug, PartialEq)]
pub struct SkyDetail {
    pub file: String,
    pub texture: model::Texture,
    pub angles: [f32; 3],
}

/// A distant environment, shared by the sky and its lighting. No scene body.
#[derive(Clone, Debug, PartialEq)]
pub struct Horizon {
    pub file: String,
    pub texture: model::Texture,
    pub revision: u64,
    /// Full turn for a seamless panorama. Otherwise mirror the front half.
    pub full: bool,
    /// Fraction from the top of the image that sits at eye level.
    pub row: f32,
    /// Heading of the centre in degrees, from -Z toward +X.
    pub yaw: f32,
    /// Width to overlap on each side of a full panorama's join, in degrees.
    pub blend: f32,
    pub detail: Option<SkyDetail>,
}

impl Horizon {
    pub(crate) fn load(dir: &Path, value: &str) -> Result<Self> {
        let usage = "expected world.horizon file.png 180|360 eye_row yaw_degrees [blend degrees] [detail file.png heading elevation width_degrees]";
        let mut words = value.split_whitespace().peekable();
        let file = words.next().filter(|s| s.ends_with(".png")).ok_or(usage)?;
        let full = match words.next() {
            Some("180") => false,
            Some("360") => true,
            _ => return Err(usage.into()),
        };
        let row = words
            .next()
            .and_then(|v| v.parse().ok())
            .filter(|v| (0.0..=1.0).contains(v))
            .ok_or("eye_row must be in 0..1")?;
        let yaw = words
            .next()
            .and_then(|v| v.parse().ok())
            .filter(|v| (-360.0..=360.0).contains(v))
            .ok_or("yaw_degrees must be in -360..360")?;
        let blend = if full && words.next_if_eq(&"blend").is_some() {
            words
                .next()
                .and_then(|v| v.parse::<f32>().ok())
                .filter(|v| *v > 0. && *v <= 30.)
                .ok_or("panorama blend must be positive and at most 30 degrees")?
        } else {
            0.
        };
        let inset = if words.next_if_eq(&"detail").is_some() {
            let path = words.next().filter(|s| s.ends_with(".png")).ok_or(usage)?;
            let range = "detail expects heading -360..360, elevation -90..90, width 1..120 degrees";
            let mut degrees = |lo, hi| {
                words
                    .next()
                    .and_then(|v| v.parse::<f32>().ok())
                    .filter(|v| (lo..=hi).contains(v))
                    .ok_or(range)
            };
            let angles = [
                degrees(-360., 360.)?,
                degrees(-90., 90.)?,
                degrees(1., 120.)?,
            ];
            Some((path, angles))
        } else {
            None
        };
        if words.next().is_some() {
            return Err(usage.into());
        }
        let bytes = asset::bytes(dir, Path::new(file), model::ASSET_BYTES)?;
        let mut revision = Fnv64::new();
        revision.write(&bytes);
        let texture = model::image(&bytes, false).map_err(|e| format!("invalid PNG: {e}"))?;
        let detail = if let Some((path, angles)) = inset {
            let image = asset::bytes(dir, Path::new(path), model::ASSET_BYTES)?;
            let texture = model::sprite_sheet(&image, model::ImageUse::Projected)
                .map_err(|e| format!("invalid sky detail PNG: {e}"))?;
            revision.write(b"/sky-detail/1");
            revision.write_u64(bytes.len() as u64);
            revision.write(&image);
            Some(SkyDetail {
                file: path.into(),
                texture,
                angles,
            })
        } else {
            None
        };
        Ok(Self {
            file: file.into(),
            texture,
            detail,
            revision: revision.finish(),
            full,
            row,
            yaw,
            blend,
        })
    }

    pub(crate) fn record(&self) -> String {
        let arc = if self.full { 360 } else { 180 };
        let mut base = format!("{} {arc} {} {}", self.file, self.row, self.yaw);
        if self.blend > 0. {
            base.push_str(&format!(" blend {}", self.blend));
        }
        if let Some(detail) = &self.detail {
            let [yaw, elevation, width] = detail.angles;
            base.push_str(&format!(
                " detail {} {yaw} {elevation} {width}",
                detail.file
            ));
        }
        base
    }
}

fn read<const N: usize>(
    text: &str,
    n: usize,
    key: &str,
    bounds: [(f32, f32); N],
) -> Result<[f32; N]> {
    let mut values = text.split_whitespace();
    let mut out = [0.; N];
    for (i, (lo, hi)) in bounds.into_iter().enumerate() {
        out[i] = values
            .next()
            .and_then(|v| v.parse::<f32>().ok())
            .filter(|v| (lo..=hi).contains(v))
            .ok_or_else(|| {
                format!(
                    "line {n}: {key} needs {N} numbers, component {} must be in {lo}..{hi}",
                    i + 1
                )
            })?;
    }
    if values.next().is_some() {
        return Err(format!("line {n}: {key} needs exactly {N} numbers").into());
    }
    Ok(out)
}

const RGB: (f32, f32) = (0., 1.);
const POWER: (f32, f32) = (0., 200_000.);
const AXIS: (f32, f32) = (-1., 1.);

impl Environment {
    pub(crate) fn set(&mut self, field: &str, v: &str, n: usize) -> Result<bool> {
        let duplicate = || format!("line {n}: `world.{field}` is given twice");
        match field {
            "ground_fog" => {
                let [r, g, b, density, base, thickness] = read(
                    v,
                    n,
                    field,
                    [
                        RGB,
                        RGB,
                        RGB,
                        (0.0001, 0.5),
                        (-10_000., 10_000.),
                        (0.1, 1_000.),
                    ],
                )?;
                let fog = GroundFog {
                    colour: [r, g, b],
                    density,
                    base,
                    thickness,
                };
                if self.ground_fog.replace(fog).is_some() {
                    return Err(duplicate().into());
                }
            }
            "mist" => {
                let [r, g, b, density, base, height, x, z] = read(
                    v,
                    n,
                    field,
                    [
                        RGB,
                        RGB,
                        RGB,
                        (0.0001, 0.5),
                        (-10_000., 10_000.),
                        (0.1, 120.),
                        (-20., 20.),
                        (-20., 20.),
                    ],
                )?;
                if self.mist.is_some() {
                    return Err(duplicate().into());
                }
                self.mist = Some(Mist {
                    colour: [r, g, b],
                    density,
                    base,
                    height,
                    wind: [x, z],
                });
            }
            "halos" => {
                let [scale] = read(v, n, field, [(0.01, 4.)])?;
                if self.halos.replace(scale).is_some() {
                    return Err(duplicate().into());
                }
            }
            "clarity" => {
                let values = read(v, n, field, [(0., 1.); 2])?;
                if self.clarity.replace(values).is_some() {
                    return Err(duplicate().into());
                }
            }
            "reflections" => {
                if !matches!(v, "on" | "stable") {
                    return Err(format!("line {n}: expected world.reflections on or stable").into());
                }
                if self.reflections {
                    return Err(duplicate().into());
                }
                self.reflections = true;
                self.stable_reflections = v == "stable";
            }
            "ripples" => {
                let values = read(v, n, field, [(0.001, 2.), (0.05, 1.)])?;
                if self.ripples.replace(values).is_some() {
                    return Err(duplicate().into());
                }
            }
            "skylight" => {
                let [v] = read(v, n, field, [(0., 10.)])?;
                if self.skylight.replace(v).is_some() {
                    return Err(duplicate().into());
                }
            }
            "weather" => {
                let usage =
                    || format!("line {n}: expected world.weather rain|ash intensity wind_x wind_z");
                let (kind, values) = v.split_once(char::is_whitespace).ok_or_else(usage)?;
                let kind = match kind {
                    "rain" => Precipitation::Rain,
                    "ash" => Precipitation::Ash,
                    _ => return Err(usage().into()),
                };
                let [intensity, x, z] = read(values, n, field, [RGB, (-20., 20.), (-20., 20.)])?;
                if intensity == 0. {
                    return Err(format!("line {n}: weather intensity must be positive").into());
                }
                if self.weather.is_some() {
                    return Err(duplicate().into());
                }
                self.weather = Some(Weather {
                    kind,
                    intensity,
                    wind: [x, z],
                });
            }
            "particles" => {
                if self.soft_particles || self.impact_warmup {
                    return Err(duplicate().into());
                }
                (self.soft_particles, self.impact_warmup) = match v {
                    "soft" => (true, false),
                    "impacts" => (false, true),
                    "soft impacts" => (true, true),
                    _ => {
                        return Err(format!(
                            "line {n}: expected world.particles soft, impacts or soft impacts"
                        )
                        .into());
                    }
                };
            }
            "sun" => {
                let sun = read(v, n, field, [AXIS, AXIS, AXIS, RGB, RGB, RGB, POWER])?;
                if sun[..3].iter().all(|v| v.abs() < 1e-5) {
                    return Err(format!("line {n}: world.sun needs a nonzero direction").into());
                }
                if self.sun.replace(sun).is_some() {
                    return Err(duplicate().into());
                }
            }
            "ambient" => {
                let lamp = read(v, n, field, [RGB, RGB, RGB, POWER])?;
                if self.ambient.replace(lamp).is_some() {
                    return Err(duplicate().into());
                }
            }
            "fog" => {
                let fog = read(v, n, field, [RGB, RGB, RGB, (0., 10.)])?;
                if self.fog.replace(fog).is_some() {
                    return Err(duplicate().into());
                }
            }
            _ => return Ok(false),
        }
        Ok(true)
    }
    pub(crate) fn records(&self, out: &mut Vec<(String, String)>) {
        if let Some(f) = self.ground_fog {
            let [r, g, b] = f.colour;
            out.push((
                "world.ground_fog".into(),
                nums(&[r, g, b, f.density, f.base, f.thickness]),
            ));
        }
        if let Some(m) = self.mist {
            let [r, g, b] = m.colour;
            let [x, z] = m.wind;
            out.push((
                "world.mist".into(),
                nums(&[r, g, b, m.density, m.base, m.height, x, z]),
            ));
        }
        if let Some(scale) = self.halos {
            out.push(("world.halos".into(), scale.to_string()));
        }
        if let Some(values) = self.clarity {
            out.push(("world.clarity".into(), nums(&values)));
        }
        if self.reflections {
            let mode = if self.stable_reflections {
                "stable"
            } else {
                "on"
            };
            out.push(("world.reflections".into(), mode.into()))
        }
        if let Some(values) = self.ripples {
            out.push(("world.ripples".into(), nums(&values)))
        }
        if let Some(v) = self.skylight {
            out.push(("world.skylight".into(), v.to_string()))
        }
        if let Some(weather) = self.weather {
            let name = match weather.kind {
                Precipitation::Rain => "rain",
                Precipitation::Ash => "ash",
            };
            let [x, z] = weather.wind;
            out.push((
                "world.weather".into(),
                format!("{name} {}", nums(&[weather.intensity, x, z])),
            ))
        }
        if self.soft_particles || self.impact_warmup {
            let particles = match (self.soft_particles, self.impact_warmup) {
                (true, true) => "soft impacts",
                (true, false) => "soft",
                _ => "impacts",
            };
            out.push(("world.particles".into(), particles.into()))
        }
        if let Some(v) = self.sun {
            out.push(("world.sun".into(), nums(&v)))
        }
        if let Some(v) = self.ambient {
            out.push(("world.ambient".into(), nums(&v)))
        }
        if let Some(v) = self.fog {
            out.push(("world.fog".into(), nums(&v)))
        }
    }
}

impl Lighting {
    pub(crate) fn check_shadows(&self) -> Result<()> {
        // A single local light can draw the scene in six directions.
        let lights = self
            .bodies
            .values()
            .chain(self.mounts.values().map(|m| &m.appearance));
        if lights.filter(|a| a.shadow_near.is_some()).count() > 2 {
            return Err("at most two point lights may cast shadows in one world".into());
        }
        if self
            .spots
            .values()
            .filter(|s| s.shadow_near.is_some())
            .count()
            > MAX_SHADOW_SPOTS
        {
            return Err(format!(
                "at most {MAX_SHADOW_SPOTS} spotlights may cast shadows in one world"
            )
            .into());
        }
        Ok(())
    }

    pub(crate) fn body(
        &mut self,
        id: u64,
        fields: &mut Fields,
        surface: Option<&crate::model::Surface>,
    ) -> Result<()> {
        if let Some((v, n)) = fields.remove("decal") {
            let sheet = self
                .decal_sheet
                .as_deref()
                .ok_or_else(|| format!("line {n}: {id}.decal needs world.decals"))?;
            if self.decals.len() >= MAX_DECALS {
                return Err(format!("line {n}: at most {MAX_DECALS} decals in a world").into());
            }
            self.decals.insert(id, Decal::parse(v, n, sheet)?);
        }
        if let Some((v, n)) = fields.remove("projector") {
            let sheet = self
                .projections
                .as_deref()
                .ok_or_else(|| format!("line {n}: {id}.projector needs world.projections"))?;
            if self.projectors.len() >= MAX_PROJECTORS {
                return Err(
                    format!("line {n}: at most {MAX_PROJECTORS} projectors in a world").into(),
                );
            }
            self.projectors.insert(id, Projector::parse(v, n, sheet)?);
        }
        if let Some((v, n)) = fields.remove("capsule_shadow") {
            let offset = (-100., 100.);
            let [radius, opacity, x, y, z, u, v, w] = read(
                v,
                n,
                "capsule_shadow",
                [
                    (0.005, 8.),
                    (0.01, 1.),
                    offset,
                    offset,
                    offset,
                    offset,
                    offset,
                    offset,
                ],
            )?;
            self.capsule_shadows.insert(
                id,
                CapsuleShadow {
                    radius,
                    opacity,
                    a: [x, y, z],
                    b: [u, v, w],
                },
            );
        }
        let a = Appearance::parse(id, fields, surface)?;
        if a != Appearance::default() {
            self.bodies.insert(id, a);
        }
        Ok(())
    }
}

impl Appearance {
    pub(crate) fn parse(
        id: u64,
        fields: &mut Fields,
        surface: Option<&crate::model::Surface>,
    ) -> Result<Self> {
        let mut a = Appearance::default();
        if let Some((v, n)) = fields.remove("light") {
            let (values, near) = match v.split_once(" shadow ") {
                Some((values, near)) => {
                    let [near] = read(near, n, "light shadow", [(0.01, 1000.)])?;
                    (values, Some(near))
                }
                None => (v, None),
            };
            let light = read(values, n, "light", [RGB, RGB, RGB, POWER, (0.01, 1000.)])?;
            if near.is_some_and(|d| d >= light[4]) {
                return Err(format!(
                    "line {n}: {id}.light shadow must start inside the light range"
                )
                .into());
            }
            a.light = Some(light);
            a.shadow_near = near;
        }
        let f = &mut a.finish;
        if let Some((v, n)) = fields.remove("unlit") {
            if v != "on" {
                return Err(format!("line {n}: expected {id}.unlit on").into());
            }
            f.unlit = true;
        }
        if let Some((v, n)) = fields.remove("emission") {
            let text = if let Some(rgb) = v.strip_suffix(" mask") {
                if !surface.is_some_and(|s| {
                    (s.colour.width, s.colour.height) == (s.roughness.width, s.roughness.height)
                }) {
                    return Err(format!(
                        "line {n}: {id}.emission mask needs matching colour and finish maps"
                    )
                    .into());
                }
                f.masked = true;
                rgb
            } else {
                v
            };
            f.emission = Some(read(text, n, "emission", [(0., 65504.); 3])?);
        }
        if let Some((v, n)) = fields.remove("flow") {
            if surface.is_none() {
                return Err(format!("line {n}: {id}.flow needs a textured model").into());
            }
            f.flow = Some(read(v, n, "flow", [(-100., 100.); 2])?);
        }
        if let Some((v, n)) = fields.remove("relief") {
            if surface.is_none() {
                return Err(format!("line {n}: {id}.relief needs a textured model").into());
            }
            if f.masked || f.unlit {
                return Err(
                    format!("line {n}: {id}.relief excludes unlit and masked emission").into(),
                );
            }
            f.relief = Some(read(v, n, "relief", [(0.0001, 0.05)])?[0]);
        }
        if f.unlit && f.emission.is_some() {
            return Err(format!("{id}.unlit excludes emission").into());
        }
        if (f.masked || f.relief.is_some())
            && matches!(
                surface.and_then(|s| s.occlusion.as_ref()),
                Some(crate::model::Occlusion::Packed)
            )
        {
            return Err(format!(
                "{id}.relief or emission mask needs a separate occlusionTexture because both use finish red"
            ).into());
        }
        if let Some((v, n)) = fields.remove("additive") {
            if v != "on" {
                return Err(format!("line {n}: expected {id}.additive on").into());
            }
            if f.emission.is_none() || f.relief.is_some() {
                return Err(format!(
                    "line {n}: {id}.additive requires emission and excludes relief"
                )
                .into());
            }
            f.additive = true;
        }
        Ok(a)
    }
    pub(crate) fn records(&self, id: u64, put: &mut impl FnMut(u64, &str, String)) {
        let f = &self.finish;
        if let Some(v) = self.light {
            let mut line = nums(&v);
            if let Some(near) = self.shadow_near {
                line.push_str(&format!(" shadow {near}"));
            }
            put(id, "light", line)
        }
        if f.unlit {
            put(id, "unlit", "on".into())
        }
        if let Some(v) = f.emission {
            let mut s = nums(&v);
            if f.masked {
                s.push_str(" mask")
            }
            put(id, "emission", s)
        }
        if f.additive {
            put(id, "additive", "on".into())
        }
        if let Some(v) = f.flow {
            put(id, "flow", nums(&v))
        }
        if let Some(v) = f.relief {
            put(id, "relief", v.to_string())
        }
    }
}

#[cfg(test)]
mod tests {
    use crate::{changes, parse, parse_files, to_text};
    const BODY: &str = "1.body static\n1.shape ball 1\n1.position 0 0 0\n";
    #[test]
    fn camera_coverage_does_not_change_contacts_or_replay() {
        use kernel::{Edit, Input, Kernel};
        let scene = "1.body static
1.shape box 2 .5 2
1.position 0 -.25 0
2.body dynamic
2.shape ball .2
2.position 0 .4 0
value.cover 1
world.complete";
        let a = parse(scene).unwrap();
        let b = parse(&format!("1.opacity cover\n{scene}")).unwrap();
        assert_eq!(a.scene, b.scene);
        let mut a = Kernel::new(&a.scene);
        let mut b = Kernel::new(&b.scene);
        a.watch_contacts();
        b.watch_contacts();
        let mut impulses = 0;
        for i in 0..60 {
            let gain = if i < 30 { 0. } else { 1. };
            for kernel in [&mut a, &mut b] {
                kernel.apply(&[Edit::Value("cover".into(), gain)]).unwrap();
                kernel.step(Input::default());
            }
            assert_eq!(a.state_hash(), b.state_hash());
            let hit = b.impulse_on(2, 1).unwrap();
            assert_eq!(a.impulse_on(2, 1), Some(hit));
            if gain == 0. && hit[1] > 0. {
                impulses += 1;
            }
        }
        assert!(impulses > 0);
    }

    #[test]
    fn presentation_round_trip_and_fixed_keys() {
        let text = format!(
            "{BODY}world.sun .3 .5 -1 1 .8 .3 8000\nworld.fog .7 .2 .1 .05\nworld.ambient 0 0 1 4\n1.light 1 .5 0 12 3\n1.emission 4 2 .3\nworld.reflections on\nworld.complete\n"
        );
        let a = parse(&text).unwrap();
        let b = parse(&format!("{BODY}world.complete\n")).unwrap();
        assert_eq!(a.scene, b.scene);
        assert_eq!(a, parse(&to_text(&a)).unwrap());
        assert_eq!(changes(&a, &b).len(), 6);
        parse_files(&text, "10.fixed 1.light world.fog 1.emission\n").unwrap();
    }
    #[test]
    fn shadow_distance_is_part_of_a_light_edit() {
        let text = format!("{BODY}1.light 1 .5 0 12400 3 shadow .18\nworld.complete\n");
        let lamp = parse(&text).unwrap();
        let fill = parse(&text.replace(" shadow .18", "")).unwrap();
        assert_eq!(lamp.lighting.bodies[&1].shadow_near, Some(0.18));
        assert_eq!(fill.lighting.bodies[&1].shadow_near, None);
        assert_eq!(lamp.scene, fill.scene);
        assert_eq!(lamp, parse(&to_text(&lamp)).unwrap());
        parse_files(&text, "10.fixed 1.light\n").unwrap();
        let diff = changes(&fill, &lamp);
        assert_eq!(diff.len(), 1);
        assert_eq!(diff[0].key, "1.light");
        for value in ["", "-1", "0", "0.001", "NaN", "3", "6", "1 2", "1 shadow 1"] {
            assert!(parse(&text.replace(".18", value)).is_err(), "{value}");
        }
        let mut world = text.replace("world.complete\n", "");
        for id in [2, 3] {
            world.push_str(&format!(
                "{}{}.light 1 .5 .1 2200 2 shadow .1\n",
                BODY.replace("1.", &format!("{id}.")),
                id
            ));
            let result = parse(&format!("{world}world.complete\n"));
            if id == 2 {
                result.unwrap();
            } else {
                assert!(
                    result
                        .unwrap_err()
                        .to_string()
                        .contains("at most two point lights")
                );
            }
        }
    }

    #[test]
    fn additive_emission_is_explicit_and_visual() {
        let lit = format!("{BODY}1.emission 4 .3 0\n");
        let a = parse(&format!("{lit}world.complete\n")).unwrap();
        let text = format!("{lit}1.additive on\nworld.complete\n");
        let b = parse(&text).unwrap();
        assert_eq!(a.scene, b.scene);
        assert!(!a.lighting.bodies[&1].finish.additive);
        assert!(b.lighting.bodies[&1].finish.additive);
        assert_eq!(b, parse(&to_text(&b)).unwrap());
        assert_eq!(changes(&a, &b).len(), 1);
        parse_files(&text, "10.fixed 1.additive\n").unwrap();
        for bad in [
            "1.additive on",
            "1.emission 1 1 0\n1.additive .4",
            "1.emission 1 0 0\n1.additive off",
            "1.emission 1 1 1\n1.unlit on\n1.additive on",
        ] {
            assert!(parse(&format!("{BODY}{bad}\nworld.complete\n")).is_err());
        }
    }
    #[test]
    fn local_volume_is_an_optional_visual_property() {
        let a = parse(&format!("{BODY}world.complete\n")).unwrap();
        let line = "1.capsule_shadow .08 .74 0 -.03 .04 0 -.03 -.13";
        let src = format!("{BODY}{line}\nworld.complete\n");
        let b = parse(&src).unwrap();
        assert_eq!(a.scene, b.scene);
        assert_eq!(b.lighting.capsule_shadows[&1].b, [0., -0.03, -0.13]);
        assert_eq!(b, parse(&to_text(&b)).unwrap());
        assert_eq!(changes(&a, &b).len(), 1);
        parse_files(&src, "4.fixed 1.capsule_shadow\n").unwrap();
        for bad in [
            "0 .9 0 0 0 0 0 0",
            "1 1.01 0 0 0 0 0 0",
            ".9 1 0 0 101 0 0 0",
            "1 1 0 0 0 0 0",
            "1 1 0 0 0 0 NaN 0",
        ] {
            assert!(parse(&format!("{BODY}1.capsule_shadow {bad}\nworld.complete\n")).is_err());
        }
    }

    #[test]
    fn layers_of_air_are_visual_and_independently_editable() {
        let dry = parse(&format!("{BODY}world.complete\n")).unwrap();
        let text = format!(
            "{BODY}world.mist .4 .5 .6 .03 -4 1.7 .21 -.8\nworld.halos 1.3\nworld.complete\n"
        );
        let sky = parse_files(&text, "3.fixed world.mist world.halos\n").unwrap();
        assert_eq!(dry.scene, sky.scene);
        let env = sky.lighting.environment;
        assert_eq!(env.halos, Some(1.3));
        assert_eq!(env.mist.unwrap().wind, [0.21, -0.8]);
        let a = parse(&text).unwrap();
        assert_eq!(a, parse(&to_text(&a)).unwrap());
        assert_eq!(changes(&dry, &a).len(), 2);
    }

    #[test]
    fn a_still_ground_layer_is_one_visual_change() {
        let dry = parse(&format!("{BODY}world.complete\n")).unwrap();
        let src = format!("{BODY}world.ground_fog .7 .8 .9 .035 -2.5 8\nworld.complete\n");
        let fixed = parse_files(&src, "3.fixed world.ground_fog\n").unwrap();
        assert_eq!(dry.scene, fixed.scene);
        let layer = fixed.lighting.environment.ground_fog.unwrap();
        assert_eq!(layer.colour, [0.7, 0.8, 0.9]);
        assert_eq!(
            (layer.density, layer.base, layer.thickness),
            (0.035, -2.5, 8.)
        );
        let plain = parse(&src).unwrap();
        assert_eq!(parse(&to_text(&plain)).unwrap(), plain);
        assert_eq!(changes(&dry, &plain).len(), 1);
        for bad in [
            "1 .5 0 .1 -2",
            "1 .5 0 .1 -2 1 4",
            "1.1 .5 0 .1 -2 1",
            "1 .5 0 0 -2 1",
            "1 .5 0 .51 -2 1",
            "1 .5 0 NaN -2 1",
            "1 .5 0 .1 inf 1",
            "1 .5 0 .1 0 0",
            "1 .5 0 .1 0 -1",
            "1 .5 0 .1 0 1\nworld.ground_fog 1 .5 0 .1 0 1",
        ] {
            assert!(parse(&format!("{BODY}world.ground_fog {bad}\nworld.complete\n")).is_err());
        }
    }

    #[test]
    fn clarity_is_one_edit_with_two_independent_visual_controls() {
        let dry = parse(&format!("{BODY}world.complete\n")).unwrap();
        let src = format!("{BODY}world.clarity .75 1\nworld.complete\n");
        let w = parse(&src).unwrap();
        assert_eq!(dry.scene, w.scene);
        assert_eq!(w.lighting.environment.clarity, Some([0.75, 1.]));
        assert_eq!(parse(&to_text(&w)).unwrap(), w);
        parse_files(&src, "7.fixed world.clarity\n").unwrap();
        let delta = changes(&dry, &w);
        assert_eq!(delta.len(), 1);
        assert_eq!(delta[0].key, "world.clarity");
        for value in [
            "1",
            "1 .5 0",
            "nan 1",
            "1 -0.01",
            "1.01 0",
            "0 0\nworld.clarity 1 1",
        ] {
            assert!(parse(&format!("{BODY}world.clarity {value}\nworld.complete\n")).is_err());
        }
    }

    #[test]
    fn a_stable_reflection_edit_keeps_rain_and_physics() {
        let text =
            format!("{BODY}world.ripples 1.2 .34\nworld.reflections stable\nworld.complete\n");
        let stable = parse_files(&text, "10.fixed world.reflections\n").unwrap();
        let regular = parse_files(
            &text.replace("stable", "on"),
            "10.fixed world.reflections\n",
        )
        .unwrap();
        assert_eq!(stable.scene, regular.scene);
        assert!(stable.lighting.environment.reflections);
        assert!(stable.lighting.environment.stable_reflections);
        assert!(!regular.lighting.environment.stable_reflections);
        assert_eq!(parse(&to_text(&stable)).unwrap().lighting, stable.lighting);
        let delta = changes(&regular, &stable);
        assert_eq!(delta.len(), 1);
        assert_eq!(delta[0].key, "world.reflections");
        for invalid in ["stable on", "on\nworld.reflections stable", "rgb"] {
            assert!(parse(&text.replace("stable", invalid)).is_err());
        }
    }

    #[test]
    fn ripples_need_a_reflective_world_and_do_not_change_play() {
        let dry = parse(&format!("{BODY}world.reflections on\nworld.complete\n")).unwrap();
        let text = format!("{BODY}world.ripples 1.2 .34\nworld.reflections on\nworld.complete\n");
        let wet = parse_files(&text, "10.fixed world.ripples\n").unwrap();
        assert_eq!(dry.scene, wet.scene);
        assert_eq!(wet.lighting.environment.ripples, Some([1.2, 0.34]));
        let wet = parse(&text).unwrap();
        assert_eq!(wet, parse(&to_text(&wet)).unwrap());
        let edits = changes(&dry, &wet);
        assert_eq!(edits.len(), 1);
        assert_eq!(edits[0].key, "world.ripples");
        let missing = parse(&text.replace("world.reflections on\n", "")).unwrap_err();
        assert!(missing.to_string().contains("world.reflections on"));
        for bad in [
            "0 .1",
            "-.01 1",
            "2.1 .1",
            "1 .04",
            "1 1.1",
            "1 NaN",
            "1",
            "1 .4 0",
            "1 .4\nworld.ripples 1 .3",
        ] {
            assert!(parse(&text.replace("1.2 .34", bad)).is_err(), "{bad}");
        }
    }

    #[test]
    fn focus_binds_two_existing_values_in_either_order() {
        let dry = format!("{BODY}value.iris 0\nvalue.focal 1.65\nworld.complete\n");
        let src = format!("world.focus focal iris\n{dry}");
        let on = parse(&src).unwrap();
        let off = parse(&dry).unwrap();
        assert_eq!(on.scene, off.scene);
        assert_eq!(on, parse(&to_text(&on)).unwrap());
        parse_files(&src, "7.fixed world.focus\n").unwrap();
        let edits = changes(&off, &on);
        assert_eq!(edits.len(), 1);
        assert_eq!(edits[0].key, "world.focus");
        for bad in [
            "missing iris",
            "focal missing",
            "focal",
            "focal 5",
            "focal iris extra",
            "focal iris\nworld.focus focal iris",
        ] {
            assert!(parse(&src.replacen("focal iris", bad, 1)).is_err(), "{bad}");
        }
    }

    #[test]
    fn grade_binds_two_existing_values_without_affecting_the_scene() {
        let dry = format!("{BODY}value.ev 0\nvalue.colour 1\nworld.complete\n");
        let src = format!("world.grade ev colour\n{dry}");
        let on = parse(&src).unwrap();
        let off = parse(&dry).unwrap();
        assert_eq!(on.scene, off.scene);
        assert_eq!(on, parse(&to_text(&on)).unwrap());
        parse_files(&src, "7.fixed world.grade\n").unwrap();
        let edits = changes(&off, &on);
        assert_eq!(edits.len(), 1);
        assert_eq!(edits[0].key, "world.grade");
        for bad in [
            "missing colour",
            "ev missing",
            "ev",
            "ev 1",
            "ev colour extra",
            "ev colour\nworld.grade ev colour",
        ] {
            assert!(parse(&src.replacen("ev colour", bad, 1)).is_err(), "{bad}");
        }
    }

    #[test]
    fn weather_is_a_single_presentation_edit() {
        let dry = parse(&format!("{BODY}world.complete\n")).unwrap();
        assert!(dry.lighting.environment.weather.is_none());
        for v in ["rain .56 2.4 -.8", "ash 1 -20 20"] {
            let text = format!("{BODY}world.weather {v}\nworld.complete\n");
            let wet = parse(&text).unwrap();
            assert_eq!(dry.scene, wet.scene);
            assert_eq!(wet, parse(&to_text(&wet)).unwrap());
            let edits = changes(&dry, &wet);
            assert_eq!(edits.len(), 1);
            assert_eq!(edits[0].key, "world.weather");
            parse_files(&text, "10.fixed world.weather\n").unwrap();
        }
    }

    #[test]
    fn material_impact_preparation_is_optional_and_round_trips_alongside_soft_particles() {
        let bare = parse(&format!("{BODY}world.complete\n")).unwrap();
        assert!(!bare.lighting.environment.impact_warmup);
        for (mode, soft, warm) in [
            ("soft", true, false),
            ("impacts", false, true),
            ("soft impacts", true, true),
        ] {
            let text = format!("{BODY}world.particles {mode}\nworld.complete\n");
            let world = parse(&text).unwrap();
            assert_eq!(world.scene, bare.scene);
            assert_eq!(world.lighting.environment.impact_warmup, warm);
            assert_eq!(world.lighting.environment.soft_particles, soft);
            assert_eq!(world, parse(&to_text(&world)).unwrap());
            assert_eq!(changes(&bare, &world).len(), 1);
        }
    }

    #[test]
    fn invalid_appearance_never_silently_falls_back() {
        for line in [
            "world.particles impacts\nworld.particles soft",
            "world.particles impacts soft",
            "world.particles soft impacts extra",
            "world.sun 0 0 0 1 1 1 99",
            "world.fog 1 1 1 -1",
            "world.weather rain 0 0 0",
            "world.weather rain -1 0 0",
            "world.weather rain 1.01 0 0",
            "world.weather rain .5 20.1 0",
            "world.weather ash .5 0 -21",
            "world.weather ash .5 NaN 0",
            "world.mist 0 .4 .5 .01 -3 0 0 0",
            "world.mist 0 .4 .5 .01 -3 1 0",
            "world.mist 0 .4 .5 .01 -3 1 0 NaN",
            "world.mist 0 .4 .5 .01 -3 1 0 21",
            "world.mist 0 .4 .5 .01 -3 1 0 0 0",
            "world.mist 0 .4 .5 0 -3 1 0 0",
            "world.mist 0 .4 .5 .1 0 1 0 0\nworld.mist 0 0 1 .01 0 1 0 0",
            "world.halos 0",
            "world.halos 4.1",
            "world.halos 1\nworld.halos 2",
            "world.weather ash .5 0",
            "world.weather ash .5 0 1 extra",
            "world.weather rain",
            "world.weather haze 1 0 0",
            "world.weather rain .1 2 3\nworld.weather ash .4 5 6",
            "world.ambient 1 1 1 NaN",
            "world.fog 1 1 1 0\nworld.fog 1 1 1 1",
            "1.light 1 1 1 4 0",
            "1.emission -1 1 0",
            "1.emission 1 2 3 mask",
            "1.unlit on\n1.emission 1 1 1",
            "1.flow 1 1",
            "1.relief .006",
            "1.light 1 1 1 1 1 1",
        ] {
            assert!(
                parse(&format!("{BODY}{line}\nworld.complete\n")).is_err(),
                "{line}"
            );
        }
    }
}
