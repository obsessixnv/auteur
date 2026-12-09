//! Edit: one change to a world that is already running.
//!
//! An edit changes only the values it names. A body that has its shape changed
//! keeps the position it has reached; a body that has its position changed is
//! moved there. Edits are part of a world's history: a snapshot records them
//! next to the inputs, so a replay applies each one at the tick it happened.
//!
//! As text, an edit is one line in the words of the scene format:
//!
//! ```text
//! gravity 0 -1.62 0
//! body 7 dynamic box 1 1 1 at 0 5 0          a new body
//! set 7 at 0 9 0 ball 0.5 undriven           some values of a body
//! joint 8 distance 2 7 limits 0.5 1.5        a new joint, or a joint replaced
//! remove 8                                   a body or a joint
//! ```

use crate::{
    BodyKind, Result, Scene, SceneBody, SceneJoint, Shape,
    scene::{self, Tokens},
};
use std::fmt::Write as _;

/// New values for a body. `None` leaves a value as it is.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct BodyPatch {
    pub kind: Option<BodyKind>,
    pub shape: Option<Shape>,
    pub position: Option<[f32; 3]>,
    pub rotation: Option<[f32; 4]>,
    pub linear_velocity: Option<[f32; 3]>,
    pub angular_velocity: Option<[f32; 3]>,
    /// `Some(None)` stops the body from being driven by the input log.
    pub driven: Option<Option<f32>>,
}

impl BodyPatch {
    pub fn is_empty(&self) -> bool {
        *self == Self::default()
    }

    /// The patch that turns `old` into `new`. Both must be the same body.
    pub fn between(old: &SceneBody, new: &SceneBody) -> Self {
        fn changed<T: PartialEq + Copy>(old: T, new: T) -> Option<T> {
            (old != new).then_some(new)
        }
        Self {
            kind: changed(old.kind, new.kind),
            shape: changed(old.shape, new.shape),
            position: changed(old.position, new.position),
            rotation: changed(old.rotation, new.rotation),
            linear_velocity: changed(old.linear_velocity, new.linear_velocity),
            angular_velocity: changed(old.angular_velocity, new.angular_velocity),
            driven: changed(old.driven, new.driven),
        }
    }

    fn apply_to(&self, b: &mut SceneBody) {
        fn set<T: Copy>(to: &mut T, v: Option<T>) {
            if let Some(v) = v {
                *to = v;
            }
        }
        set(&mut b.kind, self.kind);
        set(&mut b.shape, self.shape);
        set(&mut b.position, self.position);
        set(&mut b.rotation, self.rotation);
        set(&mut b.linear_velocity, self.linear_velocity);
        set(&mut b.angular_velocity, self.angular_velocity);
        set(&mut b.driven, self.driven);
    }
}

#[derive(Clone, Debug, PartialEq)]
pub enum Edit {
    Gravity([f32; 3]),
    /// Adds a body. Its ID must be unused.
    Body(SceneBody),
    /// Changes values of the body with this ID.
    Set(u64, BodyPatch),
    /// Adds a joint, or replaces the joint with the same ID.
    Joint(SceneJoint),
    /// Removes a body or a joint. A body that a joint names cannot be removed.
    Remove(u64),
}

impl Edit {
    pub fn to_text(&self) -> String {
        match self {
            Edit::Gravity(g) => format!("gravity{}", scene::nums(g)),
            Edit::Body(b) => format!("body {}", scene::body_line(b)),
            Edit::Joint(j) => format!("joint {}", scene::joint_line(j)),
            Edit::Remove(id) => format!("remove {id}"),
            Edit::Set(id, p) => {
                let mut o = format!("set {id}");
                if let Some(k) = p.kind {
                    write!(o, " {}", scene::kind_word(k)).unwrap();
                }
                if let Some(s) = p.shape {
                    write!(o, " {}", scene::shape_words(s)).unwrap();
                }
                let vectors: [(&str, Option<&[f32]>); 4] = [
                    ("at", p.position.as_ref().map(|v| &v[..])),
                    ("rot", p.rotation.as_ref().map(|v| &v[..])),
                    ("vel", p.linear_velocity.as_ref().map(|v| &v[..])),
                    ("angvel", p.angular_velocity.as_ref().map(|v| &v[..])),
                ];
                for (name, v) in vectors {
                    if let Some(v) = v {
                        write!(o, " {name}{}", scene::nums(v)).unwrap();
                    }
                }
                match p.driven {
                    Some(Some(s)) => write!(o, " driven{}", scene::nums(&[s])).unwrap(),
                    Some(None) => o.push_str(" undriven"),
                    None => {}
                }
                o
            }
        }
    }

