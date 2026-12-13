//! Delivery stalls must not stretch out a held control or a short tap.
use kernel::{Input, Kernel, Scene};
use net::{Conditions, Host, Line, link};

#[test]
fn three_ticks_of_jitter_do_not_stretch_a_press() {
    // The first four packets take the shortest path. From the fifth
    // onward the path takes an additional 50 ms (3 frames at 60 Hz).
    // Only the fourth input holds the action. Count actual host ticks.
    for extra in 0..=3 {
        let mut host = Host::new(Kernel::new(&Scene::default()));
        host.keep_record();
        let (a, b) = link::pair();
        let player = host.link(Line::new(a, Conditions::none()));
        let mut client = Line::new(b, Conditions::none());
        client.send_sure(0, "join".into());
        for frame in 0..32 {
            for n in 1..=12 {
                if frame == 3 + n + if n > 4 { extra } else { 0 } {
                    let held = if n == 4 { "1:tap" } else { "1:idle" };
                    client.send_fast(frame, format!("in {n} 1 {held}"));
                }
            }
            client.frame(frame);
            host.frame(frame, &Input::default(), |_, _| Ok(())).unwrap();
        }
        let used: Vec<_> = (1..=12).map(|n| host.used_at(player, n).unwrap()).collect();
        let ticks = host
            .record()
            .iter()
            .filter(|s| s.input.held(player, "tap"))
            .count();
        println!("extra {extra}, used {used:?}, tap lasted {ticks} tick(s)");
        assert_eq!(ticks, 1);
        assert!(used.windows(2).all(|p| p[1] == p[0] + 1));
        assert!(used[0] <= 8, "four samples are sufficient");
        assert_eq!(host.refused(player), 0);
    }
}

#[test]
fn the_first_press_survives_the_join_round_trip() {
    for lag in [0, 3, 6, 12] {
        let mut host = Host::new(Kernel::new(&Scene::default()));
        host.keep_record();
        let (a, b) = link::pair();
        let path = Conditions {
            lag,
            ..Conditions::none()
        };
        let player = host.link(Line::new(a, path));
        let mut client = net::Client::new(Line::new(b, path));
        for frame in 0..55 {
            let mut input = Input::default();
            if frame == 0 {
                input.hold(1, "start", 1);
                input.hold(2, "forbidden", 1);
            }
            host.frame(frame, &Input::default(), |_, _| Ok(())).unwrap();
            client.frame(frame, &input).unwrap();
        }
        let first = host.used_at(player, 1).unwrap();
        println!("lag {lag}, first press consumed at {first}");
        assert_eq!(first, lag + net::INPUT_QUEUE as u64);
        let presses: Vec<_> = host
            .record()
            .iter()
            .filter(|s| !s.input.is_empty())
            .collect();
        assert_eq!(presses.len(), 1);
        assert_eq!(presses[0].tick, first);
        assert!(presses[0].input.held(player, "start"));
        assert_eq!(presses[0].input.iter().count(), 1);
    }
}

#[test]
fn the_join_preserves_the_length_of_a_short_press() {
    // All five holds end before the seat comes back. Sending just the
    // last identical sample turns every one into a one-tick impulse.
    let mut observed = vec![];
    for length in 1..net::INPUTS_PER_PACKET {
        let mut host = Host::new(Kernel::new(&Scene::default()));
        host.keep_record();
        let (a, b) = link::pair();
        let path = Conditions {
            lag: 12,
            ..Conditions::none()
        };
        let player = host.link(Line::new(a, path));
        let mut client = net::Client::new(Line::new(b, path));
        for n in 0..55 {
            let mut input = Input::default();
            if n < length as u64 {
                input.hold(1, "throttle", 3);
            }
            host.frame(n, &Input::default(), |_, _| Ok(())).unwrap();
            client.frame(n, &input).unwrap();
        }
        let ticks: Vec<_> = host
            .record()
            .iter()
            .filter(|t| t.input.value(player, "throttle") == 3)
            .map(|t| t.tick)
            .collect();
        assert!(ticks.windows(2).all(|p| p[0] + 1 == p[1]));
        observed.push(ticks.len());
    }
    println!("join hold lengths {observed:?}");
    assert_eq!(observed, (1..net::INPUTS_PER_PACKET).collect::<Vec<_>>());
}

#[test]
fn a_seat_alone_cannot_start_a_continuous_stick_on_the_loading_screen() {
    // Seat and world are on the reliable stream. The fast state might
    // arrive late. After an arbitrarily long wait change direction.
    let (a, b) = link::pair();
    let mut sender = Line::new(a, Conditions::none());
    let mut client = net::Client::new(Line::new(b, Conditions::none()));
    for t in 0..14 {
        if t == 1 {
            sender.send_sure(t, "you 2 0".into());
        }
        if t == 3 {
            sender.send_sure(t, "world 1\ngravity 0 0 0".into());
        }
        let input = Input::xyz(if t < 13 { 1 } else { -1 }, 0, 0);
        client.frame(t, &input).unwrap();
        let got = sender.frame(t);
        if t == 0 {
            assert_eq!(got, vec!["join"]);
        } else if t < 13 {
            assert!(got.is_empty(), "loading sent {got:?} on {t}");
        } else {
            assert_eq!(got, vec!["in 2@0 2 1 0 0|-1 0 0"]);
        }
    }
}
