//! Test scene format: text, one item per line.
//!
//! ```text
//! gravity 0 -9.81 0
//! body 1 static  box 40 1 40   at 0 -0.5 0
//! body 2 dynamic box 1 1 1     at 0 0.5 0   rot 0 0 0 1
//! body 3 dynamic ball 0.5      at 0 3 0     driven 0.05
//! joint 4 revolute  2 3  anchor1 0 0.5 0  anchor2 0 -0.5 0  axis 0 0 1  limits -0.5 0.5
//! joint 5 spherical 2 3  anchor1 ..       anchor2 ..        swing -0.5 0.5  twist -0.3 0.3
//! joint 6 distance  2 3  anchor1 ..       anchor2 ..        limits 0.5 1.5
//! ```
//!
//! The first number after `body` or `joint` is the stable ID. Box sizes are full
//! extents. `rot` is a unit quaternion `x y z w`. `vel` and `angvel` are linear and
//! angular velocity. `driven s` marks a body moved by the input log: each tick its
//! velocity changes by `input * s` metres per second, where the input is the
//! actions `x`, `y` and `z` of player 1, or of the player that `player n` names.
//!
//! Numbers are decimal. Writing uses the shortest decimal that reads back to the
//! same bits, so parse and write round-trip exactly.
//!
//! A world can also hold state that is not a body (decision 0012):
//!
//! ```text
//! value turns 3
//! view 50 45 at 3 11 12 target 4 0 0
//! outcome won 12
//! ```
//!
//! A value is a number with a name. A view is a place the world is seen from:
//! its ID, a vertical field of view in degrees, a point, and the point it
//! looks at. The outcome is a word and a score.
//!
//! This is the M1 test format only. The world file format is decided in M2.

