use super::super::super::{MAX_ANIMATION_KEYS, fields, number, read_accessor};
use super::super::Rig;
use super::{Clip, Track, dot, shortest};
use kernel::{Result, is_name};
use rmcp::serde_json::Value;
use std::collections::BTreeMap;

const MAX_CLIPS: usize = 256;
const MAX_TRACKS: usize = Rig::ENDS.len() - 1; // Exclude the root.

fn list<'a>(value: &'a Value, what: &str, max: usize) -> Result<&'a [Value]> {
    value
        .as_array()
        .filter(|items| (1..=max).contains(&items.len()))
        .map(Vec::as_slice)
        .ok_or_else(|| format!("rig needs 1..={max} {what}").into())
}

pub(in super::super) fn read(root: &Value, bin: &[u8]) -> Result<BTreeMap<String, Clip>> {
    let mut clips = BTreeMap::new();
    let Some(animations) = root.get("animations") else {
        return Ok(clips);
    };
    let mut remaining = MAX_ANIMATION_KEYS;
    for animation in list(animations, "animations", MAX_CLIPS)? {
        fields(animation, "animation", &["channels", "samplers"])?;
        let name = animation["name"]
            .as_str()
            .filter(|s| s.len() <= 64 && is_name(s))
            .ok_or("rig animation needs a lower-case name of at most 64 bytes")?;
        if clips.contains_key(name) {
            return Err(format!("duplicate rig animation `{name}`").into());
        }
        let clip = channels(root, bin, animation, &mut remaining)
            .map_err(|e| format!("rig animation `{name}`: {e}"))?;
        clips.insert(name.to_owned(), clip);
    }
    Ok(clips)
}

fn channels(root: &Value, bin: &[u8], animation: &Value, remaining: &mut usize) -> Result<Clip> {
    let samplers = list(&animation["samplers"], "samplers", MAX_TRACKS)?;
    let mut used = vec![false; samplers.len()];
    let mut tracks = BTreeMap::new();
    for channel in list(&animation["channels"], "channels", MAX_TRACKS)? {
        fields(channel, "animation channel", &["sampler", "target"])?;
        let target = &channel["target"];
        fields(target, "animation target", &["node", "path"])?;
        if target["path"] != "rotation" {
            return Err("only local joint rotation is supported".into());
        }
        let joint = number(&target["node"], "animation node")?;
        if joint >= Rig::ENDS.len() || Rig::PARENTS[joint].is_none() {
            return Err("animation must target a joint other than the Hips root".into());
        }
        let name = Rig::NAMES[joint];
        if tracks.contains_key(&joint) {
            return Err(format!("duplicate rotation channel for {name}").into());
        }
        let index = number(&channel["sampler"], "animation sampler index")?;
        let sampler = samplers.get(index).ok_or("missing animation sampler")?;
        used[index] = true;
        let track =
            read_track(root, bin, sampler, remaining).map_err(|e| format!("{name}: {e}"))?;
        tracks.insert(joint, track);
    }
    if used.contains(&false) {
        return Err("unused animation sampler".into());
    }
    let clip = Clip { tracks };
    if clip.duration() == 0. {
        return Err("animation needs a positive duration".into());
    }
    Ok(clip)
}

// Input min/max are required by glTF. If output bounds are supplied,
// compare those too, before normalizing or choosing quaternion signs.
fn bounds(accessor: &Value, min: &[f32], max: &[f32], required: bool) -> Result<()> {
    for (field, expected) in [("min", min), ("max", max)] {
        if !required && accessor.get(field).is_none() {
            continue;
        }
        if !accessor[field].as_array().is_some_and(|values| {
            values.len() == expected.len()
                && values
                    .iter()
                    .zip(expected)
                    .all(|(v, &x)| v.as_f64().is_some_and(|v| v as f32 == x))
        }) {
            return Err(format!("animation accessor needs matching {field}").into());
        }
    }
    Ok(())
}

fn read_track(root: &Value, bin: &[u8], sampler: &Value, remaining: &mut usize) -> Result<Track> {
    fields(
        sampler,
        "animation sampler",
        &["input", "output", "interpolation"],
    )?;
    let step = match sampler.get("interpolation") {
        None => false,
        Some(v) if v == "LINEAR" => false,
        Some(v) if v == "STEP" => true,
        _ => return Err("animation interpolation must be LINEAR or STEP".into()),
    };
    let times = read_accessor(root, bin, &sampler["input"], "SCALAR", true)?;
    let rotations = read_accessor(root, bin, &sampler["output"], "VEC4", true)?;
    if times.count != rotations.count {
        return Err("animation needs one rotation per time".into());
    }
    *remaining = remaining
        .checked_sub(times.count)
        .ok_or("rig exceeds animation key budget")?;
    let mut keys = Vec::with_capacity(times.count);
    let mut min = [f32::INFINITY; 4];
    let mut max = [f32::NEG_INFINITY; 4];
    let mut previous = [0., 0., 0., 1.];
    let mut last_time = -1.;
    let times = times.bytes.as_chunks::<4>().0.iter().take(times.count);
    let rotations = rotations.bytes.as_chunks::<16>().0;
    for (i, (&time, value)) in times.zip(rotations).enumerate() {
        let seconds = f32::from_le_bytes(time);
        if !seconds.is_finite() || seconds < 0. || seconds <= last_time {
            return Err(
                format!("time {i} must be finite, nonnegative and strictly increasing").into(),
            );
        }
        let rotation = std::array::from_fn(|j| {
            let v = f32::from_le_bytes(value[4 * j..4 * j + 4].try_into().unwrap());
            min[j] = min[j].min(v);
            max[j] = max[j].max(v);
            f64::from(v)
        });
        let length2 = dot(rotation, rotation);
        if !length2.is_finite() || (length2 - 1.).abs() > 1e-5 {
            return Err(format!("rotation {i} must be a finite unit quaternion").into());
        }
        let length = libm::sqrt(length2);
        previous = shortest(previous, rotation.map(|v| v / length));
        keys.push((f64::from(seconds), previous));
        last_time = seconds;
    }
    let metadata = |key: &str| -> Result<&Value> {
        Ok(&root["accessors"][number(&sampler[key], "animation accessor")?])
    };
    bounds(metadata("input")?, &[keys[0].0 as f32], &[last_time], true)?;
    bounds(metadata("output")?, &min, &max, false)?;
    Ok(Track { step, keys })
}
