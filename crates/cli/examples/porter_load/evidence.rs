use super::*;
use kernel::BodyState;
use std::collections::VecDeque;
use std::fmt::Write as _;

#[path = "intervals.rs"]
mod intervals;
use intervals::Sample;

const SHARE: f32 = MASS * G / 2.;
const CARRY: f32 = REST + 0.05;

fn norm([x, y, z]: [f32; 3]) -> f32 {
    x.hypot(y).hypot(z)
}
fn upright(body: &BodyState) -> f32 {
    let [x, _, z, _] = body.rotation;
    1. - 2. * (x * x + z * z)
}

#[derive(Default)]
struct Streak {
    current: u64,
    longest: u64,
}
impl Streak {
    fn observe(&mut self, active: bool) {
        self.current = if active { self.current + 1 } else { 0 };
        self.longest = self.longest.max(self.current);
    }
}

#[derive(Default)]
struct Foot {
    previous: Option<BodyState>,
    current: f32,
    peak: f32,
    total: f32,
    ticks: u64,
}

#[derive(Default)]
pub(super) struct Evidence {
    pub error: Option<String>,
    pub delivered: bool,
    hashes: String,
    tick: u64,
    rack: Streak,
    dock: Streak,
    settled: Streak,
    rack_y: f32,
    peak_y: f32,
    final_y: f32,
    first: u64,
    last: u64,
    start_z: f32,
    end_z: f32,
    doses: [f64; 4],
    rolling: VecDeque<[f32; 2]>,
    minimum: [f32; 2],
    both: u64,
    last_v: [f32; 3],
    residual: f32,
    residual_four: f32,
    strict: Option<String>,
    upper_ns: [f64; 4],
    timeline: Vec<Sample>,
    min_up: f32,
    max_torque_ratio: f32,
    gap: f32,
    feet: [Foot; 4],
    dock_ns: [f64; 2],
    release: f32,
    landing: u64,
}

impl Evidence {
    pub fn new(hash: u64) -> Self {
        Self {
            hashes: format!("{hash:016x}"),
            minimum: [f32::MAX; 2],
            min_up: 1.,
            release: f32::MAX,
            ..Self::default()
        }
    }
    pub fn fail(&mut self, tick: u64, reason: impl Into<String>) {
        if self.error.is_none() {
            self.error = Some(format!("tick {tick} {}", reason.into()));
        }
    }

    fn lifted(&mut self, k: &Kernel, load: &BodyState) {
        if self.first == 0 {
            self.first = self.tick;
            self.start_z = load.position[2];
        } else if self.last + 1 != self.tick {
            self.fail(self.tick, "cargo dropped and rose again");
        }
        self.end_z = load.position[2];
        self.last = self.tick;
        // Only the four forearms get credit for holding the case. Compute
        // the three-axis momentum balance independently of collision flags.
        let mut delta = load.linear_velocity;
        for (i, d) in delta.iter_mut().enumerate() {
            *d = MASS * (*d - self.last_v[i] + if i == 1 { G / HZ } else { 0. });
        }
        let mut force = [0.; 2];
        for (i, id) in ARMS.into_iter().enumerate() {
            let impulse = k.impulse_on(LOAD, id).unwrap();
            self.doses[i] += f64::from(impulse[1]);
            force[i / 2] += impulse[1] * HZ;
            for (d, j) in delta.iter_mut().zip(impulse) {
                *d -= j;
            }
        }
        // Preserve the stricter four-contact calculation. The momentum
        // audit in tests/haul.rs includes both upper arms too. They get
        // no credit in the independent per-player forearm thresholds.
        self.residual_four = self.residual_four.max(norm(delta));
        if !norm(delta).is_finite() || self.residual_four >= 0.003 {
            self.strict.get_or_insert_with(|| {
                format!("tick {} four-arm residual {:.6}", self.tick, norm(delta))
            });
        }
        for (i, id) in ARMS.into_iter().enumerate() {
            let impulse = k.impulse_on(LOAD, id - 1).unwrap();
            self.upper_ns[i] += f64::from(impulse[1]);
            for (d, j) in delta.iter_mut().zip(impulse) {
                *d -= j;
            }
        }
        self.residual = self.residual.max(norm(delta));
        self.both += u64::from(force.iter().all(|n| *n > 0.));
        self.rolling.push_back(force);
        if self.rolling.len() == 30 {
            for i in 0..2 {
                let mean = self.rolling.iter().map(|f| f[i]).sum::<f32>() / 30.;
                self.minimum[i] = self.minimum[i].min(mean);
                if mean < 0.6 * SHARE {
                    self.fail(
                        self.tick,
                        format!(
                            "carrier {} supplied only {mean:.2} N in the last half-second",
                            i + 1
                        ),
                    );
                }
            }
            self.rolling.pop_front();
        }
        if upright(load) < 0.97 || !norm(delta).is_finite() || self.residual >= 0.003 {
            self.fail(
                self.tick,
                format!(
                    "case tipped or unaccounted impulse {:.6} N s",
                    self.residual
                ),
            );
        }
    }

