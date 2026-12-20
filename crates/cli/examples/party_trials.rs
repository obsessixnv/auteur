//! Headless play through the normal menu, one new world and rule
//! context per run. Saves replayable inputs and the final board hash.
#[path = "../../../fixtures/party_players.rs"]
mod players;
use kernel::{Input, InputLog, Kernel};
use std::collections::BTreeSet;
use std::fmt::Write;
use std::fs;
use std::path::Path;
use std::sync::Mutex;

struct Game {
    name: &'static str,
    world: store::World,
    code: Vec<(String, String)>,
}

struct ResultRow {
    trial: u32,
    seats: usize,
    won: bool,
    ticks: u64,
    score: f64,
    progress: f64,
    state: u64,
    log: String,
}

fn session(game: &Game, level: usize, follow: bool, trial: u32) -> ResultRow {
    let seats = 2 + trial as usize % 3;
    let mut k = Kernel::new(&game.world.scene);
    let mut rules = script::Rules::load(&game.code).unwrap();
    let mut crew = players::Crew::new(seats, trial, follow);
    let mut log = String::new();
    let mut prev = Input::default();
    let mut active = BTreeSet::new();
    let mut sounds = Vec::new();
    let mut history = Vec::new();
    let mut finish = 0;
    for t in 0..3000 {
        let mut input = Input::default();
        if (10..15).contains(&t) && level > 1 {
            input.hold(1, if level == 2 { "right" } else { "left" }, 1);
        }
        if (30..33).contains(&t) {
            input.hold(1, "crew", seats as i32);
            input.hold(1, "go", 1);
        }
        let s = k.structure();
        if s.outcome.is_none() {
            let keys = crew.respond(|id| s.controls.get(id).map(|p| p.label.as_str()));
            for (p, key) in keys.into_iter().enumerate() {
                if key != 0 {
                    assert!(p < seats);
                    active.insert(p);
                    input.hold(p as u32 + 1, if key < 0 { "left" } else { "right" }, 1);
                }
            }
        }
        for (p, id, _) in prev.iter() {
            if !input.held(p, id) {
                writeln!(&mut log, "{t} {p} -{id}").unwrap();
            }
        }
        for (p, id, v) in input.iter() {
            if prev.value(p, id) != v {
                writeln!(&mut log, "{t} {p} +{id}={v}").unwrap();
            }
        }
        prev = input.clone();
        history.push(prev.clone());
        sounds.extend(
            rules
                .run_with_sounds(&mut k, &input, |s| game.world.sounds.contains_key(s))
                .unwrap(),
        );
        k.step(input);
        if k.structure().outcome.is_some() && finish == 0 {
            finish = k.tick();
        }
        if k.structure().controls.contains_key("ending") {
            break;
        }
    }
    let parsed = InputLog::parse(&log).unwrap();
    assert!(
        history
            .iter()
            .enumerate()
            .all(|(i, k)| *k == parsed.at(i as u64))
    );
    let s = k.structure();
    let end = s.outcome.as_ref().expect("game failed to finish");
    assert_eq!(finish + 1, k.tick());
    assert_eq!(s.values["level"], level as f64);
    assert_eq!(s.values["crew"], seats as f64);
    assert_eq!(
        s.controls["tally"].label,
        format!("{}   SCORE {}", end.result.to_uppercase(), end.score)
    );
    let won = end.result == "won";
    if !won {
        assert_eq!(end.result, "lost");
    }
    let last = sounds.last().unwrap();
    assert_eq!(last.name, if won { "win" } else { "lose" });
    assert_eq!(last.tick + 1, finish);
    let (progress, goal) = match game.name {
        "sundae" => (s.values["tosses"], [4., 8., 16.]),
        "piggy" => (s.values["wave"], [4., 8., 16.]),
        "tub" => (s.values["washed"], [4., 12., 32.]),
        _ => unreachable!(),
    };
    if won {
        assert_eq!(active.len(), seats);
        assert_eq!(progress, goal[level - 1]);
    } else {
        assert!(active.len() >= 2, "nobody played");
        if !follow {
            match game.name {
                "sundae" => assert_eq!(progress, 2., "second throw must hit the candy"),
                "piggy" => assert!(
                    progress == 0. && finish < 150,
                    "crash before the second gust"
                ),
                "tub" => {
                    let end_keys = &history[(finish - 1) as usize];
                    assert_eq!(active.len(), seats);
                    assert_eq!(
                        end_keys.iter().count(),
                        seats,
                        "keep pumping until the bell"
                    );
                    assert!(progress < goal[level - 1]);
                }
                _ => unreachable!(),
            }
        }
    }
    ResultRow {
        trial,
        seats,
        won,
        ticks: finish,
        score: end.score,
        progress,
        state: k.state_hash(),
        log,
    }
}

