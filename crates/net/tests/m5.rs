//! M5, rebuilt: the host sends state (docs/decisions/0014).
//!
//! One host and three clients, each driving a ball of its own, over links
//! with 200 ms of lag each way, up to 50 ms of jitter and 5 fast messages of
//! 100 lost. One client joins late and one leaves in the middle.
//!
//! The numbers a run gives are printed; the limits they are held to are the
//! constants below.

use kernel::{BodyState, Edit, Input, Kernel, Scene};
use net::{Client, Conditions, Event, Host, Line, link};
use std::collections::BTreeMap;

/// How far a body a client does not drive may be shown from where the host
/// had it at the tick shown, in metres.
const OTHERS_NEAR: f32 = 0.05;

/// How far a client may show its own body from where the host has it once
/// the host has used the same inputs, in metres, while no other moving body
/// is near it. It is not zero: when an input comes too late, the host holds
/// the last one for a tick more, and until the client hears of it, it is one
/// tick of motion off (0.05 m at 3 m/s).
const OWN_NEAR: f32 = 0.05;

/// The same when another moving body has been within [`CLOSE`] metres of it
/// in the last [`AFTER_TOUCH`] ticks. The client knows where the other body
/// was one round of the link ago, so here it can be wrong about what its own
/// body hits, and is put right. The largest in this session is 1.05 m, when
/// the shoved ball meets the host's at 5 m/s: in one round of this link
/// (0.45 s) such a ball goes 2.3 m.
const OWN_TOUCHED: f32 = 1.25;
const CLOSE: f32 = 2.0;
const AFTER_TOUCH: u64 = 90;

/// The same in the [`AFTER_SHOVE`] ticks after the host's world shoved the
/// body with 5 m/s, which no client can foresee.
const OWN_SHOVED: f32 = 1.5;
const AFTER_SHOVE: u64 = 90;

const FRAMES: u64 = 900;
const JOINS_AT: u64 = 240;
const LEAVES_AT: u64 = 480;
const SHOVED_AT: u64 = 660;

fn scene() -> Scene {
    Scene::load("../../scenes/m5_peers.scene".as_ref()).unwrap()
}

/// What a player holds in a frame: a direction that changes every 45
/// frames, from a fixed series. Written as player 1's, as a client gives it.
fn holds(player: u32, frame: u64) -> Input {
    let mut n = (frame / 45 + 1) * 2654435761 + player as u64 * 40503;
    n ^= n >> 13;
    n = n.wrapping_mul(0x9E37_79B9_7F4A_7C15);
    n ^= n >> 29;
    let x = (n % 3) as i32 - 1;
    let z = ((n / 3) % 3) as i32 - 1;
    Input::xyz(2 * x, 0, 2 * z)
}

fn far(a: [f32; 3], b: [f32; 3]) -> f32 {
    (0..3).map(|i| (a[i] - b[i]).powi(2)).sum::<f32>().sqrt()
}

/// What one run found.
#[derive(Debug, PartialEq)]
struct Found {
    /// The hash of the host's world after every tick.
    hashes: Vec<u64>,
    /// For each client: the farthest a body it does not drive was shown from
    /// where the host had it.
    others: Vec<f32>,
    /// For each client: the farthest its own body was shown from the host's
    /// while no moving body was near it, and when one was.
    own: Vec<f32>,
    own_touched: Vec<f32>,
    /// The same for the client whose body was shoved, just after the shove.
    own_shoved: f32,
    /// Samples compared: of other bodies, of own bodies with nothing near,
    /// of own bodies with something near, and after the shove.
    compared: (u64, u64, u64, u64),
    events: Vec<Event>,
    /// Lines the host could not read from the fourth peer.
    refused: u64,
}

