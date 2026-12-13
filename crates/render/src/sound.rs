//! One stream for a continuous mix, or independent cursors for one-shot clips.
pub(crate) mod stream;
use bevy::{
    audio::{AddAudioSource, ChannelCount, SampleRate, Source},
    prelude::*,
};
use std::{sync::Arc, time::Duration};
use store::sound::Clip;
pub(crate) use stream::{Draining, drained};

#[derive(Asset, TypePath, Clone)]
struct Sample(Arc<Clip>);

struct Cursor {
    clip: Arc<Clip>,
    at: usize,
}

impl Iterator for Cursor {
    type Item = f32;
    fn next(&mut self) -> Option<f32> {
        let v = *self.clip.samples.get(self.at)?;
        self.at += 1;
        Some(v as f32 / 32768.0)
    }
}
impl Source for Cursor {
    fn current_span_len(&self) -> Option<usize> {
        None
    }
    fn channels(&self) -> ChannelCount {
        self.clip.channels
    }
    fn sample_rate(&self) -> SampleRate {
        self.clip.rate
    }
    fn total_duration(&self) -> Option<Duration> {
        let frames = self.clip.samples.len() / self.clip.channels.get() as usize;
        Some(Duration::from_secs_f64(
            frames as f64 / self.clip.rate.get() as f64,
        ))
    }
}
impl Decodable for Sample {
    type Decoder = Cursor;
    fn decoder(&self) -> Cursor {
        Cursor {
            clip: self.0.clone(),
            at: 0,
        }
    }
}

pub fn register(app: &mut App) {
    app.add_audio_source::<Sample>()
        .add_audio_source::<stream::Mix>();
}

pub fn play(world: &mut World, clips: Vec<Arc<Clip>>, pcm: Vec<i16>) {
    if !world.contains_resource::<Assets<Sample>>() {
        return;
    }
    if !pcm.is_empty() {
        return stream::play(world, &pcm);
    }
    for clip in clips {
        let sound = world.resource_mut::<Assets<Sample>>().add(Sample(clip));
        world.spawn((AudioPlayer(sound), PlaybackSettings::DESPAWN));
    }
}

#[test]
fn two_plays_have_independent_pcm_cursors_of_exact_duration() {
    let game = store::load("../../scenes/sound/game.world".as_ref()).unwrap();
    let clip = &game.sounds["high"];
    let mut a = Sample(clip.clone()).decoder();
    let b = Sample(clip.clone()).decoder();
    assert_eq!(a.total_duration(), Some(Duration::from_millis(180)));
    assert_eq!(a.channels().get(), 1);
    assert_eq!(a.sample_rate().get(), 24_000);
    let first: Vec<_> = a.by_ref().take(500).collect();
    assert!(first.iter().any(|v| v.abs() > 0.05));
    let samples = b.collect::<Vec<_>>();
    assert_eq!(&samples[..500], first);
    assert_eq!(a.collect::<Vec<_>>(), &samples[500..]);
    assert_eq!(samples.len(), 4320);
    for (raw, decoded) in clip.samples.iter().zip(samples) {
        assert_eq!(*raw as f32, decoded * 32768.);
    }
}
