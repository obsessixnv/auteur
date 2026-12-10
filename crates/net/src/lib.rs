//! Two peers and one world: a host that owns the state, and a client that
//! predicts (docs/decisions/0010).
//!
//! Both peers run the same deterministic kernel. The host decides which
//! input is applied at which tick and says so, with the hash of its world
//! after every tick. The client runs ahead of what it has heard from the
//! host, applying its own inputs at once: that is the prediction. Each tick
//! of the host then either confirms the client's own tick, input and hash,
//! or shows that the client was wrong. If it was wrong, the client asks for
//! the host's state and goes on from that.
//!
//! A peer that joins late gets state from the host the same way.

pub mod link;
pub mod platform;
pub mod room;

use kernel::{BodyKind, Input, InputLog, Kernel, Result, Snapshot};
use std::collections::{BTreeMap, BTreeSet, VecDeque};

/// Something that happened in the world at a tick: two dynamic bodies began
/// to touch. Both peers find events the same way, each in its own world.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Event {
    /// The tick at which the two bodies touch for the first time.
    pub tick: u64,
    pub body1: u64,
    pub body2: u64,
}

/// Finds events in a world, one tick after the other.
#[derive(Default)]
struct Contacts {
    touching: BTreeSet<(u64, u64)>,
}

impl Contacts {
    /// The pairs of dynamic bodies that touch now.
    fn now(kernel: &mut Kernel) -> BTreeSet<(u64, u64)> {
        let dynamic: Vec<u64> = (kernel.structure().bodies.iter())
            .filter(|b| b.kind == BodyKind::Dynamic)
            .map(|b| b.id)
            .collect();
        let mut touching = BTreeSet::new();
        for (i, a) in dynamic.iter().enumerate() {
            for b in &dynamic[i + 1..] {
                if kernel.gap(*a, *b) == Some(0.0) {
                    touching.insert((*a, *b));
                }
            }
        }
        touching
    }

    /// Starts from the world as it is, with no event for what touches now.
    fn of(kernel: &mut Kernel) -> Self {
        Self {
            touching: Self::now(kernel),
        }
    }

    /// Call after every tick: the events of that tick.
    fn after_tick(&mut self, kernel: &mut Kernel) -> Vec<Event> {
        let now = Self::now(kernel);
        let tick = kernel.tick();
        let began = now.difference(&self.touching);
        let events = began
            .map(|(a, b)| Event {
                tick,
                body1: *a,
                body2: *b,
            })
            .collect();
        self.touching = now;
        events
    }
}

/// One end of a link, with simulated lag: every line is held back until
/// `lag` frames after it was sent. Time is the frame number the caller
/// gives, which stands for 1/60 s, so the lag is exact and the same in every
/// run. Lightyear carries the lines; it brings them within one or two
/// frames, and the rest of the lag is waited out here.
pub struct Lagged {
    end: link::End,
    lag: u64,
    held: VecDeque<(u64, String)>,
    /// For every line that arrived: the frame it was sent and the frame it
    /// was handed over.
    pub arrivals: Vec<(u64, u64)>,
}

impl Lagged {
    pub fn new(end: link::End, lag: u64) -> Self {
        assert!(lag >= 2, "Lightyear itself needs up to two frames");
        Self {
            end,
            lag,
            held: VecDeque::new(),
            arrivals: Vec::new(),
        }
    }

    pub fn send(&mut self, now: u64, line: &str) {
        self.end.send(format!("{now} {line}"));
    }

    /// One frame: sends what is queued and gives the lines whose lag is over.
    pub fn frame(&mut self, now: u64) -> Vec<String> {
        for line in self.end.frame() {
            let (sent, line) = line.split_once(' ').expect("a line starts with its frame");
            let sent: u64 = sent.parse().expect("a line starts with its frame");
            self.held.push_back((sent, line.to_string()));
        }
        let mut out = Vec::new();
        while self
            .held
            .front()
            .is_some_and(|(sent, _)| sent + self.lag <= now)
        {
            let (sent, line) = self.held.pop_front().unwrap();
            self.arrivals.push((sent, now));
            out.push(line);
        }
        out
    }
}

fn input_of(words: &[&str]) -> Result<Input> {
    let n = |w: &str| w.parse::<i32>().map_err(|_| format!("bad number `{w}`"));
    Ok(Input {
        x: n(words[0])?,
        y: n(words[1])?,
        z: n(words[2])?,
    })
}

fn events_text(events: &[Event]) -> String {
    let words: Vec<String> = events
        .iter()
        .map(|e| format!(" {}-{}", e.body1, e.body2))
        .collect();
    words.concat()
}

