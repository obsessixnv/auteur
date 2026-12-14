use super::super::super::{MAX_ANIMATION_KEYS, access, base64, document, payload};
use super::super::{PORTER_GLTF, PORTER_RECIPE, TEXTURES, decode, porter, surface};
use super::read;
use kernel::Result;
use rmcp::serde_json::{self, Value, json};
use std::collections::BTreeSet;

const ID: [f32; 4] = [0., 0., 0., 1.];

fn append<const N: usize>(data: &mut Value, bin: &mut Vec<u8>, values: &[[f32; N]]) -> usize {
    // Exercise both byte offsets. Keep padding inside the view as well.
    bin.resize(bin.len().next_multiple_of(4), 0);
    let offset = bin.len();
    bin.extend_from_slice(&[0xff; 4]);
    for value in values.iter().flatten() {
        bin.extend_from_slice(&value.to_le_bytes());
    }
    let views = data["bufferViews"].as_array_mut().unwrap();
    let view = views.len();
    views.push(json!({"buffer":0, "byteOffset":offset, "byteLength":bin.len() - offset}));
    let mut entry = json!({
        "type": if N == 1 { "SCALAR" } else { "VEC4" },
        "count":values.len(), "bufferView":view, "byteOffset":4, "componentType":5126
    });
    if N == 1 {
        entry["min"] = json!([values[0][0]]);
        entry["max"] = json!([values.last().unwrap()[0]]);
    }
    let accessors = data["accessors"].as_array_mut().unwrap();
    accessors.push(entry);
    accessors.len() - 1
}

fn animation(input: usize, output: usize) -> Value {
    json!({
        "name":"reach",
        "channels":[{"sampler":0, "target":{"node":12, "path":"rotation"}}],
        "samplers":[{"input":input,"output":output}]
    })
}

fn empty() -> Value {
    json!({"accessors":[],"bufferViews":[],"asset":{"version":"2.0"}})
}

fn turn(axis: [f64; 3], radians: f64) -> [f32; 4] {
    let (sin, cos) = (0.5 * radians).sin_cos();
    let [x, y, z] = axis.map(|v| (v * sin) as f32);
    [x, y, z, cos as f32]
}

fn error(value: [f32; 4], expected: [f32; 4]) -> f32 {
    assert!(value.into_iter().all(f32::is_finite));
    value
        .into_iter()
        .zip(expected)
        .map(|(a, b)| (a - b).abs())
        .fold(0., f32::max)
}

