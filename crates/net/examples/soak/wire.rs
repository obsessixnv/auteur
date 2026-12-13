//! One real TCP connection per guest process. Only game and control
//! messages cross the socket. Neither side reads the other's memory.
use super::{controls, rss};
use kernel::{Fnv64, Result};
use net::{
    Client, Event, Host,
    local::{Listener, Socket},
};
use std::{
    io::ErrorKind,
    process::{Child, Command, Stdio},
    thread,
    time::{Duration, Instant},
};

const LIMIT: Duration = Duration::from_secs(2);

fn wait(start: Instant, op: &str) -> Result<()> {
    if start.elapsed() > LIMIT {
        return Err(format!("local timeout during {op}").into());
    }
    thread::sleep(Duration::from_micros(75));
    Ok(())
}

fn send(socket: &mut Socket, text: &str) -> Result<()> {
    socket.control(text);
    let at = Instant::now();
    while !socket.flush()? {
        wait(at, "write")?;
    }
    Ok(())
}

fn receive(socket: &mut Socket) -> Result<String> {
    let at = Instant::now();
    loop {
        let mut frames = socket.poll()?;
        match frames.len() {
            0 => wait(at, "read")?,
            1 => return Ok(frames.pop().unwrap()),
            _ => return Err("duplicate control frame".into()),
        }
    }
}

fn events(events: &[Event]) -> u64 {
    let mut hash = Fnv64::new();
    for event in events {
        hash.write_u64(event.tick);
        hash.write_u64(event.body1);
        hash.write_u64(event.body2);
    }
    hash.finish()
}

pub fn guest(port: u16, player: u32, start: u64) -> Result<()> {
    let (mut socket, line, hello) = Socket::join(port)?;
    assert_eq!(hello, format!("yard {player} {start}"));
    let mut client = Client::new(line);
    let mut next = start;
    let mut views = 0;
    let mut previous = 0.;
    let body = u64::from(player) + 10;
    loop {
        let text = receive(&mut socket)?;
        let (action, token) = text.split_once(' ').ok_or("missing tick")?;
        let t: u64 = token.parse()?;
        if action == "step" {
            assert_eq!(t, next);
            client.frame(t, &controls(player, t))?;
            if t > start {
                assert_eq!(client.player(), Some(player));
                assert_eq!(client.body(), Some(body));
            }
            if let Some(shown) = client.shown() {
                views += 1;
                assert_eq!(shown.own, Some((body, next - start + 1)));
                assert!(
                    shown.tick > previous && shown.tick < t as f64 && t as f64 - shown.tick <= 9.
                );
                previous = shown.tick;
                assert!(
                    shown.bodies.iter().all(|b| b
                        .position
                        .iter()
                        .chain(&b.rotation)
                        .all(|n| n.is_finite()))
                );
            } else if next - start > 9 {
                return Err(format!("seat {player} missing view at tick {t}").into());
            }
            next += 1;
            send(&mut socket, token)?;
            continue;
        }
        assert_eq!(t + 1, next);
        match action {
            "memory" => send(&mut socket, &format!("{} {}", rss()?, views))?,
            // Drop the socket without the game's leave message or a final
            // acknowledgement. The host must notice EOF and release it.
            "cut" => return Ok(()),
            "leave" | "end" => {
                let shown = client.finish(t)?;
                assert_eq!(shown.tick, t as f64);
                assert!(shown.own.is_none());
                let world = client.world().ok_or("no state at departure")?;
                if action == "end" {
                    let outcome = world.outcome.as_ref().ok_or("no final outcome")?;
                    assert_eq!((&*outcome.result, outcome.score), ("complete", t as f64));
                }
                let hash = world.frame_hash_at(&shown.bodies, t);
                let digest = events(client.events());
                let count = client.events().len();
                assert!(views >= next - start - 10);
                client.leave(t);
                send(
                    &mut socket,
                    &format!("received {player} {body} {t} {hash:016x} {count} {digest:016x}"),
                )?;
                return Ok(());
            }
            _ => return Err("unknown request from host".into()),
        }
    }
}