/// The peer that owns the state.
pub struct Host {
    kernel: Kernel,
    link: Lagged,
    contacts: Contacts,
    /// Inputs that have arrived, by the tick they are for.
    pending: BTreeMap<u64, Input>,
    /// Every event, with the frame in which the host's world had it.
    pub events: Vec<(Event, u64)>,
    /// Inputs that arrived after their tick was over. Each is applied at the
    /// tick the host is at, and the client that sent it will find out.
    pub late_inputs: u32,
    /// How many times a peer was given the state. Until the first time there
    /// is no one to tell anything.
    pub states_sent: u32,
}

impl Host {
    pub fn new(kernel: Kernel, link: Lagged) -> Self {
        let mut kernel = kernel;
        Self {
            contacts: Contacts::of(&mut kernel),
            kernel,
            link,
            pending: BTreeMap::new(),
            events: Vec::new(),
            late_inputs: 0,
            states_sent: 0,
        }
    }

    pub fn tick(&self) -> u64 {
        self.kernel.tick()
    }

    pub fn hash(&mut self) -> u64 {
        self.kernel.state_hash()
    }

    pub fn link(&self) -> &Lagged {
        &self.link
    }

    /// One frame: takes what arrived, runs one tick and says what it did.
    pub fn frame(&mut self, now: u64) -> Result<()> {
        for line in self.link.frame(now) {
            let words: Vec<&str> = line.split_whitespace().collect();
            match words.as_slice() {
                // A peer needs the state. The host's world becomes a cold
                // fork of itself (decision 0002), so that the state it sends
                // and the world it goes on with are the same world.
                ["join"] => {
                    self.kernel = self.kernel.cold_fork();
                    self.contacts = Contacts::of(&mut self.kernel);
                    self.link
                        .send(now, &format!("state\n{}", self.kernel.snapshot().to_text()));
                    self.states_sent += 1;
                }
                ["input", tick, rest @ ..] if rest.len() == 3 => {
                    let tick: u64 = tick.parse().map_err(|_| format!("bad tick `{tick}`"))?;
                    let input = input_of(rest)?;
                    if tick >= self.kernel.tick() {
                        self.pending.insert(tick, input);
                    } else {
                        self.late_inputs += 1;
                        self.pending.insert(self.kernel.tick(), input);
                    }
                }
                _ => return Err(format!("the host does not know the line `{line}`").into()),
            }
        }
        let tick = self.kernel.tick();
        let input = self.pending.remove(&tick).unwrap_or_default();
        self.kernel.step(input);
        let events = self.contacts.after_tick(&mut self.kernel);
        self.events.extend(events.iter().map(|e| (*e, now)));
        if self.states_sent == 0 {
            return Ok(());
        }
        self.link.send(
            now,
            &format!(
                "tick {tick} {} {} {} {:016x}{}",
                input.x,
                input.y,
                input.z,
                self.kernel.state_hash(),
                events_text(&events)
            ),
        );
        Ok(())
    }
}

/// What the client did at a tick it ran ahead of the host.
struct Predicted {
    input: Input,
    hash: u64,
    events: Vec<Event>,
}

/// An event as the client had it: predicted in its own world first, then
/// confirmed by the host.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Seen {
    pub event: Event,
    /// The frame in which the client's own world had the event. `None` if
    /// the client first heard of it from the host.
    pub predicted: Option<u64>,
    /// The frame in which the host's word for that tick arrived.
    pub confirmed: u64,
}

/// The peer that predicts.
pub struct Client {
    link: Lagged,
    /// How many ticks the client stays ahead of the last tick it has heard
    /// of from the host.
    lead: u64,
    /// `None` until the host's state has arrived.
    kernel: Option<Kernel>,
    contacts: Contacts,
    /// The host has run every tick before this one, as far as it has said.
    host_tick: u64,
    /// The ticks run ahead, not yet confirmed.
    ahead: BTreeMap<u64, (Predicted, u64)>,
    /// Waiting for the host's state: nothing else is taken in.
    waiting: bool,
    /// Every confirmed event, in the host's order.
    pub events: Vec<Seen>,
    /// Ticks the host has confirmed: the client had the same input and hash.
    pub confirmed_ticks: u64,
    /// Ticks at which the client had a different input or hash than the host.
    pub wrong_ticks: u32,
    /// How many times the client took the host's state: once to join, and
    /// once more each time it was wrong.
    pub states_taken: u32,
}

impl Client {
    /// A client that will ask the host for the state in its first frame.
    /// `lag` is the lag of the link, one way, in frames.
    pub fn new(link: Lagged, lag: u64) -> Self {
        // An input for tick t leaves when the newest tick heard of is
        // t - lead. That news is `lag` frames old and the input needs `lag`
        // frames more, and each way Lightyear and the frame order can add
        // one: the host is then at most at tick t - lead + 2 * lag + 3.
        Self::with_lead(link, 2 * lag + 4)
    }

