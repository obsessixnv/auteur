//! Portable directional indirect light. Local files carry the bake bounds,
//! inputs and a checksum. The renderer never traces this grid at startup.
use crate::{asset, model};
use kernel::{Fnv64, Result};
use std::{path::Path, sync::Arc};

const MAGIC: &[u8; 8] = b"AUTIRR01";
const MAX_RANGES: usize = 128;
const MAX_CELLS: usize = 196_608;

/// XYZ bounds in metres. Only explicitly selected stationary geometry
/// and emitters belong to the bake. A moving receiver needs no membership.
#[derive(Clone, Debug, PartialEq)]
pub struct Plan {
    pub min: [f32; 3],
    pub max: [f32; 3],
    pub size: [u32; 3],
    pub samples: u32,
    pub include: Vec<[u64; 2]>,
}

impl Plan {
    pub fn cells(&self) -> Result<usize> {
        for i in 0..3 {
            if !(-100_000.0..=100_000.0).contains(&self.min[i])
                || !(-100_000.0..=100_000.0).contains(&self.max[i])
                || !(0.05..=65_536.0).contains(&(self.max[i] - self.min[i]))
            {
                return Err("invalid irradiance bounds in metres".into());
            }
        }
        if !self.size.iter().all(|n| (1..=192).contains(n)) {
            return Err("irradiance grid needs 1–192 cells on each axis".into());
        }
        let count = self.size.iter().map(|n| *n as usize).product::<usize>();
        if count > MAX_CELLS
            || !(32..=4096).contains(&self.samples)
            || count * self.samples as usize > 134_217_728
        {
            return Err("irradiance needs at most 196608 cells, 32–4096 samples per cell and up to 134217728 samples in total".into());
        }
        if !valid_selection(&self.include) {
            return Err("irradiance needs 1–128 increasing non-overlapping ID ranges".into());
        }
        Ok(count)
    }

    pub fn contains(&self, id: u64) -> bool {
        selected(&self.include, id)
    }
}

/// Shared by the stationary lighting and visibility bakes.
pub fn valid_selection(ids: &[[u64; 2]]) -> bool {
    !ids.is_empty()
        && ids.len() <= MAX_RANGES
        && ids.iter().all(|[lo, hi]| lo <= hi)
        && ids.windows(2).all(|p| p[0][1] < p[1][0])
}

pub fn selected(ids: &[[u64; 2]], id: u64) -> bool {
    let i = ids.partition_point(|[_, hi]| *hi < id);
    ids.get(i).is_some_and(|[lo, _]| *lo <= id)
}

/// Incoming diffuse light for a white receiver. Axis order +X, −X,
/// +Y, −Y, +Z, −Z. Linear RGB, X varying fastest in the voxel array.
pub type Cube = [[f32; 3]; 6];

#[derive(Clone, Debug, PartialEq)]
pub struct Field {
    pub plan: Plan,
    pub source: u64,
    pub cubes: Vec<Cube>,
}

fn checksum(bytes: &[u8]) -> u64 {
    let mut hash = Fnv64::new();
    hash.write(bytes);
    hash.finish()
}

fn energy(value: f32) -> Result<f32> {
    if !(0.0..=65_504.0).contains(&value) {
        return Err(
            "irradiance must be finite, non-negative and representable in half precision".into(),
        );
    }
    Ok(value)
}

impl Field {
    pub fn encode(&self) -> Result<Vec<u8>> {
        let n = self.plan.cells()?;
        if self.cubes.len() != n {
            return Err("wrong number of irradiance cubes".into());
        }
        let p = &self.plan;
        let mut bytes = Vec::with_capacity(68 + 16 * p.include.len() + n * 72);
        bytes.extend(*MAGIC);
        bytes.extend(self.source.to_le_bytes());
        for v in p.min.into_iter().chain(p.max) {
            bytes.extend(v.to_le_bytes());
        }
        for v in p
            .size
            .into_iter()
            .chain([p.samples, p.include.len() as u32])
        {
            bytes.extend(v.to_le_bytes());
        }
        for v in p.include.iter().flatten() {
            bytes.extend(v.to_le_bytes());
        }
        for &v in self.cubes.iter().flatten().flatten() {
            bytes.extend(energy(v)?.to_le_bytes());
        }
        let hash = checksum(&bytes);
        bytes.extend(hash.to_le_bytes());
        Ok(bytes)
    }

    pub fn decode(bytes: &[u8]) -> Result<Self> {
        if bytes.len() < 68 || bytes.len() > model::ASSET_BYTES as usize || &bytes[..8] != MAGIC {
            return Err("expected an AUTIRR01 grid".into());
        }
        let (body, tail) = bytes.split_at(bytes.len() - 8);
        if checksum(body) != u64::from_le_bytes(tail.try_into().unwrap()) {
            return Err("irradiance checksum mismatch".into());
        }
        let word = |i: usize| u32::from_le_bytes(body[i..i + 4].try_into().unwrap());
        let long = |i: usize| u64::from_le_bytes(body[i..i + 8].try_into().unwrap());
        let source = long(8);
        let count = word(56) as usize;
        if count > MAX_RANGES || body.len() < 60 + count * 16 {
            return Err("invalid irradiance ID table".into());
        }
        let plan = Plan {
            min: std::array::from_fn(|i| f32::from_bits(word(16 + i * 4))),
            max: std::array::from_fn(|i| f32::from_bits(word(28 + i * 4))),
            size: std::array::from_fn(|i| word(40 + i * 4)),
            samples: word(52),
            include: (0..count)
                .map(|i| [long(60 + 16 * i), long(68 + 16 * i)])
                .collect(),
        };
        let n = plan.cells()?;
        let samples = &body[60 + count * 16..];
        if samples.len() != n * 72 {
            return Err("invalid irradiance grid length".into());
        }
        let mut cubes = vec![[[0.; 3]; 6]; n];
        for (v, b) in cubes
            .iter_mut()
            .flatten()
            .flatten()
            .zip(samples.as_chunks::<4>().0)
        {
            *v = energy(f32::from_le_bytes(*b))?;
        }
        Ok(Self {
            plan,
            source,
            cubes,
        })
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct Irradiance {
    pub file: String,
    pub revision: u64,
    pub field: Arc<Field>,
    pub gain: f32,
}

impl Irradiance {
    pub(crate) fn load(dir: &Path, value: &str) -> Result<Self> {
        let usage = "expected world.irradiance file.irr gain";
        let mut items = value.split_whitespace();
        let file = items.next().filter(|s| s.ends_with(".irr")).ok_or(usage)?;
        let gain = items
            .next()
            .and_then(|v| v.parse::<f32>().ok())
            .filter(|&v| v > 0. && v <= 8.)
            .ok_or("irradiance gain must be positive and at most 8")?;
        if items.next().is_some() {
            return Err(usage.into());
        }
        let bytes = asset::bytes(dir, Path::new(file), model::ASSET_BYTES)?;
        let field = Arc::new(Field::decode(&bytes)?);
        let revision = u64::from_le_bytes(bytes[bytes.len() - 8..].try_into().unwrap());
        Ok(Self {
            file: file.into(),
            revision,
            field,
            gain,
        })
    }

    pub(crate) fn record(&self) -> String {
        format!("{} {}", self.file, self.gain)
    }
}

#[cfg(test)]
mod tests;
