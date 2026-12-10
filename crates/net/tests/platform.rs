//! M6 groundwork: a lobby and voice against the local stand-in for the
//! platform. No account, no network: every player here is in this process.

use net::platform::{Channel, Hub, Local, Platform, VOICE_FRAME, VOICE_RATE};
use net::room::{Room, SEATS, VOICE_DEPTH, VoiceCount, mix};
use std::time::{Duration, Instant};

/// A room of `n` players with IDs 1 to `n`; player 1 opened it.
fn room(hub: &Hub, n: u64) -> Vec<Room<Local>> {
    let first = Room::open(hub.player(1)).unwrap();
    let lobby = first.lobby().unwrap().id;
    let mut rooms = vec![first];
    for id in 2..=n {
        rooms.push(Room::join(hub.player(id), lobby).unwrap());
    }
    rooms
}

/// One 20 ms frame of a tone, starting at this sample of the tone.
fn tone(hz: f64, size: f64, from: usize) -> Vec<i16> {
    (from..from + VOICE_FRAME)
        .map(|i| (size * (std::f64::consts::TAU * hz * i as f64 / VOICE_RATE as f64).sin()) as i16)
        .collect()
}

/// The tone a listener should find in what it heard, as its pitch: the
/// number of times the samples go from below zero to zero or above.
fn rises(samples: &[i16]) -> usize {
    samples.windows(2).filter(|w| w[0] < 0 && w[1] >= 0).count()
}

/// Signal over error in decibels, of what was heard against what was spoken.
fn quality(spoken: &[i16], heard: &[i16]) -> f64 {
    assert_eq!(spoken.len(), heard.len());
    let power = |it: &mut dyn Iterator<Item = f64>| it.map(|v| v * v).sum::<f64>();
    let signal = power(&mut spoken.iter().map(|s| *s as f64));
    let error = power(&mut spoken.iter().zip(heard).map(|(s, h)| *s as f64 - *h as f64));
    10.0 * (signal / error).log10()
}

#[test]
fn a_room_has_four_seats_and_the_fifth_player_is_refused() {
    let hub = Hub::new();
    let rooms = room(&hub, SEATS as u64);
    let lobby = rooms[0].lobby().unwrap();
    assert_eq!(lobby.members, [1, 2, 3, 4]);
    assert_eq!((lobby.owner, lobby.seats), (1, 4));
    // Every member sees the same lobby.
    assert!(rooms.iter().all(|r| r.lobby().as_ref() == Some(&lobby)));
    assert_eq!(
        rooms.iter().map(|r| r.is_host()).collect::<Vec<_>>(),
        [true, false, false, false]
    );

    let error = Room::join(hub.player(5), lobby.id).err().unwrap();
    println!("{error}");
    assert!(error.to_string().contains("full"));
    assert_eq!(rooms[0].lobby().unwrap().members, [1, 2, 3, 4]);
    assert!(
        Room::join(hub.player(5), lobby.id + 1).is_err(),
        "no such lobby"
    );
}

#[test]
fn lines_reach_every_member_once_and_in_order_while_voice_is_being_lost() {
    let hub = Hub::new();
    let mut rooms = room(&hub, 4);
    // Losing voice does not lose lines.
    hub.lose_every(2);
    for n in 0..100 {
        rooms[0].send_all(&format!("tick {n}")).unwrap();
        rooms[2].send(1, &format!("input {n}")).unwrap();
    }
    for listener in 1..4 {
        let lines = rooms[listener].lines().unwrap();
        let want: Vec<_> = (0..100).map(|n| (1, format!("tick {n}"))).collect();
        assert_eq!(lines, want);
        assert!(
            rooms[listener].lines().unwrap().is_empty(),
            "each line once"
        );
    }
    let want: Vec<_> = (0..100).map(|n| (3, format!("input {n}"))).collect();
    assert_eq!(rooms[0].lines().unwrap(), want);

    // A line to a player who is not in the room is refused.
    let error = rooms[0].send(9, "hello").err().unwrap();
    println!("{error}");
    let mut outsider = hub.player(9);
    assert!(outsider.send(1, Channel::Game, b"hello").is_err());
}