use crate::Result;
use std::{collections::BTreeMap, fmt::Write as _};

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum BodyKind {
    Static,
    Dynamic,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Shape {
    Box([f32; 3]),
    Ball(f32),
    /// Along local Y. The length excludes the two hemispheres.
    Capsule {
        radius: f32,
        length: f32,
    },
}

#[derive(Clone, Debug, PartialEq)]
pub struct SceneBody {
    pub id: u64,
    pub kind: BodyKind,
    pub shape: Shape,
    /// Static scenery can keep its shape for display without a collider.
    pub collision: bool,
    pub position: [f32; 3],
    pub rotation: [f32; 4],
    pub linear_velocity: [f32; 3],
    pub angular_velocity: [f32; 3],
    pub driven: Option<f32>,
    /// Kilograms. None keeps the collider's density-based default.
    pub mass: Option<f32>,
    /// Input stream for external test loads in newtons.
    pub load: Option<u32>,
    /// The player whose input drives the body, if it is driven.
    pub player: u32,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum SceneJointKind {
    Revolute { axis: [f32; 3], limits: [f32; 2] },
    Spherical { swing: [f32; 2], twist: [f32; 2] },
    Distance { limits: [f32; 2] },
}

#[derive(Clone, Debug, PartialEq)]
pub struct SceneJoint {
    pub id: u64,
    pub body1: u64,
    pub body2: u64,
    pub anchor1: [f32; 3],
    pub anchor2: [f32; 3],
    pub kind: SceneJointKind,
    pub motor: Option<crate::Motor>,
    pub ball_motor: Option<crate::BallMotor>,
}

/// A place the world is seen from. The simulation does not use it.
#[derive(Clone, Debug, PartialEq)]
pub struct View {
    pub id: u64,
    pub position: [f32; 3],
    pub target: [f32; 3],
    /// Vertical field of view, in degrees.
    pub fov: f32,
}

/// What a game says has happened: a word such as `won` and a score.
#[derive(Clone, Debug, PartialEq)]
pub struct Outcome {
    pub result: String,
    pub score: f64,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Scene {
    pub gravity: [f32; 3],
    pub substeps: crate::Substeps,
    pub contacts: crate::ContactMode,
    pub impacts: crate::ImpactMode,
    pub joint_inertia: crate::JointInertia,
    /// Sorted by stable ID.
    pub bodies: Vec<SceneBody>,
    /// Sorted by stable ID.
    pub joints: Vec<SceneJoint>,
    /// Named numbers: state of the world that is not a body.
    pub values: BTreeMap<String, f64>,
    /// A rule recreates the visible controls each tick.
    pub controls: BTreeMap<String, crate::Control>,
    /// Visible bursts and their launch ticks, oldest first.
    pub effects: Vec<crate::Effect>,
    /// Sorted by stable ID.
    pub views: Vec<View>,
    pub outcome: Option<Outcome>,
}

impl Default for Scene {
    /// An empty world with the gravity of the earth.
    fn default() -> Self {
        Scene {
            gravity: [0.0, -9.81, 0.0],
            substeps: crate::Substeps::default(),
            contacts: crate::ContactMode::default(),
            impacts: crate::ImpactMode::default(),
            joint_inertia: crate::JointInertia::default(),
            bodies: Vec::new(),
            joints: Vec::new(),
            values: BTreeMap::new(),
            controls: BTreeMap::new(),
            effects: Vec::new(),
            views: Vec::new(),
            outcome: None,
        }
    }
}

/// A name of a value or the word of an outcome: lower-case letters, digits
/// and `_`, not starting with a digit.
pub fn is_name(word: &str) -> bool {
    let mut chars = word.chars();
    chars
        .next()
        .is_some_and(|c| c.is_ascii_lowercase() || c == '_')
        && chars.all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == '_')
}

pub(crate) struct Tokens<'a> {
    pub(crate) it: std::str::SplitWhitespace<'a>,
    line: usize,
}

impl<'a> Tokens<'a> {
    /// Tokens of one line. Text after `#` is a comment.
    pub(crate) fn new(line: &'a str, number: usize) -> Self {
        Tokens {
            it: line.split('#').next().unwrap().split_whitespace(),
            line: number,
        }
    }
    pub(crate) fn err(&self, what: &str) -> crate::Error {
        format!("line {}: {what}", self.line).into()
    }
    /// Fails if the line has tokens left.
    pub(crate) fn end(&mut self) -> Result<()> {
        match self.it.next() {
            Some(extra) => Err(self.err(&format!("unexpected `{extra}`"))),
            None => Ok(()),
        }
    }
    pub(crate) fn word(&mut self) -> Result<&'a str> {
        self.it.next().ok_or_else(|| self.err("line ends early"))
    }
    pub(crate) fn f32(&mut self) -> Result<f32> {
        let w = self.word()?;
        let v: f32 = w
            .parse()
            .map_err(|_| self.err(&format!("bad number `{w}`")))?;
        if !v.is_finite() {
            return Err(self.err("number is not finite"));
        }
        Ok(v)
    }
    pub(crate) fn f64(&mut self) -> Result<f64> {
        let w = self.word()?;
        let v: f64 = w
            .parse()
            .map_err(|_| self.err(&format!("bad number `{w}`")))?;
        if !v.is_finite() {
            return Err(self.err("number is not finite"));
        }
        Ok(v)
    }
    pub(crate) fn name(&mut self) -> Result<&'a str> {
        let w = self.word()?;
        if !is_name(w) {
            return Err(self.err(&format!(
                "`{w}` is not a name: use lower-case letters, digits and `_`"
            )));
        }
        Ok(w)
    }
    pub(crate) fn u64(&mut self) -> Result<u64> {
        let w = self.word()?;
        w.parse().map_err(|_| self.err(&format!("bad ID `{w}`")))
    }
    pub(crate) fn arr<const N: usize>(&mut self) -> Result<[f32; N]> {
        let mut a = [0.0; N];
        for v in &mut a {
            *v = self.f32()?;
        }
        Ok(a)
    }
}

impl Scene {
    pub fn typing(&self, player: u32) -> bool {
        self.controls
            .values()
            .any(|c| c.player == player && c.text.is_some() && c.active)
    }

