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
//! extents. `rot` is a quaternion `x y z w`. `driven s` marks a body moved by the
//! input log: each tick its velocity changes by `input * s` metres per second.
//!
//! This is the M1 test format only. The world file format is decided in M2.

use crate::Result;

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

#[derive(Clone, Debug)]
pub struct SceneBody {
    pub id: u64,
    pub kind: BodyKind,
    pub shape: Shape,
    pub position: [f32; 3],
    pub rotation: [f32; 4],
    pub driven: Option<f32>,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum SceneJointKind {
    Revolute { axis: [f32; 3], limits: [f32; 2] },
    Spherical { swing: [f32; 2], twist: [f32; 2] },
    Distance { limits: [f32; 2] },
}

#[derive(Clone, Debug)]
pub struct SceneJoint {
    pub id: u64,
    pub body1: u64,
    pub body2: u64,
    pub anchor1: [f32; 3],
    pub anchor2: [f32; 3],
    pub kind: SceneJointKind,
}

#[derive(Clone, Debug)]
pub struct Scene {
    pub gravity: [f32; 3],
    /// Sorted by stable ID.
    pub bodies: Vec<SceneBody>,
    /// Sorted by stable ID.
    pub joints: Vec<SceneJoint>,
}

struct Tokens<'a> {
    it: std::iter::Peekable<std::str::SplitWhitespace<'a>>,
    line: usize,
}

impl<'a> Tokens<'a> {
    fn err(&self, what: &str) -> crate::Error {
        format!("scene line {}: {what}", self.line).into()
    }
    fn word(&mut self) -> Result<&'a str> {
        self.it.next().ok_or_else(|| self.err("line ends early"))
    }
    fn f32(&mut self) -> Result<f32> {
        let w = self.word()?;
        let v: f32 = w.parse().map_err(|_| self.err(&format!("bad number `{w}`")))?;
        if !v.is_finite() {
            return Err(self.err("number is not finite"));
        }
        Ok(v)
    }
    fn u64(&mut self) -> Result<u64> {
        let w = self.word()?;
        w.parse().map_err(|_| self.err(&format!("bad ID `{w}`")))
    }
    fn arr<const N: usize>(&mut self) -> Result<[f32; N]> {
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
            let line = line.split('#').next().unwrap();
            let mut t = Tokens {
                it: line.split_whitespace().peekable(),
                line: n + 1,
            };
            let Some(head) = t.it.next() else { continue };
            match head {
                "gravity" => scene.gravity = t.arr()?,
                "body" => scene.bodies.push(parse_body(&mut t)?),
                "joint" => scene.joints.push(parse_joint(&mut t)?),
                other => return Err(t.err(&format!("unknown item `{other}`"))),
            }
            if let Some(extra) = t.it.next() {
                return Err(t.err(&format!("unexpected `{extra}`")));
            }
        }
        scene.bodies.sort_by_key(|b| b.id);
        scene.joints.sort_by_key(|j| j.id);

        let mut ids: Vec<u64> = scene
            .bodies
            .iter()
            .map(|b| b.id)
            .chain(scene.joints.iter().map(|j| j.id))
            .collect();
        ids.sort_unstable();
        if let Some(w) = ids.windows(2).find(|w| w[0] == w[1]) {
            return Err(format!("scene: stable ID {} is used twice", w[0]).into());
        }
        for j in &scene.joints {
            for b in [j.body1, j.body2] {
                if scene.bodies.binary_search_by_key(&b, |x| x.id).is_err() {
                    return Err(format!("scene: joint {} names missing body {b}", j.id).into());
                }
            }
        }
        Ok(scene)
    }
}

fn parse_body(t: &mut Tokens) -> Result<SceneBody> {
    let id = t.u64()?;
    let kind = match t.word()? {
        "static" => BodyKind::Static,
        "dynamic" => BodyKind::Dynamic,
        w => return Err(t.err(&format!("unknown body kind `{w}`"))),
    };
    let shape = match t.word()? {
        "box" => Shape::Box(t.arr()?),
        "ball" => Shape::Ball(t.f32()?),
        w => return Err(t.err(&format!("unknown shape `{w}`"))),
    };
    let mut body = SceneBody {
        id,
        kind,
        shape,
        position: [0.0; 3],
        rotation: [0.0, 0.0, 0.0, 1.0],
        driven: None,
    };
    while let Some(key) = t.it.next() {
        match key {
            "at" => body.position = t.arr()?,
            "rot" => body.rotation = t.arr()?,
            "driven" => body.driven = Some(t.f32()?),
            w => return Err(t.err(&format!("unknown body field `{w}`"))),
        }
    }
    Ok(body)
}

fn parse_joint(t: &mut Tokens) -> Result<SceneJoint> {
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
