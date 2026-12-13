//! The same loopback sockets used by eng, with no display or GPU.
use kernel::{Edit, Input, Kernel, Outcome, Scene};
use net::{
    Client, Host,
    local::{Listener, Socket},
};
use std::{
    sync::mpsc,
    thread,
    time::{Duration, Instant},
};

fn until<T>(mut f: impl FnMut() -> Option<T>) -> T {
    let end = Instant::now() + Duration::from_secs(10);
    loop {
        if let Some(value) = f() {
            return value;
        }
        assert!(Instant::now() < end, "loopback timed out");
        thread::sleep(Duration::from_millis(1));
    }
}

#[test]
fn three_guests_first_tap_delayed_seat_and_an_odd_final_tick() {
    let lobby = Listener::bind(0).unwrap();
    let port = lobby.port().unwrap();
    let scene = Scene::parse(
        "gravity 0 0 0\nbody 7 dynamic box 1 1 1 vel 0.1 0 0 angvel 1 2 3\nvalue points 0",
    )
    .unwrap();
    let mut host = Host::new(Kernel::new(&scene));
    host.keep_record();
    let mut sockets = vec![];
    let mut workers = vec![];
    let (release, wait) = mpsc::channel();
    let mut gate = Some(wait);
    for seat in 2..=4 {
        let hold = if seat == 4 { gate.take() } else { None };
        let worker = thread::spawn(move || {
            let (mut socket, line, setup) = Socket::join(port).unwrap();
            assert_eq!(setup, seat.to_string());
            let mut client = Client::new(line);
            if let Some(wait) = hold {
                wait.recv_timeout(Duration::from_secs(10)).unwrap();
            }
            for t in 0..7 {
                let mut input = Input::default();
                if t == 0 || t == 6 {
                    input.hold(1, "tap", seat as i32);
                }
                input.hold(2, "spoof", 1);
                client.frame(t, &input).unwrap();
            }
            socket.control("ready");
            until(|| socket.flush().unwrap().then_some(()));
            until(|| (!socket.poll().unwrap().is_empty()).then_some(()));
            let shown = client.finish(7).unwrap();
            assert_eq!(client.player(), Some(seat));
            assert_eq!(shown.tick, 7.);
            let scene = client.world().unwrap();
            assert_eq!(scene.outcome.as_ref().unwrap().score, 7.);
            scene.frame_hash(&shown.bodies)
        });
        let (mut socket, line) = until(|| lobby.accept(&seat.to_string()).unwrap());
        assert_eq!(host.link(line), seat);
        if seat != 4 {
            until(|| (!socket.poll().unwrap().is_empty()).then_some(()));
        }
        sockets.push(socket);
        workers.push(worker);
    }
    assert!(!host.local_ready().unwrap());
    assert_eq!(host.tick(), 0);
    release.send(()).unwrap();
    until(|| (!sockets[2].poll().unwrap().is_empty()).then_some(()));
    for t in 0..7 {
        assert!(host.local_ready().unwrap());
        host.frame(t, &Input::default(), |k, all| {
            assert_eq!(all.iter().count(), if t == 0 || t == 6 { 3 } else { 0 });
            for p in 2..=4 {
                assert_eq!(
                    all.value(p, "tap"),
                    if t == 0 || t == 6 { p as i32 } else { 0 }
                );
            }
            k.apply(&[Edit::Value("points".into(), (t + 1) as f64)])?;
            if t == 6 {
                k.apply(&[Edit::Outcome(Outcome {
                    result: "won".into(),
                    score: 7.,
                })])?;
            }
            Ok(())
        })
        .unwrap();
    }
    assert!(!host.local_ready().unwrap());
    host.finish_local();
    let expected = host.world().state_hash();
    for peer in &mut sockets {
        peer.control("end");
        until(|| peer.flush().unwrap().then_some(()));
    }
    for worker in workers {
        assert_eq!(worker.join().unwrap(), expected);
    }
    net::check(&scene, host.record()).unwrap();
    println!("3 loopback guests, 7 ticks, identical {expected:016x}");
}