    pub fn step(&mut self, k: &mut Kernel, limits: &BTreeMap<u64, f32>) {
        let t = k.tick();
        self.tick = t;
        write!(self.hashes, " {:016x}", k.state_hash()).unwrap();
        let all = k.bodies();
        let body = |id| &all[all.binary_search_by_key(&id, |b| b.id).unwrap()];
        let load = body(LOAD);
        let y = load.position[1];
        self.final_y = y;
        self.peak_y = self.peak_y.max(y);
        if !y.is_finite() || y < REST - 0.01 {
            self.fail(t, format!("premature drop to {y:.4} m"));
        }
        let contacts = k.touching();
        for &(a, b) in &contacts {
            let other = if a == LOAD {
                b
            } else if b == LOAD {
                a
            } else {
                continue;
            };
            if !ARMS.contains(&other)
                && !(y < CARRY && (RACK.contains(&other) || DOCK.contains(&other)))
                && norm(k.impulse_on(LOAD, other).unwrap()) > 1e-6
            {
                self.strict
                    .get_or_insert_with(|| format!("tick {t} contact {other}"));
                if !ARMS.iter().any(|id| id - 1 == other) {
                    self.fail(t, format!("unexpected cargo support from body {other}"));
                }
            }
        }
        for joint in &k.structure().joints {
            if limits.contains_key(&joint.id) {
                let d = anchors::separation(joint, body(joint.body1), body(joint.body2));
                self.gap = self.gap.max(d);
                if !d.is_finite() || d > 0.01 {
                    self.fail(t, format!("joint {} gap {d:.5} m", joint.id));
                }
            }
        }
        let mut sample = Sample::default();
        sample.moving = y >= CARRY && load.linear_velocity[2].abs() > 0.1;
        let mut count = 0;
        for (id, torque) in k.motor_torques() {
            if let Some(cap) = limits.get(&id) {
                count += 1;
                if let Some(i) = intervals::MOTORS.iter().position(|m| *m == id) {
                    sample.torques[i] = torque.abs();
                }
                self.max_torque_ratio = self.max_torque_ratio.max(torque.abs() / cap);
                if !torque.is_finite() || torque.abs() > *cap {
                    self.fail(t, format!("motor {id} exceeded cap"));
                }
            }
        }
        if count != 24 || k.disturbed_at().is_some() {
            self.fail(t, "missing motors or displaced body");
        }
        for id in [10, 110] {
            let up = upright(body(id));
            self.min_up = self.min_up.min(up);
            if up <= 0.85 || body(id).position[1] <= 1. {
                self.fail(t, format!("carrier {id} fell"));
            }
        }
        for (i, (foot, id)) in self.feet.iter_mut().zip(FEET).enumerate() {
            let on = contacts.contains(&(1, id)) && k.gap(1, id).unwrap() <= judges::TOUCHING;
            if on {
                foot.ticks += 1;
                sample.slip[i] = Some(0.);
                if let Some(last) = foot.previous.replace(*body(id)) {
                    let d = sole::skid(&last, body(id), 1);
                    foot.current += d;
                    sample.slip[i] = Some(d);
                    foot.total += d;
                    foot.peak = foot.peak.max(foot.current);
                }
            } else {
                foot.current = 0.;
                foot.previous = None;
            }
        }
        self.timeline.push(sample);
        let impulse = |id| k.impulse_on(LOAD, id).unwrap()[1];
        let on_rack = RACK.map(impulse).iter().all(|p| *p * HZ > 20.);
        let at_dock = DOCK.map(impulse);
        let supported = at_dock.iter().all(|p| *p * HZ > 20.);
        self.rack.observe(self.first == 0 && on_rack);
        if self.rack.current > 0 {
            self.rack_y = y;
        }
        if supported && self.landing == 0 {
            self.landing = t;
        }
        self.dock.observe(supported);
        for (sum, p) in self.dock_ns.iter_mut().zip(at_dock) {
            *sum += f64::from(p);
        }
        if y >= CARRY {
            self.lifted(k, load);
        }
        self.last_v = load.linear_velocity;
        // A sleeping contact can have zero solver work. Require a real
        // load on both plinths first, then check the final geometry.
        let clear = ARMS
            .map(|id| k.gap(LOAD, id).unwrap())
            .into_iter()
            .fold(f32::MAX, f32::min);
        let seated = DOCK
            .into_iter()
            .all(|id| contacts.contains(&(LOAD, id)) && k.gap(LOAD, id).unwrap().abs() <= 0.001);
        self.settled.observe(
            seated
                && clear > judges::TOUCHING
                && (y - REST).abs() <= 0.001
                && upright(load) > 0.999
                && norm(load.linear_velocity) < 0.06,
        );
        self.release = if self.settled.current > 0 {
            self.release.min(clear)
        } else {
            f32::MAX
        };
    }

