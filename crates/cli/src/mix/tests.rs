use super::*;

fn clip(rate: u32, channels: u16, samples: Vec<i16>) -> Arc<Clip> {
    Arc::new(Clip {
        channels: channels.try_into().unwrap(),
        rate: rate.try_into().unwrap(),
        file: "synth.wav".into(),
        revision: 42,
        samples,
    })
}

fn event(tick: u64, name: &str, output: Output) -> Sound {
    Sound {
        tick,
        name: name.into(),
        output,
    }
}

/// Recompute the interpolated stereo sample from its absolute index.
/// A 97-frame loop will wrap several times inside each block.
fn reference(clip: &Clip, sample: u128, channel: usize, gain: i64) -> i16 {
    let n = clip.samples.len() / 2;
    let units = sample * u128::from(clip.rate.get());
    let index = ((units / 48_000) % n as u128) as usize;
    let part = (units % 48_000) as i64;
    let value = |i: usize| i64::from(clip.samples[(i % n) * 2 + channel]);
    ((value(index) + (value(index + 1) - value(index)) * part / 48_000) * gain / 1000) as i16
}

#[test]
fn short_stereo_beds_keep_phase_on_gain_change_seek_and_replacement() {
    for seed in 61231_u32..=61250 {
        let n = 97 + (seed % 13) as usize;
        let rate = [8000, 22050, 44117, 48000, 96000][seed as usize % 5];
        let samples = (0..n * 2)
            .map(|i| (seed.wrapping_mul(65537).wrapping_add(i as u32 * 443) as i16) / 2)
            .collect();
        let music = clip(rate, 2, samples);
        let wind = clip(48000, 1, vec![1200]);
        let bank = Sounds::from([("song".into(), music.clone()), ("wind".into(), wind)]);
        let start = 1 + u64::from(seed % 5);
        let seek = start + 13 + u64::from(seed % 17);
        let gain = (100 + seed % 900) as u16;
        let mut history = vec![
            event(start, "song", Output::Music { gain: 1000 }),
            event(start + 1, "wind", Output::Ambience { gain: 750 }),
            event(seek - 1, "song", Output::Music { gain }),
        ];
        let mut direct = Mixer::default();
        let mut through = Mixer::default();
        let mut pcm = Vec::new();
        let mut expected = Vec::new();
        for t in 0..=seek {
            expected.clear();
            let starts = history
                .iter()
                .filter(|s| s.tick == t)
                .cloned()
                .collect::<Vec<_>>();
            through
                .block(t, &starts, &bank, Listener::default(), &mut expected)
                .unwrap();
        }
        direct
            .block(seek, &history, &bank, Listener::default(), &mut pcm)
            .unwrap();
        assert_eq!(expected, pcm);
        for (i, pair) in pcm.as_chunks::<2>().0.iter().enumerate() {
            for (c, &sample) in pair.iter().enumerate() {
                let t = u128::from(seek - start) * 800 + i as u128;
                assert_eq!(
                    sample,
                    reference(&music, t, c, gain.into()) + 900,
                    "seek {seed}"
                );
            }
        }
        // Replacing a track restarts it. Stopping one never stops the other.
        history.extend([
            event(seek + 1, "wind", Output::Music { gain: 250 }),
            event(seek + 1, "", Output::Ambience { gain: 0 }),
        ]);
        pcm.clear();
        direct
            .block(
                seek + 1,
                &history[3..],
                &bank,
                Listener::default(),
                &mut pcm,
            )
            .unwrap();
        assert!(pcm.iter().all(|v| *v == 300));
        pcm.clear();
        direct
            .block(
                seek + 2,
                &[event(seek + 2, "", Output::Music { gain: 0 })],
                &bank,
                Listener::default(),
                &mut pcm,
            )
            .unwrap();
        assert!(pcm.iter().all(|v| *v == 0));
        // A late seek may overflow a 64-bit product at the source rate.
        pcm.clear();
        direct
            .block(
                u64::MAX,
                &history[..1],
                &bank,
                Listener::default(),
                &mut pcm,
            )
            .unwrap();
        assert_eq!(
            pcm[0],
            reference(&music, u128::from(u64::MAX - start) * 800, 0, 1000)
        );
    }
    println!("20/20 phase, stereo, gain, replacement, independent stop and late seek");
}

#[test]
fn listener_turns_during_an_attack_and_loud_cues_cancel_before_clipping() {
    for seed in 61251_u32..=61270 {
        let source = clip(48000, 2, [30000, 10000].repeat(4 * BLOCK));
        let bank = Sounds::from([
            ("chime".into(), source),
            ("negative".into(), clip(48000, 1, vec![-30000; BLOCK])),
        ]);
        let mut mixer = Mixer::default();
        let d = 1000 + (seed % 20) as i32 * 850;
        let gain = (280 + seed % 700) as u16;
        let cue = event(
            0,
            "chime",
            Output::At {
                mm: [d, 0, 0],
                gain,
            },
        );
        let mut pcm = Vec::new();
        let mut ears = Listener {
            eye: [0.; 3],
            target: [0., 0., -1.],
        };
        mixer.block(0, &[cue], &bank, ears, &mut pcm).unwrap();
        let level =
            (20. * f64::from(gain) / (1. + (f64::from(d) / 6000.).powi(2)).sqrt()).round() as i16;
        assert!(pcm.as_chunks::<2>().0.iter().all(|p| *p == [0, level]));
        ears.target = [0., 0., 1.];
        pcm.clear();
        mixer.block(1, &[], &bank, ears, &mut pcm).unwrap();
        assert!(pcm.as_chunks::<2>().0.iter().all(|p| *p == [level, 0]));
        ears.target = [0., 1., 0.];
        pcm.clear();
        mixer.block(2, &[], &bank, ears, &mut pcm).unwrap();
        assert!(
            pcm.as_chunks::<2>()
                .0
                .iter()
                .all(|p| p[0] == p[1] && p[0] > 0)
        );
        ears.eye = [d as f32 / 1000., 0., 0.];
        ears.target = [ears.eye[0], 0., -1.];
        pcm.clear();
        mixer.block(3, &[], &bank, ears, &mut pcm).unwrap();
        assert!(pcm[0] + pcm[1] > level);
        assert!(pcm.as_chunks::<2>().0.iter().all(|p| p[0] == p[1]));
        let sound = |name| event(4, name, Output::Once);
        pcm.clear();
        mixer
            .block(
                4,
                &[sound("chime"), sound("chime"), sound("negative")],
                &bank,
                ears,
                &mut pcm,
            )
            .unwrap();
        assert!(pcm.as_chunks::<2>().0.iter().all(|p| *p == [30000, -10000]));
    }
    println!("20/20 stereo downmix, listener turn, vertical and coincident views and cancellation");
}
