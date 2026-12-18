//! Camera-only ordered coverage on an opaque rigid mesh.
use super::Drawn;
use bevy::{camera::visibility::VisibilityRange, prelude::*};
use std::collections::BTreeMap;

pub(crate) fn coverage(values: &BTreeMap<String, f64>, name: &str) -> u8 {
    let value = values.get(name).copied().unwrap_or_default();
    (16. * value.clamp(0., 1.)).round() as u8
}

// Bevy 0.20.1's get_visibility_range_dither_level evaluates the start
// margin at the mesh origin, rounds to 16 steps and uses the same 4×4
// mask in the colour, normal and deferred passes. Centre the requested
// step at zero distance. A step wider than twice sqrt(f32::MAX) keeps
// every finite camera distance within that step. This also keeps every
// owner in range for the undithered shadow passes. Bevy retains each
// distinct range for the app's lifetime, so use just 17 fixed ranges.
fn range(level: u8) -> VisibilityRange {
    const STEP: f32 = 1e22;
    let n = f32::from(level);
    VisibilityRange {
        start_margin: (-n * STEP)..((16. - n) * STEP),
        end_margin: (16. * STEP)..(17. * STEP),
        use_aabb: false,
    }
}

pub(crate) fn apply(
    world: &mut World,
    drawn: &BTreeMap<u64, (Entity, Drawn)>,
    scene: &kernel::Scene,
    looks: &crate::Looks<'_>,
) {
    let Some(lighting) = looks.lighting else {
        return;
    };
    for (id, name) in &lighting.opacities {
        let Some((entity, body)) = drawn.get(id) else {
            continue;
        };
        if !body.dithered {
            continue;
        }
        let next = range(coverage(&scene.values, name));
        if let Some(mut current) = world.get_mut::<VisibilityRange>(*entity) {
            current.set_if_neq(next);
        } else {
            world.entity_mut(*entity).insert(next);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn each_fixed_range_selects_one_step_at_any_camera_distance() {
        let mut values = BTreeMap::new();
        for n in 0..=16 {
            values.insert("pillar".into(), f64::from(n) / 16.);
            let level = coverage(&values, "pillar");
            assert_eq!(level, n);
            let r = range(level);
            assert!(!r.is_abrupt());
            assert!(r.start_margin.end <= r.end_margin.start);
            for distance in [0., 0.1, 1000., 1e12, f32::MAX.sqrt()] {
                assert!(r.is_visible_at_all(distance));
                let span = r.start_margin.end - r.start_margin.start;
                let sample = ((distance - r.start_margin.start) / span * 16.).round();
                assert_eq!(sample, f32::from(n));
            }
        }
    }
}