// Reap on every path, including a failed assertion in the host.
struct Process(Child);
impl Drop for Process {
    fn drop(&mut self) {
        if !matches!(self.0.try_wait(), Ok(Some(_))) {
            let _ = self.0.kill();
            let _ = self.0.wait();
        }
    }
}

pub struct Peer {
    process: Process,
    socket: Socket,
    pub player: u32,
    start: u64,
    first_event: Option<usize>,
}

impl Peer {
    pub fn spawn(host: &mut Host, lobby: &Listener, player: u32) -> Result<Self> {
        let start = host.tick() + 1;
        let port = lobby.port()?;
        let process = Process(
            Command::new(std::env::current_exe()?)
                .args([
                    "--guest",
                    &port.to_string(),
                    &player.to_string(),
                    &start.to_string(),
                ])
                .stdin(Stdio::null())
                .spawn()?,
        );
        let at = Instant::now();
        let hello = format!("yard {player} {start}");
        let (socket, line) = loop {
            if let Some(link) = lobby.accept(&hello)? {
                break link;
            }
            wait(at, "accept")?;
        };
        if start == 1 {
            assert_eq!(host.link(line), player);
        } else {
            host.rejoin_local(player, line)?;
        }
        Ok(Self {
            process,
            socket,
            player,
            start,
            first_event: None,
        })
    }

    pub fn id(&self) -> u32 {
        self.process.0.id()
    }

    pub fn request(&mut self, message: &str) -> Result<()> {
        send(&mut self.socket, message)
    }

    pub fn input(&mut self, tick: u64) -> Result<()> {
        let reply = receive(&mut self.socket)?;
        if reply != tick.to_string() {
            return Err(format!("guest {} expected {tick}, got {reply}", self.player).into());
        }
        Ok(())
    }

    pub fn joined(&mut self, host: &Host) {
        // A join includes the state *after* this step. Events are sent
        // from the following tick onwards.
        if self.first_event.is_none() {
            assert_eq!(host.tick(), self.start);
            self.first_event = Some(host.events().len());
        }
    }

    pub fn memory(&mut self, tick: u64) -> Result<(u64, u64)> {
        self.request(&format!("memory {tick}"))?;
        let reply = receive(&mut self.socket)?;
        let (rss, views) = reply.split_once(' ').ok_or("bad process sample")?;
        let views = views.parse::<u64>()?;
        assert!(views + 10 > tick - self.start);
        Ok((rss.parse()?, views))
    }

    pub fn close(mut self, host: &mut Host, action: &str) -> Result<()> {
        let t = host.tick();
        if action != "cut" {
            host.finish_local();
        }
        self.request(&format!("{action} {t}"))?;
        match action {
            "cut" => {
                let at = Instant::now();
                loop {
                    match self.socket.poll() {
                        Ok(c) if c.is_empty() => wait(at, "transport close")?,
                        Err(e) if e.to_string() == "local peer disconnected" => break,
                        Err(e)
                            if e.downcast_ref::<std::io::Error>()
                                .is_some_and(|io| io.kind() == ErrorKind::ConnectionReset) =>
                        {
                            break;
                        }
                        _ => return Err("expected transport close".into()),
                    }
                }
                host.disconnect_local(self.player)?;
            }
            "end" | "leave" => {
                let reply = receive(&mut self.socket)?;
                let hash = host.world().state_hash();
                let stream = &host.events()[self.first_event.unwrap()..];
                let p = self.player;
                assert_eq!(
                    reply,
                    format!(
                        "received {p} {} {t} {hash:016x} {} {:016x}",
                        p + 10,
                        stream.len(),
                        events(stream)
                    )
                );
                // All inputs of the completed tick were spent. The leave
                // must now be visible, with no new tick required.
                assert!(!host.ready_with_vacancies()?);
            }
            _ => unreachable!(),
        }
        assert!(!host.players().contains(&self.player));
        let at = Instant::now();
        loop {
            if let Some(status) = self.process.0.try_wait()? {
                if !status.success() {
                    return Err(format!("guest {} exited {status}", self.player).into());
                }
                return Ok(());
            }
            wait(at, "child exit")?;
        }
    }
}
