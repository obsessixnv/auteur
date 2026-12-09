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
//! velocity changes by `input * s` metres per second.
//!
//! Numbers are decimal. Writing uses the shortest decimal that reads back to the
//! same bits, so parse and write round-trip exactly.
//!
//! This is the M1 test format only. The world file format is decided in M2.

use crate::Result;
use std::fmt::Write as _;

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum BodyKind {
    Static,
    Dynamic,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Shape {
    Box([f32; 3]),
    Ball(f32),
}

#[derive(Clone, Debug, PartialEq)]
pub struct SceneBody {
    pub id: u64,
    pub kind: BodyKind,
    pub shape: Shape,
    pub position: [f32; 3],
    pub rotation: [f32; 4],
    pub linear_velocity: [f32; 3],
    pub angular_velocity: [f32; 3],
    pub driven: Option<f32>,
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
}

#[derive(Clone, Debug, PartialEq)]
pub struct Scene {
    pub gravity: [f32; 3],
    /// Sorted by stable ID.
    pub bodies: Vec<SceneBody>,
    /// Sorted by stable ID.
    pub joints: Vec<SceneJoint>,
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
    pub fn load(path: &std::path::Path) -> Result<Self> {
        let text = std::fs::read_to_string(path)
            .map_err(|e| format!("cannot read scene {}: {e}", path.display()))?;
        Self::parse(&text)
    }

    pub fn parse(text: &str) -> Result<Self> {
        let mut scene = Scene {
            gravity: [0.0, -9.81, 0.0],
            bodies: Vec::new(),
            joints: Vec::new(),
        };
        for (n, line) in text.lines().enumerate() {
            let mut t = Tokens::new(line, n + 1);
            let Some(head) = t.it.next() else { continue };
            match head {
                "gravity" => scene.gravity = t.arr()?,
                "body" => scene.bodies.push(parse_body(&mut t)?),
                "joint" => scene.joints.push(parse_joint(&mut t)?),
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
        let mut ids: Vec<u64> = self
            .bodies
            .iter()
            .map(|b| b.id)
            .chain(self.joints.iter().map(|j| j.id))
            .collect();
        ids.sort_unstable();
        if let Some(w) = ids.windows(2).find(|w| w[0] == w[1]) {
            return Err(format!("stable ID {} is used twice", w[0]).into());
        }
        for j in &self.joints {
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
    /// Writes the scene as text that [`Scene::parse`] reads back to an equal value.
    pub fn to_text(&self) -> String {
        let mut o = String::new();
        writeln!(o, "gravity{}", nums(&self.gravity)).unwrap();
        for b in &self.bodies {
            writeln!(o, "body {}", body_line(b)).unwrap();
        }
        for j in &self.joints {
            writeln!(o, "joint {}", joint_line(j)).unwrap();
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
    if let Some(s) = b.driven {
        write!(o, " driven{}", nums(&[s])).unwrap();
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
    format!(
        "{} {name} {} {} anchor1{} anchor2{} {tail}",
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
        w => return Err(t.err(&format!("unknown shape `{w}`"))),
    };
    let positive = match shape {
        Shape::Box(e) => e.iter().all(|v| *v > 0.0),
        Shape::Ball(r) => r > 0.0,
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
    };
    while let Some(key) = t.it.next() {
        match key {
            "at" => body.position = t.arr()?,
            "rot" => body.rotation = parse_rotation(t)?,
            "vel" => body.linear_velocity = t.arr()?,
            "angvel" => body.angular_velocity = t.arr()?,
            "driven" => body.driven = Some(t.f32()?),
            w => return Err(t.err(&format!("unknown body field `{w}`"))),
        }
    }
    Ok(body)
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
    while let Some(key) = t.it.next() {
        match key {
            "anchor1" => anchor1 = t.arr()?,
            "anchor2" => anchor2 = t.arr()?,
            "axis" => axis = t.arr()?,
            "limits" => limits = Some(t.arr()?),
            "swing" => swing = Some(t.arr()?),
            "twist" => twist = Some(t.arr()?),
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
    })
}
