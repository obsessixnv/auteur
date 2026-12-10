//! M5: two simulated peers agree on one event under 200 ms of simulated lag.
//!
//! The host owns the state. The client joins late, gets the state from the
//! host, runs ahead of it and applies its own inputs at once. The input
//! pushes a ball into a box: that the two touch is the event.

use kernel::{InputLog, Kernel, Scene};
use net::{Client, Event, Host, Lagged, link};

/// 200 ms, one way, at 60 frames per second.
const LAG: u64 = 12;
/// The client appears when the host has run for a second.
const JOIN: u64 = 60;
const BALL: u64 = 10;
const BOX: u64 = 20;

fn scene() -> Scene {
    Scene::load("../../scenes/m5_peers.scene".as_ref()).unwrap()
}

/// The client's inputs: a push along x for half a second.
fn inputs() -> InputLog {
    let lines: Vec<String> = (150..180).map(|tick| format!("{tick} 4 0 0\n")).collect();
    InputLog::parse(&lines.concat()).unwrap()
}

fn ball_x(kernel: &mut Kernel) -> f32 {
    kernel
        .bodies()
        .iter()
        .find(|b| b.id == BALL)
        .unwrap()
        .position[0]
}

struct Run {
    host: Host,
    client: Client,
    /// For each frame: the host's tick and hash after it.
    host_hashes: Vec<(u64, u64)>,
    /// The frame in which the client's own ball first moved along x.
    moved_for_client: Option<u64>,
    /// For every tick the client ran ahead: its hash, kept to compare.
    predicted: std::collections::BTreeMap<u64, u64>,
}

fn run(frames: u64, client: impl FnOnce(Lagged) -> Client) -> Run {
    let (host_end, client_end) = link::pair();
    let host = Host::new(Kernel::new(&scene()), Lagged::new(host_end, LAG));
    let client = client(Lagged::new(client_end, LAG));
    let inputs = inputs();
    let mut run = Run {
        host,
        client,
        host_hashes: Vec::new(),
        moved_for_client: None,
        predicted: Default::default(),
    };
    for now in 0..frames {
        run.host.frame(now).unwrap();
        run.host_hashes.push((run.host.tick(), run.host.hash()));
        if now >= JOIN {
            run.client.frame(now, &inputs).unwrap();
            if let Some(tick) = run.client.tick() {
                for t in tick.saturating_sub(40)..tick {
                    if let Some(hash) = run.client.predicted_hash(t) {
                        run.predicted.insert(t + 1, hash);
                    }
                }
            }
            if run.moved_for_client.is_none()
                && run.client.world().is_some_and(|k| ball_x(k) > -2.99)
            {
                run.moved_for_client = Some(now);
            }
        }
    }
    run
}

