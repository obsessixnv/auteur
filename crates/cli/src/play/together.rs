//! Two to four independent windows. The host alone runs rules and records the
//! combined inputs. The guest draws network state and predicts its own body.
use super::{
    Args, Keys, Pace, Pad, Session, audio, changes, check_display, clock, key_table, shown,
};
use kernel::{BodyState, Input, Kernel, Result, Scene};
use net::{
    Client, Host,
    local::{Listener, Socket},
};
use std::{
    cell::RefCell,
    io::Write,
    rc::Rc,
    time::{Duration, Instant},
};

fn port(args: &Args) -> Result<u16> {
    args.opt("port")
        .unwrap_or("43179")
        .parse()
        .map_err(|_| "--port expects a local port number".into())
}

fn finish(scene: &Scene, bodies: &[BodyState]) {
    for (body, state) in scene.bodies.iter().zip(bodies) {
        if body.driven.is_some() {
            println!(
                "player {} body {} position {:?}",
                body.player, body.id, state.position
            );
        }
    }
    if let Some(o) = &scene.outcome {
        println!("outcome {} {}", o.result, o.score);
    }
}

// The guests can sample this many ticks ahead. Only the host's clock
// grants more ticks. The ordered socket preserves every short press.
const LEAD: u64 = 3;
const TIMEOUT: Duration = Duration::from_secs(8);

struct Guest {
    socket: Socket,
    confirmed: bool,
}

fn starting_bodies(scene: &Scene) -> Vec<BodyState> {
    scene
        .bodies
        .iter()
        .map(|b| BodyState {
            id: b.id,
            position: b.position,
            rotation: b.rotation,
            linear_velocity: b.linear_velocity,
            angular_velocity: b.angular_velocity,
        })
        .collect()
}

fn preview(world: &store::World, view: u64, title: &str) -> Result<render::Shown> {
    shown(
        world,
        world.scene.clone(),
        starting_bodies(&world.scene),
        view,
        title,
        0,
    )
}

pub fn host(args: &Args) -> Result<()> {
    clock::run(args, host_session)
}

