//! Judges: code that measures a world and returns numbers with pass or fail.
//!
//! A judge never changes the world and never decides what to do about a
//! result. It reads the bodies of one tick and gives one number per thing it
//! watches. A [`Watch`] keeps the worst number over a run of ticks and
//! compares it with the tolerance that the world file states.
//!
//! The first four judges:
//!
//! | Judge | Watches | Number | Tolerance |
//! | --- | --- | --- | --- |
//! | `contact_distance` | each `hold` intent | distance between the two anchor points, m | the intent's |
//! | `foot_sliding` | each `plant` intent | how fast the anchor point moves over the other body while the two touch, from its positions at two ticks, m/s | the intent's |
//! | `mesh_gaps` | each `touch` intent | distance between the two surfaces, m | the intent's |
//! | `joint_limits` | each joint | how far past its limits the joint is, rad or m | `world.joint_tolerance` |

pub mod look;
mod math;
pub mod physics;

use kernel::{BodyState, Kernel, SceneJoint, SceneJointKind};
use math::*;
use std::collections::BTreeMap;
use store::{Intent, IntentKind, World};

/// Two bodies closer than this count as touching, for `foot_sliding`. Metres.
pub const TOUCHING: f32 = 0.01;

/// One number from one judge at one tick.
#[derive(Clone, Debug, PartialEq)]
pub struct Measure {
    pub judge: &'static str,
    /// Stable ID of the intent or joint that was measured.
    pub subject: u64,
    /// `None` if there was nothing to measure at this tick. A `plant` always
    /// is `None` here: [`Watch`] measures it over two ticks.
    pub value: Option<f32>,
    pub unit: &'static str,
    pub tolerance: f32,
}

fn body(bodies: &[BodyState], id: u64) -> &BodyState {
    let at = bodies.binary_search_by_key(&id, |b| b.id);
    &bodies[at.expect("the caller has checked that the body is there")]
}

/// Are both bodies of an intent in the world? A rule can remove a body.
fn both(bodies: &[BodyState], i: &Intent) -> bool {
    let there = |id: u64| bodies.binary_search_by_key(&id, |b| b.id).is_ok();
    there(i.body1) && there(i.body2)
}

/// A point given in a body's frame, in the world.
fn point(b: &BodyState, anchor: V3) -> V3 {
    add(b.position, rotate(b.rotation, anchor))
}

/// A point of the world, in a body's frame.
fn local(b: &BodyState, p: V3) -> V3 {
    unrotate(b.rotation, sub(p, b.position))
}

/// Where the anchor of a `plant` intent is on the second body, in that body's
/// frame, if the two bodies touch. `None` if they do not.
fn planted_at(kernel: &mut Kernel, bodies: &[BodyState], i: &Intent) -> Option<V3> {
    if !both(bodies, i) {
        return None;
    }
    let touching = kernel.gap(i.body1, i.body2).is_some_and(|g| g <= TOUCHING);
    let (b1, b2) = (body(bodies, i.body1), body(bodies, i.body2));
    touching.then(|| local(b2, point(b1, i.anchor1)))
}

fn past_limits(value: f32, limits: [f32; 2]) -> f32 {
    (limits[0] - value).max(value - limits[1]).max(0.0)
}

