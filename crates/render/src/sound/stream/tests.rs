use super::*;

fn output() -> World {
    let mut world = World::new();
    world.init_resource::<Assets<Mix>>();
    world.init_resource::<Assets<crate::sound::Sample>>();
    world
}

fn decode(world: &World) -> Player {
    let player = world.resource::<Output>().player;
    let handle = &world.get::<AudioPlayer<Mix>>(player).unwrap().0;
    world
        .resource::<Assets<Mix>>()
        .get(handle)
        .unwrap()
        .decoder()
}

// Independent, asymmetric channels including both signed extrema.
fn signal(ticks: usize, seed: u32) -> Vec<i16> {
    (0..ticks * 800)
        .flat_map(|frame| {
            let phase = (frame as i16).wrapping_mul(73).wrapping_add(seed as i16);
            [
                i16::MIN.wrapping_add(phase),
                i16::MAX.wrapping_sub(phase.wrapping_mul(3)),
            ]
        })
        .collect()
}

fn compare(actual: &[f32], expected: &[i16], seed: u32) {
    assert_eq!(actual.len(), expected.len(), "seed {seed}");
    for (i, (&a, &b)) in actual.iter().zip(expected).enumerate() {
        assert_eq!(a * 32768., f32::from(b), "seed {seed}, sample {i}");
    }
}

#[test]
fn irregular_window_updates_reach_the_device_once_in_stereo() {
    // At a callback boundary, deliver all updates due by that instant.
    // 1..5 game ticks per update. Each callback reads an integral number
    // of frames at 44.1 kHz from the 48 kHz source via the 160:147 ratio.
    let ticks = 180;
    let mut starts = Vec::new();
    for seed in 0..20 {
        let mut world = output();
        let data = signal(ticks, seed);
        play(&mut world, &data[..1600]);
        let mut player = decode(&world);
        assert_eq!(player.channels().get(), 2);
        assert_eq!(player.sample_rate().get(), 48_000);
        assert_eq!(player.total_duration(), None);

        let mut random = seed;
        let mut next = |sent: usize| {
            random = random.wrapping_mul(1664525).wrapping_add(1013904223);
            (sent + 1 + random as usize % 5).min(ticks)
        };
        let mut sent = 1;
        let mut due = next(sent);
        let mut device = 0;
        let mut frames = 0;
        let mut received = Vec::new();
        while sent < ticks {
            while sent < ticks && due <= 1 + frames / 800 {
                play(&mut world, &data[sent * 1600..due * 1600]);
                sent = due;
                due = next(sent);
            }
            device += [512, 1024, 2048][seed as usize % 3];
            let end = device * 160 / 147;
            received.extend(player.by_ref().take(2 * (end - frames)));
            frames = end;
        }
        assert!(drained(&mut world)); // No physical sink.
        received.extend(player.by_ref().take(60 * 1600));
        assert_eq!(player.next(), None);
        let first = received.iter().position(|&s| s != 0.).unwrap();
        assert_eq!(first % 1600, 0);
        assert!((1..=15).contains(&(first / 1600)), "seed {seed}");
        starts.push(first / 1600);
        let end = first + data.len();
        compare(&received[first..end], &data, seed);
        assert_eq!(received.len(), end + TAIL * 1600);
        assert!(received[end..].iter().all(|&s| s == 0.));
    }
    println!(
        "20/20 burst schedules, {} stereo frames each, initial silent ticks {starts:?}",
        ticks * 800
    );
}

#[test]
fn starvation_rebuilds_the_reserve_and_close_releases_the_last_partial_burst() {
    let mut world = output();
    let data = signal(2 * RESERVE + 1, 0);
    let batch = RESERVE * 1600;
    play(&mut world, &data[..batch - 1600]);
    let mut player = decode(&world);
    let silence = |player: &mut Player, count| {
        assert!(player.take(count).eq(std::iter::repeat_n(0., count)));
    };
    silence(&mut player, 3 * 1600);
    play(&mut world, &data[batch - 1600..batch]);
    compare(
        &player.by_ref().take(batch).collect::<Vec<_>>(),
        &data[..batch],
        0,
    );

    // Data turns up between the left and right samples of a silent pair.
    silence(&mut player, 1);
    play(&mut world, &data[batch..2 * batch - 1600]);
    silence(&mut player, 2 * 1600 - 1);
    play(&mut world, &data[2 * batch - 1600..2 * batch]);
    compare(
        &player.by_ref().take(batch).collect::<Vec<_>>(),
        &data[batch..2 * batch],
        0,
    );
    silence(&mut player, 1600);
    play(&mut world, &data[2 * batch..]);
    silence(&mut player, 1600);
    assert!(drained(&mut world));
    compare(
        &player.by_ref().take(1600).collect::<Vec<_>>(),
        &data[2 * batch..],
        0,
    );
    silence(&mut player, TAIL * 1600);
    assert_eq!(player.next(), None);
}

#[test]
fn one_bounded_queue_with_no_device_and_immediate_exit_when_disabled() {
    let mut disabled = World::new();
    crate::sound::play(&mut disabled, Vec::new(), signal(1, 0));
    assert!(!disabled.contains_resource::<Output>());
    assert!(drained(&mut disabled));

    let mut world = output();
    let prefix = signal(CAPACITY, 0);
    play(&mut world, &prefix);
    let count = world.entity_count();
    let extra = signal(5, 1);
    for _ in 0..1000 {
        play(&mut world, &extra);
    }
    assert_eq!(world.entity_count(), count);
    assert_eq!(world.resource::<Assets<Mix>>().len(), 1);
    let mut player = decode(&world);
    assert!(drained(&mut world));
    let samples: Vec<_> = player.by_ref().take(60 * 1600).collect();
    assert_eq!(player.next(), None);
    assert_eq!(samples.len(), 1600 + prefix.len() + TAIL * 1600);
    compare(&samples[1600..1600 + prefix.len()], &prefix, 0);
}