/// Runs the whole session. With `hostile`, a fourth peer sends lines that
/// are wrong or are not its to send.
fn session(hostile: bool, ms: u32) -> Found {
    let scene = scene();
    let mut host = Host::new(Kernel::new(&scene));
    host.keep_record();
    let peer = |host: &mut Host, seed: u64| {
        let (at_host, at_client) = link::pair();
        let player = host.link(Line::new(at_host, Conditions::poor(seed)).with_lag_ms(ms));
        (
            player,
            Line::new(at_client, Conditions::poor(seed + 100)).with_lag_ms(ms),
        )
    };
    // Clients 0 and 1 are there from the start; client 2 joins late.
    let mut clients: Vec<Option<Client>> = Vec::new();
    for seed in [1, 2] {
        let (_, line) = peer(&mut host, seed);
        clients.push(Some(Client::new(line)));
    }
    let (_, late) = peer(&mut host, 3);
    let mut late = Some(late);
    clients.push(None);
    let (bad_player, mut bad) = peer(&mut host, 4);

    // The host's bodies after every tick, by tick.
    let mut history: BTreeMap<u64, Vec<BodyState>> = BTreeMap::new();
    history.insert(0, host.world().bodies());
    // What each client showed of its own body, by player and input number.
    let mut own_shown: Vec<(usize, u32, u64, [f32; 3])> = Vec::new();
    let mut others = vec![0f32; 3];
    let mut compared = (0, 0, 0, 0);
    // The ticks after which each body had another moving body near it.
    let mut touched: BTreeMap<u64, Vec<u64>> = BTreeMap::new();
    let mut hashes = Vec::new();
    let mut previous_contacts = Vec::new();
    let mut beginnings = Vec::new();
    let mut gaps = Vec::new();

    for frame in 0..FRAMES {
        if frame == SHOVED_AT {
            // Something in the host's world that no client can foresee.
            let shove = Edit::parse("set 12 vel 0 0 5", 1).unwrap();
            host.world().apply(&[shove]).unwrap();
        }
        host.frame(frame, &holds(1, frame), |_, _| Ok(())).unwrap();
        history.insert(host.tick(), host.world().bodies());
        hashes.push(host.world().state_hash());
        // Independently collect new solver contacts. Repeating an event
        // or reporting a near miss cannot fill the collision quota.
        let contacts = host.world().touching();
        for &(body1, body2) in &contacts {
            if body1 >= 10 && !previous_contacts.contains(&(body1, body2)) {
                let tick = host.tick();
                beginnings.push(Event { tick, body1, body2 });
                gaps.push((tick, body1, body2, host.world().gap(body1, body2).unwrap()));
            }
        }
        previous_contacts = contacts;

        // IDs from 10 on are the moving bodies of this scene.
        let moving: Vec<&BodyState> = history[&host.tick()]
            .iter()
            .filter(|b| b.id >= 10)
            .collect();
        for a in &moving {
            if moving
                .iter()
                .any(|b| b.id != a.id && far(a.position, b.position) < CLOSE)
            {
                touched.entry(a.id).or_default().push(host.tick());
            }
        }

        if frame == JOINS_AT {
            clients[2] = Some(Client::new(late.take().unwrap()));
        }
        if frame == LEAVES_AT {
            clients[1].as_mut().unwrap().leave(frame);
        }
        if hostile {
            // The first line makes it a peer; the rest are wrong, or are
            // another player's to send, or are the host's to send.
            let lines = [
                "join",
                "in 7 1 2:x=100 3:z=-100",
                "in x y z",
                "in 3 9 0 0 0",
                "st 1 1 0",
                "world 0\nbody 12 dynamic ball 9 at 0 0 0",
                "edit remove 12",
                "leave now",
            ];
            let line = match frame {
                0 => lines[0],
                _ => lines[1 + frame as usize % (lines.len() - 1)],
            };
            bad.send_sure(frame, line.to_string());
        }
        bad.frame(frame);

        for (i, slot) in clients.iter_mut().enumerate() {
            let Some(client) = slot else { continue };
            let player = i as u32 + 2;
            client.frame(frame, &holds(player, frame)).unwrap();
            if i == 1 && frame >= LEAVES_AT {
                continue;
            }
            let Some(shown) = client.shown() else {
                continue;
            };
            let own = shown.own.map(|(id, _)| id);
            // Other bodies: against the host at the tick shown.
            let (a, b) = (shown.tick.floor() as u64, shown.tick.ceil() as u64);
            let part = (shown.tick - a as f64) as f32;
            for body in &shown.bodies {
                if Some(body.id) == own {
                    continue;
                }
                let at = |tick: u64| {
                    (history[&tick].iter().find(|h| h.id == body.id)).map(|h| h.position)
                };
                let (Some(pa), Some(pb)) = (at(a), at(b)) else {
                    continue;
                };
                let host_had = [0, 1, 2].map(|k| pa[k] + (pb[k] - pa[k]) * part);
                let off = far(body.position, host_had);
                if off > 0.04 && off > others[i] && !hostile {
                    println!(
                        "remote error {off} at shown tick {:.3}, frame {frame}, player {player} viewing body {}",
                        shown.tick, body.id
                    );
                }
                others[i] = others[i].max(off);
                compared.0 += 1;
            }
            // Its own body: against the host once it has used that input.
            if let Some((id, number)) = shown.own {
                let place = shown.bodies.iter().find(|b| b.id == id).unwrap().position;
                own_shown.push((i, player, number, place));
            }
        }
    }

    let mut own = vec![0f32; 3];
    let mut own_touched = vec![0f32; 3];
    let mut own_shoved = 0f32;
    for (i, player, number, place) in own_shown {
        // The host passes over an input now and then; those have no tick.
        let Some(used) = host.used_at(player, number) else {
            continue;
        };
        let Some(after) = history.get(&(used + 1)) else {
            continue;
        };
        let id = 10 + player as u64;
        let host_has = after.iter().find(|b| b.id == id).unwrap().position;
        let off = far(place, host_has);
        let after_touch = (touched.get(&id).into_iter().flatten())
            .any(|tick| (*tick..=*tick + AFTER_TOUCH).contains(&(used + 1)));
        if i == 0 && (SHOVED_AT..SHOVED_AT + AFTER_SHOVE).contains(&used) {
            own_shoved = own_shoved.max(off);
            compared.3 += 1;
        } else if after_touch {
            own_touched[i] = own_touched[i].max(off);
            compared.2 += 1;
        } else {
            own[i] = own[i].max(off);
            compared.1 += 1;
        }
    }

    // What the session must have done besides staying near.
    let late = clients[2].as_ref().unwrap();
    assert_eq!(late.player(), Some(4));
    assert_eq!(late.body(), Some(14));
    assert_eq!(
        host.players(),
        if hostile { vec![2, 4, 5] } else { vec![2, 4] }
    );
    // After it left, nothing of player 3 is in the host's inputs.
    let after_leave = &host.record()[(LEAVES_AT + 60) as usize..];
    assert!(after_leave.iter().all(|t| t.input.of(3).is_empty()));
    assert!(
        host.record()[..LEAVES_AT as usize]
            .iter()
            .any(|t| !t.input.of(3).is_empty())
    );
    // Events come from the host: each client has the host's, in order, from
    // the tick it joined to as far as its link has brought them.
    let all = host.events().to_vec();
    assert_eq!(all, beginnings);
    if !hostile {
        println!("{ms} ms: contacts (tick, pair, end-of-tick gap in m) {gaps:?}");
    }
    for (i, client) in clients.iter().enumerate() {
        let got = client.as_ref().unwrap().events();
        assert!(!got.is_empty(), "client {i} heard of no event");
        let from = all.iter().position(|e| e == &got[0]).unwrap();
        assert_eq!(got, &all[from..from + got.len()], "client {i}");
        let heard_to = got.last().unwrap().tick;
        let end = if i == 1 { LEAVES_AT } else { FRAMES };
        let missed = all
            .iter()
            .filter(|e| e.tick > heard_to && e.tick + 60 < end)
            .count();
        assert_eq!(missed, 0, "client {i} misses events");
        if i < 2 {
            // Only what happened before its `join` reached the host (one
            // way of the link) is not an event for it.
            assert!(
                all[..from].iter().all(|e| e.tick < 30),
                "client {i} was there from the start"
            );
        }
    }
    if !hostile {
        for (index, frames) in [FRAMES, LEAVES_AT, FRAMES - JOINS_AT]
            .into_iter()
            .enumerate()
        {
            let player = 2 + index as u32;
            let tx = host.line(player).unwrap().count();
            let rx = clients[index].as_ref().unwrap().line().count();
            assert!(tx.payload_bytes > 0 && tx.link_bytes > 0 && tx.packets > 0);
            let per_second = |n: u64| n as f64 * kernel::TICKS_PER_SECOND as f64 / frames as f64;
            // Under half the old wire cost even counting control traffic.
            assert!(per_second(tx.link_bytes) < 20_000.0, "{tx:?}");
            assert!(per_second(tx.fast_sent) < 40.0, "{tx:?}");
            println!(
                "traffic {ms} ms P{player} frames {frames} states {} payload {} link {} packets {} down {:.1} B/s up {:.1} B/s offered {:.1} B/s",
                tx.fast_sent,
                tx.payload_bytes,
                tx.link_bytes,
                tx.packets,
                per_second(tx.link_bytes),
                per_second(rx.link_bytes),
                per_second(tx.payload_bytes)
            );
        }
    }
    // The debug check: the host's world came from its inputs and edits alone.
    net::check(&scene, host.record()).unwrap();

    Found {
        hashes,
        others,
        own,
        own_touched,
        own_shoved,
        compared,
        events: all,
        refused: host.refused(bad_player),
    }
}