#[test]
fn when_the_host_leaves_the_member_who_joined_first_hosts() {
    let hub = Hub::new();
    let mut rooms = room(&hub, 4);
    rooms[0].send(3, "sent before leaving").unwrap();
    rooms[0].leave();
    assert_eq!(rooms[0].lobby(), None);
    assert!(!rooms[0].is_host());

    let lobby = rooms[1].lobby().unwrap();
    assert_eq!((lobby.owner, &lobby.members[..]), (2, &[2, 3, 4][..]));
    assert!(
        rooms[1..]
            .iter()
            .all(|r| r.lobby().as_ref() == Some(&lobby))
    );
    assert_eq!(
        rooms.iter().map(|r| r.is_host()).collect::<Vec<_>>(),
        [false, true, false, false]
    );

    // The room goes on: the new host's lines arrive, the old host's seat is
    // free, and nothing more can be sent to the player who left.
    rooms[1].send_all("the host is now 2").unwrap();
    let got = rooms[2].lines().unwrap();
    assert_eq!(
        got,
        [
            (1, "sent before leaving".to_string()),
            (2, "the host is now 2".to_string())
        ]
    );
    assert!(rooms[1].send(1, "are you there").is_err());
    let fifth = Room::join(hub.player(5), lobby.id).unwrap();
    assert_eq!(fifth.lobby().unwrap().members, [2, 3, 4, 5]);

    // The last member to leave closes the lobby.
    let mut fifth = fifth;
    for r in rooms[1..].iter_mut().chain([&mut fifth]) {
        r.leave();
    }
    assert!(Room::join(hub.player(6), lobby.id).is_err());
}

/// One second of a 440 Hz tone from player 1 is heard by the three others.
///
/// Tolerance: every frame is heard, none lost; what is heard is the tone,
/// with signal over error of at least 30 dB and a pitch within 2 Hz.
/// Budget: half of all voice steps cost under 2 ms each (a step has 20 ms).
#[test]
fn a_second_of_voice_is_heard_whole_by_every_listener() {
    const FRAMES: usize = VOICE_RATE / VOICE_FRAME;
    let hub = Hub::new();
    let mut rooms = room(&hub, 4);
    rooms[0].talk(true);
    let mut spoken = Vec::new();
    let mut heard = vec![Vec::new(); 4];
    let mut costs = Vec::new();
    // The listeners start to play VOICE_DEPTH frames late, so run on until
    // they have played everything.
    for step in 0..FRAMES + VOICE_DEPTH {
        if step < FRAMES {
            let frame = tone(440.0, 8000.0, step * VOICE_FRAME);
            rooms[0].platform().speak(&frame);
            spoken.extend(frame);
        }
        for (r, heard) in rooms.iter_mut().zip(&mut heard) {
            let start = Instant::now();
            let frames = r.voice_frame().unwrap();
            costs.push(start.elapsed());
            assert!(frames.keys().all(|speaker| *speaker == 1));
            if !frames.is_empty() {
                heard.extend(mix(&frames));
            }
        }
    }
    assert!(heard[0].is_empty(), "the speaker does not hear itself");
    for (listener, heard) in heard.iter().enumerate().skip(1) {
        let count = rooms[listener].voice_count();
        let db = quality(&spoken, heard);
        let pitch = rises(heard);
        println!(
            "listener {}: {count:?}, {db:.1} dB, {pitch} Hz",
            listener + 1
        );
        let all = VoiceCount {
            heard: FRAMES as u64,
            lost: 0,
            late: 0,
        };
        assert_eq!(count, all);
        assert!(db >= 30.0, "signal over error is {db:.1} dB");
        assert!(pitch.abs_diff(440) <= 2, "pitch is {pitch} Hz");
    }
    costs.sort();
    let median = costs[costs.len() / 2];
    println!(
        "voice step: median {median:?}, longest {:?}",
        costs[costs.len() - 1]
    );
    assert!(
        median < Duration::from_millis(2),
        "a voice step took {median:?}"
    );
}

