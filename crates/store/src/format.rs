//! World file format: one value per line, `owner.field value`.
//!
//! ```text
//! world.gravity 0 -9.81 0
//!
//! 2.body dynamic
//! 2.shape box 1 1 1
//! 2.position 0 0.5 0
//! 2.rotation 0 0 0 1
//! 2.velocity 0 0 0
//! 2.angular_velocity 0 0 0
//! 2.driven 0.05
//! 2.player 2
//!
//! 4.joint revolute 2 3
//! 4.anchor1 0 0.5 0
//! 4.anchor2 0 -0.5 0
//! 4.axis 0 0 1
//! 4.limits -0.5 0.5
//!
//! 12.view 45
//! 12.position 0 2 6
//! 12.target 0 0.5 0
//!
//! value.turns 0
//!
//! 13.label Turns: {turns}
//! 13.position 0 2 0
//! 13.size 0.3
//! world.complete
//! ```
//!
//! A view is a place the world is seen from: a point, the point it looks at,
//! and a vertical field of view in degrees. A `value` line is a named number:
//! state of the world that is not a body. A label is a line of text drawn in
//! the world, in which `{name}` shows a value. The owner is `world`, `value`
//! or a stable ID. Every line stands alone, so a change
//! to one value is a change to one line, and a line of a diff says what it
//! belongs to. `#` starts a comment. The last line must be `world.complete`. Other lines may come in any order.
//!
//! The director's file holds the constraints, their anchors and the limits:
//!
//! ```text
//! world.joint_tolerance 0.02
//! 9.intent hold 2 3
//! 9.anchor1 0 0.5 0
//! 9.anchor2 0 -0.5 0
//! 9.tolerance 0.02
//! 10.fixed 3.position 4 9.anchor2
//! ```
//!
//! Every intent must have a tolerance there. A `fixed` line marks values of
//! the world file that a running session will not let anyone change:
//! `3.position` is one value, `4` is every value of 4. None of these lines is
//! taken from a world file.
//!
//! The format is provisional (docs/decisions/0004). Nothing outside this file
//! knows it.

use crate::{
    DEFAULT_JOINT_TOLERANCE, DEFAULT_LABEL_SIZE, Fixed, Intent, IntentKind, Label, View, World,
};
use kernel::{BodyKind, Edit, Result, Scene, SceneJointKind, Shape};
use std::collections::BTreeMap;

/// Body fields and the word each has in a kernel scene line.
const BODY_FIELDS: [(&str, &str); 9] = [
    ("collision", "collision"),
    ("mass", "mass"),
    ("load", "load"),
    ("player", "player"),
    ("position", "at"),
    ("rotation", "rot"),
    ("velocity", "vel"),
    ("angular_velocity", "angvel"),
    ("driven", "driven"),
];
const JOINT_FIELDS: [&str; 8] = [
    "ball_motor",
    "motor",
    "anchor1",
    "anchor2",
    "axis",
    "limits",
    "swing",
    "twist",
];
/// Every field a `fixed` line may name, by what the owner is.
const BODY_VALUES: [&str; 28] = [
    "collision",
    "capsule_shadow",
    "projector",
    "decal",
    "light",
    "emission",
    "unlit",
    "flow",
    "relief",
    "additive",
    "fade",
    "opacity",
    "skin",
    "deform",
    "stains",
    "roughness",
    "mass",
    "load",
    "model",
    "colour",
    "player",
    "body",
    "shape",
    "position",
    "rotation",
    "velocity",
    "angular_velocity",
    "driven",
];
const JOINT_VALUES: [&str; 9] = [
    "ball_motor",
    "motor",
    "joint",
    "anchor1",
    "anchor2",
    "axis",
    "limits",
    "swing",
    "twist",
];
const INTENT_VALUES: [&str; 4] = ["intent", "anchor1", "anchor2", "drive"];
const VIEW_VALUES: [&str; 3] = ["view", "position", "target"];
const SPOT_VALUES: [&str; 3] = ["spot", "position", "target"];
const MIST_VOLUME_VALUES: [&str; 2] = ["mist_volume", "position"];
const SHELTER_VALUES: [&str; 2] = ["shelter", "position"];
const LABEL_VALUES: [&str; 3] = ["label", "position", "size"];

pub(crate) fn nums(vs: &[f32]) -> String {
    let words: Vec<String> = vs.iter().map(|v| v.to_string()).collect();
    words.join(" ")
}

