//! Both the film and each window consume the same committed cue sequence.
//! Speakers never advance the simulation. See decision 0096.
pub mod wav;

use kernel::{Result, TICKS_PER_SECOND, View};
use script::{Output, Sound};
use std::sync::Arc;
use store::sound::{Clip, RATE, Sounds};

pub const BLOCK: usize = (RATE / TICKS_PER_SECOND) as usize;
const _: () = assert!(RATE.is_multiple_of(TICKS_PER_SECOND));
type Frame = [i64; 2];

#[derive(Default, Debug, Clone, Copy, PartialEq)]
pub struct Listener {
    pub eye: [f32; 3],
    pub target: [f32; 3],
}

impl From<&View> for Listener {
    fn from(v: &View) -> Self {
        Self {
            eye: v.position,
            target: v.target,
        }
    }
}

impl Listener {
    fn weights(self, mm: [i32; 3], gain: u16) -> [f64; 2] {
        let [x, y, z] = std::array::from_fn(|i| f64::from(mm[i]) * 0.001 - f64::from(self.eye[i]));
        let d2 = x * x + y * y + z * z;
        // right = (target - eye) cross world up. A view straight down
        // has no well-defined right vector, so centre the sound.
        let rx = f64::from(self.eye[2]) - f64::from(self.target[2]);
        let rz = f64::from(self.target[0]) - f64::from(self.eye[0]);
        let scale = (d2 * (rx * rx + rz * rz)).sqrt();
        // Treat positions within one millimetre as coincident. The
        // source and listener use different coordinate precision.
        let pan = if scale > 0. && d2 >= 0.000_001 {
            ((rx * x + rz * z) / scale).clamp(-1., 1.)
        } else {
            0.
        };
        let level = f64::from(gain) / (1000. * (1. + d2 / 36.).sqrt());
        [1. - pan, 1. + pan].map(|power| level * (power * 0.5).sqrt())
    }
}

/// Camera changes, indexed by the same clock as the cues.
#[derive(Default)]
pub struct Cameras(Vec<(u64, Listener)>);
impl Cameras {
    pub fn see(&mut self, t: u64, view: &View) {
        let ears = Listener::from(view);
        if self.0.last().is_none_or(|(_, last)| *last != ears) {
            self.0.push((t, ears));
        }
    }

    pub fn at(&self, t: u64) -> Listener {
        let count = self.0.partition_point(|(tick, _)| *tick <= t);
        self.0[..count]
            .last()
            .map_or_else(Listener::default, |(_, v)| *v)
    }
}

#[derive(Clone, Default)]
pub struct Mixer {
    beds: [Option<(String, Voice)>; 2],
    notes: Vec<Voice>,
}

#[derive(Clone)]
struct Voice {
    start: u64,
    clip: Arc<Clip>,
    output: Output,
}

impl Mixer {
    fn request(&mut self, cue: &Sound, bank: &Sounds) -> Result<()> {
        let slot = match cue.output {
            Output::Music { .. } => Some(0),
            Output::Ambience { .. } => Some(1),
            _ => None,
        };
        if let Some(i) = slot
            && cue.name.is_empty()
        {
            self.beds[i] = None;
            return Ok(());
        }
        let clip = bank
            .get(&cue.name)
            .ok_or_else(|| format!("unknown sound {}", cue.name))?;
        let voice = Voice {
            start: cue.tick,
            clip: clip.clone(),
            output: cue.output,
        };
        if let Some(i) = slot {
            // Reloading an unrelated world field can allocate a new Arc.
            // A new name always restarts, even if it aliases the same WAV.
            if let Some((name, bed)) = &mut self.beds[i]
                && *name == cue.name
                && bed.clip.revision == clip.revision
            {
                bed.output = cue.output;
            } else {
                self.beds[i] = Some((cue.name.clone(), voice));
            }
        } else {
            self.notes.push(voice);
        }
        Ok(())
    }

