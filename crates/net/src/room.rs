//! A room: the players of one lobby, the lines of text they send each other,
//! and their voices.
//!
//! A room is built on a [`Platform`] and knows nothing about which one. The
//! game's own messages (the lines of `Host` and `Client`) go through
//! [`Room::send`] and [`Room::lines`]. Voice goes through
//! [`Room::voice_frame`], which the caller runs once per 20 ms.
//!
//! Voice frames may be lost and may come late. Each speaker's frames are
//! numbered. A listener keeps a few frames of each speaker before it starts
//! to play them, plays one per call, and plays silence for a number that has
//! not arrived when its turn comes.

use crate::platform::{Channel, LobbyId, LobbyView, Platform, PlayerId, VOICE_FRAME};
use kernel::Result;
use std::collections::BTreeMap;

/// Seats in a room: the game is for four.
pub const SEATS: usize = 4;
/// Frames of a speaker a listener holds before it plays the first: 40 ms.
pub const VOICE_DEPTH: usize = 2;

/// What a listener has done with the voice frames of the others.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct VoiceCount {
    /// Frames played as they were spoken.
    pub heard: u64,
    /// Frames that had not arrived at their turn: silence was played.
    pub lost: u64,
    /// Frames that arrived after their turn, or twice, and were dropped.
    pub late: u64,
}

#[derive(Default)]
struct Speaker {
    /// Frames that wait for their turn, by number.
    waiting: BTreeMap<u32, Vec<i16>>,
    /// The number whose turn is next. `None` while the first frames gather.
    next: Option<u32>,
}

pub struct Room<P: Platform> {
    platform: P,
    /// The number of the next frame this player speaks.
    spoken: u32,
    speakers: BTreeMap<PlayerId, Speaker>,
    count: VoiceCount,
}

impl<P: Platform> Room<P> {
    /// Opens a room of [`SEATS`] seats. This player hosts it.
    pub fn open(mut platform: P) -> Result<Self> {
        platform.create_lobby(SEATS)?;
        Ok(Self::of(platform))
    }

    /// Takes a seat in the room of a lobby.
    pub fn join(mut platform: P, lobby: LobbyId) -> Result<Self> {
        platform.join_lobby(lobby)?;
        Ok(Self::of(platform))
    }

    fn of(platform: P) -> Self {
        Self {
            platform,
            spoken: 0,
            speakers: BTreeMap::new(),
            count: VoiceCount::default(),
        }
    }

    pub fn me(&self) -> PlayerId {
        self.platform.me()
    }

    /// The platform under the room, for what only it can do (the microphone).
    pub fn platform(&mut self) -> &mut P {
        &mut self.platform
    }

    /// The lobby as it is now. `None` after [`Room::leave`].
    pub fn lobby(&self) -> Option<LobbyView> {
        self.platform.lobby()
    }

    /// True if this player owns the state of the game (decision 0010): the
    /// owner of the lobby.
    pub fn is_host(&self) -> bool {
        self.lobby().is_some_and(|l| l.owner == self.me())
    }

    /// The members other than this player, in the order they joined.
    pub fn others(&self) -> Vec<PlayerId> {
        let me = self.me();
        let members = self.lobby().map(|l| l.members).unwrap_or_default();
        members.into_iter().filter(|m| *m != me).collect()
    }

    pub fn leave(&mut self) {
        self.platform.voice_capture(false);
        self.platform.leave_lobby();
        self.speakers.clear();
    }

    /// Sends one line of text to one member. It arrives once, in order.
    pub fn send(&mut self, to: PlayerId, line: &str) -> Result<()> {
        self.platform.send(to, Channel::Game, line.as_bytes())
    }

    /// Sends one line of text to every other member.
    pub fn send_all(&mut self, line: &str) -> Result<()> {
        for to in self.others() {
            self.send(to, line)?;
        }
        Ok(())
    }

    /// The lines that have arrived since the last call, with their senders,
    /// in the order they arrived.
    pub fn lines(&mut self) -> Result<Vec<(PlayerId, String)>> {
        let packets = self.platform.receive(Channel::Game);
        (packets.into_iter())
            .map(|p| {
                let line = String::from_utf8(p.bytes)
                    .map_err(|_| format!("player {} sent a line that is not text", p.from))?;
                Ok((p.from, line))
            })
            .collect()
    }

    /// Turns this player's microphone on or off.
    pub fn talk(&mut self, on: bool) {
        self.platform.voice_capture(on);
    }

    /// One step of voice; call it once per 20 ms. Sends what this player
    /// has spoken to the others, takes in what has arrived, and returns the
    /// frame to play now for each speaker whose turn has a frame or a gap.
    /// A speaker who is not talking is not in the answer.
    pub fn voice_frame(&mut self) -> Result<BTreeMap<PlayerId, Vec<i16>>> {
        let others = self.others();
        while let Some(frame) = self.platform.voice_read() {
            let mut bytes = self.spoken.to_le_bytes().to_vec();
            bytes.extend_from_slice(&frame);
            // The number wraps after 2.7 years of talk; a session is 20 minutes.
            self.spoken = self.spoken.wrapping_add(1);
            for to in &others {
                self.platform.send(*to, Channel::Voice, &bytes)?;
            }
        }

        for packet in self.platform.receive(Channel::Voice) {
            let Some((number, frame)) = packet.bytes.split_first_chunk::<4>() else {
                return Err(
                    format!("player {} sent a voice frame with no number", packet.from).into(),
                );
            };
            let number = u32::from_le_bytes(*number);
            let samples = self.platform.voice_decode(frame)?;
            let speaker = self.speakers.entry(packet.from).or_default();
            let passed = speaker.next.is_some_and(|next| number < next);
            if passed || speaker.waiting.contains_key(&number) {
                self.count.late += 1;
            } else {
                speaker.waiting.insert(number, samples);
            }
        }

        // A member who left is not played.
        self.speakers.retain(|id, _| others.contains(id));
        let mut out = BTreeMap::new();
        for (id, speaker) in &mut self.speakers {
            if speaker.next.is_none() && speaker.waiting.len() >= VOICE_DEPTH {
                speaker.next = speaker.waiting.keys().next().copied();
            }
            let Some(next) = speaker.next else { continue };
            match speaker.waiting.remove(&next) {
                Some(samples) => {
                    self.count.heard += 1;
                    out.insert(*id, samples);
                }
                // Later frames wait: this one did not come.
                None if !speaker.waiting.is_empty() => {
                    self.count.lost += 1;
                    out.insert(*id, vec![0; VOICE_FRAME]);
                }
                // Nothing waits: the speaker has stopped, or is behind. The
                // next frames gather again before they are played.
                None => {
                    speaker.next = None;
                    continue;
                }
            }
            speaker.next = Some(next.wrapping_add(1));
        }
        Ok(out)
    }

    pub fn voice_count(&self) -> VoiceCount {
        self.count
    }
}

/// The frames of several speakers as one frame to play: the sum, held within
/// the range of a sample.
pub fn mix(frames: &BTreeMap<PlayerId, Vec<i16>>) -> Vec<i16> {
    let mut out = vec![0i16; VOICE_FRAME];
    for frame in frames.values() {
        for (o, s) in out.iter_mut().zip(frame) {
            *o = o.saturating_add(*s);
        }
    }
    out
}
