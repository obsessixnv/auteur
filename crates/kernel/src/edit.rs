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
//! remove 8                                   a body, a joint or a view
//! value turns 3                              a named value that the world has
//! view 50 45 at 3 11 12 target 4 0 0         a new view, or a view replaced
//! outcome won 12                             what the game says has happened
//! ```

use crate::{
    BodyKind, Outcome, Result, Scene, SceneBody, SceneJoint, Shape, View,
    scene::{self, Tokens},
};
use std::fmt::Write as _;

/// New values for a body. `None` leaves a value as it is.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct BodyPatch {
    pub kind: Option<BodyKind>,
    pub shape: Option<Shape>,
    pub collision: Option<bool>,
    pub position: Option<[f32; 3]>,
    pub rotation: Option<[f32; 4]>,
    pub linear_velocity: Option<[f32; 3]>,
    pub angular_velocity: Option<[f32; 3]>,
    /// `Some(None)` stops the body from being driven by the input log.
    pub driven: Option<Option<f32>>,
    /// The player whose input drives the body.
    pub player: Option<u32>,
    pub mass: Option<Option<f32>>,
    pub load: Option<Option<u32>>,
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
            collision: changed(old.collision, new.collision),
            position: changed(old.position, new.position),
            rotation: changed(old.rotation, new.rotation),
            linear_velocity: changed(old.linear_velocity, new.linear_velocity),
            angular_velocity: changed(old.angular_velocity, new.angular_velocity),
            driven: changed(old.driven, new.driven),
            player: changed(old.player, new.player),
            mass: changed(old.mass, new.mass),
            load: changed(old.load, new.load),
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
        set(&mut b.collision, self.collision);
        set(&mut b.position, self.position);
        set(&mut b.rotation, self.rotation);
        set(&mut b.linear_velocity, self.linear_velocity);
        set(&mut b.angular_velocity, self.angular_velocity);
        set(&mut b.driven, self.driven);
        set(&mut b.player, self.player);
        set(&mut b.mass, self.mass);
        set(&mut b.load, self.load);
    }
}

#[derive(Clone, Debug, PartialEq)]
pub enum Edit {
    Gravity([f32; 3]),
    Substeps(crate::Substeps),
    Contacts(crate::ContactMode),
    Impacts(crate::ImpactMode),
    JointInertia(crate::JointInertia),
    /// Adds a body. Its ID must be unused.
    Body(SceneBody),
    /// Changes values of the body with this ID.
    Set(u64, BodyPatch),
    /// Adds a joint, or replaces the joint with the same ID.
    Joint(SceneJoint),
    /// Change a servo goal without touching its gains or moving either body.
    Motor(u64, f32, f32),
    /// Change the relative orientation and rate requested from a ball motor.
    BallMotor(u64, [f32; 4], [f32; 3]),
    /// Removes a body, a joint or a view. A body that a joint names cannot
    /// be removed.
    Remove(u64),
    /// Sets a named value. The world must have a value of that name.
    Value(String, f64),
    /// Gives the world a named value, or with `None` takes it away. This is
    /// what a change to the world file does; a rule can only set.
    Declare(String, Option<f64>),
    /// Adds a view, or replaces the view with the same ID.
    View(View),
    /// Replace or dismiss a rule-declared control.
    Control(String, Option<crate::Control>),
    /// A finite visual event, with no physics counterpart.
    Effect(crate::Effect),
    /// States the outcome.
    Outcome(Outcome),
}

impl Edit {
    /// True for an edit that cannot move or disturb any body: velocities, a
    /// value, a view, the outcome.
    pub fn leaves_bodies_in_place(&self) -> bool {
        match self {
            Edit::Set(_, p) => {
                p.kind.is_none()
                    && p.mass.is_none()
                    && p.load.is_none()
                    && p.player.is_none()
                    && p.shape.is_none()
                    && p.collision.is_none()
                    && p.position.is_none()
                    && p.rotation.is_none()
            }
            Edit::Motor(..)
            | Edit::BallMotor(..)
            | Edit::Value(..)
            | Edit::Declare(..)
            | Edit::View(_)
            | Edit::Effect(_)
            | Edit::Control(..)
            | Edit::Outcome(_) => true,
            _ => false,
        }
    }
}