    fn ticks(&self) -> u64 {
        if self.first == 0 {
            0
        } else {
            self.last - self.first + 1
        }
    }
    fn mean(&self) -> [f32; 4] {
        self.doses
            .map(|p| (p * HZ as f64 / self.ticks().max(1) as f64) as f32)
    }
    pub fn finish(&mut self) {
        let n = self.ticks();
        let hands = self.mean();
        if self.rack.longest < 10 {
            self.fail(0, "no sustained starting support");
        }
        if n < 30 || self.peak_y < REST + 0.10 {
            self.fail(self.tick, "failed to lift the case");
        }
        if self.end_z - self.start_z < 4. {
            self.fail(self.last, "premature release before 4 m");
        }
        if self.both * 10 < n * 9
            || hands.iter().any(|n| *n < SHARE * 0.1)
            || hands.chunks_exact(2).any(|p| p[0] + p[1] < SHARE * 0.8)
        {
            self.fail(self.last, "unequal or intermittent arm load");
        }
        if self.dock.longest < 20 || self.landing <= self.last || self.settled.current < 30 {
            self.fail(self.tick, "no sustained handoff to both plinths");
        }
        if self.feet.iter().any(|f| f.ticks == 0 || f.total > 1.5) {
            self.fail(self.tick, "no planted foot or total skid over 1.50 m");
        }
        if !self.delivered {
            self.fail(self.tick, "time limit before delivery");
        }
    }

    pub fn extra_pass(&self) -> bool {
        self.strict.is_none() && self.feet.iter().all(|f| f.ticks > 0 && f.peak <= 0.05)
    }
    pub fn print(&self, file: &str, header: bool) {
        let hands = self.mean();
        let n = self.ticks();
        let mut data = vec![
            ("file", file.into()),
            (
                "status",
                if self.error.is_none() { "pass" } else { "fail" }.into(),
            ),
            (
                "reason",
                self.error
                    .clone()
                    .unwrap_or_else(|| "-".into())
                    .replace(['\t', '\n'], " "),
            ),
            ("tick", self.tick.to_string()),
        ];
        macro_rules! field {
            ($name:expr,$v:expr) => {
                data.push(($name, format!("{:.7}", $v)))
            };
        }
        for (name, v) in [
            ("first", self.first),
            ("last", self.last),
            ("flight", n),
            ("both", self.both),
            ("rack", self.rack.longest),
            ("landing", self.landing),
            ("dock", self.dock.longest),
            ("rest", self.settled.current),
        ] {
            data.push((name, v.to_string()));
        }
        field!("rack_y", self.rack_y);
        field!("peak_y", self.peak_y);
        field!("final_y", self.final_y);
        field!("advance", self.end_z - self.start_z);
        for (name, p) in ["arm24_ns", "arm34_ns", "arm124_ns", "arm134_ns"]
            .into_iter()
            .zip(self.doses)
        {
            field!(name, p);
        }
        field!("a_n", hands[0] + hands[1]);
        field!("b_n", hands[2] + hands[3]);
        for (name, v) in ["a_low_n", "b_low_n"].into_iter().zip(self.minimum) {
            field!(name, if v == f32::MAX { 0. } else { v });
        }
        field!("dock5_ns", self.dock_ns[0]);
        field!("dock8_ns", self.dock_ns[1]);
        field!(
            "release",
            if self.release == f32::MAX {
                0.
            } else {
                self.release
            }
        );
        field!("upright", self.min_up);
        field!("residual", self.residual);
        field!("residual_four", self.residual_four);
        for (name, p) in ["upper23_ns", "upper33_ns", "upper123_ns", "upper133_ns"]
            .into_iter()
            .zip(self.upper_ns)
        {
            field!(name, p);
        }
        data.push((
            "strict",
            if self.error.is_none() && self.strict.is_none() {
                "pass"
            } else {
                "fail"
            }
            .into(),
        ));
        data.push((
            "strict_reason",
            self.strict
                .as_ref()
                .or(self.error.as_ref())
                .cloned()
                .unwrap_or_else(|| "-".into()),
        ));
        field!("gap", self.gap);
        field!("torque_ratio", self.max_torque_ratio);
        field!("skid", self.feet.iter().map(|f| f.peak).fold(0., f32::max));
        field!(
            "skid_total",
            self.feet.iter().map(|f| f.total).fold(0., f32::max)
        );
        let worst = intervals::analyse(file, &self.timeline, self.first, self.last);
        let passed = worst.metres <= 0.05 && self.feet.iter().all(|foot| foot.ticks > 0);
        data.push(("plant", if passed { "pass" } else { "fail" }.into()));
        for (name, v) in [
            ("plant_foot", worst.id),
            ("plant_start", worst.start),
            ("plant_end", worst.end),
            ("plant_peak_at", worst.peak_at),
        ] {
            data.push((name, v.to_string()));
        }
        field!("plant_peak", worst.peak);
        if header {
            println!(
                "{}\tstates",
                data.iter()
                    .map(|(key, _)| *key)
                    .collect::<Vec<_>>()
                    .join("\t")
            );
        }
        println!(
            "{}\t{}",
            data.into_iter()
                .map(|(_, value)| value)
                .collect::<Vec<_>>()
                .join("\t"),
            self.hashes
        );
    }
}