#[test]
fn clients_show_the_hosts_world_and_cannot_change_it() {
    check_session(200);
}

#[test]
fn three_clients_at_40_ms_each_way() {
    check_session(40);
}

#[test]
fn three_clients_at_100_ms_each_way() {
    check_session(100);
}

fn check_session(ms: u32) {
    let found = session(false, ms);
    println!(
        "{ms} ms: others {:?} m, own {:?} m, own with a moving body near {:?} m, own after the shove {} m, compared {:?}, {} events",
        found.others,
        found.own,
        found.own_touched,
        found.own_shoved,
        found.compared,
        found.events.len()
    );
    // Every run is the same run.
    let again = session(false, ms);
    assert_eq!(found, again);

    // A peer that sends what it must not changes nothing in the host's
    // world: every hash is the same as without it.
    let with_hostile = session(true, ms);
    assert!(with_hostile.refused > 100, "{}", with_hostile.refused);
    assert_eq!(found.hashes, with_hostile.hashes);
    println!(
        "{ms} ms: repeat identical, {} hashes equal with hostile peer, {} messages refused",
        found.hashes.len(),
        with_hostile.refused
    );

    let (c0, c1, c2, c3) = found.compared;
    assert!(
        c0 > 10_000 && c1 > 1_000 && c2 > 100 && c3 > 30,
        "{:?}",
        found.compared
    );
    for (i, off) in found.others.iter().enumerate() {
        assert!(
            *off <= OTHERS_NEAR,
            "client {i} showed another body {off} m off"
        );
    }
    for (i, off) in found.own.iter().enumerate() {
        assert!(
            *off <= OWN_NEAR,
            "client {i} showed its own body {off} m off"
        );
    }
    for (i, off) in found.own_touched.iter().enumerate() {
        assert!(
            *off <= OWN_TOUCHED,
            "client {i} showed its own body {off} m off near another"
        );
    }
    // The shove is seen as an error by the client. It is put right: after
    // `AFTER_SHOVE` ticks the body is held to the limits above again.
    assert!(
        found.own_shoved > OWN_NEAR,
        "the shove was not an error: {}",
        found.own_shoved
    );
    assert!(found.own_shoved <= OWN_SHOVED, "{}", found.own_shoved);

    // Keep the full scenario check. Report the distance and replay
    // measurements first so a different collision count is diagnosable.
    for run in [&found, &again, &with_hostile] {
        let all = &run.events;
        assert!(
            all.len() >= 4,
            "the session should have collisions: {all:?}"
        );
    }
}