#[test]
fn seeded_rigs_follow_the_authored_clock_and_constant_angular_speed() -> Result<()> {
    let source: Value = serde_json::from_slice(PORTER_GLTF)?;
    let bytes = payload(&source, None)?;
    let plain = porter()?;
    assert!(plain.clips.is_empty());
    let mut revisions = BTreeSet::new();
    let mut worst = 0_f32;
    for seed in 88301..=88320_u64 {
        let mut state = seed;
        let mut draw = |n: u64| {
            state = state.wrapping_mul(6364136223846793005).wrapping_add(1);
            (state >> 32) % n
        };
        let mut data = source.clone();
        let mut bin = bytes.clone();
        let raw = std::array::from_fn(|_| draw(101) as f64 - 50.);
        let length = raw.iter().map(|x| x * x).sum::<f64>().sqrt();
        let axis = raw.map(|v| v / length);
        let start = (1 + draw(11)) as f64 / 32.;
        let middle = start + (1 + draw(10)) as f64 / 8.;
        let end = middle + (1 + draw(16)) as f64 / 16.;
        let first = (draw(100) as f64 - 50.) / 100.;
        let arc = (2. + draw(100) as f64 / 100.) * if seed % 2 == 0 { 1. } else { -1. };
        let times = append(
            &mut data,
            &mut bin,
            &[[start as f32], [middle as f32], [end as f32]],
        );
        let q = turn(axis, first);
        let peak = turn(axis, first + arc);
        let rotations = append(&mut data, &mut bin, &[q, peak.map(|x| -x), q]);
        let mut clip = animation(times, rotations);
        if seed % 2 == 0 {
            clip["samplers"][0]["interpolation"] = json!("LINEAR");
        }
        let hold = append(&mut data, &mut bin, &[[0.], [start as f32]]);
        let steps = append(&mut data, &mut bin, &[ID, q]);
        clip["samplers"].as_array_mut().unwrap().push(json!({
            "input":hold, "output":steps, "interpolation":"STEP"
        }));
        clip["channels"].as_array_mut().unwrap().push(json!({
            "sampler":1, "target":{"path":"rotation","node":0}
        }));
        let mut other = animation(times, rotations);
        other["name"] = json!("return_2");
        data["animations"] = json!([clip, other]);
        data["buffers"][0]["byteLength"] = json!(bin.len());
        data["buffers"][0]["uri"] = json!(format!(
            "data:application/octet-stream;base64,{}",
            base64(&bin)
        ));
        let rig = decode(
            "test.gltf",
            PORTER_RECIPE,
            &serde_json::to_vec(&data)?,
            surface::Files::Bundle(TEXTURES),
        )?;
        assert!(revisions.insert(rig.mesh.revision));
        assert_eq!(rig.mesh.positions, plain.mesh.positions);
        assert_eq!(rig.inverse, plain.inverse);
        assert_eq!(rig.clips.len(), 2);
        let clip: &crate::model::Clip = &rig.clips["reach"];
        assert_eq!(clip.duration(), end);
        let keys: Vec<_> = clip.keys().collect();
        assert_eq!(
            keys.iter().map(|k| k.0).collect::<Vec<_>>(),
            [0, 0, 12, 12, 12]
        );
        for ((_, actual), expected) in keys.into_iter().zip([ID, q, q, peak, q]) {
            assert!(error(actual, expected) <= 2e-7);
        }
        // The expected path is an analytic turn around a fixed oblique
        // axis. Unequal spans and off-centre samples catch nlerp and
        // playback based on key indices instead of seconds.
        let mut check = |time: f64, angle: f64| {
            let values: Vec<_> = clip.rotations(time).collect();
            assert_eq!(values.len(), 2);
            assert_eq!((values[0].0, values[1].0), (0, 12));
            assert!(error(values[0].1, if time < start { ID } else { q }) <= 2e-7);
            let e = error(values[1].1, turn(axis, angle));
            assert!(e <= 2e-7, "seed {seed} time {time} error {e}");
            worst = worst.max(e);
            assert!(values.into_iter().eq(clip.rotations(time)));
        };
        check(-1., first);
        check(start - 1e-10, first);
        check(end + 1., first);
        for i in 0..=32 {
            let f = i as f64 / 32.;
            check(start + (middle - start) * f, first + arc * f);
            check(middle + (end - middle) * f, first + arc * (1. - f));
        }
    }
    println!(
        "20/20 animated rigs, 69 sample times each, max component error {worst:.9} <= 0.0000002"
    );
    Ok(())
}

fn small() -> (Value, Vec<u8>) {
    let mut data = empty();
    let mut bin = Vec::new();
    let input = append(&mut data, &mut bin, &[[0.], [1.]]);
    let output = append(&mut data, &mut bin, &[ID, [0., 1., 0., 0.]]);
    data["animations"] = json!([animation(input, output)]);
    (data, bin)
}

fn refused(data: &Value, bytes: &[u8], reason: &str) {
    match read(data, bytes) {
        Ok(_) => panic!("accepted broken animation: {reason}"),
        Err(err) => assert!(
            err.to_string().contains(reason),
            "expected {reason}, got {err}"
        ),
    }
}

#[test]
fn animation_is_only_admitted_through_the_rig_gate() -> Result<()> {
    let (mut data, bin) = small();
    document(&data, true)?;
    let err = document(&data, false).unwrap_err();
    assert!(err.to_string().contains("static glTF"));
    assert!(
        access(&data, &bin, &json!(0), "SCALAR").is_err(),
        "float indices escaped into the static loader"
    );
    data["extensionsRequired"] = json!(["unsupported"]);
    assert!(document(&data, true).is_err());
    Ok(())
}

