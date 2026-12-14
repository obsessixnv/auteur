//! Resolve rig-relative targets into stable joint actions. Only the game
//! can request torque. Playing a clip never touches the scene directly.
use super::{Cue, Timeline};
use crate::{World, model::Rig};
use kernel::{Input, Result, SceneJointKind};
use std::{collections::BTreeMap, sync::Arc};

#[cfg(test)]
mod tests;

const UNITS: f64 = 1_000_000.0;

#[derive(Debug)]
enum Drive {
    Hinge {
        axis: [f64; 3],
        limits: [f32; 2],
        micros: [i32; 2],
    },
    Ball,
}

#[derive(Debug)]
struct Control {
    key: String,
    drive: Drive,
}

#[derive(Debug)]
pub(super) struct Motion {
    chest: u64,
    name: String,
    rig: Arc<Rig>,
    controls: BTreeMap<usize, Control>,
}

// A target must still fit after an author converts a signed integer
// request back to the f32 value accepted by the motor. Work inward
// whenever rounding to the nearest microradian crosses the hard stop.
fn micro_limits([lo, hi]: [f32; 2]) -> Result<[i32; 2]> {
    let quantize = |a| (f64::from(a) * UNITS).round() as i32;
    let back = |n| (f64::from(n) / UNITS) as f32;
    let mut low = quantize(lo);
    let mut high = quantize(hi);
    if back(low) < lo {
        low = low.saturating_add(1);
    }
    if back(high) > hi {
        high = high.saturating_sub(1);
    }
    if low > high || back(low) < lo || back(high) > hi {
        return Err("clip needs at least one representable angle inside the hinge limits".into());
    }
    Ok([low, high])
}

fn signed(q: [f32; 4], axis: [f64; 3]) -> (f64, f64) {
    let [x, y, z, w] = q.map(f64::from);
    let dot = x * axis[0] + y * axis[1] + z * axis[2];
    let other = (x * x + y * y + z * z - dot * dot).max(0.);
    let angle = if w.is_sign_negative() {
        2. * libm::atan2(-dot, -w)
    } else {
        2. * libm::atan2(dot, w)
    };
    (angle, other)
}

impl Motion {
    pub(super) fn bind(world: Option<&World>, chest: &str, name: &str) -> Result<Self> {
        let w = world.ok_or("clip needs a world with a measured glTF skin")?;
        let chest = chest
            .parse::<u64>()
            .map_err(|_| format!("clip needs a chest ID, got {chest}"))?;
        let rig = w
            .rigs
            .get(&chest)
            .ok_or_else(|| format!("clip needs a skin on body {chest}"))?;
        let skin = w
            .skins
            .get(&chest)
            .ok_or_else(|| format!("clip needs the skeleton on {chest}"))?;
        if name == "age" || !kernel::is_name(name) {
            return Err(format!("invalid or reserved clip name {name}").into());
        }
        let clip = rig
            .clips
            .get(name)
            .ok_or_else(|| format!("{} has no clip {name}", rig.mesh.file))?;
        let mut controls = BTreeMap::new();
        for (i, _) in clip.rotations(0.) {
            let a = skin.parts[Rig::PARENTS[i].ok_or("cannot animate the root")?];
            let b = skin.parts[i];
            let joint = w
                .scene
                .joints
                .iter()
                .find(|j| {
                    j.body1 == a
                        && j.body2 == b
                        && !matches!(j.kind, SceneJointKind::Distance { .. })
                })
                .ok_or_else(|| format!("clip {name} needs a joint from {a} to {b}"))?;
            let drive = match joint.kind {
                SceneJointKind::Revolute { axis, limits } if joint.motor.is_some() => {
                    let axis = axis.map(f64::from);
                    let norm = libm::sqrt(axis.iter().map(|x| x * x).sum());
                    Drive::Hinge {
                        axis: axis.map(|x| x / norm),
                        micros: micro_limits(limits)?,
                        limits,
                    }
                }
                SceneJointKind::Spherical { .. } if joint.ball_motor.is_some() => Drive::Ball,
                _ => {
                    return Err(format!(
                        "clip {name} track {} requires a motor on joint {}",
                        Rig::NAMES[i],
                        joint.id
                    )
                    .into());
                }
            };
            controls.insert(
                i,
                Control {
                    key: format!("stage_motor_{}", joint.id),
                    drive,
                },
            );
        }
        let mut previous = [None::<f64>; 13];
        for (i, q) in clip.keys() {
            if let Drive::Hinge { axis, limits, .. } = controls[&i].drive {
                let (angle, off_axis) = signed(q, axis);
                let desc = || {
                    format!(
                        "clip {name} track {} on {}",
                        Rig::NAMES[i],
                        controls[&i].key
                    )
                };
                if off_axis > 1.0e-10 {
                    return Err(format!("{} turns outside the hinge axis", desc()).into());
                }
                let [min, max] = limits.map(f64::from);
                if angle < min - 1.0e-6 || angle > max + 1.0e-6 {
                    return Err(
                        format!("{} requests {angle} rad outside {min}..{max}", desc()).into(),
                    );
                }
                if previous[i].is_some_and(|last| (last - angle).abs() > std::f64::consts::PI) {
                    return Err(
                        format!("{} crosses a half turn, add an intermediate key", desc()).into(),
                    );
                }
                previous[i] = Some(angle);
            }
        }
        Ok(Self {
            chest,
            name: name.into(),
            rig: rig.clone(),
            controls,
        })
    }
}

impl Cue<Motion> {
    pub(super) fn motor_goals(&self, tick: u64, p: u32, input: &mut Input) {
        let age = tick - self.start;
        let Motion {
            name,
            rig,
            controls,
            ..
        } = &self.value;
        let clip = &rig.clips[name];
        let time = (age as f64 / (self.end - self.start - 1) as f64) * clip.duration();
        input.hold(p, "stage_clip", 1);
        input.hold(p, "stage_clip_age", age as i32);
        input.hold(p, &format!("stage_clip_{name}"), 1);
        for (i, q) in clip.rotations(time) {
            let Control { key, drive } = &controls[&i];
            match *drive {
                Drive::Hinge {
                    axis,
                    micros: [min, max],
                    ..
                } => {
                    let (angle, _) = signed(q, axis);
                    let request = ((angle * UNITS).round() as i32).clamp(min, max);
                    input.hold(p, key, 1);
                    input.hold(p, &format!("{key}_angle"), request);
                }
                Drive::Ball => {
                    input.hold(p, key, 2);
                    for (suffix, amount) in ["x", "y", "z", "w"].into_iter().zip(q) {
                        input.hold(
                            p,
                            &format!("{key}_{suffix}"),
                            (f64::from(amount) * UNITS).round() as i32,
                        );
                    }
                }
            }
        }
    }
}

pub(super) fn check_actors(timeline: &Timeline) -> Result<()> {
    let mut occupied = BTreeMap::<u64, Vec<_>>::new();
    for cue in timeline.players.values().flat_map(|p| &p.clips) {
        occupied.entry(cue.value.chest).or_default().push(cue);
    }
    for (id, mut uses) in occupied {
        uses.sort_by_key(|c| c.start);
        for [a, b] in uses.array_windows() {
            if b.start < a.end {
                return Err(format!(
                    "line {}: clip on body {id} overlaps line {}",
                    b.line, a.line
                )
                .into());
            }
        }
    }
    Ok(())
}