    pub fn load(path: &std::path::Path) -> Result<Self> {
        let text = std::fs::read_to_string(path)
            .map_err(|e| format!("cannot read scene {}: {e}", path.display()))?;
        Self::parse(&text)
    }

    /// A standalone scene starts at tick zero, before any rules have run.
    pub fn parse(text: &str) -> Result<Self> {
        let scene = Self::parse_at(text, 0)?;
        if !scene.effects.is_empty() {
            return Err("a standalone scene cannot contain an effect launch".into());
        }
        Ok(scene)
    }

    /// The clock travels beside the scene in snapshots and host messages.
    /// A cold fork can include an edit applied just before the next step.
    pub fn parse_at(text: &str, tick: u64) -> Result<Self> {
        let mut scene = Scene::default();
        let mut contacts_declared = false;
        let mut impacts_declared = false;
        let mut joint_inertia_declared = false;
        for (n, line) in text.lines().enumerate() {
            let mut t = Tokens::new(line, n + 1);
            let Some(head) = t.it.next() else { continue };
            match head {
                "gravity" => scene.gravity = t.arr()?,
                "substeps" => scene.substeps = crate::Substeps::parse(&mut t)?,
                "impacts" => {
                    if impacts_declared {
                        return Err(t.err("impacts given twice"));
                    }
                    scene.impacts = crate::ImpactMode::parse(&mut t)?;
                    impacts_declared = true;
                }
                "joint_inertia" => {
                    if joint_inertia_declared {
                        return Err(t.err("joint_inertia given twice"));
                    }
                    scene.joint_inertia = crate::JointInertia::parse(&mut t)?;
                    joint_inertia_declared = true;
                }
                "contacts" => {
                    // A scene has one initial mode. Ordered edits to it in a
                    // snapshot's replay timeline are parsed independently.
                    if contacts_declared {
                        return Err(t.err("contacts given twice"));
                    }
                    scene.contacts = crate::ContactMode::parse(&mut t)?;
                    contacts_declared = true;
                }
                "body" => scene.bodies.push(parse_body(&mut t)?),
                "joint" => scene.joints.push(parse_joint(&mut t)?),
                "value" => {
                    let name = t.name()?;
                    if scene.values.insert(name.to_string(), t.f64()?).is_some() {
                        return Err(t.err(&format!("value `{name}` is given twice")));
                    }
                }
                "effect" => {
                    let event = crate::Effect::parse(&mut t)?;
                    if event.tick > tick {
                        return Err(t.err("effect launch is in the future"));
                    }
                    if tick - event.tick > event.kind.ticks() {
                        return Err(t.err("effect has already expired"));
                    }
                    scene.emit(event)?;
                }
                "control" => {
                    let name = t.name()?.to_string();
                    if scene
                        .controls
                        .insert(name, crate::Control::parse(&mut t)?)
                        .is_some()
                    {
                        return Err(t.err("duplicate control name"));
                    }
                }
                "view" => scene.views.push(parse_view(&mut t)?),
                "outcome" => scene.outcome = Some(parse_outcome(&mut t)?),
                other => return Err(t.err(&format!("unknown item `{other}`"))),
            }
            t.end()?;
        }
        scene.validate()?;
        Ok(scene)
    }