#[test]
fn malformed_channels_samplers_and_views_fail_at_import() -> Result<()> {
    let (valid, bin) = small();
    read(&valid, &bin)?;
    let cases = [
        ("/animations", json!(null), "animations"),
        ("/animations", json!([]), "animations"),
        ("/animations/0/name", json!(null), "name"),
        ("/animations/0/name", json!(""), "name"),
        ("/animations/0/name", json!("9invalid"), "name"),
        ("/animations/0/name", json!("arm raise"), "name"),
        ("/animations/0/name", json!("x".repeat(65)), "name"),
        ("/animations/0/samplers", json!([]), "samplers"),
        ("/animations/0/channels", json!([]), "channels"),
        (
            "/animations/0/channels/0/sampler",
            json!(1),
            "missing animation sampler",
        ),
        (
            "/animations/0/channels/0/sampler",
            json!(-1),
            "sampler index",
        ),
        (
            "/animations/0/channels/0/target/node",
            json!(null),
            "animation node",
        ),
        ("/animations/0/channels/0/target/node", json!(2), "Hips"),
        ("/animations/0/channels/0/target/node", json!(13), "joint"),
        ("/animations/0/channels/0/target/node", json!(18), "joint"),
        (
            "/animations/0/channels/0/target/node",
            json!(usize::MAX),
            "joint",
        ),
        (
            "/animations/0/channels/0/target/path",
            json!("translation"),
            "rotation",
        ),
        (
            "/animations/0/channels/0/target/path",
            json!("scale"),
            "rotation",
        ),
        (
            "/animations/0/channels/0/target/path",
            json!("weights"),
            "rotation",
        ),
        ("/animations/0/samplers/0/input", json!(1), "SCALAR"),
        ("/animations/0/samplers/0/output", json!(0), "VEC4"),
        ("/animations/0/samplers/0/output", json!(99), "VEC4"),
        ("/accessors/0/componentType", json!(5125), "float"),
        ("/accessors/1/componentType", json!(5123), "float"),
        ("/accessors/1/count", json!(1), "per time"),
        ("/accessors/1/count", json!(0), "key budget"),
        (
            "/accessors/1/count",
            json!(MAX_ANIMATION_KEYS + 1),
            "key budget",
        ),
        ("/accessors/1/byteOffset", json!(1), "misaligned"),
        ("/accessors/1/byteOffset", json!(8), "beyond"),
        ("/accessors/0/min", json!([-0.1]), "matching min"),
        ("/accessors/0/max", json!([1., 0.]), "matching max"),
        ("/bufferViews/1/buffer", json!(1), "buffer"),
        ("/bufferViews/1/byteLength", json!(35), "beyond"),
        ("/bufferViews/1/byteOffset", json!(9996), "bounds"),
    ];
    for (field, substitute, message) in &cases {
        let mut bad = valid.clone();
        *bad.pointer_mut(field).unwrap() = substitute.clone();
        refused(&bad, &bin, message);
    }
    for (path, field, value, reason) in [
        (
            "/animations/0/samplers/0",
            "interpolation",
            json!("CUBICSPLINE"),
            "interpolation",
        ),
        (
            "/animations/0/samplers/0",
            "interpolation",
            Value::Null,
            "interpolation",
        ),
        ("/bufferViews/0", "target", json!(34963), "packed"),
        ("/bufferViews/1", "byteStride", json!(16), "packed"),
        ("/accessors/1", "normalized", json!(true), "dense"),
        ("/accessors/0", "sparse", json!({}), "dense"),
        (
            "/accessors/1",
            "max",
            json!([0., 0., 0., 1.]),
            "matching max",
        ),
    ] {
        let mut bad = valid.clone();
        bad.pointer_mut(path).unwrap()[field] = value;
        refused(&bad, &bin, reason);
    }
    for path in [
        "/animations/0",
        "/animations/0/samplers/0",
        "/animations/0/channels/0",
        "/animations/0/channels/0/target",
        "/accessors/0",
        "/bufferViews/1",
    ] {
        let mut bad = valid.clone();
        bad.pointer_mut(path).unwrap()["extensions"] = json!({"unknown":{}});
        refused(&bad, &bin, "extensions");
    }
    for (path, reason) in [
        ("/animations", "duplicate rig animation"),
        ("/animations/0/channels", "duplicate rotation"),
        ("/animations/0/samplers", "unused"),
    ] {
        let mut bad = valid.clone();
        let list = bad.pointer_mut(path).unwrap().as_array_mut().unwrap();
        list.push(list[0].clone());
        refused(&bad, &bin, reason);
    }
    let mut bad = valid;
    bad["accessors"][0].as_object_mut().unwrap().remove("min");
    refused(&bad, &bin, "matching min");
    Ok(())
}