fn host_session(args: &Args, screen: clock::Screen) -> Result<()> {
    args.allow(&[
        "players", "port", "inputs", "rules", "for", "record", "keys", "pad", "view", "size",
        "audio", "render", "blood",
    ])?;
    let players = args
        .opt("players")
        .unwrap_or("2")
        .parse::<usize>()
        .ok()
        .filter(|n| (2..=4).contains(n))
        .ok_or("--players expects 2, 3 or 4, including the host")?;
    check_display()?;
    let file = args.file()?;
    let world = store::load(&file)?;
    let view = crate::view_of(&world, args)?;
    let size = crate::size_of(args)?;
    let limit = args.opt("for").map(|_| args.num("for")).transpose()?;
    if limit == Some(0) {
        return Err("--for must be at least one tick".into());
    }
    let table = key_table(args, &file)?;
    let keys = Keys::single(&table)?;
    let mut pad = Pad::new(args.opt("pad"), None)?;
    // Both windows are on the same machine. Resolve files beside the
    // host's world even if the guest started in another directory.
    let path = std::path::absolute(&file)?;
    let dir = path
        .parent()
        .and_then(|d| d.to_str())
        .ok_or("world directory needs a UTF-8 name")?;
    let setup = format!(
        "{view} {} {} {}\n{table}{dir}{}",
        audio::revision(&world.sounds),
        table.len(),
        dir.len(),
        store::to_text(&world)
    );
    let Session {
        kernel,
        inputs,
        mut rules,
        ..
    } = Session::new(Kernel::new(&world.scene), args, None)?;
    let audio = audio::enabled(args, &world.sounds)?;
    let mut mixer = crate::mix::Mixer::default();
    let mut sender = audio::Sender::default();
    let mut host = Host::new(kernel);
    let listener = Listener::bind(port(args)?)?;
    println!("listening 127.0.0.1:{}", listener.port()?);
    std::io::stdout().flush()?;
    let mut listener = Some(listener);
    let mut guests = Vec::<Guest>::new();
    let mut quit = false;
    let mut last_input = Instant::now();
    let mut ending: Option<(Instant, u64)> = None;
    let mut pace = Pace::default();
    let mut before = Input::default();
    let record = Rc::new(RefCell::new((0_u64, String::new())));
    let log = record.clone();
    let recording = args.opt("record").is_some();
    let initial = preview(&world, view, "Host · player 1")?;
    let relative_mouse = keys.relative_mouse();
    let game = move |window_input: &mut render::WindowInput,
                     last: &mut bool|
          -> Result<Option<render::Shown>> {
        let mut pcm = Vec::new();
        quit |= window_input.escape();
        if let Some(waiting) = &listener {
            let seat = guests.len() + 2;
            if let Some((socket, line)) = waiting.accept(&format!("{seat} {players}\n{setup}"))? {
                let assigned = host.link(line);
                debug_assert_eq!(assigned as usize, seat);
                guests.push(Guest {
                    socket,
                    confirmed: false,
                });
                if seat == players {
                    listener = None;
                    last_input = Instant::now();
                }
            }
        }
        for (i, guest) in guests.iter_mut().enumerate() {
            if guest.confirmed {
                continue;
            }
            for message in guest.socket.poll()? {
                if message == "quit" {
                    quit = true;
                } else if let Some((_, hash)) = ending
                    && message == format!("received {} {hash:016x}", host.tick())
                {
                    guest.confirmed = true;
                } else {
                    return Err(
                        format!("invalid message or final state from player {}", i + 2).into(),
                    );
                }
            }
        }
        let filled = listener.is_none();
        if let Some((sent, hash)) = ending {
            if guests.iter().all(|g| g.confirmed) {
                let bodies = host.world().bodies();
                finish(host.world().structure(), &bodies);
                println!("ok tick {} hash {hash:016x}", host.tick());
                return Ok(None);
            }
            if sent.elapsed() > TIMEOUT {
                return Err("missing final display confirmation from a local player".into());
            }
        } else if quit && host.tick() == 0 {
            for g in &mut guests {
                g.socket.control("cancel");
                g.socket.flush()?;
            }
            return Ok(None);
        } else if filled {
            let start = host.tick();
            for _ in 0..pace.due(host.tick(), limit) {
                if !host.local_ready()? {
                    break;
                }
                last_input = Instant::now();
                let tick = host.tick();
                let mut own = inputs.at(tick).of(1);
                let typing = host.world().structure().typing(1);
                keys.sample(window_input, &mut pad, &mut own, typing);
                own.hold(1, "session_players", players as i32);
                let mut cues = Vec::new();
                host.frame(tick, &own, |kernel, input| {
                    if let Some(dir) = &mut rules {
                        cues = dir
                            .rules()
                            .run_with_sounds(kernel, input, |name| world.sounds.contains_key(name))
                            .map_err(|e| format!("at tick {tick}: {e}"))?;
                    }
                    Ok(())
                })?;
                if !world.sounds.is_empty() {
                    let seen = host
                        .world()
                        .structure()
                        .views
                        .iter()
                        .find(|v| v.id == view)
                        .ok_or_else(|| format!("view {view} is no longer in the world"))?;
                    let ears = crate::mix::Listener::from(seen);
                    let packet = sender.packet(tick, ears, &cues);
                    for guest in &guests {
                        guest.socket.control(&packet);
                    }
                    if audio {
                        mixer.block(tick, &cues, &world.sounds, ears, &mut pcm)?;
                    }
                }
                if recording {
                    let input = host.world().last_input();
                    let mut row = log.borrow_mut();
                    row.0 = tick + 1;
                    row.1 += &changes(tick, &before, input);
                    before = input.clone();
                }
            }
            if host.tick() > 0 && (quit || limit.is_some_and(|n| host.tick() >= n)) {
                // All game packets and the last exact sample precede the
                // end marker. Each guest computes its own frame hash.
                host.finish_local();
                *last = true;
                for guest in &guests {
                    guest.socket.control(&format!("end {}", host.tick()));
                }
                ending = Some((Instant::now(), host.world().state_hash()));
            } else if host.tick() > start {
                for guest in &guests {
                    guest
                        .socket
                        .control(&format!("until {}", host.tick() + LEAD));
                }
            } else if last_input.elapsed() > TIMEOUT {
                return Err(format!("local input stopped at tick {}", host.tick()).into());
            }
        }
        for guest in &mut guests {
            if !guest.confirmed {
                guest.socket.flush()?;
            }
        }
        let name = if filled {
            format!("Host · player 1 of {players}")
        } else {
            format!(
                "Host · waiting for player {} of {players}",
                guests.len() + 2
            )
        };
        let scene = host.world().structure().clone();
        let bodies = host.world().bodies();
        let mut frame = shown(&world, scene, bodies, view, &name, host.tick())?;
        frame.pcm = pcm;
        Ok(Some(frame))
    };
    let run = screen.play(size, initial, audio, relative_mouse, game);
    if let Some(path) = args.opt("record") {
        let (ticks, actions) = &*record.borrow();
        let log = format!(
            "# played with `eng host {}`: {ticks} ticks\n{actions}",
            file.display()
        );
        crate::write_file(path, &log)?;
    }
    run
}

pub fn join(args: &Args) -> Result<()> {
    clock::run(args, join_session)
}