    /// The first block after seeking may contain cues from the whole prefix.
    /// Their start times still refer to the uncut performance.
    pub fn block(
        &mut self,
        tick: u64,
        cues: &[Sound],
        bank: &Sounds,
        ears: Listener,
        pcm: &mut Vec<i16>,
    ) -> Result<()> {
        self.observe(tick, cues, bank)?;
        self.render(tick, ears, pcm);
        Ok(())
    }

    /// Keep only voices still active at the start of this tick. A live
    /// step or judge advances their absolute phase without mixing samples.
    pub(super) fn observe(&mut self, tick: u64, cues: &[Sound], bank: &Sounds) -> Result<()> {
        for cue in cues {
            if cue.tick > tick {
                return Err("sound arrived before its tick".into());
            }
            self.request(cue, bank)?;
        }
        self.notes.retain(|voice| {
            let frames = voice.clip.samples.len() / usize::from(voice.clip.channels.get());
            let age = u128::from(tick - voice.start) * BLOCK as u128;
            age * u128::from(voice.clip.rate.get()) < frames as u128 * u128::from(RATE)
        });
        Ok(())
    }

    pub(super) fn render(&mut self, tick: u64, ears: Listener, pcm: &mut Vec<i16>) {
        let mut block = [[0_i64; 2]; BLOCK];
        let beds = self.beds.iter().flatten().map(|(_, v)| v);
        for v in beds.chain(&self.notes) {
            mix(&v.clip, tick - v.start, v.output, ears, &mut block);
        }
        // Sum wide and limit once, after cancellation.
        pcm.reserve(2 * BLOCK);
        pcm.extend(
            block
                .into_iter()
                .flatten()
                .map(|v| v.clamp(i16::MIN.into(), i16::MAX.into()) as i16),
        );
    }
}

/// Resample with the exact source phase at the start of every block.
/// The end neighbour of a loop is its first sample, that of a note is zero.
pub fn mix(
    clip: &Clip,
    age: u64,
    output: Output,
    ears: Listener,
    block: &mut [Frame; BLOCK],
) -> bool {
    let channels = usize::from(clip.channels.get());
    let rate = u64::from(clip.rate.get());
    let frames = clip.samples.len() / channels;
    let period = frames as u64 * u64::from(RATE);
    let loop_gain = match output {
        Output::Music { gain } | Output::Ambience { gain } => Some(i64::from(gain)),
        _ => None,
    };
    let weights = match output {
        Output::At { mm, gain } => Some(ears.weights(mm, gain)),
        _ => None,
    };
    let time = u128::from(age) * BLOCK as u128 * u128::from(rate);
    if loop_gain.is_none() && time >= u128::from(period) {
        return false;
    }
    let mut at = (time % u128::from(period)) as u64;
    for dst in block {
        if at >= period {
            if loop_gain.is_none() {
                return false;
            }
            at %= period;
        }
        let i = (at / u64::from(RATE)) as usize;
        let frac = (at % u64::from(RATE)) as i64;
        let pair: [i64; 2] = std::array::from_fn(|c| {
            let index = i * channels + c % channels;
            let a = i64::from(clip.samples[index]);
            let b = clip
                .samples
                .get(index + channels)
                .copied()
                .unwrap_or_else(|| {
                    if loop_gain.is_some() {
                        clip.samples[c % channels]
                    } else {
                        0
                    }
                });
            a + (i64::from(b) - a) * frac / i64::from(RATE)
        });
        if let Some(weights) = weights {
            let mono = (pair[0] + pair[1]) as f64 * 0.5;
            for c in 0..2 {
                dst[c] += (mono * weights[c]).round() as i64;
            }
        } else {
            for c in 0..2 {
                dst[c] += loop_gain.map_or(pair[c], |gain| pair[c] * gain / 1000);
            }
        }
        at += rate;
    }
    true
}

#[cfg(test)]
mod tests;