/// With every seventh voice frame lost on the way, the listener plays
/// silence in the place of each lost frame and every other frame as spoken.
///
/// Tolerance: exact. Of 50 frames, 7 are lost and 43 heard; the heard
/// frames are the spoken ones, sample for sample after the voice format.
#[test]
fn a_lost_frame_of_voice_is_silence_and_the_rest_is_in_place() {
    let hub = Hub::new();
    let mut rooms = room(&hub, 2);
    hub.lose_every(7);
    rooms[0].talk(true);
    let decode = |frame: &[i16]| {
        let mut alone = Hub::new().player(1);
        alone.voice_capture(true);
        alone.speak(frame);
        let bytes = alone.voice_read().unwrap();
        alone.voice_decode(&bytes).unwrap()
    };
    let mut played = Vec::new();
    for step in 0..50 + 2 * VOICE_DEPTH {
        if step < 50 {
            rooms[0]
                .platform()
                .speak(&tone(300.0, 6000.0, step * VOICE_FRAME));
        }
        rooms[0].voice_frame().unwrap();
        played.extend(rooms[1].voice_frame().unwrap().remove(&1));
    }
    let count = rooms[1].voice_count();
    println!("{count:?}, {} frames played", played.len());
    // Frames 6, 13, ... 48 are the 7th, 14th, ... 49th sent.
    assert_eq!(
        count,
        VoiceCount {
            heard: 43,
            lost: 7,
            late: 0
        }
    );
    assert_eq!(played.len(), 50);
    for (n, frame) in played.iter().enumerate() {
        if n % 7 == 6 {
            assert!(frame.iter().all(|s| *s == 0), "frame {n} was lost: silence");
        } else {
            assert_eq!(
                *frame,
                decode(&tone(300.0, 6000.0, n * VOICE_FRAME)),
                "frame {n}"
            );
        }
    }
}

/// A listener with nothing to hear has no evidence that voice works: the
/// counts stay at zero and nothing is played. A microphone that is off
/// sends nothing.
#[test]
fn no_voice_is_no_frames_and_a_closed_microphone_sends_nothing() {
    let hub = Hub::new();
    let mut rooms = room(&hub, 2);
    rooms[0].platform().speak(&tone(440.0, 8000.0, 0));
    for _ in 0..10 {
        rooms[0].voice_frame().unwrap();
        assert!(rooms[1].voice_frame().unwrap().is_empty());
    }
    assert_eq!(rooms[1].voice_count(), VoiceCount::default());
}

/// Two players talk at once; the third hears both, each as itself, and the
/// mix is their sum.
///
/// Tolerance: in the mix both pitches are found: against each speaker's own
/// tone the other is the error, so signal over error is near 0 dB (within
/// 1 dB), and taking the other speaker's frames away leaves the first
/// exactly.
#[test]
fn two_speakers_are_heard_apart_and_mixed() {
    let hub = Hub::new();
    let mut rooms = room(&hub, 3);
    rooms[0].talk(true);
    rooms[1].talk(true);
    let (mut from1, mut from2, mut mixed) = (Vec::new(), Vec::new(), Vec::new());
    let (mut spoken1, mut spoken2) = (Vec::new(), Vec::new());
    for step in 0..25 + VOICE_DEPTH {
        if step < 25 {
            let (a, b) = (
                tone(300.0, 5000.0, step * VOICE_FRAME),
                tone(700.0, 5000.0, step * VOICE_FRAME),
            );
            rooms[0].platform().speak(&a);
            rooms[1].platform().speak(&b);
            spoken1.extend(a);
            spoken2.extend(b);
        }
        rooms[0].voice_frame().unwrap();
        rooms[1].voice_frame().unwrap();
        let frames = rooms[2].voice_frame().unwrap();
        if frames.is_empty() {
            continue;
        }
        assert_eq!(frames.keys().copied().collect::<Vec<_>>(), [1, 2]);
        mixed.extend(mix(&frames));
        from1.extend(frames[&1].iter().copied());
        from2.extend(frames[&2].iter().copied());
    }
    let (db1, db2) = (quality(&spoken1, &from1), quality(&spoken2, &from2));
    println!("speaker 1 alone {db1:.1} dB, speaker 2 alone {db2:.1} dB");
    assert!(db1 >= 30.0 && db2 >= 30.0);
    // 300 Hz and 700 Hz for half a second.
    let (pitch1, pitch2) = (rises(&from1), rises(&from2));
    println!("pitches {} Hz and {} Hz", pitch1 * 2, pitch2 * 2);
    assert!(pitch1.abs_diff(150) <= 1 && pitch2.abs_diff(350) <= 1);
    let sum: Vec<i16> = from1.iter().zip(&from2).map(|(a, b)| a + b).collect();
    assert_eq!(mixed, sum);
    let against1 = quality(&spoken1, &mixed);
    println!("the mix against speaker 1 alone: {against1:.1} dB");
    assert!(against1.abs() <= 1.0);
    assert_eq!(
        rooms[2].voice_count(),
        VoiceCount {
            heard: 50,
            lost: 0,
            late: 0
        }
    );
    // The speakers hear each other too, and not themselves.
    assert_eq!(rooms[0].voice_count().heard, 25);
    assert_eq!(rooms[1].voice_count().heard, 25);
}