/// The scene as `(key, value)` lines in the order they are written. A value
/// that is the default is left out.
pub(crate) fn records(world: &World) -> Vec<(String, String)> {
    let scene = &world.scene;
    let mut out = vec![("world.gravity".to_string(), nums(&scene.gravity))];
    world.lighting.environment.records(&mut out);
    if let Some([target, pupil]) = &world.lighting.focus {
        out.push(("world.focus".into(), format!("{target} {pupil}")));
    }
    if let Some([stops, saturation]) = &world.lighting.grade {
        out.push(("world.grade".into(), format!("{stops} {saturation}")));
    }
    if let Some(h) = &world.lighting.horizon {
        out.push(("world.horizon".into(), h.record()));
    }
    if let Some(field) = &world.lighting.irradiance {
        out.push(("world.irradiance".into(), field.record()));
    }
    if let Some(atlas) = &world.lighting.atlas {
        out.push(("world.atlas".into(), atlas.file.clone()));
    }
    if let Some(sheet) = &world.lighting.projections {
        out.push(("world.projections".into(), sheet.file.clone()));
    }
    if let Some(sheet) = &world.lighting.decal_sheet {
        out.push(("world.decals".into(), sheet.file.clone()));
    }
    if scene.substeps != kernel::Substeps::default() {
        out.push(("world.substeps".into(), scene.substeps.count().to_string()));
    }
    if scene.impacts != kernel::ImpactMode::default() {
        out.push(("world.impacts".into(), scene.impacts.word().into()));
    }
    if scene.joint_inertia != kernel::JointInertia::default() {
        out.push((
            "world.joint_inertia".into(),
            scene.joint_inertia.word().into(),
        ));
    }
    if scene.contacts != kernel::ContactMode::default() {
        out.push(("world.contacts".into(), scene.contacts.word().into()));
    }
    let mut put = |id: u64, field: &str, value: String| out.push((format!("{id}.{field}"), value));
    for b in &scene.bodies {
        let kind = match b.kind {
            BodyKind::Static => "static",
            BodyKind::Dynamic => "dynamic",
        };
        put(b.id, "body", kind.to_string());
        let shape = match b.shape {
            Shape::Box(e) if world.models.get(&b.id).is_some_and(|m| m.fitted == Some(e)) => {
                "fit".into()
            }
            Shape::Box(e) => format!("box {}", nums(&e)),
            Shape::Ball(r) => format!("ball {r}"),
            Shape::Capsule { radius, length } => format!("capsule {radius} {length}"),
        };
        put(b.id, "shape", shape);
        put(b.id, "position", nums(&b.position));
        if b.rotation != [0.0, 0.0, 0.0, 1.0] {
            put(b.id, "rotation", nums(&b.rotation));
        }
        if b.linear_velocity != [0.0; 3] {
            put(b.id, "velocity", nums(&b.linear_velocity));
        }
        if b.angular_velocity != [0.0; 3] {
            put(b.id, "angular_velocity", nums(&b.angular_velocity));
        }
        if !b.collision {
            put(b.id, "collision", "off".into());
        }
        if let Some(m) = b.mass {
            put(b.id, "mass", m.to_string());
        }
        if let Some(n) = b.load {
            put(b.id, "load", n.to_string());
        }
        if let Some(s) = b.driven {
            put(b.id, "driven", s.to_string());
        }
        if b.player != 1 {
            put(b.id, "player", b.player.to_string());
        }
        if let Some(skin) = world.skins.get(&b.id) {
            let file = world
                .rigs
                .get(&b.id)
                .map_or("hiker", |r| r.mesh.file.as_str());
            put(b.id, "skin", skin.text(file));
        }
        if let Some(binding) = world.deforms.get(&b.id) {
            put(b.id, "deform", binding.text());
        }
        if world.lighting.stains.contains(&b.id) {
            put(b.id, "stains", "bind".into());
        } else if let Some(id) = world.lighting.stain_mounts.get(&b.id) {
            put(b.id, "stains", format!("mount {id}"));
        }
        if let Some(model) = world.models.get(&b.id) {
            put(b.id, "model", model.file.clone());
        }
        if let Some(a) = world.lighting.bodies.get(&b.id) {
            a.records(b.id, &mut put)
        }
        if let Some(shadow) = world.lighting.capsule_shadows.get(&b.id) {
            put(b.id, "capsule_shadow", shadow.record())
        }
        if let Some(projector) = world.lighting.projectors.get(&b.id) {
            put(b.id, "projector", projector.record())
        }
        if let Some(decal) = world.lighting.decals.get(&b.id) {
            put(b.id, "decal", decal.record())
        }
        if let Some(colour) = world.colours.get(&b.id) {
            put(b.id, "colour", nums(colour));
        }
        if let Some(value) = world.roughness.get(&b.id) {
            put(b.id, "roughness", value.to_string());
        }
    }
    for (&id, mount) in &world.lighting.mounts {
        mount.records(id, &mut put);
        if let Some(colour) = world.colours.get(&id) {
            put(id, "colour", nums(colour));
        }
    }
    for (&id, spot) in &world.lighting.spots {
        spot.records(id, &mut put);
    }
    for (&id, volume) in &world.lighting.mist_volumes {
        volume.records(id, &mut put);
    }
    for (&id, shelter) in &world.lighting.shelters {
        shelter.records(id, &mut put);
    }
    for (&id, name) in &world.lighting.fades {
        put(id, "fade", name.clone());
    }
    for (&id, name) in &world.lighting.opacities {
        put(id, "opacity", name.clone());
    }
    for (&id, panel) in &world.lighting.panels {
        panel.records(id, &mut put);
    }
    for j in &scene.joints {
        // The approved intent is the only authored copy of this joint.
        if world.intents.iter().any(|i| i.drive == Some(j.id)) {
            continue;
        }
        let kind = match j.kind {
            SceneJointKind::Revolute { .. } => "revolute",
            SceneJointKind::Spherical { .. } => "spherical",
            SceneJointKind::Distance { .. } => "distance",
        };
        put(j.id, "joint", format!("{kind} {} {}", j.body1, j.body2));
        put(j.id, "anchor1", nums(&j.anchor1));
        put(j.id, "anchor2", nums(&j.anchor2));
        if let Some(m) = j.ball_motor {
            put(j.id, "ball_motor", nums(&m.fields()));
        }
        if let Some(m) = j.motor {
            put(j.id, "motor", nums(&m.fields()));
        }
        match j.kind {
            SceneJointKind::Revolute { axis, limits } => {
                put(j.id, "axis", nums(&axis));
                put(j.id, "limits", nums(&limits));
            }
            SceneJointKind::Spherical { swing, twist } => {
                put(j.id, "swing", nums(&swing));
                put(j.id, "twist", nums(&twist));
            }
            SceneJointKind::Distance { limits } => put(j.id, "limits", nums(&limits)),
        }
    }
    for v in &scene.views {
        put(v.id, "view", v.fov.to_string());
        put(v.id, "position", nums(&v.position));
        put(v.id, "target", nums(&v.target));
    }
    for l in &world.labels {
        put(l.id, "label", l.text.clone());
        put(l.id, "position", nums(&l.position));
        if l.size != DEFAULT_LABEL_SIZE {
            put(l.id, "size", l.size.to_string());
        }
    }
    for (name, clip) in &world.sounds {
        out.push((format!("sound.{name}"), clip.file.clone()));
    }
    for (name, value) in &scene.values {
        out.push((format!("value.{name}"), value.to_string()));
    }
    out
}