fn main() {
    let args: Vec<_> = std::env::args().skip(1).collect();
    assert!(
        (3..=5).contains(&args.len()),
        "party_trials REPEATS WORKERS OUT_DIR [GAME [LEVEL]]"
    );
    let names = match args.get(3).map(String::as_str) {
        None => vec!["sundae", "piggy", "tub"],
        Some("sundae") => vec!["sundae"],
        Some("piggy") => vec!["piggy"],
        Some("tub") => vec!["tub"],
        Some(name) => panic!("unknown game {name}"),
    };
    let courses = if let Some(choice) = args.get(4) {
        let level: usize = choice.parse().unwrap();
        assert!((1..=3).contains(&level));
        level..=level
    } else {
        1..=3
    };
    let n: u32 = args[0].parse().unwrap();
    let workers: usize = args[1].parse().unwrap();
    assert!((1..=100).contains(&n) && (1..=16).contains(&workers));
    let path = Path::new(&args[2]);
    fs::create_dir_all(path).unwrap();
    let games = names.into_iter().map(|name| {
        let dir = Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../../fixtures")
            .join(name);
        Game {
            name,
            world: store::load(&dir.join("game.world")).unwrap(),
            code: script::compile(&dir.join("rules"), &path.join(name)).unwrap(),
        }
    });
    let mut rows =
        String::from("game,level,player,trial,seats,won,finish,score,progress,board_after_tally\n");
    let mut all = true;
    for game in games {
        let game = &game;
        let name = game.name;
        for level in courses.clone() {
            for follow in [true, false] {
                let style = if follow { "follow" } else { "mistake" };
                let dir = path.join(format!("{name}-{level}-{style}"));
                fs::create_dir_all(&dir).unwrap();
                let queue = Mutex::new(0..n);
                let result = Mutex::new(Vec::new());
                std::thread::scope(|s| {
                    for _ in 0..workers {
                        s.spawn(|| {
                            loop {
                                let Some(trial) = queue.lock().unwrap().next() else {
                                    break;
                                };
                                let row = session(game, level, follow, trial);
                                fs::write(dir.join(format!("{trial:02}.log")), &row.log).unwrap();
                                result.lock().unwrap().push(row);
                            }
                        });
                    }
                });
                let mut team = result.into_inner().unwrap();
                team.sort_by_key(|r| r.trial);
                assert_eq!(team.len(), n as usize);
                let mut actions = BTreeSet::new();
                let wins = team.iter().filter(|r| r.won).count();
                let mut ticks = vec![];
                for r in &team {
                    let keys: Vec<_> = r
                        .log
                        .lines()
                        .filter(|line| line.contains("left") || line.contains("right"))
                        .filter(|line| {
                            line.split_whitespace()
                                .next()
                                .unwrap()
                                .parse::<u64>()
                                .unwrap()
                                > 33
                        })
                        .collect();
                    actions.insert(keys);
                    ticks.push(r.ticks - 31);
                    if r.won != follow {
                        eprintln!(
                            "unexpected {name} {level} {style} {} after {} ticks progress {}",
                            r.trial, r.ticks, r.progress
                        );
                    }
                    writeln!(
                        &mut rows,
                        "{name},{level},{style},{},{},{},{},{},{},{:016x}",
                        r.trial,
                        r.seats,
                        u8::from(r.won),
                        r.ticks,
                        r.score,
                        r.progress,
                        r.state
                    )
                    .unwrap();
                }
                ticks.sort_unstable();
                println!(
                    "{name:6} {level} {style:7} {wins:3}/{n} won, {} distinct plays, {}..{} active ticks",
                    actions.len(),
                    ticks[0],
                    ticks[ticks.len() - 1]
                );
                fs::write(path.join("results.csv"), &rows).unwrap();
                all &= actions.len() == n as usize && wins == if follow { n as usize } else { 0 };
            }
        }
    }
    assert!(all, "review results.csv");
}