    /// Reads one edit. `line_number` is only used in error messages.
    pub fn parse(line: &str, line_number: usize) -> Result<Self> {
        let mut t = Tokens::new(line, line_number);
        let edit = match t.word()? {
            "gravity" => Edit::Gravity(t.arr()?),
            "body" => Edit::Body(scene::parse_body(&mut t)?),
            "joint" => Edit::Joint(scene::parse_joint(&mut t)?),
            "remove" => Edit::Remove(t.u64()?),
            "set" => {
                let id = t.u64()?;
                let mut p = BodyPatch::default();
                while let Some(key) = t.it.next() {
                    match key {
                        "static" | "dynamic" => p.kind = Some(scene::parse_kind(&t, key)?),
                        "box" | "ball" => p.shape = Some(scene::parse_shape(&mut t, key)?),
                        "at" => p.position = Some(t.arr()?),
                        "rot" => p.rotation = Some(scene::parse_rotation(&mut t)?),
                        "vel" => p.linear_velocity = Some(t.arr()?),
                        "angvel" => p.angular_velocity = Some(t.arr()?),
                        "driven" => p.driven = Some(Some(t.f32()?)),
                        "undriven" => p.driven = Some(None),
                        w => return Err(t.err(&format!("unknown body field `{w}`"))),
                    }
                }
                Edit::Set(id, p)
            }
            w => return Err(t.err(&format!("unknown edit `{w}`"))),
        };
        t.end()?;
        Ok(edit)
    }
}

impl Scene {
    /// Applies an edit to the scene, or fails and leaves it unchanged.
    pub fn apply(&mut self, edit: &Edit) -> Result<()> {
        let body_at = |s: &Scene, id: u64| s.bodies.binary_search_by_key(&id, |b| b.id);
        let joint_at = |s: &Scene, id: u64| s.joints.binary_search_by_key(&id, |j| j.id);
        match edit {
            Edit::Gravity(g) => self.gravity = *g,
            Edit::Body(b) => match (body_at(self, b.id), joint_at(self, b.id)) {
                (Err(at), Err(_)) => self.bodies.insert(at, b.clone()),
                _ => return Err(format!("stable ID {} is already used", b.id).into()),
            },
            Edit::Set(id, patch) => match body_at(self, *id) {
                Ok(at) => patch.apply_to(&mut self.bodies[at]),
                Err(_) => return Err(format!("there is no body {id}").into()),
            },
            Edit::Joint(j) => {
                if body_at(self, j.id).is_ok() {
                    return Err(format!("stable ID {} is already used by a body", j.id).into());
                }
                for b in [j.body1, j.body2] {
                    if body_at(self, b).is_err() {
                        return Err(format!("joint {} names missing body {b}", j.id).into());
                    }
                }
                match joint_at(self, j.id) {
                    Ok(at) => self.joints[at] = j.clone(),
                    Err(at) => self.joints.insert(at, j.clone()),
                }
            }
            Edit::Remove(id) => {
                if let Ok(at) = joint_at(self, *id) {
                    self.joints.remove(at);
                } else if let Ok(at) = body_at(self, *id) {
                    if let Some(j) = self
                        .joints
                        .iter()
                        .find(|j| j.body1 == *id || j.body2 == *id)
                    {
                        return Err(format!(
                            "body {id} cannot be removed: joint {} names it",
                            j.id
                        )
                        .into());
                    }
                    self.bodies.remove(at);
                } else {
                    return Err(format!("there is nothing with stable ID {id}").into());
                }
            }
        }
        Ok(())
    }
}
