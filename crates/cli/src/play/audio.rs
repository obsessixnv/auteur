//! Local sound runs on the committed host clock. A guest neither reruns
//! player inputs nor guesses an onset from a predicted body pose.
use crate::{
    Args,
    mix::{Listener, Mixer},
};
use kernel::{Fnv64, Result};
use script::Sound;
use std::fmt::Write as _;
use store::sound::Sounds;

pub(super) fn enabled(args: &Args, bank: &Sounds) -> Result<bool> {
    Ok(requested(args)? && !bank.is_empty())
}

pub(super) fn requested(args: &Args) -> Result<bool> {
    match args.opt("audio") {
        None | Some("on") => Ok(true),
        Some("off") => Ok(false),
        _ => Err("--audio expects on or off".into()),
    }
}

/// A host can wait in its lobby while the files on disk change.
pub(super) fn revision(bank: &Sounds) -> String {
    let mut hash = Fnv64::new();
    for (name, clip) in bank {
        hash.write_u64(name.len() as u64);
        hash.write(name.as_bytes());
        hash.write_u64(clip.revision);
    }
    format!("{:016x}", hash.finish())
}

/// One control per committed input tick. Send only camera changes. A
/// plain tick keeps loops and held notes running even in a quiet scene.
#[derive(Default)]
pub(super) struct Sender(Option<Listener>);
impl Sender {
    pub fn packet(&mut self, tick: u64, ears: Listener, cues: &[Sound]) -> String {
        let mut text = format!("audio {tick}");
        if self.0 != Some(ears) {
            self.0 = Some(ears);
            for f in ears.eye.into_iter().chain(ears.target) {
                write!(text, " {f}").unwrap();
            }
        }
        for cue in cues {
            write!(text, "\n{cue}").unwrap();
        }
        text
    }
}

#[derive(Default)]
pub(super) struct Receiver {
    next: u64,
    ears: Option<Listener>,
    mixer: Mixer,
}
impl Receiver {
    pub fn through(&self, end: u64, bank: &Sounds) -> Result<()> {
        if !bank.is_empty() && self.next != end {
            return Err(format!(
                "expected audio through tick {end}, received {} ticks",
                self.next
            )
            .into());
        }
        Ok(())
    }

    pub fn accept(
        &mut self,
        packet: &str,
        bank: &Sounds,
        pcm: Option<&mut Vec<i16>>,
    ) -> Result<()> {
        let mut lines = packet.split('\n');
        let mut header = lines.next().unwrap().split(' ');
        let tick = self.next;
        if bank.is_empty()
            || header.next() != Some("audio")
            || header.next().ok_or("missing audio clock")?.parse::<u64>()? != tick
        {
            return Err(format!("expected local audio tick {tick}").into());
        }
        let ears = if header.clone().next().is_none() {
            self.ears.ok_or("no initial audio listener")?
        } else {
            let mut xyz = [0_f32; 6];
            for v in &mut xyz {
                *v = header
                    .next()
                    .ok_or("missing listener coordinate")?
                    .parse()?;
                if !v.is_finite() {
                    return Err("invalid audio listener".into());
                }
            }
            if header.next().is_some() {
                return Err("extra audio listener coordinate".into());
            }
            let [x, y, z, a, b, c] = xyz;
            Listener {
                eye: [x, y, z],
                target: [a, b, c],
            }
        };
        let mut cues = Vec::new();
        for line in lines {
            let cue = Sound::parse(line)?;
            if cue.tick != tick || (!cue.name.is_empty() && !bank.contains_key(&cue.name)) {
                return Err(format!("unexpected cue {cue} at tick {tick}").into());
            }
            cues.push(cue);
        }
        if let Some(pcm) = pcm {
            self.mixer.block(tick, &cues, bank, ears, pcm)?;
        }
        self.next += 1;
        self.ears = Some(ears);
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use script::Output;

    #[test]
    fn exact_local_pcm_or_refuse_a_broken_clock_name_or_camera() {
        let bank = store::load("../../scenes/sound/game.world".as_ref())
            .unwrap()
            .sounds;
        let mut changed = bank.clone();
        changed.insert("low".into(), bank["high"].clone());
        assert_ne!(revision(&bank), revision(&changed));
        for bad in [
            "audio 0",
            "audio 2 0 0 0 1 0 0",
            "audio 0 0 0 0 1 0 nan",
            "audio 0 0 0 0 0 1 0 8",
            "audio 0 1 2 3 4 5",
            "audio 0 0 0 0 0 0 1\nsound 0 missing",
            "audio 0 0 0 0 0 0 1\nsound 1 low",
            "audio 0 0 0 0 0 0 1\nsound 0 low at 0 0 1 1001",
        ] {
            let mut guest = Receiver::default();
            let mut pcm = Vec::new();
            assert!(guest.accept(bad, &bank, Some(&mut pcm)).is_err(), "{bad}");
            assert!(pcm.is_empty());
            guest.through(0, &bank).unwrap();
        }
        for seed in 61211_i32..=61230 {
            let mut host = Mixer::default();
            let mut guest = Receiver::default();
            let mut sender = Sender::default();
            let mut wanted = Vec::new();
            let mut got = Vec::new();
            let mut rng = seed;
            for t in 0..40 {
                rng = rng.wrapping_mul(1103515245).wrapping_add(12345);
                let mut cues = Vec::new();
                if t % 5 == 0 {
                    cues.push(Sound {
                        tick: t,
                        name: "low".into(),
                        output: Output::At {
                            mm: [rng % 15000, -2500, 1000],
                            gain: (rng.unsigned_abs() % 1000) as u16,
                        },
                    });
                }
                if t == 0 || t == 24 {
                    cues.push(Sound {
                        tick: t,
                        name: "high".into(),
                        output: Output::Music { gain: 350 },
                    });
                }
                let ears = Listener {
                    eye: [0., 0.015, 0.],
                    target: [(t / 3) as f32 - 6., 0., (seed % 4) as f32 - 2.],
                };
                let packet = sender.packet(t, ears, &cues);
                host.block(t, &cues, &bank, ears, &mut wanted).unwrap();
                assert!(guest.through(t + 1, &bank).is_err());
                guest.accept(&packet, &bank, Some(&mut got)).unwrap();
                assert!(guest.accept(&packet, &bank, Some(&mut got)).is_err());
                guest.through(t + 1, &bank).unwrap();
            }
            assert_eq!(got, wanted, "seed {seed}");
        }
        println!("20/20 camera and cue streams, 800 stereo blocks, duplicates and gaps refused");
    }
}
