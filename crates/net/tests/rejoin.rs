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