fn join_session(args: &Args, screen: clock::Screen) -> Result<()> {
    args.allow(&[
        "port", "inputs", "keys", "pad", "size", "audio", "render", "blood",
    ])?;
    if !args.positional.is_empty() {
        return Err("join takes no address or world, only local options".into());
    }
    check_display()?;
    let size = crate::size_of(args)?;
    let inputs = args.inputs()?;
    let (mut socket, line, setup) = Socket::join(port(args)?)?;
    let (assignment, setup) = setup.split_once('\n').ok_or("missing seat")?;
    let (seat, players) = assignment.split_once(' ').ok_or("missing player count")?;
    let seat = seat.parse::<u32>()?;
    let players = players.parse::<u32>()?;
    if !(2..=4).contains(&players) || !(2..=players).contains(&seat) {
        return Err("invalid local seat".into());
    }
    let mut pad = Pad::for_guest(args.opt("pad"), seat)?;
    let name = format!("Joined · player {seat} of {players}");
    eprintln!("local player {seat} of {players}");
    let (header, data) = setup.split_once('\n').ok_or("missing host setup")?;
    let (view, sizes) = header.split_once(' ').ok_or("missing host view")?;
    let (revision, sizes) = sizes.split_once(' ').ok_or("missing host audio revision")?;
    let (key_bytes, dir_bytes) = sizes
        .split_once(' ')
        .ok_or("missing asset directory size")?;
    let view = view.parse()?;
    let (keys, text) = data
        .split_at_checked(key_bytes.parse()?)
        .ok_or("incomplete host setup")?;
    let keys = match args.opt("keys") {
        Some(path) => Keys::single(&std::fs::read_to_string(path)?)?,
        None => Keys::single(keys)?,
    };
    let (dir, text) = text
        .split_at_checked(dir_bytes.parse()?)
        .ok_or("incomplete host asset directory")?;
    let world = store::parse_in(std::path::Path::new(dir), text, "")?;
    if audio::revision(&world.sounds) != revision {
        return Err("sound files have changed since the host opened the world".into());
    }
    let audio = audio::enabled(args, &world.sounds)?;
    let mut receiver = audio::Receiver::default();
    let mut client = Client::new(line);
    let mut next = 0;
    let mut until = LEAD;
    let mut quitting = false;
    let mut received = None::<(u64, u64)>;
    let initial = preview(&world, view, &name)?;
    let relative_mouse = keys.relative_mouse();
    let game = move |window_input: &mut render::WindowInput,
                     last: &mut bool|
          -> Result<Option<render::Shown>> {
        if let Some((tick, hash)) = received {
            // The final frame has already been drawn by this window.
            socket.control(&format!("received {tick} {hash:016x}"));
            if !socket.flush()? {
                return Err("could not acknowledge the final tick".into());
            }
            return Ok(None);
        }
        if !quitting && window_input.escape() {
            socket.control("quit");
            quitting = true;
        }
        let mut pcm = Vec::new();
        for message in socket.poll()? {
            if message.starts_with("audio ") {
                receiver.accept(&message, &world.sounds, audio.then_some(&mut pcm))?;
                continue;
            }
            if message == "cancel" {
                return Ok(None);
            }
            if let Some(end) = message.strip_prefix("until ") {
                let end = end.parse::<u64>()?;
                if end < until || end > next + LEAD {
                    return Err("invalid local input window".into());
                }
                receiver.through(end - LEAD, &world.sounds)?;
                until = end;
                continue;
            }
            let tick = message
                .strip_prefix("end ")
                .ok_or("unexpected local host message")?
                .parse()?;
            receiver.through(tick, &world.sounds)?;
            let result = client.finish(tick)?;
            if client.player() != Some(seat) {
                return Err("seat changed".into());
            }
            let scene = client.world().ok_or("no world from host")?.clone();
            let hash = scene.frame_hash_at(&result.bodies, tick);
            finish(&scene, &result.bodies);
            println!("ok tick {tick} from host hash {hash:016x}");
            received = Some((tick, hash));
            *last = true;
            let mut frame = shown(&world, scene, result.bodies, view, &name, tick)?;
            frame.pcm = pcm;
            return Ok(Some(frame));
        }
        while next < until {
            let mut input = inputs.at(next).of(1);
            let typing = client.world().is_some_and(|s| s.typing(seat));
            keys.sample(window_input, &mut pad, &mut input, typing);
            client.frame(next, &input)?;
            next += 1;
        }
        socket.flush()?;
        let scene = client.world().unwrap_or(&world.scene).clone();
        let (tick, bodies) = match client.shown() {
            Some(s) => (s.tick as u64, s.bodies),
            None => (0, starting_bodies(&scene)),
        };
        let mut frame = shown(&world, scene, bodies, view, &name, tick)?;
        frame.pcm = pcm;
        Ok(Some(frame))
    };
    screen.play(size, initial, audio, relative_mouse, game)
}