/// A client on a perfect link shows its own body exactly where the host has
/// it: the prediction is the same physics.
#[test]
fn on_a_perfect_link_the_prediction_is_exact() {
    let scene = scene();
    let mut host = Host::new(Kernel::new(&scene));
    host.keep_record();
    let (at_host, at_client) = link::pair();
    let player = host.link(Line::new(at_host, Conditions::none()));
    let mut client = Client::new(Line::new(at_client, Conditions::none()));
    let mut history = BTreeMap::new();
    let mut shown = Vec::new();
    for frame in 0..240 {
        // Along x only, away from the boxes: nothing else pushes the ball.
        let holds = Input::xyz(if frame < 120 { 1 } else { -1 }, 0, 0);
        host.frame(frame, &Input::default(), |_, _| Ok(())).unwrap();
        history.insert(host.tick(), host.world().bodies());
        client.frame(frame, &holds).unwrap();
        if let Some(s) = client.shown()
            && let Some((id, number)) = s.own
        {
            let place = s.bodies.iter().find(|b| b.id == id).unwrap().position;
            shown.push((number, place));
        }
    }
    assert_eq!(client.body(), Some(12));
    let mut worst = 0f32;
    let mut compared = 0;
    for (number, place) in shown {
        let Some(used) = host.used_at(player, number) else {
            continue;
        };
        let Some(after) = history.get(&(used + 1)) else {
            continue;
        };
        let host_has = after.iter().find(|b| b.id == 12).unwrap().position;
        worst = worst.max(far(place, host_has));
        compared += 1;
    }
    println!("perfect link: {compared} compared, worst {worst} m");
    assert!(compared > 200);
    assert!(worst <= 0.002, "{worst}");
}