/// How far a joint is past its limits: radians for angles, metres for
/// distances. The angles are defined as the solver defines them.
fn joint_excess(j: &SceneJoint, b1: &BodyState, b2: &BodyState) -> (f32, &'static str) {
    match j.kind {
        SceneJointKind::Distance { limits } => {
            let d = length(sub(point(b2, j.anchor2), point(b1, j.anchor1)));
            (past_limits(d, limits), "m")
        }
        SceneJointKind::Revolute { axis, limits } => {
            let side = orthonormal(axis);
            let angle = angle_about(
                rotate(b1.rotation, axis),
                rotate(b1.rotation, side),
                rotate(b2.rotation, side),
            );
            (past_limits(angle, limits), "rad")
        }
        SceneJointKind::Spherical { swing, twist } => {
            // The solver's spherical joint twists about the Y axis.
            let twist_axis = [0.0, 1.0, 0.0];
            let side = orthonormal(twist_axis);
            let (a1, a2) = (rotate(b1.rotation, side), rotate(b2.rotation, side));
            let swing_excess = match unit(cross(a1, a2)) {
                Some(n) => past_limits(angle_about(n, a1, a2), swing),
                None => 0.0,
            };
            let (t1, t2) = (
                rotate(b1.rotation, twist_axis),
                rotate(b2.rotation, twist_axis),
            );
            let flat = |n: V3, t: V3| unit(sub(t, scale(n, dot(n, t))));
            let twist_excess = match unit(add(a1, a2)) {
                Some(n) => match (flat(n, t1), flat(n, t2)) {
                    (Some(n1), Some(n2)) => past_limits(angle_about(n, n1, n2), twist),
                    _ => 0.0,
                },
                None => 0.0,
            };
            (swing_excess.max(twist_excess), "rad")
        }
    }
}

fn measure_intent(kernel: &mut Kernel, bodies: &[BodyState], i: &Intent) -> Measure {
    // With a body gone there is nothing to measure: no evidence.
    let there = both(bodies, i);
    let (judge, value, unit) = match i.kind {
        IntentKind::Hold => {
            let d = there.then(|| {
                let (b1, b2) = (body(bodies, i.body1), body(bodies, i.body2));
                length(sub(point(b1, i.anchor1), point(b2, i.anchor2)))
            });
            ("contact_distance", d, "m")
        }
        IntentKind::Touch => ("mesh_gaps", kernel.gap(i.body1, i.body2), "m"),
        // Sliding is motion, and motion is a change of position between two
        // ticks. One tick alone gives no number: [`Watch`] fills it in.
        IntentKind::Plant => ("foot_sliding", None, "m/s"),
    };
    Measure {
        judge,
        subject: i.id,
        value,
        unit,
        tolerance: i.tolerance,
    }
}

/// Every judge's numbers for the world as it is at this tick, in the order
/// of the stable IDs of what they measure.
pub fn measure(kernel: &mut Kernel, world: &World) -> Vec<Measure> {
    let bodies = kernel.bodies();
    let mut out: Vec<Measure> = (world.intents.iter())
        .map(|i| measure_intent(kernel, &bodies, i))
        .collect();
    for j in &kernel.structure().joints {
        let (value, unit) = joint_excess(j, body(&bodies, j.body1), body(&bodies, j.body2));
        out.push(Measure {
            judge: "joint_limits",
            subject: j.id,
            value: Some(value),
            unit,
            tolerance: world.joint_tolerance,
        });
    }
    out.sort_by_key(|m| m.subject);
    out
}

/// The result of one judge for one thing over a run of ticks.
#[derive(Clone, Debug, PartialEq)]
pub struct Verdict {
    pub judge: &'static str,
    pub subject: u64,
    /// The largest number seen. `None` if there was never anything to measure.
    pub worst: Option<f32>,
    /// The tick of the largest number.
    pub worst_tick: u64,
    pub unit: &'static str,
    pub tolerance: f32,
    /// Ticks at which there was a number.
    pub measured: u64,
    /// Ticks looked at.
    pub ticks: u64,
    /// True if there was at least one number and none was over the tolerance.
    /// A judge that measured nothing has no evidence, and that is not a pass.
    pub pass: bool,
}

impl Verdict {
    /// True if the judge never had anything to measure.
    pub fn no_evidence(&self) -> bool {
        self.measured == 0
    }
}

