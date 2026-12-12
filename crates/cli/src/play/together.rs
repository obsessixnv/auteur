//! Two independent windows. The host alone runs rules and records the
//! combined inputs. The guest draws network state and predicts its own body.
use super::{Args, Keys, Pace, Pad, Session, changes, check_display, key_table, shown};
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

pub fn host(args: &Args) -> Result<()> {
    args.allow(&[
        "port", "inputs", "rules", "for", "record", "keys", "pad", "view", "size",
    ])?;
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
    let keys = Keys::parse(&table)?;
    let mut pad = Pad::new(args.opt("pad"), None)?;
    // Both windows are on the same machine. Resolve files beside the
    // host's world even if the guest started in another directory.
    let path = std::path::absolute(&file)?;
    let dir = path
        .parent()
        .and_then(|d| d.to_str())
        .ok_or("world directory needs a UTF-8 name")?;
    let setup = format!(
        "{view} {} {}\n{table}{dir}{}",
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
    let audio = !world.sounds.is_empty();
    let mut host = Host::new(kernel);
    let listener = Listener::bind(port(args)?)?;
    println!("listening 127.0.0.1:{}", listener.port()?);
    std::io::stdout().flush()?;
    let mut listener = Some(listener);
    let mut socket: Option<Socket> = None;
    let (mut ready, mut quit) = (false, false);
    let mut ending: Option<Instant> = None;
    let mut pace = Pace::default();
    let mut before = Input::default();
    let record = Rc::new(RefCell::new((0_u64, String::new())));
    let log = record.clone();
    let recording = args.opt("record").is_some();
    let game = move |window_input: &mut render::WindowInput| -> Result<Option<render::Shown>> {
        let mut clips = Vec::new();
        quit |= window_input.escape();
        if let Some(waiting) = &listener
            && let Some((stream, line)) = waiting.accept(&setup)?
        {
            host.link(line);
            socket = Some(stream);
            listener = None;
        }
        if let Some(peer) = &mut socket {
            for message in peer.poll()? {
                match message.as_str() {
                    "ready" => ready = true,
                    "quit" => quit = true,
                    "received" if ending.is_some() => {
                        let bodies = host.world().bodies();
                        finish(host.world().structure(), &bodies);
                        println!(
                            "ok tick {} hash {:016x}",
                            host.tick(),
                            host.world().state_hash()
                        );
                        return Ok(None);
                    }
                    _ => return Err("unexpected local player message".into()),
                }
            }
            if let Some(sent) = ending {
                if sent.elapsed() > Duration::from_secs(8) {
                    return Err("player 2 did not confirm the final tick".into());
                }
            } else if ready {
                for _ in 0..pace.due(host.tick(), limit) {
                    let tick = host.tick();
                    let mut own = inputs.at(tick).of(1);
                    let typing = host.world().structure().typing(1);
                    own.merge(&pad.input(&keys, window_input.shortcuts(typing)));
                    window_input.tick(&mut own, typing);
                    host.frame(tick, &own, |kernel, input| {
                        if let Some(dir) = &mut rules {
                            for event in dir
                                .rules()
                                .run_with_sounds(kernel, input, |name| {
                                    world.sounds.contains_key(name)
                                })
                                .map_err(|e| format!("at tick {tick}: {e}"))?
                            {
                                clips.push(world.sounds[&event.name].clone());
                            }
                        }
                        Ok(())
                    })?;
                    if recording {
                        let input = host.world().last_input();
                        let mut row = log.borrow_mut();
                        row.0 = tick + 1;
                        row.1 += &changes(tick, &before, input);
                        before = input.clone();
                    }
                }
                if host.tick() > 0 && (quit || limit.is_some_and(|n| host.tick() >= n)) {
                    // Ordered after every edit (including the outcome) and
                    // the last set of positions. Keep the connection open
                    // until the peer has displayed that exact state.
                    host.finish_local();
                    peer.control(&format!("end {}", host.tick()));
                    ending = Some(Instant::now());
                }
            }
            peer.flush()?;
        } else if quit {
            return Ok(None);
        }
        let name = if ready {
            "Host · player 1"
        } else {
            "Host · waiting for player 2"
        };
        let scene = host.world().structure().clone();
        let bodies = host.world().bodies();
        let mut frame = shown(&world, scene, bodies, view, name, host.tick())?;
        frame.sounds = clips;
        Ok(Some(frame))
    };
    let run = render::play(size, "Host · player 1", Box::new(game), audio);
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
    args.allow(&["port", "inputs", "keys", "pad", "size"])?;
    if !args.positional.is_empty() {
        return Err("join takes no address or world, only local options".into());
    }
    check_display()?;
    let size = crate::size_of(args)?;
    let mut pad = Pad::new(args.opt("pad"), Some(0))?;
    let inputs = args.inputs()?;
    let (mut socket, line, setup) = Socket::join(port(args)?)?;
    let (header, data) = setup.split_once('\n').ok_or("missing host setup")?;
    let (view, sizes) = header.split_once(' ').ok_or("missing host view")?;
    let (key_bytes, dir_bytes) = sizes
        .split_once(' ')
        .ok_or("missing asset directory size")?;
    let view = view.parse()?;
    let (keys, text) = data
        .split_at_checked(key_bytes.parse()?)
        .ok_or("incomplete host setup")?;
    let keys = match args.opt("keys") {
        Some(path) => Keys::parse(&std::fs::read_to_string(path)?)?,
        None => Keys::parse(keys)?,
    };
    let (dir, text) = text
        .split_at_checked(dir_bytes.parse()?)
        .ok_or("incomplete host asset directory")?;
    let world = store::parse_in(std::path::Path::new(dir), text, "")?;
    let mut client = Client::new(line);
    let mut pace = Pace::default();
    let (mut frame, mut input_number) = (0, 0);
    let (mut ready, mut quitting, mut received) = (false, false, false);
    let game = move |window_input: &mut render::WindowInput| -> Result<Option<render::Shown>> {
        if received {
            socket.control("received");
            if !socket.flush()? {
                return Err("could not acknowledge the final tick".into());
            }
            return Ok(None);
        }
        if !ready {
            client.frame(0, &Input::default())?;
            socket.control("ready");
            ready = true;
        }
        if !quitting && window_input.escape() {
            socket.control("quit");
            quitting = true;
        }
        if let Some(message) = socket.poll()?.first() {
            let tick = message
                .strip_prefix("end ")
                .ok_or("unexpected local host message")?
                .parse()?;
            let result = client.finish(tick)?;
            let scene = client.world().ok_or("no world from host")?.clone();
            finish(&scene, &result.bodies);
            println!("ok tick {tick} from host");
            received = true;
            return Ok(Some(shown(
                &world,
                scene,
                result.bodies,
                view,
                "Joined · player 2",
                tick,
            )?));
        }

        for _ in 0..pace.due(frame, None) {
            let mut input = inputs.at(input_number).of(1);
            let typing = client.world().is_some_and(|s| s.typing(2));
            input.merge(&pad.input(&keys, window_input.shortcuts(typing)));
            window_input.tick(&mut input, typing);
            frame += 1;
            client.frame(frame, &input)?;
            if client.player().is_some() {
                input_number += 1;
            }
        }
        socket.flush()?;
        let scene = client.world().unwrap_or(&world.scene).clone();
        let (tick, bodies) = match client.shown() {
            Some(s) => (s.tick as u64, s.bodies),
            None => (
                0,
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
                    .collect(),
            ),
        };
        Ok(Some(shown(
            &world,
            scene,
            bodies,
            view,
            "Joined · player 2",
            tick,
        )?))
    };
    // Same machine, one sound device. Only the host plays each cue.
    render::play(size, "Joined · player 2", Box::new(game), false)
}
