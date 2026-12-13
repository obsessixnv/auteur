//! A client: shows the host's world, and its own body ahead of it.

use crate::{Event, INPUTS_PER_PACKET, Line, SHOWN_BEHIND, state};
use kernel::{BodyKind, BodyPatch, BodyState, Edit, Input, Kernel, Result, Scene};
use std::collections::{BTreeMap, VecDeque};

/// The part of the difference between the shown and the predicted place of
/// the client's own body that is left after each frame.
const OFFSET_KEPT: f32 = 0.85;

/// A difference larger than this, in metres, is not smoothed: the body was
/// put somewhere else, and is shown there at once.
const OFFSET_LIMIT: f32 = 3.0;

/// What a client shows in a frame.
#[derive(Clone, Debug)]
pub struct Shown {
    /// The tick of the host's world that the bodies the client does not
    /// drive are shown at. Between two ticks if it has a fraction.
    pub tick: f64,
    /// Every body, in the order of their IDs.
    pub bodies: Vec<BodyState>,
    /// The client's own body and the number of the last of its inputs that
    /// the shown place of that body includes.
    pub own: Option<(u64, u64)>,
}

pub struct Client {
    line: Line,
    /// The player number the host gave.
    player: Option<u32>,
    /// The body the host's world gives that player.
    body: Option<u64>,
    /// What the host's world is made of.
    world: Option<Scene>,
    /// The states the host sent, by tick.
    states: BTreeMap<u64, Vec<BodyState>>,
    /// The newest state heard: its tick and the last input it includes.
    newest: Option<(u64, u64)>,
    /// True if a newer state came in this frame.
    fresh: bool,
    /// The tick shown.
    shown_at: Option<f64>,
    /// The number of the last input made.
    number: u64,
    /// Inputs the host has not yet said it used.
    ahead: VecDeque<(u64, Input)>,
    /// The last inputs, sent again with every packet.
    recent: VecDeque<Input>,
    /// The world the client's own body is predicted in.
    prediction: Option<Kernel>,
    /// Where the prediction has the client's own body.
    own: Option<BodyState>,
    /// Shown place minus predicted place: what is left of corrections.
    offset: [f32; 3],
    events: Vec<Event>,
    asked: bool,
    left: bool,
}

impl Client {
    pub fn new(line: Line) -> Self {
        Self {
            line,
            player: None,
            body: None,
            world: None,
            states: BTreeMap::new(),
            newest: None,
            fresh: false,
            shown_at: None,
            number: 0,
            ahead: VecDeque::new(),
            recent: VecDeque::new(),
            prediction: None,
            own: None,
            offset: [0.0; 3],
            events: Vec::new(),
            asked: false,
            left: false,
        }
    }

    /// The player number the host gave, once it has.
    pub fn player(&self) -> Option<u32> {
        self.player
    }

    /// The body this client drives, if the host's world gives it one.
    pub fn body(&self) -> Option<u64> {
        self.body
    }

    /// What the host's world is made of, with its values and outcome.
    pub fn world(&self) -> Option<&Scene> {
        self.world.as_ref()
    }

    /// The events the host has told of, in order.
    pub fn events(&self) -> &[Event] {
        &self.events
    }

    pub fn line(&self) -> &Line {
        &self.line
    }

    /// Tells the host this client is going. It sends no input after this.
    pub fn leave(&mut self, now: u64) {
        if !self.left {
            self.line.send_sure(now, "leave".to_string());
            self.left = true;
        }
    }

    /// Runs one frame. `holds` is what this client's player holds, written
    /// as player 1's.
    pub fn frame(&mut self, now: u64, holds: &Input) -> Result<()> {
        if !self.asked {
            self.line.send_sure(now, "join".to_string());
            self.asked = true;
        }
        self.fresh = false;
        if self.left {
            return self.receive(now);
        }
        // A held control starts when a seat is available. If there was
        // a transition during the handshake, flush both sides of that
        // edge right away so even a short tap reaches the game. Never
        // replay a whole loading screen of identical stick samples.
        let local = holds.of(1);
        let edge = self.recent.back().is_some_and(|last| *last != local);
        // A whole short gesture fits in a packet, up to and including
        // its release. If its start already fell outside the window,
        // preserve only the two sides of the edge. Replaying a truncated
        // gesture invents extra movement from the loading screen.
        if self.number == 0 && edge && self.recent.len() == INPUTS_PER_PACKET {
            self.recent.drain(..self.recent.len() - 1);
        }
        self.recent.push_back(local);
        if self.recent.len() > INPUTS_PER_PACKET {
            self.recent.pop_front();
        }
        // A local peer already knows its seat from setup. Sample the
        // first tick, including a press during the other windows' startup.
        if self.number == 0 && !edge && !self.line.is_local() {
            // No movement on a loading screen. Admit continuous
            // input in the frame that brings a complete world AND a
            // usable sample, even when the channels arrive out of order.
            self.receive(now)?;
            if self.world.is_none() || self.newest.is_none() {
                return Ok(());
            }
            self.recent.drain(..self.recent.len() - 1);
        }
        let first = if self.number == 0 {
            0
        } else {
            self.recent.len() - 1
        };
        for sample in self.recent.iter().skip(first) {
            self.number += 1;
            self.ahead
                .push_back((self.number, for_seat(sample, self.player.unwrap_or(1))));
        }
        let texts: Vec<String> = self.recent.iter().map(Input::to_text).collect();
        self.line.send_fast(
            now,
            format!(
                "in {}@{} {} {}",
                self.number,
                self.newest.map_or(0, |(t, _)| t),
                texts.len(),
                texts.join("|")
            ),
        );
        // Flush the current frame now instead of waiting for the next.
        self.receive(now)?;
        let input = self.ahead.back().unwrap().1.clone();
        self.predict(input)?;
        self.move_shown_tick();
        Ok(())
    }