/// Keep intent changes visible in diffs, even though only the director can
/// specify them. A session always uses the same approved set on both sides.
pub(crate) fn intent_records(world: &World) -> Vec<(String, String)> {
    let mut out = Vec::new();
    let mut put = |id: u64, field: &str, value: String| out.push((format!("{id}.{field}"), value));
    for i in &world.intents {
        put(
            i.id,
            "intent",
            format!("{} {} {}", i.kind.name(), i.body1, i.body2),
        );
        if let Some(id) = i.drive {
            put(i.id, "drive", id.to_string());
        }
        if i.anchor1 != [0.0; 3] {
            put(i.id, "anchor1", nums(&i.anchor1));
        }
        if i.anchor2 != [0.0; 3] {
            put(i.id, "anchor2", nums(&i.anchor2));
        }
    }
    out
}

/// The director's values as `(key, value)` lines in the order they are
/// written: intents, tolerances and fixed marks.
pub(crate) fn director_records(world: &World) -> Vec<(String, String)> {
    let mut out = Vec::new();
    if world.joint_tolerance != DEFAULT_JOINT_TOLERANCE {
        let value = world.joint_tolerance.to_string();
        out.push(("world.joint_tolerance".to_string(), value));
    }
    out.extend(intent_records(world));
    for i in &world.intents {
        out.push((format!("{}.tolerance", i.id), i.tolerance.to_string()));
    }
    for f in &world.fixed {
        out.push((format!("{}.fixed", f.id), f.keys.join(" ")));
    }
    out
}

/// Is this a line of the director's file?
pub(crate) fn director_key(key: &str) -> bool {
    key == "world.joint_tolerance"
        || key.split_once('.').is_some_and(|(owner, field)| {
            !matches!(owner, "value" | "sound")
                && matches!(field, "intent" | "tolerance" | "fixed" | "drive")
        })
}

fn owner(key: &str) -> &str {
    key.split('.').next().unwrap()
}

fn text_of(records: &[(String, String)]) -> String {
    let mut o = String::new();
    let mut last = "";
    for (key, value) in records {
        if !last.is_empty() && owner(key) != last {
            o.push('\n');
        }
        last = owner(key);
        o.push_str(&format!("{key} {value}\n"));
    }
    o
}

/// Writes the world file. With [`director_text`], [`parse_files`] reads it
/// back to an equal value.
pub fn to_text(world: &World) -> String {
    let mut fields = records(world);
    crate::skin::fit::authored(world, &mut fields);
    let mut text = text_of(&fields);
    text.push_str("world.complete\n");
    text
}

/// Writes the director's file: intents, tolerances and fixed marks.
pub fn director_text(world: &World) -> String {
    let records = director_records(world);
    records.iter().map(|(k, v)| format!("{k} {v}\n")).collect()
}

/// Reads a world file that needs nothing from the director: no intents.
pub fn parse(text: &str) -> Result<World> {
    parse_files(text, "")
}

/// The lines of a file as `(key, value, line number)`, without comments.
pub(crate) fn lines<'a>(text: &'a str, file: &str) -> Result<Vec<(&'a str, &'a str, usize)>> {
    let mut out = Vec::new();
    for (n, line) in text.lines().enumerate() {
        let n = n + 1;
        let line = line.split('#').next().unwrap().trim();
        if line.is_empty() {
            continue;
        }
        let (key, value) = line.split_once(char::is_whitespace).unwrap_or((line, ""));
        if !key.contains('.') {
            return Err(
                format!("{file}line {n}: expected `owner.field value`, found `{key}`").into(),
            );
        }
        out.push((key, value.trim(), n));
    }
    Ok(out)
}

/// The director's file as key to value, checked for form only.
pub(crate) fn director_values(text: &str) -> Result<BTreeMap<String, (String, usize)>> {
    let mut out = BTreeMap::new();
    for (key, value, n) in lines(text, "director's file, ")? {
        if !director_key(key) && !key.ends_with(".anchor1") && !key.ends_with(".anchor2") {
            return Err(format!(
                "director's file, line {n}: `{key}` is not a tolerance, intent, anchor or `fixed` line, or a hold drive"
            )
            .into());
        }
        if out
            .insert(key.to_string(), (value.to_string(), n))
            .is_some()
        {
            return Err(format!("director's file, line {n}: `{key}` is given twice").into());
        }
    }
    Ok(out)
}