#[test]
fn m5_two_peers_agree_on_one_event_under_200_ms_of_lag() {
    let run = run(420, |link| Client::new(link, LAG));
    let (host, client) = (&run.host, &run.client);

    // The lag is what it says: every line, both ways, was handed over 12
    // frames after it was sent, which is 200 ms.
    for (end, arrivals) in [
        ("host", &host.link().arrivals),
        ("client", &client.link().arrivals),
    ] {
        assert!(arrivals.len() > 30, "{end} got {} lines", arrivals.len());
        assert!(
            arrivals.iter().all(|(sent, got)| got - sent == LAG),
            "{end}: {arrivals:?}"
        );
    }

    // The event: on the host, once.
    let on_host: Vec<Event> = host.events.iter().map(|(e, _)| *e).collect();
    let hits: Vec<&(Event, u64)> = (host.events.iter())
        .filter(|(e, _)| (e.body1, e.body2) == (BALL, BOX))
        .collect();
    assert_eq!(hits.len(), 1, "the ball hits the box once: {on_host:?}");
    let (event, host_frame) = *hits[0];
    // The client has the same events, each at the same tick, in the same order.
    let on_client: Vec<Event> = client.events.iter().map(|s| s.event).collect();
    assert_eq!(on_client, on_host);
    let seen = client.events.iter().find(|s| s.event == event).unwrap();
    println!(
        "event: bodies {} and {} touch at tick {}. Host's world had it in frame {host_frame}; \
         the client's own world had it in frame {:?}; the host's word reached the client in frame {}",
        event.body1, event.body2, event.tick, seen.predicted, seen.confirmed
    );
    // The client's own world had the event before the host's world did, and
    // the host's word for it came 200 ms after the host had it.
    let predicted = seen.predicted.expect("the client predicted the event");
    assert!(
        predicted < host_frame,
        "predicted in frame {predicted}, on the host in frame {host_frame}"
    );
    assert_eq!(seen.confirmed, host_frame + LAG);
    // The client's world runs ahead of the host's by more than the lag, so
    // what the client does reaches the host before the host needs it.
    assert!(host_frame - predicted > LAG, "{predicted} {host_frame}");

    // Prediction for the local player: the ball moves in the client's world
    // in the frame the first input is made, not a round trip later.
    let first_input_tick = 150;
    let moved = run.moved_for_client.expect("the ball moved");
    println!("the client's ball first moved in frame {moved}");
    // In that frame the host was still more than the lag before the tick of
    // the input: the client did not wait for the host to see its own ball move.
    let host_tick_then = run.host_hashes[moved as usize].0;
    assert!(
        host_tick_then + LAG < first_input_tick,
        "host at tick {host_tick_then} in frame {moved}"
    );

    // Every tick the client ran ahead was confirmed by the host: same input,
    // same hash. Nothing was wrong, and the state was taken once, to join.
    assert_eq!(
        (
            client.wrong_ticks,
            client.states_taken,
            host.states_sent,
            host.late_inputs
        ),
        (0, 1, 1, 0)
    );
    assert!(
        client.confirmed_ticks >= 420 - JOIN - 2 * LAG - 4,
        "{} ticks confirmed",
        client.confirmed_ticks
    );
    // And compared here once more, outside both peers: the hash the client
    // had for a tick, before the host ran it, is the hash the host then had.
    let host_hash: std::collections::BTreeMap<u64, u64> = run.host_hashes.iter().copied().collect();
    let both: Vec<u64> = run
        .predicted
        .keys()
        .copied()
        .filter(|t| host_hash.contains_key(t))
        .collect();
    assert!(both.len() > 250, "{} ticks to compare", both.len());
    assert!(both.contains(&event.tick));
    for tick in both {
        assert_eq!(run.predicted[&tick], host_hash[&tick], "tick {tick}");
    }
    // The client joined late: the host was at tick 60 or later when it sent the state.
    assert!(client.tick().unwrap() > host.tick());
}

/// The host owns the state. A client that does not run far enough ahead
/// sends inputs that reach the host late. The host applies them when they
/// come; the client finds that its own world was wrong, takes the host's
/// state and goes on from it. In the end both have the same events.
#[test]
fn m5_when_the_client_is_wrong_the_hosts_state_stands() {
    let run = run(600, |link| Client::with_lead(link, 4));
    let (host, client) = (&run.host, &run.client);
    println!(
        "late inputs {}, wrong ticks {}, states taken {}, events on host {:?}",
        host.late_inputs, client.wrong_ticks, client.states_taken, host.events
    );
    assert!(host.late_inputs > 0 && client.wrong_ticks > 0);
    assert_eq!(client.states_taken, client.wrong_ticks + 1);
    assert_eq!(host.states_sent, client.states_taken);
    // The events the client holds as confirmed are the host's, tick for tick,
    // up to the last tick it has heard of.
    let heard = client.events.iter().map(|s| s.event).collect::<Vec<_>>();
    let on_host: Vec<Event> = host.events.iter().map(|(e, _)| *e).collect();
    assert!(
        !on_host.is_empty(),
        "the ball hits the box in the host's world"
    );
    assert_eq!(heard, on_host);
}
