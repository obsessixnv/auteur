//! Decouple irregular window updates from the sound device. A producer
//! sends whole ticks. Only the player owns a cursor into a tick.
use bevy::{
    audio::{ChannelCount, SampleRate, Source},
    prelude::*,
};
use std::{
    collections::VecDeque,
    sync::{
        Mutex,
        mpsc::{Receiver, SyncSender, TryRecvError, sync_channel},
    },
    time::{Duration, Instant},
};
use store::sound::RATE;

const SAMPLES: usize = 2 * (RATE / kernel::TICKS_PER_SECOND) as usize;
type Tick = [i16; SAMPLES];

// A window can catch up five ticks at once. Allow another three for
// a device read (~46 ms at 44.1 kHz). Only build up this reserve at
// startup or after a genuine underrun.
const RESERVE: usize = 8;
const CAPACITY: usize = 24;
// The mixer reads ahead of the speakers. Run silence through the device
// after the final tick, including after games shorter than the reserve.
const TAIL: usize = 12;
const DEADLINE: Duration = Duration::from_secs(1);

#[derive(Resource)]
struct Output {
    sender: Option<Feed>,
    player: Entity,
}

// Bevy requires a shareable asset. The only lock hands off the receiver
// once, before playback. The device never takes a lock on the asset.
#[derive(Asset, TypePath)]
pub(super) struct Mix(Mutex<Option<Receiver<Tick>>>);

/// A local session owns the producer. Once attached, playback never
/// depends on the interval between redraws of the window.
pub struct Feed(SyncSender<Tick>);
pub struct Speaker(Receiver<Tick>);

pub fn sound_pipe() -> (Feed, Speaker) {
    let (sender, receiver) = sync_channel(CAPACITY);
    (Feed(sender), Speaker(receiver))
}

impl Feed {
    pub fn append(&self, pcm: &[i16]) {
        let (ticks, rest) = pcm.as_chunks::<SAMPLES>();
        assert!(rest.is_empty(), "a mixed tick must be complete");
        for tick in ticks {
            // With a stopped or missing device, retain only the bounded
            // prefix. Never wait for the device or split a stereo frame.
            if self.0.try_send(*tick).is_err() {
                break;
            }
        }
    }
}

impl Speaker {
    pub(crate) fn attach(self, world: &mut World, sender: Option<Feed>) {
        let source = world
            .resource_mut::<Assets<Mix>>()
            .add(Mix(Mutex::new(Some(self.0))));
        let player = world.spawn(AudioPlayer(source)).id();
        world.insert_resource(Output { sender, player });
    }
}

pub(super) fn play(world: &mut World, pcm: &[i16]) {
    if !world.contains_resource::<Output>() {
        let (sender, speaker) = sound_pipe();
        speaker.attach(world, Some(sender));
    }
    if let Some(feed) = &world.resource::<Output>().sender {
        feed.append(pcm);
    }
}

#[derive(Resource)]
pub(crate) struct Draining {
    player: Entity,
    since: Instant,
}

/// Closing the sender lets even a partially filled reserve play out.
/// Query once per window update. Bevy skips attaching a sink entirely
/// when no device is available.
pub(crate) fn drained(world: &mut World) -> bool {
    if let Some(output) = world.remove_resource::<Output>() {
        world.insert_resource(Draining {
            player: output.player,
            since: Instant::now(),
        });
    }
    world.get_resource::<Draining>().is_none_or(|wait| {
        wait.since.elapsed() >= DEADLINE
            || world
                .get::<AudioSink>(wait.player)
                .is_none_or(AudioSinkPlayback::empty)
    })
}

pub(super) struct Player {
    receiver: Receiver<Tick>,
    reserve: VecDeque<Tick>,
    running: bool,
    tick: Tick,
    at: usize,
    tail: usize,
}

impl Decodable for Mix {
    type Decoder = Player;
    fn decoder(&self) -> Player {
        Player {
            receiver: self.0.lock().unwrap().take().expect("one player per mix"),
            reserve: VecDeque::with_capacity(RESERVE),
            running: false,
            // Rodio attaches an empty mono queue before appending our
            // stereo source. Prime its first span with silence.
            tick: [0; SAMPLES],
            at: 0,
            tail: TAIL,
        }
    }
}

impl Player {
    fn next_tick(&mut self) -> Option<Tick> {
        let needed = if self.running { 1 } else { RESERVE };
        while self.reserve.len() < needed {
            match self.receiver.try_recv() {
                Ok(tick) => self.reserve.push_back(tick),
                Err(TryRecvError::Disconnected) => break,
                Err(TryRecvError::Empty) => {
                    // Preserve the full pending prefix. Retry after one
                    // silent tick instead of polling for each sample.
                    self.running = false;
                    return Some([0; SAMPLES]);
                }
            }
        }
        if let Some(tick) = self.reserve.pop_front() {
            self.running = true;
            return Some(tick);
        }
        self.tail = self.tail.checked_sub(1)?;
        Some([0; SAMPLES])
    }
}

impl Iterator for Player {
    type Item = f32;
    fn next(&mut self) -> Option<f32> {
        if self.at == SAMPLES {
            self.tick = self.next_tick()?;
            self.at = 0;
        }
        let value = self.tick[self.at];
        self.at += 1;
        Some(f32::from(value) / 32768.0)
    }
}

impl Source for Player {
    fn current_span_len(&self) -> Option<usize> {
        None
    }
    fn channels(&self) -> ChannelCount {
        ChannelCount::new(2).unwrap()
    }
    fn sample_rate(&self) -> SampleRate {
        SampleRate::new(RATE).unwrap()
    }
    fn total_duration(&self) -> Option<Duration> {
        None
    }
}

#[cfg(test)]
mod tests;
