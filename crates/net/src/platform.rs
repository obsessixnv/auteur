//! The platform: what the game needs from the service that brings players
//! together. Lobbies, messages between players, and voice.
//!
//! This is the one module that knows a platform exists. Everything else uses
//! the [`Platform`] trait. Today it has one implementation, [`Local`]: a
//! stand-in that lives in this process, with no account and no network. A
//! Steam implementation goes here later, as a second type with the same
//! trait, and nothing outside this module changes.
//!
//! The trait is shaped after what such a service gives: a lobby with seats
//! and one owner, a message to one player on a channel, and voice as
//! compressed frames that the service captures and decodes. It has not been
//! checked against Steam's own documentation.

use kernel::Result;
use std::{
    collections::{BTreeMap, VecDeque},
    sync::{Arc, Mutex, MutexGuard},
};

pub type PlayerId = u64;
pub type LobbyId = u64;

/// Samples of voice per second. One channel, 16 bits.
pub const VOICE_RATE: usize = 16_000;
/// Samples in one frame of voice: 20 ms.
pub const VOICE_FRAME: usize = 320;

/// What a message is for. The two kinds travel differently.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub enum Channel {
    /// Every message arrives, once, in the order sent.
    Game,
    /// A message may be lost. One that arrives is whole.
    Voice,
}

/// A lobby as one of its members sees it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct LobbyView {
    pub id: LobbyId,
    /// The member who hosts. If the owner leaves, the platform names the
    /// member who has been in the lobby longest.
    pub owner: PlayerId,
    /// In the order they joined.
    pub members: Vec<PlayerId>,
    pub seats: usize,
}

/// A message from another player.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Packet {
    pub from: PlayerId,
    pub bytes: Vec<u8>,
}

/// One player's connection to the platform.
pub trait Platform {
    fn me(&self) -> PlayerId;

    /// Makes a lobby with this many seats and takes the first. This player
    /// is its owner.
    fn create_lobby(&mut self, seats: usize) -> Result<LobbyId>;
    /// Takes a seat in a lobby. Refused if it is full or not there.
    fn join_lobby(&mut self, lobby: LobbyId) -> Result<()>;
    /// Gives the seat up. Does nothing for a player with no seat.
    fn leave_lobby(&mut self);
    /// The lobby this player sits in, as it is now.
    fn lobby(&self) -> Option<LobbyView>;

    /// Sends bytes to a player of the same lobby.
    fn send(&mut self, to: PlayerId, channel: Channel, bytes: &[u8]) -> Result<()>;
    /// Everything that has arrived on a channel since the last call.
    fn receive(&mut self, channel: Channel) -> Vec<Packet>;

    /// Turns the microphone on or off.
    fn voice_capture(&mut self, on: bool);
    /// The next captured frame of voice, compressed, if a whole one is ready.
    fn voice_read(&mut self) -> Option<Vec<u8>>;
    /// A compressed frame as samples.
    fn voice_decode(&self, bytes: &[u8]) -> Result<Vec<i16>>;
}

// ---- the stand-in ----

struct Lobby {
    owner: PlayerId,
    members: Vec<PlayerId>,
    seats: usize,
}

#[derive(Default)]
struct Shared {
    lobbies: BTreeMap<LobbyId, Lobby>,
    last_lobby: LobbyId,
    inboxes: BTreeMap<(PlayerId, Channel), VecDeque<Packet>>,
    /// Every so many voice messages, one is lost. 0 for none.
    lose_every: u64,
    voice_sent: u64,
}

impl Shared {
    fn lobby_of(&self, player: PlayerId) -> Option<(LobbyId, &Lobby)> {
        (self.lobbies.iter())
            .find(|(_, l)| l.members.contains(&player))
            .map(|(id, l)| (*id, l))
    }

    fn leave(&mut self, player: PlayerId) {
        let Some((id, _)) = self.lobby_of(player) else {
            return;
        };
        let lobby = self.lobbies.get_mut(&id).expect("just found");
        lobby.members.retain(|m| *m != player);
        match lobby.members.first() {
            // The owner's seat passes to the member who joined first.
            Some(first) if lobby.owner == player => lobby.owner = *first,
            Some(_) => {}
            None => {
                self.lobbies.remove(&id);
            }
        }
        // What was on its way to a player who left is dropped.
        self.inboxes.retain(|(to, _), _| *to != player);
    }
}

/// The stand-in platform: every player made from one hub can meet the others.
#[derive(Clone, Default)]
pub struct Hub {
    shared: Arc<Mutex<Shared>>,
}

impl Hub {
    pub fn new() -> Self {
        Self::default()
    }

    /// From now on every `n`th voice message sent through this hub is lost;
    /// 0 for none. Game messages are never lost.
    pub fn lose_every(&self, n: u64) {
        let mut shared = lock(&self.shared);
        shared.lose_every = n;
        shared.voice_sent = 0;
    }

    /// A player's connection. The caller chooses the ID; two connections
    /// with one ID are one player.
    pub fn player(&self, id: PlayerId) -> Local {
        Local {
            shared: self.shared.clone(),
            id,
            capturing: false,
            microphone: Vec::new(),
        }
    }
}

fn lock(shared: &Arc<Mutex<Shared>>) -> MutexGuard<'_, Shared> {
    // A panic elsewhere while the lock was held leaves the data as it was.
    shared.lock().unwrap_or_else(|e| e.into_inner())
}

/// One player on the stand-in platform.
pub struct Local {
    shared: Arc<Mutex<Shared>>,
    id: PlayerId,
    capturing: bool,
    /// Samples spoken and not yet read as frames.
    microphone: Vec<i16>,
}

