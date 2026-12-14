//! A render mesh has its own origin. Fitting is an explicit world choice
//! which maps the centre of its local bounds to the body's centre of mass.
use super::{Model, check_scale};
use kernel::{Fnv64, Result};

impl Model {
    pub fn bounds(&self) -> ([f32; 3], [f32; 3]) {
        let mut min = [f32::INFINITY; 3];
        let mut max = [f32::NEG_INFINITY; 3];
        for p in &self.positions {
            for axis in 0..3 {
                min[axis] = min[axis].min(p[axis]);
                max[axis] = max[axis].max(p[axis]);
            }
        }
        (min, max)
    }

    pub fn size(&self) -> [f32; 3] {
        let (min, max) = self.bounds();
        std::array::from_fn(|i| max[i] - min[i])
    }

    pub(super) fn set_longest(&mut self, metres: f32, node: [f32; 3]) -> Result<()> {
        let span = self.size().into_iter().fold(0., f32::max);
        let factor = check_scale(metres / span)?;
        for axis in node {
            check_scale(axis * factor)?;
        }
        for coord in self.positions.iter_mut().flatten() {
            *coord *= factor;
        }
        Ok(())
    }

    pub(crate) fn fit_box(&mut self) -> Result<()> {
        let (min, max) = self.bounds();
        let size = self.size();
        if size.iter().any(|d| *d < 0.0001) {
            return Err("shape fit needs a solid model at least 0.1 mm thick on every axis".into());
        }
        // The reducer preserves all six extrema. Use the same translation
        // and collider dimensions on both sides of the detail switch.
        self.centre(min, max, size);
        if let Some(detail) = &mut self.detail {
            detail.reduced.centre(min, max, size);
        }
        Ok(())
    }

    fn centre(&mut self, min: [f32; 3], max: [f32; 3], size: [f32; 3]) {
        for p in &mut self.positions {
            for i in 0..3 {
                p[i] = ((f64::from(p[i]) - f64::from(min[i]))
                    - 0.5 * (f64::from(max[i]) - f64::from(min[i]))) as f32;
            }
        }
        self.fitted = Some(size);
        let mut fingerprint = Fnv64::new();
        fingerprint.write_u64(self.revision);
        fingerprint.write(b"shape fit");
        fingerprint.write_f32s(&size);
        self.revision = fingerprint.finish();
    }
}
