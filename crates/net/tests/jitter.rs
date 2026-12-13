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