impl std::fmt::Display for Verdict {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        let Verdict {
            judge,
            subject,
            unit,
            tolerance,
            measured,
            ticks,
            ..
        } = self;
        let result = if self.pass { "pass" } else { "FAIL" };
        match self.worst {
            Some(worst) => write!(
                f,
                "{result} {judge} {subject}: worst {worst:.4} {unit} at tick {}, tolerance {tolerance} {unit}, measured at {measured} of {ticks} ticks",
                self.worst_tick
            ),
            None => write!(
                f,
                "{result} {judge} {subject}: no evidence, tolerance {tolerance} {unit}, measured at {measured} of {ticks} ticks"
            ),
        }
    }
}

/// For this many ticks after a cold fork or an edit that can move bodies, the
/// judges take no numbers: the solver has lost what it keeps between ticks,
/// or the world is jumping to its new shape. Half a second. Measured: the
/// longest any test world took to be back at rest was 18 ticks
/// (docs/decisions/0002, `tests/settle.rs`).
pub const SETTLE_TICKS: u64 = 30;

/// Collects measures over a run of ticks.
#[derive(Default)]
pub struct Watch {
    verdicts: BTreeMap<(u64, &'static str), Verdict>,
    /// For each `plant` intent: the tick it was last seen touching, and where
    /// its anchor was on the other body then.
    planted: BTreeMap<u64, (u64, V3)>,
}

impl Watch {
    pub fn new() -> Self {
        Self::default()
    }

    /// Measures the world as it is now. Call it once per tick.
    pub fn observe(&mut self, kernel: &mut Kernel, world: &World) {
        let tick = kernel.tick();
        let mut measures = measure(kernel, world);
        // In the settle window the tick is counted and nothing is measured.
        if kernel
            .disturbed_at()
            .is_some_and(|at| tick <= at + SETTLE_TICKS)
        {
            measures.iter_mut().for_each(|m| m.value = None);
            self.planted.clear();
            self.record(tick, &measures);
            return;
        }
        // Foot sliding: how far the anchor moved over the other body since
        // the tick before, as a speed. It needs the two bodies touching at
        // both ticks. The velocities the simulation reports are not used: a
        // body at rest can report one that is not zero (decision 0009).
        let bodies = kernel.bodies();
        for i in (world.intents.iter()).filter(|i| i.kind == IntentKind::Plant) {
            let now = planted_at(kernel, &bodies, i);
            let before = match now {
                Some(at) => self.planted.insert(i.id, (tick, at)),
                None => self.planted.remove(&i.id),
            };
            if let (Some(at), Some((before_tick, before))) = (now, before)
                && before_tick + 1 == tick
            {
                let speed = length(sub(at, before)) * kernel::TICKS_PER_SECOND as f32;
                let measure =
                    (measures.iter_mut()).find(|m| m.subject == i.id && m.judge == "foot_sliding");
                measure.expect("every plant intent has a measure").value = Some(speed);
            }
        }
        self.record(tick, &measures);
    }

    /// Takes in the measures of one tick.
    pub fn record(&mut self, tick: u64, measures: &[Measure]) {
        for m in measures {
            let v = self
                .verdicts
                .entry((m.subject, m.judge))
                .or_insert(Verdict {
                    judge: m.judge,
                    subject: m.subject,
                    worst: None,
                    worst_tick: tick,
                    unit: m.unit,
                    tolerance: m.tolerance,
                    measured: 0,
                    ticks: 0,
                    pass: true,
                });
            v.ticks += 1;
            v.tolerance = m.tolerance;
            let Some(value) = m.value else { continue };
            v.measured += 1;
            if v.worst.is_none_or(|w| value > w) {
                v.worst = Some(value);
                v.worst_tick = tick;
            }
            // A number that is not a number fails.
            if value.is_nan() || value > m.tolerance {
                v.pass = false;
            }
        }
    }

    /// One verdict per judge and thing, in the order of the stable IDs. A
    /// verdict with no number at any tick is a fail.
    pub fn verdicts(&self) -> Vec<Verdict> {
        let mut verdicts: Vec<Verdict> = self.verdicts.values().cloned().collect();
        for v in &mut verdicts {
            v.pass &= !v.no_evidence();
        }
        verdicts
    }
}
