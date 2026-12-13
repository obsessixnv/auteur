//! A TCP seat can be refilled without inheriting controls or state bases.
use kernel::{Input, Kernel, Scene};
use net::{
    Client, Host, Line,
    local::{Listener, Socket},
};
use std::{
    thread,
    time::{Duration, Instant},
};

fn until<T>(mut f: impl FnMut() -> Option<T>) -> T {
    let end = Instant::now() + Duration::from_secs(8);
    loop {
        if let Some(result) = f() {
            return result;
        }
        assert!(Instant::now() < end, "local rejoin stalled");
        thread::sleep(Duration::from_millis(1));
    }
}

type Guest = thread::JoinHandle<Option<(u32, u64, u64)>>;

fn connect(lobby: &Listener, values: &[i32]) -> (Socket, Line, Guest) {
    let port = lobby.port().unwrap();
    let values = values.to_vec();
    let worker = thread::spawn(move || {
        let (mut socket, line, _) = Socket::join(port).unwrap();
        let mut client = Client::new(line);
        for (i, x) in values.iter().enumerate() {
            client.frame(i as u64, &Input::xyz(*x, 0, 0)).unwrap();
        }
        socket.control("ready");
        until(|| socket.flush().unwrap().then_some(()));
        let answer = until(|| socket.poll().unwrap().pop());
        if answer == "drop" {
            return None;
        }
        let tick = answer.parse::<u64>().unwrap();
        let state = client.finish(tick).unwrap();
        let hash = client.world().unwrap().frame_hash_at(&state.bodies, tick);
        client.leave(tick);
        socket.control("left");
        until(|| socket.flush().unwrap().then_some(()));
        Some((client.player().unwrap(), client.body().unwrap(), hash))
    });
    let (mut socket, line) = until(|| lobby.accept("test").unwrap());
    assert_eq!(until(|| socket.poll().unwrap().pop()), "ready");
    (socket, line, worker)
}

fn advance(host: &mut Host, expected: [i32; 2]) {
    assert!(host.ready_with_vacancies().unwrap());
    host.frame(host.tick(), &Input::default(), |_, all| {
        assert_eq!([all.value(2, "x"), all.value(3, "x")], expected);
        Ok(())
    })
    .unwrap();
}

fn end(socket: &mut Socket, host: &mut Host) {
    host.finish_local();
    socket.control(&host.tick().to_string());
    until(|| socket.flush().unwrap().then_some(()));
    assert_eq!(until(|| socket.poll().unwrap().pop()), "left");
}

#[test]
fn the_same_body_changes_hands_without_a_stale_input() {
    let scene = Scene::parse(
        "gravity 0 0 0
body 12 dynamic ball 0.3 at 0 0 0 driven 0.1 player 2
body 13 dynamic ball 0.3 at 0 0 2 driven 0.1 player 3",
    )
    .unwrap();
    let mut host = Host::new(Kernel::new(&scene));
    host.keep_record();
    let lobby = Listener::bind(0).unwrap();
    let (mut staying, a, stable) = connect(&lobby, &[1, 2, 3, 4, 5, 6, 7, 8]);
    let (mut leaving, b, first) = connect(&lobby, &[10, 20, 99, 99]);
    assert_eq!(host.link(a), 2);
    assert_eq!(host.link(b), 3);
    advance(&mut host, [1, 10]);
    advance(&mut host, [2, 20]);
    end(&mut leaving, &mut host);
    assert_eq!(
        first.join().unwrap(),
        Some((3, 13, host.world().state_hash()))
    );
    assert!(
        host.local_ready().is_err(),
        "the fixed lobby must still reject an early exit"
    );
    advance(&mut host, [3, 0]);
    assert_eq!(host.players(), [2]);

    let (mut dropped, c, second) = connect(&lobby, &[-3, -5, 99]);
    host.rejoin_local(3, c).unwrap();
    advance(&mut host, [4, -3]);
    advance(&mut host, [5, -5]);
    dropped.control("drop");
    until(|| dropped.flush().unwrap().then_some(()));
    assert!(second.join().unwrap().is_none());
    until(|| dropped.poll().is_err().then_some(()));
    host.disconnect_local(3).unwrap();
    advance(&mut host, [6, 0]);
    let (mut last, d, third) = connect(&lobby, &[15, 16]);
    host.rejoin_local(3, d).unwrap();
    advance(&mut host, [7, 15]);
    advance(&mut host, [8, 16]);
    end(&mut last, &mut host);
    end(&mut staying, &mut host);
    let hash = host.world().state_hash();
    assert_eq!(third.join().unwrap(), Some((3, 13, hash)));
    assert_eq!(stable.join().unwrap(), Some((2, 12, hash)));
    assert!(!host.ready_with_vacancies().unwrap());
    assert!(host.players().is_empty());
    assert!(host.disconnect_local(1).is_err());
    for (n, tick) in [0, 1, 3, 4, 6, 7].into_iter().enumerate() {
        assert_eq!(host.used_at(3, n as u64 + 1), Some(tick));
    }
    assert_eq!(host.used_at(3, 7), None);
    net::check(&scene, host.record()).unwrap();
    println!("two TCP seats, three occupants of seat 3, 8 exact inputs and replay, {hash:016x}");
}