    /// Sorts bodies and joints by stable ID and checks that every ID is used
    /// once and every joint names two bodies that exist, not both static.
    pub fn validate(&mut self) -> Result<()> {
        self.bodies.sort_by_key(|b| b.id);
        self.joints.sort_by_key(|j| j.id);
        self.views.sort_by_key(|v| v.id);
        let mut ids: Vec<u64> = self
            .bodies
            .iter()
            .map(|b| b.id)
            .chain(self.joints.iter().map(|j| j.id))
            .chain(self.views.iter().map(|v| v.id))
            .collect();
        ids.sort_unstable();
        if let Some(w) = ids.windows(2).find(|w| w[0] == w[1]) {
            return Err(format!("stable ID {} is used twice", w[0]).into());
        }
        for b in &self.bodies {
            if !b.collision && b.kind != BodyKind::Static {
                return Err(format!("body {}: collision off requires a static body", b.id).into());
            }
            if b.mass.is_some_and(|m| !m.is_finite() || m <= 0.) || b.load == Some(0) {
                return Err(format!("body {}: mass and load stream must be positive", b.id).into());
            }
        }
        for j in &self.joints {
            if let Some(m) = j.ball_motor {
                m.check(j.id, j.kind)?;
            }
            if let Some(m) = j.motor {
                m.check(j.id, j.kind)?;
            }
            for b in [j.body1, j.body2] {
                if self.bodies.binary_search_by_key(&b, |x| x.id).is_err() {
                    return Err(format!("joint {} names missing body {b}", j.id).into());
                }
            }
            // The solver cannot place a joint that no body can move for.
            let fixed = |id: u64| {
                let at = self.bodies.binary_search_by_key(&id, |x| x.id).unwrap();
                self.bodies[at].kind == BodyKind::Static
            };
            if fixed(j.body1) && fixed(j.body2) {
                return Err(format!("joint {} joins two static bodies", j.id).into());
            }
        }
        Ok(())
    }
}

pub(crate) fn nums(vs: &[f32]) -> String {
    let mut s = String::new();
    for v in vs {
        write!(s, " {v}").unwrap();
    }
    s
}

impl Scene {
    /// Round trip a live scene with [`Scene::parse_at`] and its tick.
    pub fn to_text(&self) -> String {
        let mut o = String::new();
        writeln!(o, "gravity{}", nums(&self.gravity)).unwrap();
        if self.substeps != crate::Substeps::default() {
            writeln!(o, "substeps {}", self.substeps.count()).unwrap();
        }
        if self.impacts != crate::ImpactMode::default() {
            writeln!(o, "impacts {}", self.impacts.word()).unwrap();
        }
        if self.joint_inertia != crate::JointInertia::default() {
            writeln!(o, "joint_inertia {}", self.joint_inertia.word()).unwrap();
        }
        if self.contacts != crate::ContactMode::default() {
            writeln!(o, "contacts {}", self.contacts.word()).unwrap();
        }
        for b in &self.bodies {
            writeln!(o, "body {}", body_line(b)).unwrap();
        }
        for j in &self.joints {
            writeln!(o, "joint {}", joint_line(j)).unwrap();
        }
        for (name, value) in &self.values {
            writeln!(o, "value {name} {value}").unwrap();
        }
        for (name, control) in &self.controls {
            writeln!(o, "{}", control.line(name)).unwrap();
        }
        for effect in &self.effects {
            writeln!(o, "{}", effect.line()).unwrap();
        }
        for v in &self.views {
            writeln!(o, "view {}", view_line(v)).unwrap();
        }
        if let Some(outcome) = &self.outcome {
            writeln!(o, "outcome {}", outcome_line(outcome)).unwrap();
        }
        o
    }
}

pub(crate) fn kind_word(kind: BodyKind) -> &'static str {
    match kind {
        BodyKind::Static => "static",
        BodyKind::Dynamic => "dynamic",
    }
}

pub(crate) fn shape_words(shape: Shape) -> String {
    match shape {
        Shape::Box(e) => format!("box{}", nums(&e)),
        Shape::Ball(r) => format!("ball{}", nums(&[r])),
        Shape::Capsule { radius, length } => format!("capsule{}", nums(&[radius, length])),
    }
}

/// A body as the text after the word `body`.
pub(crate) fn body_line(b: &SceneBody) -> String {
    let mut o = format!(
        "{} {} {} at{} rot{} vel{} angvel{}",
        b.id,
        kind_word(b.kind),
        shape_words(b.shape),
        nums(&b.position),
        nums(&b.rotation),
        nums(&b.linear_velocity),
        nums(&b.angular_velocity)
    );
    if !b.collision {
        o.push_str(" collision off");
    }
    if let Some(m) = b.mass {
        write!(o, " mass {m}").unwrap();
    }
    if let Some(id) = b.load {
        write!(o, " load {id}").unwrap();
    }
    if let Some(s) = b.driven {
        write!(o, " driven{}", nums(&[s])).unwrap();
    }
    if b.player != 1 {
        write!(o, " player {}", b.player).unwrap();
    }
    o
}

