//! The host: the one world, and what each peer is sent of it.

use crate::{Contacts, Event, INPUT_QUEUE, Line, QUIET_TICKS, state};
use kernel::{BodyKind, Edit, Input, Kernel, Result, Scene};
use std::{collections::BTreeMap, sync::Arc};

/// Where a peer is on its way in and out.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Stage {
    /// The link is there; the peer has not asked for the world.
    Linked,
    /// It has asked and is sent the world at the end of this frame.
    Asked,
    Joined,
    Gone,
}

struct Peer {
    line: Line,
    states: state::Sender,
    player: u32,
    stage: Stage,
    /// Inputs that have arrived and are not yet used, by their number.
    inputs: BTreeMap<u64, Input>,
    /// The number of the next input to use.
    next: u64,
    /// The number of the last input used.
    used: u64,
    /// True once the queue was long enough to start.
    started: bool,
    /// What the player holds: the last input used.
    held: Input,
    /// Ticks since anything came from the peer.
    quiet: u64,
    /// Lines from the peer that could not be read.
    refused: u64,
}

/// One tick of the host, for [`check`].
#[derive(Clone, Debug)]
pub struct Tick {
    /// The tick the world was at before the step.
    pub tick: u64,
    /// The edits applied before the step, in order.
    pub edits: Vec<Edit>,
    /// The input of the step: every player's.
    pub input: Input,
    /// The hash of the world after the step.
    pub hash: u64,
}

pub struct Host {
    kernel: Kernel,
    peers: Vec<Peer>,
    contacts: Contacts,
    events: Vec<Event>,
    record: Option<Vec<Tick>>,
    /// For each player and input number, the tick it was used in. Kept only
    /// with the record.
    used: BTreeMap<(u32, u64), u64>,
}

impl Host {
    pub fn new(mut kernel: Kernel) -> Self {
        kernel.keep_edits();
        let contacts = Contacts::of(&mut kernel);
        Self {
            kernel,
            peers: Vec::new(),
            contacts,
            events: Vec::new(),
            record: None,
            used: BTreeMap::new(),
        }
    }

    /// Keeps a record of every tick from now on (see [`check`]). For
    /// debugging: the record grows without limit.
    pub fn keep_record(&mut self) {
        self.record.get_or_insert_with(Vec::new);
    }

    pub fn record(&self) -> &[Tick] {
        self.record.as_deref().unwrap_or(&[])
    }

    /// The tick in which an input of a player was used, if a record is kept.
    pub fn used_at(&self, player: u32, input: u64) -> Option<u64> {
        self.used.get(&(player, input)).copied()
    }

    /// Takes a link to a peer and gives the peer a player number. The host's
    /// own player is 1; peers are numbered from 2 in the order they link.
    pub fn link(&mut self, line: Line) -> u32 {
        let player = self.peers.len() as u32 + 2;
        self.peers.push(Peer {
            line,
            states: state::Sender::default(),
            player,
            stage: Stage::Linked,
            inputs: BTreeMap::new(),
            next: 0,
            used: 0,
            started: false,
            held: Input::default(),
            quiet: 0,
            refused: 0,
        });
        player
    }

    pub fn world(&mut self) -> &mut Kernel {
        &mut self.kernel
    }

    pub fn tick(&self) -> u64 {
        self.kernel.tick()
    }

    /// The players whose peers are in the game now.
    pub fn players(&self) -> Vec<u32> {
        (self.peers.iter())
            .filter(|p| p.stage == Stage::Joined)
            .map(|p| p.player)
            .collect()
    }

    /// Every event so far.
    pub fn events(&self) -> &[Event] {
        &self.events
    }

    /// How many lines from a player's peer could not be read.
    pub fn refused(&self, player: u32) -> u64 {
        (self.peers.iter())
            .find(|p| p.player == player)
            .map_or(0, |p| p.refused)
    }

    /// What the link to a player's peer has done.
    pub fn line(&self, player: u32) -> Option<&Line> {
        (self.peers.iter())
            .find(|p| p.player == player)
            .map(|p| &p.line)
    }

    /// On loopback, the host requests a small window of numbered inputs.
    /// Drain the links without stepping. This prevents a faster window
    /// from spending another player's ticks while they are still loading.
    pub fn local_ready(&mut self) -> Result<bool> {
        let tick = self.tick();
        let mut ready = !self.peers.is_empty();
        for peer in &mut self.peers {
            if !peer.line.is_local() {
                return Err("only a loopback lobby waits for every input".into());
            }
            for line in peer.line.frame(tick) {
                peer.take_in(&line);
            }
            if peer.refused != 0 || peer.stage == Stage::Gone || peer.inputs.len() > 4 * INPUT_QUEUE
            {
                return Err(format!("invalid input from player {}", peer.player).into());
            }
            ready &= peer.inputs.contains_key(&(tick + 1));
        }
        Ok(ready)
    }

