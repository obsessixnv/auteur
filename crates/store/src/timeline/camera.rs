use super::{Camera, Cue};
use kernel::{Result, Scene, View};

fn check(view: &View) -> Result<()> {
    if !(view.fov > 0. && view.fov < 180.) {
        return Err(format!("view {} needs a field of view between 0 and 180", view.id).into());
    }
    if !view
        .position
        .iter()
        .chain(&view.target)
        .all(|v| v.is_finite())
    {
        return Err(format!("view {} has a non-finite coordinate", view.id).into());
    }
    if view.position == view.target {
        return Err(format!("view {} looks from and at the same point", view.id).into());
    }
    Ok(())
}

fn resolve(scene: &Scene, id: u64) -> Result<&View> {
    let at = scene
        .views
        .binary_search_by_key(&id, |v| v.id)
        .map_err(|_| format!("unknown view {id}"))?;
    let view = &scene.views[at];
    check(view)?;
    Ok(view)
}

fn interpolate(a: &View, b: &View, distance: f64) -> View {
    // Widen before taking differences so even opposite f32 extremes
    // have a finite midpoint.
    let mix = |x: f32, y: f32| (f64::from(x) + (f64::from(y) - f64::from(x)) * distance) as f32;
    View {
        id: a.id,
        position: std::array::from_fn(|i| mix(a.position[i], b.position[i])),
        target: std::array::from_fn(|i| mix(a.target[i], b.target[i])),
        fov: mix(a.fov, b.fov),
    }
}

/// The vector from eye to target follows a line segment in direction
/// space. Check the point nearest zero, even between ticks. Smoothstep
/// changes the speed along this segment, never its path.
fn check_path(from: &View, to: &View) -> Result<()> {
    let direction = |v: &View| [0, 1, 2].map(|i| f64::from(v.target[i]) - f64::from(v.position[i]));
    let a = direction(from);
    let b = direction(to);
    let delta = [0, 1, 2].map(|i| b[i] - a[i]);
    let dot = |x: [f64; 3], y: [f64; 3]| x[0] * y[0] + x[1] * y[1] + x[2] * y[2];
    // Opposed collinear vectors cross zero exactly, even if the fraction
    // at which they meet can't be represented exactly.
    let crosses = dot(a, b) < 0.
        && (0..3).all(|i| {
            let j = (i + 1) % 3;
            a[i] * b[j] == a[j] * b[i]
        });
    // Even parallel tracks can coincide after rounding to f32. Check the
    // midpoint explicitly, as well as an interior minimum if there is one.
    let coincides = |distance| {
        let view = interpolate(from, to, distance);
        view.position == view.target
    };
    let length2 = dot(delta, delta);
    let projection = -dot(a, delta);
    if crosses
        || coincides(0.5)
        || (projection > 0. && projection < length2 && coincides(projection / length2))
    {
        return Err(format!(
            "move {} to {} brings the camera and target to the same point",
            from.id, to.id
        )
        .into());
    }
    Ok(())
}

impl Camera {
    pub(super) fn cut(scene: &Scene, id: u64) -> Result<Self> {
        resolve(scene, id)?;
        Ok(Self::Cut(id))
    }

    pub(super) fn movement(scene: &Scene, from: u64, to: u64) -> Result<Self> {
        check_path(resolve(scene, from)?, resolve(scene, to)?)?;
        Ok(Self::Move { from, to })
    }
}

impl Cue<Camera> {
    pub(super) fn view(&self, tick: u64, scene: &Scene) -> Result<Option<View>> {
        Ok(Some(match self.value {
            Camera::Release => return Ok(None),
            Camera::Cut(id) => resolve(scene, id)?.clone(),
            Camera::Move { to, .. } if tick >= self.end => resolve(scene, to)?.clone(),
            Camera::Move { from, to } => {
                let a = resolve(scene, from)?;
                let b = resolve(scene, to)?;
                // Rules can change a view after validation. Check the
                // actual interpolated result before passing it on.
                let u = (tick - self.start) as f64 / (self.end - self.start) as f64;
                let view = interpolate(a, b, u * u * (3. - 2. * u));
                check(&view)?;
                view
            }
        }))
    }
}