/// A joint as the text after the word `joint`.
pub(crate) fn joint_line(j: &SceneJoint) -> String {
    let (name, tail) = match j.kind {
        SceneJointKind::Revolute { axis, limits } => (
            "revolute",
            format!("axis{} limits{}", nums(&axis), nums(&limits)),
        ),
        SceneJointKind::Spherical { swing, twist } => (
            "spherical",
            format!("swing{} twist{}", nums(&swing), nums(&twist)),
        ),
        SceneJointKind::Distance { limits } => ("distance", format!("limits{}", nums(&limits))),
    };
    let motor = j
        .motor
        .map(|m| format!(" motor{}", nums(&m.fields())))
        .or_else(|| {
            j.ball_motor
                .map(|m| format!(" ball_motor{}", nums(&m.fields())))
        })
        .unwrap_or_default();
    format!(
        "{} {name} {} {} anchor1{} anchor2{} {tail}{motor}",
        j.id,
        j.body1,
        j.body2,
        nums(&j.anchor1),
        nums(&j.anchor2)
    )
}

pub(crate) fn parse_kind(t: &Tokens, w: &str) -> Result<BodyKind> {
    match w {
        "static" => Ok(BodyKind::Static),
        "dynamic" => Ok(BodyKind::Dynamic),
        w => Err(t.err(&format!("unknown body kind `{w}`"))),
    }
}

pub(crate) fn parse_shape(t: &mut Tokens, w: &str) -> Result<Shape> {
    let shape = match w {
        "box" => Shape::Box(t.arr()?),
        "ball" => Shape::Ball(t.f32()?),
        "capsule" => Shape::Capsule {
            radius: t.f32()?,
            length: t.f32()?,
        },
        w => return Err(t.err(&format!("unknown shape `{w}`"))),
    };
    let positive = match shape {
        Shape::Box(e) => e.iter().all(|v| *v > 0.0),
        Shape::Ball(r) => r > 0.0,
        Shape::Capsule { radius, length } => radius > 0.0 && length > 0.0,
    };
    if !positive {
        return Err(t.err("shape sizes must be greater than 0"));
    }
    Ok(shape)
}

/// Reads a unit quaternion. The kernel uses the value as written, so it must
/// already be unit length.
pub(crate) fn parse_rotation(t: &mut Tokens) -> Result<[f32; 4]> {
    let r: [f32; 4] = t.arr()?;
    let len2: f32 = r.iter().map(|v| v * v).sum();
    if (len2 - 1.0).abs() > 1e-4 {
        return Err(t.err("rotation is not a unit quaternion"));
    }
    Ok(r)
}

pub(crate) fn parse_body(t: &mut Tokens) -> Result<SceneBody> {
    let id = t.u64()?;
    let w = t.word()?;
    let kind = parse_kind(t, w)?;
    let w = t.word()?;
    let shape = parse_shape(t, w)?;
    let mut body = SceneBody {
        id,
        kind,
        shape,
        position: [0.0; 3],
        rotation: [0.0, 0.0, 0.0, 1.0],
        linear_velocity: [0.0; 3],
        angular_velocity: [0.0; 3],
        driven: None,
        load: None,
        mass: None,
        collision: true,
        player: 1,
    };
    while let Some(key) = t.it.next() {
        match key {
            "at" => body.position = t.arr()?,
            "rot" => body.rotation = parse_rotation(t)?,
            "vel" => body.linear_velocity = t.arr()?,
            "angvel" => body.angular_velocity = t.arr()?,
            "collision" => body.collision = parse_collision(t)?,
            "mass" => body.mass = Some(t.f32()?),
            "load" => body.load = Some(parse_player(t)?),
            "driven" => body.driven = Some(t.f32()?),
            "player" => body.player = parse_player(t)?,
            w => return Err(t.err(&format!("unknown body field `{w}`"))),
        }
    }
    Ok(body)
}