impl Edit {
    pub fn to_text(&self) -> String {
        match self {
            Edit::Gravity(g) => format!("gravity{}", scene::nums(g)),
            Edit::Substeps(n) => format!("substeps {}", n.count()),
            Edit::Impacts(mode) => format!("impacts {}", mode.word()),
            Edit::JointInertia(mode) => format!("joint_inertia {}", mode.word()),
            Edit::Contacts(mode) => format!("contacts {}", mode.word()),
            Edit::Body(b) => format!("body {}", scene::body_line(b)),
            Edit::BallMotor(id, q, v) => {
                format!("ball_motor {id}{}{}", scene::nums(q), scene::nums(v))
            }
            Edit::Motor(id, angle, speed) => format!("motor {id} {angle} {speed}"),
            Edit::Joint(j) => format!("joint {}", scene::joint_line(j)),
            Edit::Remove(id) => format!("remove {id}"),
            Edit::Value(name, value) => format!("value {name} {value}"),
            Edit::Declare(name, Some(value)) => format!("declare {name} {value}"),
            Edit::Declare(name, None) => format!("undeclare {name}"),
            Edit::Effect(e) => e.line(),
            Edit::Control(name, Some(c)) => c.line(name),
            Edit::Control(name, None) => format!("dismiss {name}"),
            Edit::View(v) => format!("view {}", scene::view_line(v)),
            Edit::Outcome(o) => format!("outcome {}", scene::outcome_line(o)),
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
                if let Some(on) = p.collision {
                    o.push_str(if on {
                        " collision on"
                    } else {
                        " collision off"
                    });
                }
                match p.mass {
                    Some(Some(m)) => write!(o, " mass {m}").unwrap(),
                    Some(None) => o.push_str(" automass"),
                    None => {}
                }
                match p.load {
                    Some(Some(n)) => write!(o, " load {n}").unwrap(),
                    Some(None) => o.push_str(" unload"),
                    None => {}
                }
                match p.driven {
                    Some(Some(s)) => write!(o, " driven{}", scene::nums(&[s])).unwrap(),
                    Some(None) => o.push_str(" undriven"),
                    None => {}
                }
                if let Some(player) = p.player {
                    write!(o, " player {player}").unwrap();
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
            "substeps" => Edit::Substeps(crate::Substeps::parse(&mut t)?),
            "impacts" => Edit::Impacts(crate::ImpactMode::parse(&mut t)?),
            "joint_inertia" => Edit::JointInertia(crate::JointInertia::parse(&mut t)?),
            "contacts" => Edit::Contacts(crate::ContactMode::parse(&mut t)?),
            "body" => Edit::Body(scene::parse_body(&mut t)?),
            "ball_motor" => Edit::BallMotor(t.u64()?, scene::parse_rotation(&mut t)?, t.arr()?),
            "motor" => Edit::Motor(t.u64()?, t.f32()?, t.f32()?),
            "joint" => Edit::Joint(scene::parse_joint(&mut t)?),
            "remove" => Edit::Remove(t.u64()?),
            "value" => Edit::Value(t.name()?.to_string(), t.f64()?),
            "declare" => Edit::Declare(t.name()?.to_string(), Some(t.f64()?)),
            "undeclare" => Edit::Declare(t.name()?.to_string(), None),
            "control" => Edit::Control(t.name()?.to_owned(), Some(crate::Control::parse(&mut t)?)),
            "dismiss" => Edit::Control(t.name()?.to_owned(), None),
            "effect" => Edit::Effect(crate::Effect::parse(&mut t)?),
            "view" => Edit::View(scene::parse_view(&mut t)?),
            "outcome" => Edit::Outcome(scene::parse_outcome(&mut t)?),
            "set" => {
                let id = t.u64()?;
                let mut p = BodyPatch::default();
                while let Some(key) = t.it.next() {
                    match key {
                        "static" | "dynamic" => p.kind = Some(scene::parse_kind(&t, key)?),
                        "box" | "ball" | "capsule" => {
                            p.shape = Some(scene::parse_shape(&mut t, key)?)
                        }
                        "at" => p.position = Some(t.arr()?),
                        "rot" => p.rotation = Some(scene::parse_rotation(&mut t)?),
                        "vel" => p.linear_velocity = Some(t.arr()?),
                        "angvel" => p.angular_velocity = Some(t.arr()?),
                        "driven" => p.driven = Some(Some(t.f32()?)),
                        "undriven" => p.driven = Some(None),
                        "collision" => p.collision = Some(scene::parse_collision(&mut t)?),
                        "mass" => p.mass = Some(Some(t.f32()?)),
                        "automass" => p.mass = Some(None),
                        "load" => p.load = Some(Some(scene::parse_player(&mut t)?)),
                        "unload" => p.load = Some(None),
                        "player" => p.player = Some(scene::parse_player(&mut t)?),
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

// Slots that a reversible transaction can overwrite. The batch also
// records the length of the append-only effects list.
pub(crate) enum Saved<'a> {
    Pose(usize, [f32; 3], [f32; 4]),
    Value(&'a str, f64),
    View(usize, View),
}

impl Scene {
    /// Applies an edit to the scene, or fails and leaves it unchanged.
    pub fn apply(&mut self, edit: &Edit) -> Result<()> {
        self.apply_recording(edit, None)
    }

    // Only batch::stage passes a log and only for reversible edits.
    // Capture the old field here to avoid a second lookup by name or ID.
    pub(crate) fn apply_recording<'a>(
        &mut self,
        edit: &'a Edit,
        before: Option<&mut Vec<Saved<'a>>>,
    ) -> Result<()> {
        let body_at = |s: &Scene, id: u64| s.bodies.binary_search_by_key(&id, |b| b.id);
        let joint_at = |s: &Scene, id: u64| s.joints.binary_search_by_key(&id, |j| j.id);
        let view_at = |s: &Scene, id: u64| s.views.binary_search_by_key(&id, |v| v.id);
        match edit {
            Edit::Gravity(g) => self.gravity = *g,
            Edit::Substeps(n) => self.substeps = *n,
            Edit::Contacts(mode) => self.contacts = *mode,
            Edit::Impacts(mode) => self.impacts = *mode,
            Edit::JointInertia(mode) => self.joint_inertia = *mode,
            Edit::Body(b) => match (body_at(self, b.id), joint_at(self, b.id)) {
                (Err(at), Err(_)) if view_at(self, b.id).is_err() => {
                    self.bodies.insert(at, b.clone())
                }
                _ => return Err(format!("stable ID {} is already used", b.id).into()),
            },
            Edit::Value(name, value) => {
                if !value.is_finite() {
                    return Err(format!("value `{name}` must be a finite number").into());
                }
                match self.values.get_mut(name) {
                    Some(v) => {
                        if let Some(log) = before {
                            log.push(Saved::Value(name, *v));
                        }
                        *v = *value;
                    }
                    None => return Err(format!("the world has no value `{name}`").into()),
                }
            }
            Edit::Declare(name, value) => {
                if !scene::is_name(name) || value.is_some_and(|v| !v.is_finite()) {
                    return Err(format!("`{name}` needs a name and a finite number").into());
                }
                match value {
                    Some(v) => {
                        self.values.insert(name.clone(), *v);
                    }
                    None if self.values.remove(name).is_some() => {}
                    None => return Err(format!("the world has no value `{name}`").into()),
                }
            }
            Edit::Effect(e) => self.emit(*e)?,
            Edit::Control(name, control) => {
                if !scene::is_name(name) {
                    return Err("invalid control name".into());
                }
                if let Some(value) = control {
                    value.validate()?;
                    self.controls.insert(name.clone(), value.clone());
                } else {
                    self.controls.remove(name);
                }
            }
            Edit::View(v) => {
                if body_at(self, v.id).is_ok() || joint_at(self, v.id).is_ok() {
                    return Err(format!("stable ID {} is already used", v.id).into());
                }
                let finite = v.position.iter().chain(&v.target).all(|n| n.is_finite());
                if !finite || v.position == v.target || !(v.fov > 0.0 && v.fov < 180.0) {
                    return Err(format!("view {} is not valid", v.id).into());
                }
                match view_at(self, v.id) {
                    Ok(at) => {
                        let old = std::mem::replace(&mut self.views[at], v.clone());
                        if let Some(log) = before {
                            log.push(Saved::View(at, old));
                        }
                    }
                    Err(at) => self.views.insert(at, v.clone()),
                }
            }
            Edit::Outcome(o) => {
                if !scene::is_name(&o.result) || !o.score.is_finite() {
                    return Err("an outcome is a word and a finite score".into());
                }
                self.outcome = Some(o.clone());
            }
            Edit::Set(id, patch) => match body_at(self, *id) {
                Ok(at) => {
                    let body = &mut self.bodies[at];
                    if let Some(log) = before {
                        log.push(Saved::Pose(at, body.position, body.rotation));
                    }
                    patch.apply_to(body);
                }
                Err(_) => return Err(format!("there is no body {id}").into()),
            },
            Edit::BallMotor(id, q, v) => {
                let at = joint_at(self, *id).map_err(|_| format!("no joint {id}"))?;
                let joint = &mut self.joints[at];
                let mut m = joint
                    .ball_motor
                    .ok_or_else(|| format!("joint {id} has no ball motor"))?;
                m.target = *q;
                m.rate = *v;
                m.check(*id, joint.kind)?;
                joint.ball_motor = Some(m);
            }
            Edit::Motor(id, angle, speed) => {
                let at = joint_at(self, *id).map_err(|_| format!("no joint {id}"))?;
                let joint = &mut self.joints[at];
                let mut m = joint
                    .motor
                    .ok_or_else(|| format!("joint {id} has no motor"))?;
                m.angle = *angle;
                m.speed = *speed;
                m.check(*id, joint.kind)?;
                joint.motor = Some(m);
            }
            Edit::Joint(j) => {
                if body_at(self, j.id).is_ok() || view_at(self, j.id).is_ok() {
                    return Err(format!("stable ID {} is already used", j.id).into());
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
                } else if let Ok(at) = view_at(self, *id) {
                    self.views.remove(at);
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
                    // A later body that reuses the ID starts with a clean surface.
                    self.effects
                        .retain(|e| e.kind != crate::EffectKind::Stain(*id));
                } else {
                    return Err(format!("there is nothing with stable ID {id}").into());
                }
            }
        }
        Ok(())
    }
}