    /// Like [`Client::new`] with a lead chosen by hand. With too small a
    /// lead, inputs reach the host late and the client's prediction is wrong.
    pub fn with_lead(link: Lagged, lead: u64) -> Self {
        Self {
            link,
            lead,
            kernel: None,
            contacts: Contacts::default(),
            host_tick: 0,
            ahead: BTreeMap::new(),
            waiting: false,
            events: Vec::new(),
            confirmed_ticks: 0,
            wrong_ticks: 0,
            states_taken: 0,
        }
    }

    /// The tick of the client's own world, which runs ahead of the host's.
    pub fn tick(&self) -> Option<u64> {
        self.kernel.as_ref().map(Kernel::tick)
    }

    /// The client's own world: the prediction.
    pub fn world(&mut self) -> Option<&mut Kernel> {
        self.kernel.as_mut()
    }

    /// The hash the client had for its own world after tick `tick`, while
    /// that tick is still not confirmed.
    pub fn predicted_hash(&self, tick: u64) -> Option<u64> {
        self.ahead.get(&tick).map(|(p, _)| p.hash)
    }

    pub fn link(&self) -> &Lagged {
        &self.link
    }

    fn ask_for_state(&mut self, now: u64) {
        self.link.send(now, "join");
        self.waiting = true;
        self.ahead.clear();
    }

    /// One frame: takes what arrived from the host, then runs its own world
    /// ahead with the inputs `inputs` has for those ticks.
    pub fn frame(&mut self, now: u64, inputs: &InputLog) -> Result<()> {
        if self.kernel.is_none() && !self.waiting {
            self.ask_for_state(now);
        }
        for line in self.link.frame(now) {
            if let Some(text) = line.strip_prefix("state\n") {
                let mut kernel = Kernel::restore(&Snapshot::parse(text)?)?;
                self.contacts = Contacts::of(&mut kernel);
                self.host_tick = kernel.tick();
                self.kernel = Some(kernel);
                self.waiting = false;
                self.states_taken += 1;
                continue;
            }
            if self.waiting {
                // Said before the state that is on its way.
                continue;
            }
            let words: Vec<&str> = line.split_whitespace().collect();
            let ["tick", tick, x, y, z, hash, events @ ..] = words.as_slice() else {
                return Err(format!("the client does not know the line `{line}`").into());
            };
            let tick: u64 = tick.parse().map_err(|_| format!("bad tick `{tick}`"))?;
            let input = input_of(&[x, y, z])?;
            let hash = u64::from_str_radix(hash, 16).map_err(|_| format!("bad hash `{hash}`"))?;
            let mut said = Vec::new();
            for e in events {
                let pair = e
                    .split_once('-')
                    .and_then(|(a, b)| Some((a.parse().ok()?, b.parse().ok()?)));
                let (body1, body2) = pair.ok_or_else(|| format!("bad event `{e}`"))?;
                said.push(Event {
                    tick: tick + 1,
                    body1,
                    body2,
                });
            }
            let kernel = self.kernel.as_mut().expect("a state came before any tick");
            if tick < self.host_tick {
                continue;
            }
            self.host_tick = tick + 1;
            let (mine, predicted_in) = match self.ahead.remove(&tick) {
                Some((p, frame)) => (p, Some(frame)),
                // Not run ahead yet: run it now with the host's input.
                None => {
                    assert_eq!(kernel.tick(), tick, "the host's ticks come in order");
                    kernel.step(input);
                    let events = self.contacts.after_tick(kernel);
                    let hash = kernel.state_hash();
                    (
                        Predicted {
                            input,
                            hash,
                            events,
                        },
                        None,
                    )
                }
            };
            if mine.input != input || mine.hash != hash || mine.events != said {
                // The host owns the state: its word stands and the client's
                // own world from this tick on is thrown away.
                self.wrong_ticks += 1;
                self.ask_for_state(now);
                continue;
            }
            self.confirmed_ticks += 1;
            self.events.extend(said.into_iter().map(|event| Seen {
                event,
                predicted: predicted_in,
                confirmed: now,
            }));
        }
        // The prediction: run ahead of the host with this peer's own inputs,
        // and send each to the host with the tick it is for.
        if let Some(kernel) = self.kernel.as_mut().filter(|_| !self.waiting) {
            while kernel.tick() < self.host_tick + self.lead {
                let tick = kernel.tick();
                let input = inputs.at(tick);
                if input != Input::default() {
                    self.link.send(
                        now,
                        &format!("input {tick} {} {} {}", input.x, input.y, input.z),
                    );
                }
                kernel.step(input);
                let events = self.contacts.after_tick(kernel);
                let hash = kernel.state_hash();
                self.ahead.insert(
                    tick,
                    (
                        Predicted {
                            input,
                            hash,
                            events,
                        },
                        now,
                    ),
                );
            }
        }
        Ok(())
    }
}