/// One owner's lines: field name to value and line number.
pub(crate) type Fields<'a> = BTreeMap<&'a str, (&'a str, usize)>;

/// Reads a world file and the director's file that goes with it.
pub fn parse_files(text: &str, director: &str) -> Result<World> {
    parse_in(std::path::Path::new("."), text, director)
}

/// Parse world text in its asset directory. All the referenced files
/// must import successfully before a new World is available to a session.
pub fn parse_in(dir: &std::path::Path, text: &str, director: &str) -> Result<World> {
    parse_import(dir, text, director, None)
}

pub(crate) fn parse_import(
    dir: &std::path::Path,
    text: &str,
    director: &str,
    campaign: Option<&mut crate::package::Campaign>,
) -> Result<World> {
    crate::model::sharing_textures(|| read(dir, text, director, campaign))
}

/// `N.colour r g b` in sRGB on a body or a mount.
fn tint(id: u64, (value, n): (&str, usize)) -> Result<[f32; 3]> {
    let colour = vec3(value, n)?;
    if colour.iter().any(|part| !(0.0..=1.0).contains(part)) {
        return Err(
            format!("line {n}: `{id}.colour` is red, green and blue, each from 0 to 1").into(),
        );
    }
    Ok(colour)
}

fn read(
    dir: &std::path::Path,
    text: &str,
    director: &str,
    mut campaign: Option<&mut crate::package::Campaign>,
) -> Result<World> {
    let text = text.trim_end();
    let (body, end) = text.rsplit_once('\n').unwrap_or(("", text));
    if end.trim() != "world.complete" {
        return Err("incomplete world file: the last line must be `world.complete`".into());
    }
    let director = director_values(director)?;
    let mut intent_fields: BTreeMap<u64, Fields> = BTreeMap::new();
    let mut fixed = Vec::new();
    let mut fixed_lines = Vec::new();
    for (key, (value, n)) in &director {
        if key == "world.joint_tolerance" {
            continue;
        }
        let (owner, field) = key.split_once('.').unwrap();
        let id: u64 = owner
            .parse()
            .map_err(|_| format!("director's file, line {n}: `{owner}` is not a stable ID"))?;
        if field == "fixed" {
            let keys: Vec<String> = value.split_whitespace().map(str::to_string).collect();
            if keys.is_empty() {
                return Err(
                    format!("director's file, line {n}: `{id}.fixed` names no value").into(),
                );
            }
            fixed.push(Fixed { id, keys });
            fixed_lines.push(*n);
        } else if intent_fields
            .entry(id)
            .or_default()
            .insert(field, (value, *n))
            .is_some()
        {
            return Err(format!("director's file, line {n}: `{id}.{field}` is given twice").into());
        }
    }
    let mut intents = Vec::new();
    for (id, fields) in intent_fields {
        intents.push(parse_intent(id, fields).map_err(|e| format!("director's file, {e}"))?);
    }
    let mut lighting = crate::lighting::Lighting::default();
    let mut gravity = None;
    let mut substeps = None;
    let mut contacts = None;
    let mut impacts = None;
    let mut joint_inertia = None;
    let mut values = BTreeMap::new();
    let mut sounds = crate::sound::Sounds::new();
    let mut owners: BTreeMap<u64, Fields> = BTreeMap::new();
    for (key, value, n) in lines(body, "")? {
        let (owner, field) = key.split_once('.').unwrap();
        let twice = || format!("line {n}: `{key}` is given twice");
        if director_key(key) {
            return Err(format!(
                "line {n}: `{key}` is the director's and is not taken from the world file: \
                 intents, tolerances and `fixed` lines are in the director's file"
            )
            .into());
        }
        if owner == "sound" {
            if !kernel::is_name(field) {
                return Err(format!("line {n}: invalid sound name `{field}`").into());
            }
            if sounds.contains_key(field) {
                return Err(twice().into());
            }
            let clip = crate::sound::load(dir, value)
                .map_err(|e| format!("line {n}: {key} {value}: {e}"))?;
            sounds.insert(field.to_owned(), clip.into());
            continue;
        }
        if owner == "value" {
            if !kernel::is_name(field) {
                return Err(format!(
                    "line {n}: `{field}` is not a name: use lower-case letters, digits and `_`"
                )
                .into());
            }
            let number = match value.parse::<f64>() {
                Ok(v) if v.is_finite() => v,
                _ => return Err(format!("line {n}: bad number `{value}`").into()),
            };
            if values.insert(field.to_string(), number).is_some() {
                return Err(twice().into());
            }
            continue;
        }
        if owner == "world" {
            if matches!(field, "atlas" | "projections" | "decals") {
                use crate::model::ImageUse;
                let (slot, kind) = match field {
                    "atlas" => (&mut lighting.atlas, ImageUse::Panel),
                    "decals" => (&mut lighting.decal_sheet, ImageUse::Projected),
                    _ => (&mut lighting.projections, ImageUse::Projected),
                };
                if slot.is_some() {
                    return Err(twice().into());
                }
                *slot = Some(
                    crate::panel::Atlas::load(dir, value, kind)
                        .map_err(|e| format!("line {n}: world.{field} {value}: {e}"))?
                        .into(),
                );
                continue;
            }
            if field == "focus" || field == "grade" {
                let (slot, needs) = if field == "focus" {
                    (&mut lighting.focus, "a distance and an aperture value name")
                } else {
                    (
                        &mut lighting.grade,
                        "an exposure and a saturation value name",
                    )
                };
                if slot.is_some() {
                    return Err(twice().into());
                }
                let mut keys = value.split_whitespace();
                let (Some(a), Some(b), None) = (keys.next(), keys.next(), keys.next()) else {
                    return Err(format!("line {n}: world.{field} needs {needs}").into());
                };
                *slot = Some([a.to_owned(), b.to_owned()]);
                continue;
            }
            if field == "irradiance" {
                if lighting.irradiance.is_some() {
                    return Err(twice().into());
                }
                lighting.irradiance = Some(
                    crate::irradiance::Irradiance::load(dir, value)
                        .map_err(|e| format!("line {n}: world.irradiance {value}: {e}"))?,
                );
                continue;
            }
            if field == "horizon" {
                if lighting.horizon.is_some() {
                    return Err(twice().into());
                }
                lighting.horizon = Some(
                    crate::lighting::Horizon::load(dir, value)
                        .map_err(|e| format!("line {n}: world.horizon {value}: {e}"))?,
                );
                continue;
            }
            if lighting.environment.set(field, value, n)? {
                continue;
            }
            let setting = match field {
                "gravity" => &mut gravity,
                "substeps" => &mut substeps,
                "contacts" => &mut contacts,
                "impacts" => &mut impacts,
                "joint_inertia" => &mut joint_inertia,
                _ => return Err(format!("line {n}: unknown world value `{field}`").into()),
            };
            if setting.replace((value, n)).is_some() {
                return Err(twice().into());
            }
            continue;
        }
        let id: u64 = owner
            .parse()
            .map_err(|_| format!("line {n}: `{owner}` is not `world`, `value` or a stable ID"))?;
        if matches!(field, "anchor1" | "anchor2") && intents.iter().any(|i| i.id == id) {
            return Err(format!(
                "line {n}: `{key}` is the director's and is not taken from the world file"
            )
            .into());
        }
        if owners
            .entry(id)
            .or_default()
            .insert(field, (value, n))
            .is_some()
        {
            return Err(twice().into());
        }
    }
    let joint_tolerance = director.get("world.joint_tolerance");

    let mut scene = Scene {
        values,
        ..Scene::default()
    };
    if let Some((value, n)) = gravity {
        scene.apply(&Edit::parse(&format!("gravity {value}"), n)?)?;
    }
    if let Some((value, n)) = substeps {
        scene.apply(&Edit::parse(&format!("substeps {value}"), n)?)?;
    }
    if let Some((value, n)) = impacts {
        scene.apply(&Edit::parse(&format!("impacts {value}"), n)?)?;
    }
    if let Some((value, n)) = joint_inertia {
        scene.apply(&Edit::parse(&format!("joint_inertia {value}"), n)?)?;
    }
    if let Some((value, n)) = contacts {
        scene.apply(&Edit::parse(&format!("contacts {value}"), n)?)?;
    }
    let mut labels = Vec::new();
    let mut colours = crate::Colours::new();
    let mut roughness = crate::Roughness::new();
    let fitted_skins = crate::skin::fit::Fitted::read(dir, &owners)?;
    let mut skins = Vec::new();
    let mut deforms = Vec::new();
    let mut models = crate::model::Models::new();
    let mut loaded = BTreeMap::<(String, bool), std::sync::Arc<crate::model::Model>>::new();
    let read = |file: &str, fit: bool| -> Result<std::sync::Arc<crate::model::Model>> {
        let mut model = crate::model::load(dir, file)?;
        if fit {
            model.fit_box()?;
        }
        Ok(model.into())
    };
    let mut prepared = {
        let references = owners.values().filter_map(|fields| {
            let &(file, _) = fields.get("model")?;
            if fields.contains_key("mount") {
                return Some((file, false));
            }
            fields.get("body")?;
            Some((file, fields.get("shape")?.0 == "fit"))
        });
        crate::package::Prepared::gather(campaign.as_deref(), dir, references, read)
    };
    let mut model_for =
        |id: u64, file: &str, n: usize, fit: bool| -> Result<std::sync::Arc<crate::model::Model>> {
            let key = (file.to_string(), fit);
            if let std::collections::btree_map::Entry::Vacant(slot) = loaded.entry(key.clone()) {
                let model = match campaign.as_deref_mut() {
                    Some(batch) => batch.model(&mut prepared, dir, file, fit, || read(file, fit)),
                    None => prepared
                        .local_model(&key)
                        .unwrap_or_else(|| read(file, fit)),
                };
                slot.insert(model.map_err(|e| format!("line {n}: {id}.model {file}: {e}"))?);
            }
            Ok(loaded[&key].clone())
        };
    for (id, mut fields) in owners {
        fitted_skins.expand(id, &mut fields)?;
        if let Some(definition) = fields.remove("mist_volume") {
            use crate::lighting::{MAX_MIST_VOLUMES, MistVolume};
            if lighting.mist_volumes.len() >= MAX_MIST_VOLUMES {
                return Err(format!(
                    "line {}: at most {MAX_MIST_VOLUMES} mist volumes in one world",
                    definition.1
                )
                .into());
            }
            lighting
                .mist_volumes
                .insert(id, MistVolume::parse(id, definition, fields)?);
            continue;
        }
        if let Some(definition) = fields.remove("shelter") {
            use crate::lighting::{MAX_SHELTERS, Shelter};
            if lighting.shelters.len() >= MAX_SHELTERS {
                return Err(format!(
                    "line {}: at most {MAX_SHELTERS} shelters in one world",
                    definition.1
                )
                .into());
            }
            lighting
                .shelters
                .insert(id, Shelter::parse(id, definition, fields)?);
            continue;
        }
        if let Some(definition) = fields.remove("spot") {
            use crate::lighting::{MAX_SPOTS, Spot};
            if lighting.spots.len() >= MAX_SPOTS {
                return Err(format!(
                    "line {}: at most {MAX_SPOTS} spotlights in one world",
                    definition.1
                )
                .into());
            }
            lighting
                .spots
                .insert(id, Spot::parse(id, definition, fields)?);
            continue;
        }
        if fields.contains_key("body") || fields.contains_key("mount") {
            if let Some((name, n)) = fields.remove("fade") {
                if !fields.contains_key("emission") && !fields.contains_key("decal") {
                    return Err(format!(
                        "line {n}: {id}.fade requires {id}.emission or {id}.decal"
                    )
                    .into());
                }
                if !scene.values.contains_key(name) {
                    return Err(format!("line {n}: {id}.fade needs value.{name}").into());
                }
                lighting.fades.insert(id, name.to_owned());
            }
            if let Some((name, n)) = fields.remove("opacity") {
                if fields.contains_key("additive") {
                    return Err(format!("line {n}: {id}.opacity excludes {id}.additive").into());
                }
                if !kernel::is_name(name) {
                    return Err(format!("line {n}: {id}.opacity expects one value name").into());
                }
                if !scene.values.contains_key(name) {
                    return Err(format!("line {n}: {id}.opacity needs value.{name}").into());
                }
                lighting.opacities.insert(id, name.to_owned());
            }
        }
        if let Some(rect) = fields.remove("panel") {
            let atlas = lighting
                .atlas
                .as_deref()
                .ok_or_else(|| format!("line {}: {id}.panel needs world.atlas", rect.1))?;
            let panel = crate::panel::Panel::parse(id, rect, fields, atlas, &scene.values)?;
            lighting.panels.insert(id, panel.into());
            continue;
        }
        if let Some(parent) = fields.remove("mount") {
            let (file, n) = fields
                .remove("model")
                .ok_or_else(|| format!("line {}: {id}.mount needs {id}.model", parent.1))?;
            let model = model_for(id, file, n, false)?;
            // The same tint as on a body. A part without one stays white.
            if let Some(colour) = fields.remove("colour") {
                colours.insert(id, tint(id, colour)?);
            }
            let mount = crate::mount::Mount::parse(id, parent, fields, model, &scene.values)?;
            lighting.mounts.insert(id, mount.into());
            continue;
        }
        if let Some((fov, n)) = fields.remove("view") {
            let mut point = |name: &str| match fields.remove(name) {
                Some((value, n)) => vec3(value, n),
                None => Err(format!("line {n}: view {id} has no `{id}.{name}`").into()),
            };
            let (position, target) = (point("position")?, point("target")?);
            if let Some((field, (_, n))) = fields.first_key_value() {
                return Err(format!("line {n}: `{id}.{field}` is not a value of a view").into());
            }
            let fov = number(fov, n)?;
            if !(fov > 0.0 && fov < 180.0) {
                return Err(format!("line {n}: `{id}.view` is a field of view in degrees, more than 0 and less than 180").into());
            }
            if position == target {
                return Err(format!("line {n}: view {id} looks from and at the same point").into());
            }
            scene.views.push(View {
                id,
                position,
                target,
                fov,
            });
            continue;
        }
        if let Some((text, n)) = fields.remove("label") {
            if text.is_empty() {
                return Err(format!("line {n}: label {id} has no text").into());
            }
            let position = match fields.remove("position") {
                Some((value, n)) => vec3(value, n)?,
                None => return Err(format!("line {n}: label {id} has no `{id}.position`").into()),
            };
            let size = match fields.remove("size") {
                Some((value, n)) => positive(value, n, "size")?,
                None => DEFAULT_LABEL_SIZE,
            };
            if let Some((field, (_, n))) = fields.first_key_value() {
                return Err(format!("line {n}: `{id}.{field}` is not a value of a label").into());
            }
            labels.push(Label {
                id,
                text: text.to_string(),
                position,
                size,
            });
            continue;
        }
        // The values are put into one kernel scene line, so the kernel's own
        // reader checks them and there is one set of rules.
        let first_line = fields.values().map(|(_, n)| *n).min().unwrap();
        let (line, known) = if let Some((kind, _)) = fields.remove("body") {
            let (shape, _) = fields
                .remove("shape")
                .ok_or_else(|| format!("line {first_line}: body {id} has no `{id}.shape`"))?;
            if let Some((value, n)) = fields.remove("stains") {
                if let Some(target) = crate::mount::stain_target(value) {
                    lighting.stain_mounts.insert(id, target);
                } else if value == "bind"
                    && fields.contains_key("skin") != fields.contains_key("deform")
                {
                    lighting.stains.insert(id);
                } else {
                    return Err(format!(
                        "line {n}: use `{id}.stains bind` on exactly one .skin or .deform owner or `{id}.stains mount ID`"
                    )
                    .into());
                }
            }
            if let Some((value, n)) = fields.remove("skin") {
                skins.push((id, value, n));
            }
            if let Some((value, n)) = fields.remove("deform") {
                deforms.push((id, value, n));
            }
            let fit = shape == "fit";
            if let Some((file, n)) = fields.remove("model") {
                models.insert(id, model_for(id, file, n, fit)?);
            }
            let fitted;
            let shape = if fit {
                let size = models.get(&id).and_then(|m| m.fitted).ok_or_else(|| {
                    format!("line {first_line}: {id}.shape fit requires {id}.model")
                })?;
                fitted = format!("box {}", nums(&size));
                &fitted
            } else {
                shape
            };
            // A colour is how the body is drawn; the kernel does not know it.
            if let Some(colour) = fields.remove("colour") {
                colours.insert(id, tint(id, colour)?);
            }
            if let Some((value, n)) = fields.remove("roughness") {
                let v = number(value, n)
                    .ok()
                    .filter(|v| (0.0..=1.0).contains(v))
                    .ok_or_else(|| {
                        format!("line {n}: `{id}.roughness` must be a number from 0 to 1")
                    })?;
                roughness.insert(id, v);
            }
            lighting.body(
                id,
                &mut fields,
                models.get(&id).and_then(|m| m.material.as_ref()),
            )?;
            let mut line = format!("body {id} {kind} {shape}");
            for (field, word) in BODY_FIELDS {
                if let Some((value, _)) = fields.remove(field) {
                    line.push_str(&format!(" {word} {value}"));
                }
            }
            (line, "a body")
        } else if let Some((head, _)) = fields.remove("joint") {
            let mut line = format!("joint {id} {head}");
            for field in JOINT_FIELDS {
                if let Some((value, _)) = fields.remove(field) {
                    line.push_str(&format!(" {field} {value}"));
                }
            }
            (line, "a joint")
        } else {
            return Err(format!(
                "line {first_line}: {id} has no `{id}.body`, `{id}.joint`, `{id}.view` or `{id}.label` and no `{id}.mount`, `{id}.panel`, `{id}.spot`, `{id}.mist_volume` or `{id}.shelter`"
            )
            .into());
        };
        if let Some((field, (_, n))) = fields.first_key_value() {
            return Err(format!("line {n}: `{field}` is not a value of {known}").into());
        }
        match Edit::parse(&line, first_line).map_err(|e| format!("{id}: {e}"))? {
            Edit::Body(b) => scene.bodies.push(b),
            Edit::Joint(j) => scene.joints.push(j),
            _ => unreachable!("the line starts with `body` or `joint`"),
        }
    }
    crate::drive::install(&mut scene, &intents)?;
    if lighting.environment.ripples.is_some() && !lighting.environment.reflections {
        return Err("world.ripples requires world.reflections on".into());
    }
    scene.validate()?;
    lighting.check_shadows()?;
    lighting.check_stain_mounts()?;
    for (field, bindings) in [("focus", &lighting.focus), ("grade", &lighting.grade)] {
        for key in bindings.iter().flatten() {
            if !scene.values.contains_key(key) {
                return Err(format!("world.{field} needs value.{key}").into());
            }
        }
    }
    for (id, mount) in &lighting.mounts {
        if let Some(span) = &mount.span
            && !scene.bodies.iter().any(|b| b.id == span.target)
        {
            return Err(format!("{id}.span needs a physical body, missing {}", span.target).into());
        }
        if !scene.bodies.iter().any(|b| b.id == mount.parent) {
            return Err(
                format!("{id}.mount needs a physical body, missing {}", mount.parent).into(),
            );
        }
    }

    // An ID belongs to one thing. The kernel has checked bodies, joints and
    // views among themselves.
    let mut others: Vec<u64> = (intents.iter().map(|i| i.id))
        .chain(labels.iter().map(|l| l.id))
        .chain(lighting.mounts.keys().copied())
        .chain(lighting.spots.keys().copied())
        .chain(lighting.shelters.keys().copied())
        .chain(lighting.mist_volumes.keys().copied())
        .chain(lighting.panels.keys().copied())
        .collect();
    others.sort_unstable();
    let taken = |id: u64| {
        scene.bodies.iter().any(|b| b.id == id)
            || scene.joints.iter().any(|j| j.id == id)
            || scene.views.iter().any(|v| v.id == id)
    };
    if let Some(id) = (others.windows(2).find(|w| w[0] == w[1]).map(|w| w[0]))
        .or_else(|| others.iter().copied().find(|id| taken(*id)))
    {
        return Err(format!("stable ID {id} is used twice").into());
    }
    for i in &intents {
        if i.body1 == i.body2 {
            return Err(format!(
                "intent {} names body {} twice: an intent is between two bodies",
                i.id, i.body1
            )
            .into());
        }
        for b in [i.body1, i.body2] {
            if !scene.bodies.iter().any(|x| x.id == b) {
                return Err(format!("intent {} names missing body {b}", i.id).into());
            }
        }
    }
    // What a `fixed` line names must be there, so that a slip of the pen does
    // not leave a value unguarded.
    let used = |id: u64| {
        scene.bodies.iter().any(|b| b.id == id)
            || scene.joints.iter().any(|j| j.id == id)
            || intents.iter().any(|i| i.id == id)
            || scene.views.iter().any(|v| v.id == id)
            || labels.iter().any(|l| l.id == id)
            || lighting.mounts.contains_key(&id)
            || lighting.spots.contains_key(&id)
            || lighting.shelters.contains_key(&id)
            || lighting.mist_volumes.contains_key(&id)
            || lighting.panels.contains_key(&id)
    };
    for (f, n) in fixed.iter().zip(fixed_lines) {
        if used(f.id) || fixed.iter().filter(|g| g.id == f.id).count() > 1 {
            return Err(format!("stable ID {} is used twice", f.id).into());
        }
        for key in &f.keys {
            let (owner, field) = key.split_once('.').unwrap_or((key.as_str(), ""));
            let known = if owner == "world" {
                matches!(
                    field,
                    "gravity"
                        | "substeps"
                        | "contacts"
                        | "impacts"
                        | "joint_inertia"
                        | "ambient"
                        | "sun"
                        | "fog"
                        | "weather"
                        | "mist"
                        | "ground_fog"
                        | "halos"
                        | "clarity"
                        | "particles"
                        | "reflections"
                        | "ripples"
                        | "skylight"
                        | "horizon"
                        | "irradiance"
                        | "focus"
                        | "grade"
                        | "atlas"
                        | "projections"
                        | "decals"
                )
            } else if owner == "sound" {
                sounds.contains_key(field)
            } else if owner == "value" {
                scene.values.contains_key(field)
            } else {
                let fields: &[&str] = match owner.parse::<u64>() {
                    Ok(id) if scene.bodies.iter().any(|b| b.id == id) => &BODY_VALUES,
                    Ok(id) if scene.joints.iter().any(|j| j.id == id) => &JOINT_VALUES,
                    Ok(id) if intents.iter().any(|i| i.id == id) => &INTENT_VALUES,
                    Ok(id) if scene.views.iter().any(|v| v.id == id) => &VIEW_VALUES,
                    Ok(id) if labels.iter().any(|l| l.id == id) => &LABEL_VALUES,
                    Ok(id) if lighting.mounts.contains_key(&id) => crate::mount::FIELDS,
                    Ok(id) if lighting.spots.contains_key(&id) => &SPOT_VALUES,
                    Ok(id) if lighting.shelters.contains_key(&id) => &SHELTER_VALUES,
                    Ok(id) if lighting.mist_volumes.contains_key(&id) => &MIST_VOLUME_VALUES,
                    Ok(id) if lighting.panels.contains_key(&id) => crate::panel::FIELDS,
                    _ => &[],
                };
                (field.is_empty() && !fields.is_empty() && !key.ends_with('.'))
                    || fields.contains(&field)
            };
            if !known {
                return Err(format!(
                    "director's file, line {n}: `{}.fixed` names `{key}`, which is not a value of the world file",
                    f.id
                )
                .into());
            }
        }
    }
    let joint_tolerance = match joint_tolerance {
        Some((value, n)) => positive(value, *n, "world.joint_tolerance")?,
        None => DEFAULT_JOINT_TOLERANCE,
    };
    let (skins, rigs) = crate::skin::bindings(&scene, &models, skins, &fitted_skins)?;
    let mut world = World {
        skins,
        rigs,
        deforms: crate::skin::Deforms::new(),
        scene,
        intents,
        joint_tolerance,
        fixed,
        labels,
        colours,
        lighting,
        roughness,
        models,
        sounds,
    };
    crate::skin::attach(dir, &mut world, deforms)?;
    crate::skin::check_stains(&world)?;
    Ok(world)
}

fn number(word: &str, n: usize) -> Result<f32> {
    match word.parse::<f32>() {
        Ok(v) if v.is_finite() => Ok(v),
        _ => Err(format!("line {n}: bad number `{word}`").into()),
    }
}

fn positive(value: &str, n: usize, what: &str) -> Result<f32> {
    let v = number(value, n)?;
    if v <= 0.0 {
        return Err(format!("line {n}: `{what}` must be greater than 0").into());
    }
    Ok(v)
}

pub(crate) fn vec3(value: &str, n: usize) -> Result<[f32; 3]> {
    let words: Vec<&str> = value.split_whitespace().collect();
    let [x, y, z] = words.as_slice() else {
        return Err(format!("line {n}: expected three numbers, found `{value}`").into());
    };
    Ok([number(x, n)?, number(y, n)?, number(z, n)?])
}

fn parse_intent(id: u64, mut fields: Fields) -> Result<Intent> {
    let Some((head, n)) = fields.remove("intent") else {
        let (field, (_, n)) = fields.first_key_value().unwrap();
        return Err(format!("line {n}: `{id}.{field}` has no matching `{id}.intent`").into());
    };
    let (tolerance, tn) = fields.remove("tolerance").ok_or_else(|| {
        format!("line {n}: intent {id} has no `{id}.tolerance` in the director's file")
    })?;
    let words: Vec<&str> = head.split_whitespace().collect();
    let [kind, body1, body2] = words.as_slice() else {
        return Err(format!("line {n}: expected `{id}.intent kind body body`").into());
    };
    let kind = IntentKind::ALL
        .into_iter()
        .find(|k| k.name() == *kind)
        .ok_or_else(|| format!("line {n}: unknown intent `{kind}`: use hold, plant or touch"))?;
    let body = |w: &str| {
        w.parse::<u64>()
            .map_err(|_| format!("line {n}: bad ID `{w}`"))
    };
    let mut anchor = |name: &str| match fields.remove(name) {
        Some((value, n)) => vec3(value, n),
        None => Ok([0.0; 3]),
    };
    let (anchor1, anchor2) = (anchor("anchor1")?, anchor("anchor2")?);
    let drive = fields
        .remove("drive")
        .map(|(value, line)| {
            value
                .parse::<u64>()
                .map_err(|_| format!("line {line}: bad drive joint ID `{value}`"))
        })
        .transpose()?;
    if let Some((field, (_, n))) = fields.first_key_value() {
        return Err(format!("line {n}: `{id}.{field}` is not a value of an intent").into());
    }
    Ok(Intent {
        id,
        kind,
        drive,
        body1: body(body1)?,
        body2: body(body2)?,
        anchor1,
        anchor2,
        tolerance: positive(tolerance, tn, "tolerance")?,
    })
}