const INTERRUPTED_PORT: &str = "AUTEUR_TEST_INTERRUPTED_PORT";

/// A real guest can disappear between sending a game packet and its
/// control receipt. Exit inside the step with no leave and no cleanup.
fn interrupted_guest(port: u16) -> ! {
    let (mut socket, line, _) = Socket::join(port).unwrap();
    let mut client = Client::new(line);
    for (i, x) in [7, 8, 77].into_iter().enumerate() {
        assert_eq!(until(|| socket.poll().unwrap().pop()), format!("step {i}"));
        client.frame(i as u64, &Input::xyz(x, 0, 0)).unwrap();
        if i == 2 {
            assert_eq!(client.player(), Some(4));
            assert_eq!(client.body(), Some(14));
            client.frame(3, &Input::xyz(88, 0, 0)).unwrap();
            until(|| socket.flush().unwrap().then_some(()));
            std::process::exit(86);
        }
        socket.control(&i.to_string());
        until(|| socket.flush().unwrap().then_some(()));
    }
    unreachable!()
}

#[test]
fn process_lost_while_waiting_for_input_does_not_stop_the_match() {
    if let Some(port) = std::env::var_os(INTERRUPTED_PORT) {
        interrupted_guest(port.to_str().unwrap().parse().unwrap());
    }
    let scene = Scene::parse(
        "gravity 0 0 0
body 12 dynamic ball 0.3 at 0 0 0 driven 0.1 player 2
body 13 dynamic ball 0.3 at 0 0 2 driven 0.1 player 3
body 14 dynamic ball 0.3 at 0 0 4 driven 0.1 player 4
body 15 dynamic ball 0.3 at 0 0 6 driven 0.1 player 5",
    )
    .unwrap();
    let mut host = Host::new(Kernel::new(&scene));
    host.keep_record();
    let lobby = Listener::bind(0).unwrap();
    let mut survivors = vec![];
    for p in [2, 3] {
        let (s, line, worker) = connect(&lobby, &[p; 7]);
        assert_eq!(host.link(line), p as u32);
        survivors.push((p as u32, s, worker));
    }
    let mut child = std::process::Command::new(std::env::current_exe().unwrap())
        .args([
            "--exact",
            "process_lost_while_waiting_for_input_does_not_stop_the_match",
        ])
        .env(INTERRUPTED_PORT, lobby.port().unwrap().to_string())
        .spawn()
        .unwrap();
    let (mut interrupted, line) = until(|| lobby.accept("test").unwrap());
    assert_eq!(host.link(line), 4);
    let (socket, line, worker) = connect(&lobby, &[5; 7]);
    assert_eq!(host.link(line), 5);
    survivors.push((5, socket, worker));

    for (t, expected) in [7, 8, 0, 0, -6, -7, -8].into_iter().enumerate() {
        if t < 3 {
            assert!(!host.ready_with_vacancies().unwrap());
            interrupted.control(&format!("step {t}"));
            until(|| interrupted.flush().unwrap().then_some(()));
            let receipt = until(
                || match host.poll_local_seat(4, &mut interrupted).unwrap() {
                    None => Some(None),
                    Some(lines) if lines.is_empty() => {
                        // There may already be a complete game packet.
                        // Queue it, but never spend it without the receipt.
                        host.ready_with_vacancies().unwrap();
                        None
                    }
                    Some(lines) => Some(Some(lines)),
                },
            );
            if t < 2 {
                assert_eq!(receipt, Some(vec![t.to_string()]));
            } else {
                assert_eq!(receipt, None);
                assert_eq!(host.players(), [2, 3, 5]);
                assert_eq!(until(|| child.try_wait().unwrap()).code(), Some(86));
            }
        }
        if t == 4 {
            let (mut socket, line, worker) = connect(&lobby, &[-6, -7, -8]);
            host.rejoin_local(4, line).unwrap();
            // A late event on the dead socket cannot evict this occupant,
            // and a different seat cannot poll the new stream.
            assert!(host.poll_local_seat(4, &mut interrupted).is_err());
            assert!(host.poll_local_seat(3, &mut socket).is_err());
            survivors.push((4, socket, worker));
        }
        assert!(host.ready_with_vacancies().unwrap());
        host.frame(t as u64, &Input::default(), |_, all| {
            assert_eq!([2, 3, 4, 5].map(|p| all.value(p, "x")), [2, 3, expected, 5]);
            Ok(())
        })
        .unwrap();
    }
    let hash = host.world().state_hash();
    assert_eq!(host.players(), [2, 3, 4, 5]);
    for (p, mut socket, worker) in survivors {
        end(&mut socket, &mut host);
        assert_eq!(worker.join().unwrap(), Some((p, u64::from(p + 10), hash)));
    }
    for (i, tick) in [0, 1, 4, 5, 6].into_iter().enumerate() {
        assert_eq!(host.used_at(4, i as u64 + 1), Some(tick));
    }
    assert_eq!(host.used_at(4, 6), None);
    net::check(&scene, host.record()).unwrap();
    println!(
        "P4 exited 86 before receipt, P2/3/5 continued, P4 [7,8,0,0,-6,-7,-8], all four and replay {hash:016x}"
    );
}