    /// Runs one frame: takes in what the peers sent, runs one tick with what
    /// every player holds, and sends the new state. `own` is what the host's
    /// own player holds. `before` runs before the step with the input of the
    /// tick: the place for the rules.
    pub fn frame(
        &mut self,
        now: u64,
        own: &Input,
        mut before: impl FnMut(&mut Kernel, &Input) -> Result<()>,
    ) -> Result<()> {
        let mut input = own.of(1);
        for peer in &mut self.peers {
            for line in peer.line.frame(now) {
                peer.take_in(&line);
            }
            if let Some(held) = peer.input_of_tick() {
                input.merge(held);
            }
        }

        let tick = self.kernel.tick();
        before(&mut self.kernel, &input)?;
        self.kernel.step(input.clone());
        let edits = self.kernel.take_edits();
        let events = self.contacts.after_tick(&mut self.kernel);
        if let Some(record) = &mut self.record {
            for peer in self.peers.iter().filter(|p| p.started) {
                self.used.entry((peer.player, peer.used)).or_insert(tick);
            }
            record.push(Tick {
                tick,
                edits: edits.clone(),
                input,
                hash: self.kernel.state_hash(),
            });
        }

        // What every peer is sent.
        let structure = self.kernel.structure();
        let fixed =
            |id: u64| (structure.bodies.iter()).any(|b| b.id == id && b.kind == BodyKind::Static);
        let sure: Vec<String> = (edits.iter())
            .filter(|e| changes_the_world(e, &fixed))
            .map(|e| format!("edit {}", e.to_text()))
            .chain((events.iter()).map(|e| format!("event {} {} {}", e.tick, e.body1, e.body2)))
            .collect();
        let tick = self.kernel.tick();
        // A collision or sudden displacement can change a trajectory between samples.
        let sample = tick.is_multiple_of(state::INTERVAL) || !events.is_empty() || edits.iter().any(|e| {
            matches!(e, Edit::Set(_, p) if p.linear_velocity.is_some() || p.position.is_some())
        });
        let mut bodies = None;
        self.events.extend(events);

        let mut world: Option<Scene> = None;
        for peer in &mut self.peers {
            let joining = peer.stage == Stage::Asked;
            match peer.stage {
                Stage::Linked | Stage::Gone => continue,
                Stage::Asked => {
                    let world = world.get_or_insert_with(|| self.kernel.world());
                    // The body the world gives this player, if any.
                    let body = (world.bodies.iter())
                        .find(|b| b.driven.is_some() && b.player == peer.player)
                        .map_or(0, |b| b.id);
                    peer.line
                        .send_sure(now, format!("you {} {body}", peer.player));
                    peer.line
                        .send_sure(now, format!("world {tick}\n{}", world.to_text()));
                    peer.stage = Stage::Joined;
                }
                Stage::Joined => {
                    for line in &sure {
                        peer.line.send_sure(now, line.clone());
                    }
                }
            }
            if joining || sample {
                let current = bodies.get_or_insert_with(|| moving(&mut self.kernel));
                let packet = peer.states.encode(tick, peer.used, current.clone());
                peer.line.send_packet(now, packet);
            }
        }
        Ok(())
    }

    /// The ordered loopback stream must include the exact final tick,
    /// even when the last input fell between scheduled samples.
    pub fn finish_local(&mut self) {
        let tick = self.tick();
        let mut bodies = None;
        for peer in &mut self.peers {
            if peer.stage == Stage::Joined && peer.line.is_local() && !peer.states.sent(tick) {
                let current = bodies.get_or_insert_with(|| moving(&mut self.kernel));
                let packet = peer.states.encode(tick, peer.used, current.clone());
                peer.line.send_packet(tick, packet);
            }
        }
    }
}

fn moving(kernel: &mut Kernel) -> Arc<[kernel::BodyState]> {
    let mut bodies = kernel.bodies();
    let mut definition = kernel.structure().bodies.iter();
    bodies.retain(|b| {
        let info = definition.next().expect("one definition per body");
        debug_assert_eq!(b.id, info.id);
        info.kind == BodyKind::Dynamic
    });
    bodies.into()
}

/// True for an edit a client must be told of: one that changes what the
/// world is made of. A sampled change to a moving pose or velocity already travels in
/// the binary patch. Sending the same edit reliably would duplicate it.
fn changes_the_world(edit: &Edit, fixed: &impl Fn(u64) -> bool) -> bool {
    match edit {
        Edit::Set(id, p) => {
            fixed(*id)
                || p.kind.is_some()
                || p.shape.is_some()
                || p.mass.is_some()
                || p.load.is_some()
                || p.driven.is_some()
                || p.player.is_some()
        }
        _ => true,
    }
}