pub(crate) fn parse_collision(t: &mut Tokens) -> Result<bool> {
    match t.word()? {
        "on" => Ok(true),
        "off" => Ok(false),
        _ => Err(t.err("collision must be on or off")),
    }
}

pub(crate) fn parse_player(t: &mut Tokens) -> Result<u32> {
    match t.word()?.parse::<u32>() {
        Ok(p) if p > 0 => Ok(p),
        _ => Err(t.err("players are numbered from 1")),
    }
}

pub(crate) fn parse_joint(t: &mut Tokens) -> Result<SceneJoint> {
    let id = t.u64()?;
    let kind_word = t.word()?;
    let body1 = t.u64()?;
    let body2 = t.u64()?;
    let (mut anchor1, mut anchor2) = ([0.0; 3], [0.0; 3]);
    let mut axis = [0.0, 0.0, 1.0];
    let mut limits = None;
    let mut swing = None;
    let mut twist = None;
    let mut motor = None;
    let mut ball_motor = None;
    while let Some(key) = t.it.next() {
        match key {
            "anchor1" => anchor1 = t.arr()?,
            "anchor2" => anchor2 = t.arr()?,
            "axis" => axis = t.arr()?,
            "limits" => limits = Some(t.arr()?),
            "swing" => swing = Some(t.arr()?),
            "twist" => twist = Some(t.arr()?),
            "ball_motor" => ball_motor = Some(crate::BallMotor::from(t.arr::<10>()?)),
            "motor" => motor = Some(crate::Motor::from(t.arr::<5>()?)),
            w => return Err(t.err(&format!("unknown joint field `{w}`"))),
        }
    }
    let need = |v: Option<[f32; 2]>, name: &str| {
        v.ok_or_else(|| t.err(&format!("{kind_word} joint needs `{name} min max`")))
    };
    let kind = match kind_word {
        "revolute" => SceneJointKind::Revolute {
            axis,
            limits: need(limits, "limits")?,
        },
        "spherical" => SceneJointKind::Spherical {
            swing: need(swing, "swing")?,
            twist: need(twist, "twist")?,
        },
        "distance" => SceneJointKind::Distance {
            limits: need(limits, "limits")?,
        },
        w => return Err(t.err(&format!("unknown joint kind `{w}`"))),
    };
    Ok(SceneJoint {
        id,
        body1,
        body2,
        anchor1,
        anchor2,
        kind,
        motor,
        ball_motor,
    })
}

/// A view as the text after the word `view`.
pub(crate) fn view_line(v: &View) -> String {
    format!(
        "{} {} at{} target{}",
        v.id,
        v.fov,
        nums(&v.position),
        nums(&v.target)
    )
}

pub(crate) fn outcome_line(o: &Outcome) -> String {
    format!("{} {}", o.result, o.score)
}

pub(crate) fn parse_view(t: &mut Tokens) -> Result<View> {
    let id = t.u64()?;
    let fov = t.f32()?;
    let (mut position, mut target) = (None, None);
    while let Some(key) = t.it.next() {
        match key {
            "at" => position = Some(t.arr()?),
            "target" => target = Some(t.arr()?),
            w => return Err(t.err(&format!("unknown view field `{w}`"))),
        }
    }
    let (Some(position), Some(target)) = (position, target) else {
        return Err(t.err(&format!("view {id} needs `at x y z` and `target x y z`")));
    };
    if !(fov > 0.0 && fov < 180.0) {
        return Err(t.err(&format!(
            "view {id}: the field of view is in degrees, more than 0 and less than 180"
        )));
    }
    if position == target {
        return Err(t.err(&format!("view {id} looks from and at the same point")));
    }
    Ok(View {
        id,
        position,
        target,
        fov,
    })
}

pub(crate) fn parse_outcome(t: &mut Tokens) -> Result<Outcome> {
    Ok(Outcome {
        result: t.name()?.to_string(),
        score: t.f64()?,
    })
}
