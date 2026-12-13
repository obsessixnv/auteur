use super::{shoe, sole};
use kernel::{BodyState, Edit, Fnv64, Kernel};

fn heading(body: BodyState) -> f32 {
    let [x, y, z, w] = body.rotation;
    (2. * (w * y + x * z)).atan2(1. - 2. * (x * x + y * y))
}

// Signed change from +Z towards +X, including across the ±180° seam.
pub fn turn(a: BodyState, b: BodyState) -> f32 {
    let d = heading(b) - heading(a);
    d.sin().atan2(d.cos()).to_degrees()
}

pub fn advance(a: BodyState, b: BodyState, facing: BodyState) -> f32 {
    let (x, z) = heading(facing).sin_cos();
    (b.position[0] - a.position[0]) * x + (b.position[2] - a.position[2]) * z
}

#[derive(Default)]
struct Foot {
    last: Option<BodyState>,
    takeoff: Option<(BodyState, BodyState)>,
    peak: f32,
    skid: f32,
    down: u64,
    forward: u32,
    back: u32,
}

impl Foot {
    // At lift-off save the last contact and actual facing of the pelvis.
    // Count only signed travel in the air. Sideways sway earns no step.
    fn sample(&mut self, foot: BodyState, facing: BodyState, down: bool, gap: f32) -> Option<f32> {
        if !down {
            if let Some(last) = self.last.take() {
                self.takeoff = Some((last, facing));
            }
            self.peak = self.peak.max(gap);
            return None;
        }
        self.down += 1;
        if let Some(last) = self.last.replace(foot) {
            self.skid += sole::skid(&last, &foot, 1);
        }
        let peak = std::mem::take(&mut self.peak);
        let (from, yaw) = self.takeoff.take()?;
        let distance = advance(from, foot, yaw);
        if peak < 0.025 || distance.abs() < 0.14 {
            return None;
        }
        if distance > 0. {
            self.forward += 1;
        } else {
            self.back += 1;
        }
        Some(distance)
    }
}

struct Landing {
    tick: u64,
    side: usize,
    back: bool,
}

#[derive(Default)]
pub struct Evidence {
    watch: judges::Watch,
    trace: Fnv64,
    pelvis: Vec<BodyState>,
    low: f32,
    up: f32,
    torque_fraction: f32,
    feet: [Foot; 2],
    landings: Vec<Landing>,
    sink: f32,
    flight: u64,
    longest: u64,
    idle: u64,
    settled: Option<[BodyState; 2]>,
    pub stops: u64,
    stop_ticks: u64,
    speed: f32,
    drift: f32,
    failure: Option<String>,
}

impl Evidence {
    pub fn new(k: &mut Kernel) -> Self {
        let mut trace = Fnv64::new();
        trace.write_u64(k.state_hash());
        let pelvis = k.bodies().into_iter().find(|b| b.id == 12).unwrap();
        Self {
            trace,
            pelvis: vec![pelvis],
            low: f32::INFINITY,
            up: 1.,
            ..Self::default()
        }
    }

    pub fn at(&self, tick: u64) -> BodyState {
        self.pelvis[tick as usize]
    }

    // Record the first violation but keep the trial running. A fall still
    // produces a complete trace for comparison with the input-log replay.
    pub fn check(&mut self, ok: bool, tick: u64, reason: &str) {
        if !ok && self.failure.is_none() {
            self.failure = Some(format!("tick {tick} {reason}"));
        }
    }