impl Peer {
    /// Takes in one line from the peer. A line that cannot be read is
    /// counted and changes nothing: a peer cannot stop the host.
    fn take_in(&mut self, line: &str) {
        let words: Vec<&str> = line.splitn(4, ' ').collect();
        match words.as_slice() {
            ["join"] if self.stage == Stage::Linked => self.stage = Stage::Asked,
            ["leave"] => self.leave(),
            ["in", newest, count, inputs] if matches!(self.stage, Stage::Asked | Stage::Joined) => {
                if self.inputs_in(newest, count, inputs).is_none() {
                    self.refused += 1;
                }
            }
            _ => self.refused += 1,
        }
    }

    fn inputs_in(&mut self, newest: &str, count: &str, inputs: &str) -> Option<()> {
        let (newest, confirmed) = match newest.split_once('@') {
            Some((number, tick)) => (number, tick.parse::<u64>().ok()?),
            None => (newest, 0),
        };
        let newest: u64 = newest.parse().ok()?;
        let count: u64 = count.parse().ok()?;
        let inputs: Vec<&str> = inputs.split('|').collect();
        let first = newest.checked_add(1)?.checked_sub(count)?;
        if inputs.len() as u64 != count || count > 64 {
            return None;
        }
        let mut read = Vec::new();
        for text in &inputs {
            // Whatever player the peer names, the actions are its own
            // player's.
            let input = Input::parse(text).ok()?;
            let mut own = Input::default();
            for (_, action, value) in input.iter() {
                own.hold(self.player, action, value);
            }
            read.push(own);
        }
        for (number, input) in (first..).zip(read) {
            if number >= self.next {
                self.inputs.entry(number).or_insert(input);
            }
        }
        self.states.confirm(confirmed);
        self.quiet = 0;
        Some(())
    }

    fn leave(&mut self) {
        self.stage = Stage::Gone;
        self.inputs.clear();
        self.held = Input::default();
    }

    /// What the peer's player holds in this tick. `None` if the peer is not
    /// in the game.
    fn input_of_tick(&mut self) -> Option<&Input> {
        let local = self.line.is_local();
        if self.stage != Stage::Joined && !(local && self.stage == Stage::Asked) {
            return None;
        }
        self.quiet += 1;
        if self.quiet > QUIET_TICKS {
            self.leave();
            return None;
        }
        if !self.started && (local || self.inputs.len() >= INPUT_QUEUE) {
            self.started = true;
        }
        if self.started {
            // A queue that only grows means the peer's inputs come faster
            // than ticks pass: the oldest are passed over.
            while self.inputs.len() > 4 * INPUT_QUEUE {
                self.inputs.pop_first();
            }
            // The next input, or the first after a gap. With none, what was
            // held stays held.
            if let Some((number, input)) = self.inputs.pop_first() {
                self.held = input;
                self.used = number;
                self.next = number + 1;
            } else {
                // On an underrun the stick stays held, but the same press
                // or typed character must never be delivered twice.
                kernel::interface::clear_edges(&mut self.held, self.player);
            }
        }
        Some(&self.held)
    }
}

/// The debug check: runs a fresh kernel through a host's record from the
/// world the host began with, and compares the hash of the whole world after
/// every tick. An error names the first tick that differs.
pub fn check(scene: &Scene, record: &[Tick]) -> Result<()> {
    let mut kernel = Kernel::new(scene);
    for t in record {
        if kernel.tick() != t.tick {
            return Err(
                format!("the record goes from tick {} to {}", kernel.tick(), t.tick).into(),
            );
        }
        kernel.apply(&t.edits)?;
        kernel.step(t.input.clone());
        let hash = kernel.state_hash();
        if hash != t.hash {
            return Err(format!(
                "after tick {} the world's hash is {hash:016x}; the host had {:016x}",
                t.tick, t.hash
            )
            .into());
        }
    }
    Ok(())
}

#[test]
fn missing_input_carries_the_stick_and_pointer_but_never_a_click_or_text() {
    let (a, _b) = crate::link::pair();
    let mut host = Host::new(Kernel::new(&Scene::default()));
    host.link(Line::new(a, crate::Conditions::none()));
    let p = &mut host.peers[0];
    p.stage = Stage::Joined;
    p.started = true;
    p.inputs_in(
        "1",
        "1",
        "1:pointer_click 1:pointer_down 1:pointer_x=10 1:text_0=97 1:x=-1",
    )
    .unwrap();
    let first = p.input_of_tick().unwrap();
    assert_eq!(first.value(2, "text_0"), 97);
    assert!(first.held(2, "pointer_click"));
    let next = p.input_of_tick().unwrap();
    assert_eq!(next.to_text(), "2:pointer_down 2:pointer_x=10 2:x=-1");
}