/// A change of what the world is made of reaches a client: a body added by
/// the host is shown, and a value and the outcome are known.
#[test]
fn clients_are_told_what_changes_in_the_world() {
    let mut scene = scene();
    scene.values.insert("round".to_string(), 1.0);
    let mut host = Host::new(Kernel::new(&scene));
    let (at_host, at_client) = link::pair();
    host.link(Line::new(at_host, Conditions::poor(7)));
    let mut client = Client::new(Line::new(at_client, Conditions::poor(8)));
    for frame in 0..200 {
        if frame == 60 {
            let edits = [
                "body 30 dynamic ball 0.3 at 0 4 3",
                "value round 2",
                "outcome won 7",
                "remove 23",
            ];
            let edits: Vec<Edit> = edits.iter().map(|e| Edit::parse(e, 1).unwrap()).collect();
            host.world().apply(&edits).unwrap();
        }
        host.frame(frame, &Input::default(), |_, _| Ok(())).unwrap();
        client.frame(frame, &Input::default()).unwrap();
    }
    let world = client.world().unwrap();
    assert_eq!(world.values["round"], 2.0);
    let outcome = world.outcome.as_ref().unwrap();
    assert_eq!((outcome.result.as_str(), outcome.score), ("won", 7.0));
    let shown = client.shown().unwrap();
    assert!(shown.bodies.iter().all(|b| b.id != 23));
    // The new ball has fallen to the floor at the client too.
    let ball = shown.bodies.iter().find(|b| b.id == 30).unwrap();
    assert!((ball.position[1] - 0.3).abs() < 0.02, "{ball:?}");
}

/// Send enough distinct input numbers to get past the host's starting
/// queue. Repeating a single number would leave the peer idle throughout.
fn one_packet_then_silence(controls: &str) -> (Host, u32, u64) {
    let mut host = Host::new(Kernel::new(&scene()));
    host.keep_record();
    let (a, b) = link::pair();
    let player = host.link(Line::new(a, Conditions::none()));
    let mut peer = Line::new(b, Conditions::none());
    peer.send_sure(0, "join".into());
    let mut sent = false;
    for frame in 0..15 {
        if !sent && host.players() == [player] {
            let count = net::INPUT_QUEUE;
            let inputs = vec![controls; count].join("|");
            peer.send_fast(frame, format!("in {count} {count} {inputs}"));
            sent = true;
        }
        peer.frame(frame);
        host.frame(frame, &Input::default(), |_, _| Ok(())).unwrap();
        if let Some(tick) = host.used_at(player, 1) {
            assert_eq!(host.refused(player), 0);
            return (host, player, tick);
        }
    }
    panic!("the host did not use the first input in 15 frames");
}

#[test]
fn the_host_assigns_received_actions_only_to_the_sending_player() {
    let (host, player, tick) = one_packet_then_silence("1:x=7 77:z=-4");
    let input = &host.record()[tick as usize].input;
    assert_eq!(input.axes(player), [7, 0, -4]);
    assert_eq!(input, &input.of(player));
}

#[test]
fn silence_releases_a_peers_controls_at_the_quiet_limit() {
    let (mut host, player, first) = one_packet_then_silence("2:x=1");
    assert_eq!(net::QUIET_TICKS, 180);
    let expires = first + net::QUIET_TICKS;
    for frame in first + 1..=expires {
        host.frame(frame, &Input::default(), |_, _| Ok(())).unwrap();
        let held = !host.record()[frame as usize].input.of(player).is_empty();
        assert_eq!(held, frame < expires, "tick {frame}, cutoff {expires}");
        assert_eq!(host.players().contains(&player), frame < expires);
    }
}