    pub fn observe(&mut self, k: &mut Kernel, world: &store::World, idle: bool) {
        let tick = k.tick();
        let scene = &world.scene;
        for edit in k.take_edits() {
            let allowed = match &edit {
                Edit::Motor(..) | Edit::BallMotor(..) | Edit::View(_) => true,
                Edit::Value(name, v) => {
                    name.starts_with("p1_") && v.is_finite() && scene.values.contains_key(name)
                }
                _ => false,
            };
            assert!(allowed, "tick {tick} forbidden edit {edit:?}");
        }
        assert_eq!(k.disturbed_at(), None);
        self.trace.write_u64(k.state_hash());
        let torques = k.motor_torques();
        assert_eq!(torques.len(), scene.joints.len());
        for ((id, m), j) in torques.into_iter().zip(&scene.joints) {
            assert_eq!(id, j.id);
            let cap = j
                .motor
                .map(|m| m.max_torque)
                .or_else(|| j.ball_motor.map(|m| m.max_torque))
                .unwrap();
            assert!(
                m.is_finite() && m.abs() <= cap,
                "tick {tick} drive {id} gave {m} N m, limit {cap}"
            );
            self.torque_fraction = self.torque_fraction.max(m.abs() / cap);
        }
        self.watch.observe(k, world);

        let all = k.bodies();
        let body = |id| *all.iter().find(|b| b.id == id).unwrap();
        for b in &all {
            assert!(
                b.position
                    .iter()
                    .chain(&b.rotation)
                    .chain(&b.linear_velocity)
                    .chain(&b.angular_velocity)
                    .all(|n| n.is_finite()),
                "tick {tick} nonfinite {b:?}"
            );
        }
        let chest = body(10);
        let pelvis = body(12);
        let [x, _, z, _] = chest.rotation;
        let up = 1. - 2. * (x * x + z * z);
        self.low = self.low.min(chest.position[1]);
        self.up = self.up.min(up);
        self.check(chest.position[1] > 1. && up > 0.80, tick, "chest fell");

        let contacts = k.touching();
        self.check(
            contacts
                .iter()
                .all(|&(a, b)| a != 1 || matches!(b, 22 | 32)),
            tick,
            "other ground contact",
        );
        let mut support = 0;
        for (side, id) in [22, 32].into_iter().enumerate() {
            let foot = body(id);
            let gap = k.gap(1, id).unwrap();
            let corner = shoe::sole_height(&foot);
            assert!(gap.is_finite() && corner.is_finite());
            self.sink = self.sink.max(-corner);
            let down = contacts.contains(&(1, id)) && gap.max(corner) <= judges::TOUCHING;
            support += u32::from(down);
            let previous = self.at(tick - 1);
            if let Some(distance) = self.feet[side].sample(foot, previous, down, gap.min(corner)) {
                self.landings.push(Landing {
                    tick,
                    side,
                    back: distance < 0.,
                });
            }
        }
        self.pelvis.push(pelvis);
        self.flight = if support == 0 { self.flight + 1 } else { 0 };
        self.longest = self.longest.max(self.flight);
        self.check(self.flight <= 2, tick, "unsupported flight");

        // A slow modifier alone is still rest. Keep the clock through
        // changes of modifier or repeated idle segments in a random stream.
        self.idle = if idle { self.idle + 1 } else { 0 };
        if self.idle == 120 {
            self.settled = Some([chest, pelvis]);
        }
        if self.idle > 120 {
            self.stop_ticks += 1;
            self.stops += u64::from(self.idle == 180);
            self.check(support == 2, tick, "shoe lifted during stop");
            for (at_rest, b) in self.settled.unwrap().into_iter().zip([chest, pelvis]) {
                let [vx, _, vz] = b.linear_velocity;
                let dx = b.position[0] - at_rest.position[0];
                let dz = b.position[2] - at_rest.position[2];
                self.speed = self.speed.max(vx.hypot(vz));
                self.drift = self.drift.max(dx.hypot(dz));
                self.check(
                    self.speed < 0.15 && self.drift < 0.05,
                    tick,
                    "body moved during stop",
                );
            }
        }
    }

    pub fn check_steps(&mut self, start: u64, end: u64, back: bool) {
        // A qualifying landing on one side must be followed by the
        // other side, on a later tick and in the same direction.
        let alternating = self.landings.windows(2).any(|pair| {
            let (a, b) = (&pair[0], &pair[1]);
            start < a.tick
                && a.tick < b.tick
                && b.tick <= end
                && a.side != b.side
                && a.back == back
                && b.back == back
        });
        self.check(alternating, end, "no alternating swings");
    }

    pub fn finish(mut self, k: &mut Kernel, world: &store::World) -> (String, bool) {
        let ticks = k.tick();
        let verdicts = self.watch.verdicts();
        assert_eq!(verdicts.len(), world.scene.joints.len());
        for (v, j) in verdicts.iter().zip(&world.scene.joints) {
            assert_eq!((v.judge, v.subject), ("joint_limits", j.id));
            if !(v.pass && v.measured == ticks && v.ticks == ticks) {
                self.check(false, v.worst_tick, &v.to_string());
            }
        }
        let changes = self
            .landings
            .windows(2)
            .filter(|s| s[0].tick < s[1].tick && s[0].side != s[1].side)
            .count();
        let [a, b] = &self.feet;
        assert!(a.skid.is_finite() && b.skid.is_finite());
        let record = format!(
            "ticks {ticks} hash {:016x} trace {:016x} low {:.4} up {:.4} longest {} torque_ratio {:.5} joints {} forward_steps {} {} back_steps {} {} alternations {changes} down {} {} skid {:.5} {:.5} sink {:.5} stops {} stop_ticks {} speed {:.5} drift {:.5} {}",
            k.state_hash(),
            self.trace.finish(),
            self.low,
            self.up,
            self.longest,
            self.torque_fraction,
            verdicts.len(),
            a.forward,
            b.forward,
            a.back,
            b.back,
            a.down,
            b.down,
            a.skid,
            b.skid,
            self.sink,
            self.stops,
            self.stop_ticks,
            self.speed,
            self.drift,
            self.failure.as_deref().unwrap_or("pass"),
        );
        (record, self.failure.is_none())
    }
}