#[test]
fn twenty_seeds_of_binary_corruption_in_later_keys() -> Result<()> {
    for seed in 88321..=88340usize {
        let mut data = empty();
        let mut bytes = Vec::new();
        let at = 1 + (seed * 13) % 20;
        let times: Vec<_> = (0..=21).map(|i| [i as f32 * 0.125]).collect();
        let input = append(&mut data, &mut bytes, &times);
        let rotations = bytes.len() + 4;
        let output = append(&mut data, &mut bytes, &[ID; 22]);
        data["animations"] = json!([animation(input, output)]);
        read(&data, &bytes)?;
        let damage = |position: usize, value: f32, reason: &str| {
            let mut bad = bytes.clone();
            bad[position..position + 4].copy_from_slice(&value.to_le_bytes());
            refused(&data, &bad, reason);
        };
        for time in [
            f32::NAN,
            f32::INFINITY,
            -1.,
            times[at - 1][0],
            times[at - 1][0] - 0.0625,
        ] {
            damage(4 + at * 4, time, "strictly increasing");
        }
        let key = rotations + at * 16;
        damage(key + seed % 4 * 4, f32::NAN, "finite unit");
        damage(key + seed % 4 * 4, f32::NEG_INFINITY, "finite unit");
        damage(key + 12, 0., "finite unit");
        damage(key + 12, 1.0001, "finite unit");
    }
    println!("20/20 interior key locations, each refused five bad times and four bad rotations");
    Ok(())
}

#[test]
fn half_turns_and_antipodes_do_not_depend_on_quaternion_signs() -> Result<()> {
    for axis in [[1., 0., 0.], [0., 1., 0.], [0., 0., 1.], [0.6, -0.8, 0.]] {
        for sign in [-1., 1.] {
            let mut data = empty();
            let mut bytes = Vec::new();
            let input = append(&mut data, &mut bytes, &[[0.], [1.], [2.]]);
            let [x, y, z] = axis.map(|v| (v * sign) as f32);
            let output = append(
                &mut data,
                &mut bytes,
                &[ID, [x, y, z, 0.], [-x, -y, -z, -0.]],
            );
            data["animations"] = json!([animation(input, output)]);
            let clips = read(&data, &bytes)?;
            let clip = &clips["reach"];
            for i in 0..=32 {
                let t = f64::from(i) / 16.;
                let expected = turn(axis, t.min(1.) * std::f64::consts::PI);
                let actual = clip.rotations(t).next().unwrap().1;
                if i >= 16 {
                    assert_eq!(
                        actual[3].to_bits(),
                        0,
                        "signed zero changes the hinge angle"
                    );
                }
                assert!(error(actual, expected) <= 2e-7);
            }
        }
    }
    Ok(())
}

#[test]
fn shared_samplers_still_count_towards_the_total_key_budget() -> Result<()> {
    let count = MAX_ANIMATION_KEYS / 10;
    let times: Vec<_> = (0..count).map(|i| [i as f32]).collect();
    let mut data = empty();
    let mut bytes = Vec::new();
    let input = append(&mut data, &mut bytes, &times);
    let output = append(&mut data, &mut bytes, &vec![ID; count]);
    let mut clip = animation(input, output);
    let channels: Vec<_> = [0, 1, 3, 4, 5, 6, 7, 8, 9, 10]
        .map(|node| json!({"sampler":0, "target":{"node":node, "path":"rotation"}}))
        .into();
    clip["channels"] = json!(channels);
    data["animations"] = json!([clip]);
    let clips = read(&data, &bytes)?;
    assert_eq!(clips["reach"].keys().count(), MAX_ANIMATION_KEYS);
    let mut extra = animation(input, output);
    extra["name"] = json!("one_more");
    data["animations"].as_array_mut().unwrap().push(extra);
    refused(&data, &bytes, "key budget");
    Ok(())
}

#[test]
fn single_key_holds_require_a_positive_clip_duration() -> Result<()> {
    let mut data = empty();
    let mut bytes = Vec::new();
    let input = append(&mut data, &mut bytes, &[[0.]]);
    let output = append(&mut data, &mut bytes, &[ID]);
    data["animations"] = json!([animation(input, output)]);
    refused(&data, &bytes, "positive duration");
    let later = append(&mut data, &mut bytes, &[[0.375]]);
    let animation = &mut data["animations"][0];
    animation["samplers"]
        .as_array_mut()
        .unwrap()
        .push(json!({"input":later,"output":output}));
    animation["channels"]
        .as_array_mut()
        .unwrap()
        .push(json!({"sampler":1,"target":{"path":"rotation","node":1}}));
    let clips = read(&data, &bytes)?;
    let clip = &clips["reach"];
    assert_eq!(clip.duration(), 0.375);
    for t in [-1., 0., 0.375, 0.5, 1.] {
        assert!(clip.rotations(t).eq([(1, ID), (12, ID)]));
    }
    Ok(())
}
