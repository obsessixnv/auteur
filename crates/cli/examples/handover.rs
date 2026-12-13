//! E5 cutaway. Read the first minute of the independent simulation
//! and the actual seat transitions. Put the roof back in every hash.
use kernel::{BodyState, Input, Kernel, Result, Scene, Snapshot};
use render::{Colours, Film, Label, Size, View};
use std::path::Path;

struct Change {
    seat: u32,
    out: u64,
    back: u64,
    reason: &'static str,
}

fn field<'a>(line: &'a str, prefix: &str) -> &'a str {
    line.split_whitespace()
        .find_map(|s| s.strip_prefix(prefix))
        .expect("missing log field")
}

fn transitions(log: &str) -> Vec<Change> {
    let mut lines = log
        .lines()
        .filter(|s| s.starts_with("leave ") || s.starts_with("cut ") || s.starts_with("return "));
    (0..3)
        .map(|_| {
            let out = lines.next().expect("departure");
            let back = lines.next().expect("return");
            assert!(back.starts_with("return "));
            assert_eq!(field(out, "seat="), field(back, "seat="));
            assert_ne!(field(out, "pid="), field(back, "pid="));
            Change {
                seat: field(out, "seat=").parse().unwrap(),
                out: field(out, "tick=").parse().unwrap(),
                back: field(back, "tick=").parse().unwrap(),
                reason: match out.split_whitespace().next() {
                    Some("cut") => "SOCKET CUT",
                    Some("leave") => "QUIT",
                    _ => panic!("missing departure"),
                },
            }
        })
        .collect()
}

// The left-hand scorecard exists only in the picture. The right-hand
// arena is the played world with its ceiling omitted from the drawing.
fn cutaway(scene: &Scene) -> Result<(Scene, Vec<BodyState>, Colours)> {
    let mut stage = scene.clone();
    stage.bodies.retain(|b| b.id != 6);
    let mut card = String::from(
        "body 100 static box 60 0.1 40 at -7 -1.2 0
body 101 static box 13.2 0.45 16 at -15.75 -0.3 0
body 102 static box 13.2 0.1 0.14 at -15.75 -0.04 -4.35
body 103 static box 13.2 0.1 0.14 at -15.75 -0.04 4.95\n",
    );
    let navy = [0.09, 0.17, 0.28];
    let mut colours = Colours::from([
        (1, [0.84, 0.80, 0.69]),
        (100, navy),
        (101, [0.90, 0.91, 0.86]),
        (102, navy),
        (103, navy),
    ]);
    for id in 2..6 {
        colours.insert(id, [0.20, 0.32, 0.44]);
    }
    for id in 20..24 {
        colours.insert(id, [0.54, 0.40, 0.29]);
    }
    for (i, c) in [
        [0.08, 0.38, 0.92],
        [0.84, 0.04, 0.22],
        [0.01, 0.67, 0.43],
        [1.0, 0.53, 0.01],
        [0.57, 0.18, 0.78],
    ]
    .into_iter()
    .enumerate()
    {
        let z = -3.32 + i as f32 * 1.8;
        let id = i as u64 + 110;
        card.push_str(&format!("body {id} static ball 0.49 at -20.95 0.43 {z}\n"));
        colours.insert(id, c);
        colours.insert(i as u64 + 11, c);
    }
    let board = Scene::parse(&card)?;
    let markers = Kernel::new(&board).bodies();
    stage.bodies.extend(board.bodies);
    Ok((stage, markers, colours))
}

fn labels(index: usize, event: &Change, t: u64, input: &Input) -> Vec<Label> {
    let mut labels = Vec::new();
    let mut write = |x, z, size, text| {
        labels.push(Label {
            id: 200 + labels.len() as u64,
            text,
            position: [x, 0.08, z],
            size,
        })
    };
    let missing = t > event.out && t < event.back;
    let active = (2..=5).filter(|&p| input.held(p, "sequence")).count();
    write(-15.75, -6.69, 0.79, format!("REPLAY  {} / 3", index + 1));
    write(
        -15.75,
        -5.27,
        0.51,
        format!("TICK {t:04}   {active}/4 GUESTS"),
    );
    for p in 1..=5 {
        let z = -3.32 + (p - 1) as f32 * 1.8;
        write(
            -18.38,
            z,
            0.56,
            if p == 1 {
                "HOST".into()
            } else {
                format!("P{p}")
            },
        );
        let [x, _, forward] = input.axes(p);
        let text = if !input.held(p, "sequence") {
            "NO INPUT".to_owned()
        } else {
            format!("X{x:+}  Z{forward:+}")
        };
        write(-13.44, z, 0.58, text);
    }
    let caption = if t <= event.out {
        format!("P{}  CONNECTED", event.seat)
    } else if missing {
        format!("P{}  {}", event.seat, event.reason)
    } else {
        format!("P{}  REPLACED", event.seat)
    };
    write(-15.75, 6.41, 0.69, caption);
    labels
}

fn main() -> Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let [path, record, dir] = args.as_slice() else {
        return Err("give a snapshot, hour log and output directory".into());
    };
    let log = std::fs::read_to_string(record)?;
    let snap = Snapshot::load(Path::new(path))?;
    assert_eq!((snap.tick, snap.world_tick()), (0, 3720));
    let changes = transitions(&log);
    let mut k = Kernel::new(&snap.scene);
    let (stage, markers, colours) = cutaway(&snap.scene)?;
    let view = View {
        id: 500,
        position: [-7., 32.4, 0.1],
        target: [-7., 0., 0.],
        fov: 34.,
    };
    let mut film = Film::new(
        Path::new(dir),
        Size {
            width: 1280,
            height: 720,
        },
    )?
    .ok_or("adapter required")?;
    let mut frames = 0;
    let mut trace = String::new();
    for (i, input) in snap.replay.iter().enumerate() {
        let tick = i as u64 + 1;
        for (at, e) in &snap.edits {
            if *at == i {
                k.apply(std::slice::from_ref(e))?;
            }
        }
        for p in 1..=5 {
            let away = changes
                .iter()
                .any(|e| p == e.seat && tick > e.out && tick < e.back);
            if away {
                assert!(input.of(p).is_empty());
            } else {
                assert_eq!(input.value(p, "sequence"), tick as i32);
            }
        }
        k.step(input.clone());
        let hash = k.state_hash();
        if tick == 120 || tick == 3720 {
            let sample = log
                .lines()
                .find(|row| row.starts_with("minute=") && field(row, "tick=") == tick.to_string())
                .expect("real-time checkpoint");
            assert_eq!(field(sample, "hash="), format!("{hash:016x}"));
            println!("live checkpoint {tick} {hash:016x}");
        }
        for (j, change) in changes.iter().enumerate() {
            if !(change.out - 119..=change.out + 240).contains(&tick) {
                continue;
            }
            let mut shown = k.bodies();
            shown.retain(|b| b.id != 6);
            shown.extend_from_slice(&markers);
            film.shot(
                frames,
                &stage,
                &shown,
                &view,
                &labels(j, change, tick, input),
                &colours,
            )?;
            trace.push_str(&format!("{frames} {tick} {hash:016x}\n"));
            frames += 1;
        }
    }
    assert_eq!(frames, 1080);
    std::fs::write(Path::new(dir).join("ticks.txt"), trace)?;
    println!("{}", film.cost());
    println!("{}", film.video()?.ok_or("ffmpeg required")?.display());
    Ok(())
}