    /// The last frame on a reliable local link must show the exact
    /// authoritative state, including edits that arrived with the end.
    pub fn finish(&mut self, tick: u64) -> Result<Shown> {
        self.receive(tick)?;
        if !self.states.contains_key(&tick) {
            return Err(format!("missing final host state at tick {tick}").into());
        }
        self.own = None;
        self.shown_at = Some(tick as f64);
        if let Some(world) = &mut self.world {
            world.expire_effects(tick);
        }
        self.shown().ok_or("missing final host world".into())
    }

    fn receive(&mut self, now: u64) -> Result<()> {
        for packet in self.line.packets(now) {
            if packet.first() != Some(&state::MARKER) {
                self.take_in(std::str::from_utf8(&packet)?)?;
                continue;
            }
            if let Some(state::Sample { tick, used, bodies }) =
                state::decode(&packet, &self.states)?
            {
                if self.newest.is_none_or(|(newest, _)| tick > newest) {
                    self.newest = Some((tick, used));
                    self.fresh = true;
                }
                self.states.insert(tick, bodies);
            }
        }
        Ok(())
    }

    fn take_in(&mut self, line: &str) -> Result<()> {
        let (word, rest) = line.split_once(' ').unwrap_or((line, ""));
        let bad = || format!("the client does not know the line `{line}`");
        match word {
            "you" => {
                let (player, body) = rest.split_once(' ').ok_or_else(bad)?;
                let player = player.parse().map_err(|_| bad())?;
                // Only prediction uses the assigned number. On the wire
                // every sample is always for the sender's local player.
                for (_, sample) in &mut self.ahead {
                    *sample = for_seat(sample, player);
                }
                self.player = Some(player);
                let body: u64 = body.parse().map_err(|_| bad())?;
                self.body = (body != 0).then_some(body);
            }
            "world" => {
                let (tick, scene) = rest.split_once('\n').ok_or_else(bad)?;
                self.world = Some(Scene::parse_at(scene, tick.parse().map_err(|_| bad())?)?);
                self.build_prediction();
            }
            "edit" => {
                let edit = Edit::parse(rest, 1)?;
                if let Some(world) = &mut self.world {
                    world.apply(&edit)?;
                    // What the world is made of has changed, so the world
                    // of the prediction is made again. This is rare.
                    if !matches!(edit, Edit::Control(..) | Edit::Effect(_)) {
                        self.build_prediction();
                    }
                }
            }
            "event" => {
                let n: Vec<u64> = (rest.split(' '))
                    .map(|w| w.parse().map_err(|_| bad()))
                    .collect::<std::result::Result<_, _>>()?;
                let [tick, body1, body2] = n[..] else {
                    return Err(bad().into());
                };
                self.events.push(Event { tick, body1, body2 });
            }
            _ => return Err(bad().into()),
        }
        Ok(())
    }

    /// Makes the world the client's own body is predicted in: the host's
    /// world with every other body fixed.
    fn build_prediction(&mut self) {
        self.prediction = None;
        let (Some(world), Some(own)) = (&self.world, self.body) else {
            return;
        };
        if !world.bodies.iter().any(|b| b.id == own) {
            return;
        }
        let mut scene = world.clone();
        for b in &mut scene.bodies {
            if b.id != own {
                b.kind = BodyKind::Static;
                b.linear_velocity = [0.0; 3];
                b.angular_velocity = [0.0; 3];
                b.driven = None;
            }
        }
        // A joint needs the bodies it ties to be as the host has them; the
        // prediction is of one body among fixed ones.
        scene.joints.clear();
        if scene.validate().is_err() {
            return;
        }
        // The world is built again every so often, so that what the kernel
        // keeps for snapshots does not grow.
        self.prediction = Some(Kernel::with_epoch_ticks(&scene, 600));
        // The next state puts every body where the host has it.
        self.fresh = self.newest.is_some();
    }