impl Local {
    /// Stands for the microphone: these samples were spoken. They are kept
    /// only while capture is on.
    pub fn speak(&mut self, samples: &[i16]) {
        if self.capturing {
            self.microphone.extend_from_slice(samples);
        }
    }
}

impl Platform for Local {
    fn me(&self) -> PlayerId {
        self.id
    }

    fn create_lobby(&mut self, seats: usize) -> Result<LobbyId> {
        if seats == 0 {
            return Err("a lobby needs at least one seat".into());
        }
        let mut shared = lock(&self.shared);
        shared.leave(self.id);
        shared.last_lobby += 1;
        let id = shared.last_lobby;
        let lobby = Lobby {
            owner: self.id,
            members: vec![self.id],
            seats,
        };
        shared.lobbies.insert(id, lobby);
        Ok(id)
    }

    fn join_lobby(&mut self, lobby: LobbyId) -> Result<()> {
        let mut shared = lock(&self.shared);
        let found =
            (shared.lobbies.get(&lobby)).ok_or_else(|| format!("there is no lobby {lobby}"))?;
        if found.members.contains(&self.id) {
            return Ok(());
        }
        if found.members.len() >= found.seats {
            return Err(
                format!("lobby {lobby} is full: all {} seats are taken", found.seats).into(),
            );
        }
        shared.leave(self.id);
        let found = shared.lobbies.get_mut(&lobby).expect("found above");
        found.members.push(self.id);
        Ok(())
    }

    fn leave_lobby(&mut self) {
        lock(&self.shared).leave(self.id);
    }

    fn lobby(&self) -> Option<LobbyView> {
        let shared = lock(&self.shared);
        let (id, lobby) = shared.lobby_of(self.id)?;
        Some(LobbyView {
            id,
            owner: lobby.owner,
            members: lobby.members.clone(),
            seats: lobby.seats,
        })
    }

    fn send(&mut self, to: PlayerId, channel: Channel, bytes: &[u8]) -> Result<()> {
        let mut shared = lock(&self.shared);
        let together = (shared.lobby_of(self.id))
            .is_some_and(|(_, l)| to != self.id && l.members.contains(&to));
        if !together {
            return Err(format!("player {to} is not in a lobby with player {}", self.id).into());
        }
        if channel == Channel::Voice {
            shared.voice_sent += 1;
            if shared.lose_every != 0 && shared.voice_sent % shared.lose_every == 0 {
                return Ok(());
            }
        }
        let packet = Packet {
            from: self.id,
            bytes: bytes.to_vec(),
        };
        (shared.inboxes.entry((to, channel)).or_default()).push_back(packet);
        Ok(())
    }

    fn receive(&mut self, channel: Channel) -> Vec<Packet> {
        let mut shared = lock(&self.shared);
        match shared.inboxes.get_mut(&(self.id, channel)) {
            Some(inbox) => inbox.drain(..).collect(),
            None => Vec::new(),
        }
    }

    fn voice_capture(&mut self, on: bool) {
        self.capturing = on;
        if !on {
            self.microphone.clear();
        }
    }

    fn voice_read(&mut self) -> Option<Vec<u8>> {
        if self.microphone.len() < VOICE_FRAME {
            return None;
        }
        let frame: Vec<u8> = (self.microphone.drain(..VOICE_FRAME))
            .map(compress)
            .collect();
        Some(frame)
    }

    fn voice_decode(&self, bytes: &[u8]) -> Result<Vec<i16>> {
        if bytes.len() != VOICE_FRAME {
            return Err(format!(
                "a frame of voice is {VOICE_FRAME} bytes, this one is {}",
                bytes.len()
            )
            .into());
        }
        Ok(bytes.iter().map(|b| expand(*b)).collect())
    }
}

// The stand-in's voice format: one byte per sample, on a logarithmic scale
// (the mu-law of telephone lines). Small samples keep small steps.

const BIAS: i32 = 0x84;
const CLIP: i32 = 32_635;

fn compress(sample: i16) -> u8 {
    let (sign, size) = match sample as i32 {
        s if s < 0 => (0x80, -s),
        s => (0, s),
    };
    let size = size.min(CLIP) + BIAS;
    // The highest set bit, from bit 7 (exponent 0) to bit 14 (exponent 7).
    let exponent = (24 - size.leading_zeros() as i32).clamp(0, 7);
    let mantissa = (size >> (exponent + 3)) & 0x0f;
    !(sign | exponent << 4 | mantissa) as u8
}

fn expand(byte: u8) -> i16 {
    let byte = !byte as i32;
    let (exponent, mantissa) = ((byte >> 4) & 7, byte & 0x0f);
    let size = (((mantissa << 3) + BIAS) << exponent) - BIAS;
    (if byte & 0x80 != 0 { -size } else { size }) as i16
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Tolerance: a sample comes back within one sixteenth of its size plus
    /// 4, the step of the scale. Every one of the 65536 samples is tried.
    #[test]
    fn every_sample_survives_the_voice_format() {
        let mut worst = 0.0f32;
        for sample in i16::MIN..=i16::MAX {
            let back = expand(compress(sample)) as i32;
            let sample = (sample as i32).clamp(-CLIP, CLIP);
            let error = (back - sample).abs();
            let allowed = sample.abs() / 16 + 4;
            assert!(error <= allowed, "{sample} came back as {back}");
            worst = worst.max(error as f32 / (sample.abs() as f32 + 64.0));
        }
        println!("worst error relative to the sample (plus 64): {worst:.4}");
    }
}