    /// Moves the prediction one input on, and puts it right if a new state
    /// has come from the host.
    fn predict(&mut self, input: Input) -> Result<()> {
        let (Some(kernel), Some(own)) = (&mut self.prediction, self.body) else {
            self.own = None;
            return Ok(());
        };
        let find = |kernel: &mut Kernel| kernel.bodies().into_iter().find(|b| b.id == own);
        // Where the body would be shown if no state had come.
        kernel.step(input);
        let expected = find(kernel);

        if self.fresh
            && let Some((tick, used)) = self.newest
            && let Some(state) = self.states.get(&tick)
        {
            while self.ahead.front().is_some_and(|(n, _)| *n <= used) {
                self.ahead.pop_front();
            }
            // Every body where the host had it; then this client's inputs
            // since, again.
            let known: Vec<u64> = kernel.structure().bodies.iter().map(|b| b.id).collect();
            let edits: Vec<Edit> = (state.iter())
                .filter(|s| known.binary_search(&s.id).is_ok())
                .map(|s| {
                    let mut patch = BodyPatch {
                        position: Some(s.position),
                        rotation: Some(s.rotation),
                        ..BodyPatch::default()
                    };
                    if s.id == own {
                        patch.linear_velocity = Some(s.linear_velocity);
                        patch.angular_velocity = Some(s.angular_velocity);
                    }
                    Edit::Set(s.id, patch)
                })
                .collect();
            kernel.apply(&edits)?;
            for (_, input) in &self.ahead {
                kernel.step(input.clone());
            }
            let corrected = find(kernel);
            if let (Some(expected), Some(corrected)) = (&expected, &corrected) {
                for i in 0..3 {
                    self.offset[i] += expected.position[i] - corrected.position[i];
                }
            }
            self.own = corrected;
        } else {
            self.own = expected;
        }

        let far = self.offset.iter().map(|d| d * d).sum::<f32>().sqrt();
        if far > OFFSET_LIMIT {
            self.offset = [0.0; 3];
        }
        // Never keep a second character's worth of correction on
        // screen. Limit the visual lag of a large reconciliation to
        // five frames at a normal movement speed of 3 m/s.
        let keep = OFFSET_KEPT.min(0.25 / far.max(f32::EPSILON));
        self.offset = self.offset.map(|d| d * keep);
        Ok(())
    }

    /// Moves the shown tick one on, and a little more or less to stay
    /// [`SHOWN_BEHIND`] the newest state heard.
    fn move_shown_tick(&mut self) {
        let Some((newest, _)) = self.newest else {
            return;
        };
        let wanted = newest.saturating_sub(SHOWN_BEHIND) as f64;
        let next = match self.shown_at {
            Some(at) if (at + 1.0 - wanted).abs() <= 6.0 => {
                at + 1.0 + ((wanted - (at + 1.0)) * 0.1).clamp(-0.25, 0.25)
            }
            // The first state, or too far off to drift back: go there.
            _ => wanted,
        };
        // Extrapolation itself stops after one interval. The shown
        // timestamp must stop with it, even through consecutive losses.
        let next = next.min((newest + state::INTERVAL) as f64);
        self.shown_at = Some(next);
        if let Some(world) = &mut self.world {
            world.expire_effects(next as u64);
        }
        let oldest = (next as u64).saturating_sub(state::RETAIN);
        self.states = self.states.split_off(&oldest);
    }

    /// What to draw in this frame. `None` until the world and a state as old
    /// as the shown tick have come from the host.
    pub fn shown(&self) -> Option<Shown> {
        let world = self.world.as_ref()?;
        let at = self.shown_at?;
        // Interpolate when bracketed. With jitter and back-to-back losses
        // the five-tick buffer can run dry for part of a send interval.
        let before = self.states.range(..=at.floor() as u64).next_back();
        let after = self.states.range(at.ceil() as u64..).next();
        let (a, b) = match (before, after) {
            (Some(a), Some(b)) => (a, b),
            (Some(a), None) => (a, a),
            // Nothing as old as the shown tick has come yet: a newer state
            // would show the bodies ahead of their time.
            (None, _) => return None,
        };
        let part = if b.0 > a.0 {
            ((at - *a.0 as f64) / (*b.0 - *a.0) as f64) as f32
        } else {
            0.0
        };
        let past = (at - *b.0 as f64).max(0.0) as f32;
        let mut bodies: Vec<BodyState> = (world.bodies.iter())
            .map(|body| {
                let find = |s: &Vec<BodyState>| {
                    s.binary_search_by_key(&body.id, |b| b.id)
                        .ok()
                        .map(|i| s[i])
                };
                match (find(a.1), find(b.1)) {
                    (_, Some(b)) if past > 0. => coast(b, past),
                    // Re-normalizing an exact quaternion changes its bits.
                    (Some(s), Some(_)) if a.0 == b.0 => s,
                    (Some(a), Some(b)) => between(&a, &b, part),
                    (Some(s), None) | (None, Some(s)) => s,
                    // A fixed body, or one no state has yet.
                    (None, None) => BodyState {
                        id: body.id,
                        position: body.position,
                        rotation: body.rotation,
                        linear_velocity: body.linear_velocity,
                        angular_velocity: body.angular_velocity,
                    },
                }
            })
            .collect();
        let mut own = None;
        if let (Some(id), Some(predicted)) = (self.body, &self.own)
            && let Some(body) = bodies.iter_mut().find(|b| b.id == id)
        {
            *body = *predicted;
            for i in 0..3 {
                body.position[i] += self.offset[i];
            }
            own = Some((id, self.number));
        }
        Some(Shown {
            tick: at,
            bodies,
            own,
        })
    }
}

/// Coast for at most one send interval. This affects presentation only.
/// Never carry this estimate into an acknowledged state or prediction.
fn coast(mut body: BodyState, ticks: f32) -> BodyState {
    let seconds = ticks.min(state::INTERVAL as f32) / kernel::TICKS_PER_SECOND as f32;
    for (p, v) in body.position.iter_mut().zip(body.linear_velocity) {
        *p += v * seconds;
    }
    body
}

#[test]
fn a_buffer_underrun_uses_one_send_interval_at_most() {
    let body = BodyState {
        id: 5,
        position: [0.; 3],
        rotation: [0., 0., 0., 1.],
        linear_velocity: [-3., 0., 6.],
        angular_velocity: [0.; 3],
    };
    let half = coast(body, 0.5);
    assert!((half.position[0] + 0.025).abs() < 0.000001);
    let far = coast(body, 100.);
    assert_eq!(far, coast(body, state::INTERVAL as f32));
    assert!((far.position[2] - 0.2).abs() < 0.000001);
}

/// The state a part of the way from one state to another: a straight line,
/// and for the rotation the shorter arc.
fn between(a: &BodyState, b: &BodyState, part: f32) -> BodyState {
    let mix = |a: f32, b: f32| a + (b - a) * part;
    let mix3 = |a: [f32; 3], b: [f32; 3]| [mix(a[0], b[0]), mix(a[1], b[1]), mix(a[2], b[2])];
    // A rotation and its negative are the same turn: take the nearer.
    let dot: f32 = (0..4).map(|i| a.rotation[i] * b.rotation[i]).sum();
    let sign = if dot < 0.0 { -1.0 } else { 1.0 };
    let mut rotation = [0.0; 4];
    for i in 0..4 {
        rotation[i] = mix(a.rotation[i], sign * b.rotation[i]);
    }
    let length = rotation.iter().map(|r| r * r).sum::<f32>().sqrt();
    if length > 0.0 {
        rotation = rotation.map(|r| r / length);
    } else {
        rotation = a.rotation;
    }
    BodyState {
        id: a.id,
        position: mix3(a.position, b.position),
        rotation,
        linear_velocity: mix3(a.linear_velocity, b.linear_velocity),
        angular_velocity: mix3(a.angular_velocity, b.angular_velocity),
    }
}

#[test]
fn the_same_rotation_with_either_sign_takes_the_short_arc() {
    let start = BodyState {
        id: 1,
        position: [0.0; 3],
        rotation: [0.0, 0.0, 0.0, 1.0],
        linear_velocity: [0.0; 3],
        angular_velocity: [0.0; 3],
    };
    // Two encodings of a 90 degree turn. Halfway must give +45 degrees.
    for sign in [-1.0, 1.0] {
        let q = sign * std::f32::consts::FRAC_1_SQRT_2;
        let end = BodyState {
            rotation: [0.0, 0.0, q, q],
            ..start
        };
        let [x, y, z, w] = between(&start, &end, 0.5).rotation;
        assert_eq!([x, y], [0.0; 2]);
        assert!(
            (z - 0.38268343).abs() < 1e-6 && (w - 0.9238795).abs() < 1e-6,
            "{z} {w}"
        );
    }
}

fn for_seat(input: &Input, player: u32) -> Input {
    let mut assigned = Input::default();
    for (_, action, value) in input.iter() {
        assigned.hold(player, action, value);
    }
    assigned
}
