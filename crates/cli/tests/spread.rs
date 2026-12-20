//! The original spread and the fresh-author game are deliberately unlike each other,
//! each made of a world file, rule files in TypeScript and input logs, and
//! nothing else (`fixtures/`). Nothing in the core crates knows any of them;
//! what they need is the author API of docs/decisions/0012 and the named
//! inputs of 0013. docs/milestones/spread-report.md has the result.
//!
//! Each test plays a game through `eng live` with a recorded input log and
//! reads how it ended from what the game reports: its outcome and its values.

use std::{
    collections::BTreeMap,
    io::{Read, Write},
    process::{Command, Stdio},
    sync::{Arc, Mutex, mpsc},
    time::Duration,
};

/// How far a body may be from where the game should have put it, in metres.
const NEAR: f32 = 0.001;

/// How long one run of a game may take before the test gives up on it.
const PATIENCE: Duration = Duration::from_secs(120);

/// How a run of a game ended.
#[derive(Debug)]
struct Ended {
    /// The outcome the game reported: its word and its score.
    outcome: Option<(String, f64)>,
    /// The values of the world.
    values: BTreeMap<String, f64>,
    /// The position of each body asked for.
    bodies: Vec<[f32; 3]>,
}

/// Runs `eng live` on a game with these commands and returns what it wrote.
/// A run that does not end is stopped, and fails the test.
fn live(game: &str, log: &str, commands: &str) -> String {
    let dir = format!("../../fixtures/{game}");
    let mut child = Command::new(env!("CARGO_BIN_EXE_eng"))
        .arg("live")
        .arg(format!("{dir}/game.world"))
        .args(["--rules", &format!("{dir}/rules")])
        .args(["--inputs", &format!("{dir}/{log}")])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    // Each pipe is served from a thread of its own, so neither side can wait
    // for the other for ever. What has been read so far is kept where the
    // watchdog can print it: a run that hangs then says how far it came.
    let mut stdin = child.stdin.take().unwrap();
    let commands = commands.to_string();
    std::thread::spawn(move || {
        let _ = stdin.write_all(commands.as_bytes());
    });
    let (done, wait) = mpsc::channel();
    let mut so_far = Vec::new();
    let pipes: [Box<dyn Read + Send>; 2] = [
        Box::new(child.stdout.take().unwrap()),
        Box::new(child.stderr.take().unwrap()),
    ];
    for (which, mut pipe) in pipes.into_iter().enumerate() {
        let text = Arc::new(Mutex::new(String::new()));
        so_far.push(text.clone());
        let done = done.clone();
        std::thread::spawn(move || {
            let mut chunk = [0u8; 4096];
            while let Ok(n @ 1..) = pipe.read(&mut chunk) {
                *text.lock().unwrap() += &String::from_utf8_lossy(&chunk[..n]);
            }
            let _ = done.send(which);
        });
    }
    let read = |which: usize| so_far[which].lock().unwrap().clone();
    // Both pipes end when `eng` does.
    for _ in 0..2 {
        if wait.recv_timeout(PATIENCE).is_err() {
            let _ = child.kill();
            panic!(
                "{game} {log}: `eng live` did not end in {PATIENCE:?}\nit wrote:\n{}\nand to stderr:\n{}",
                read(0),
                read(1)
            );
        }
    }
    let status = child.wait().unwrap();
    assert!(
        status.success(),
        "{game} {log}: eng live failed on exit {status}\n{}",
        read(1)
    );
    eprint!("{}", read(1));
    read(0)
}

/// Plays `fixtures/<game>` with one input log for some ticks. Plays it twice:
/// the two runs must agree to the last bit.
fn play(game: &str, log: &str, ticks: u32, bodies: &[u64]) -> Ended {
    let mut commands = format!("step {ticks}\nstatus\n");
    for id in bodies {
        commands += &format!("body {id}\n");
    }
    commands += "quit\n";
    let first = live(game, log, &commands);
    let second = live(game, log, &commands);
    assert!(!first.contains("\nerror"), "{game} {log}:\n{first}");
    assert!(
        first.contains(&format!("ok tick {ticks} ")),
        "{game} {log}:\n{first}"
    );
    assert_eq!(first, second, "{game} {log}: two runs differ");

    let mut ended = Ended {
        outcome: None,
        values: BTreeMap::new(),
        bodies: Vec::new(),
    };
    for line in first.lines() {
        let words: Vec<&str> = line.split(' ').collect();
        match words.as_slice() {
            ["outcome", result, score] => {
                ended.outcome = Some((result.to_string(), score.parse().unwrap()));
            }
            ["value", name, value] => {
                ended
                    .values
                    .insert(name.to_string(), value.parse().unwrap());
            }
            ["position", ..] => {
                let numbers = line["position [".len()..].trim_end_matches(']');
                let v: Vec<f32> = numbers.split(", ").map(|n| n.parse().unwrap()).collect();
                ended.bodies.push([v[0], v[1], v[2]]);
            }
            _ => {}
        }
    }
    assert_eq!(ended.bodies.len(), bodies.len(), "{game} {log}:\n{first}");
    ended
}

fn near(a: [f32; 3], b: [f32; 3]) -> bool {
    a.iter().zip(&b).all(|(a, b)| (a - b).abs() <= NEAR)
}

fn outcome(ended: &Ended) -> (&str, f64) {
    let (result, score) = ended
        .outcome
        .as_ref()
        .expect("the game reported an outcome");
    (result.as_str(), *score)
}

/// Real time, 3D: steer a ball round a wall to the goal while another hunts it.
#[test]
fn chase_is_won_by_steering_and_lost_by_standing_still() {
    // Won at tick 153, when the player touches the goal plate.
    let won = play("chase", "win.log", 420, &[10, 20]);
    assert_eq!(outcome(&won), ("won", 153.0));
    // A finished game holds both balls: 100 ticks later neither has moved
    // by more than a centimetre (the player settles on the plate's edge).
    let later = play("chase", "win.log", 520, &[10, 20]);
    assert_eq!(outcome(&later), ("won", 153.0));
    for (then, now) in won.bodies.iter().zip(&later.bodies) {
        assert!(
            (0..3).all(|i| (then[i] - now[i]).abs() < 0.01),
            "{won:?} {later:?}"
        );
    }
    // Before the player reaches the plate there is no outcome.
    assert!(play("chase", "win.log", 150, &[]).outcome.is_none());

    // Lost: with no input the chaser reaches the player, which has not left
    // its start by more than the push of that touch.
    let lost = play("chase", "still.log", 420, &[10]);
    assert_eq!(outcome(&lost), ("lost", 124.0));
    assert!(
        lost.bodies[0][0].abs() < 0.1 && lost.bodies[0][2].abs() < 0.1,
        "{lost:?}"
    );
}

/// Turn-based, on a grid: one cell per turn, walls refuse a move, and the
/// number of turns is a value of the world.
#[test]
fn grid_takes_one_cell_per_turn_and_counts_the_turns() {
    // Twelve turns from (0, 0) to the exit at (4, 4).
    let solved = play("grid", "solve.log", 400, &[10]);
    assert_eq!(outcome(&solved), ("won", 12.0));
    assert_eq!(solved.values["turns"], 12.0);
    assert!(near(solved.bodies[0], [4.0, 0.35, 4.0]), "{solved:?}");

    // Six presses, of which three are turns: one is into a wall, one is off
    // the board, one is diagonal.
    let refused = play("grid", "refused.log", 100, &[10]);
    assert!(refused.outcome.is_none());
    assert_eq!(refused.values["turns"], 3.0);
    assert!(near(refused.bodies[0], [0.0, 0.35, 3.0]), "{refused:?}");

    // Turns five seconds apart: the token has gone to sleep in between.
    let slow = play("grid", "slow.log", 700, &[10]);
    assert_eq!(slow.values["turns"], 3.0);
    assert!(near(slow.bodies[0], [1.0, 0.35, 2.0]), "{slow:?}");
}

/// Physics-driven: two shots at a tower; the score is the boxes off the
/// table, counted by the game.
#[test]
fn topple_scores_a_strong_shot_and_not_a_weak_one() {
    let boxes = [100, 101, 102, 103, 104, 105];
    // The game is judged 300 ticks after the last shot (tick 90).
    assert!(play("topple", "strong.log", 380, &[]).outcome.is_none());
    let strong = play("topple", "strong.log", 400, &boxes);
    assert_eq!(outcome(&strong), ("won", 3.0));
    assert_eq!((strong.values["score"], strong.values["taken"]), (3.0, 2.0));
    // The game's count is the count of boxes lower than the table's top
    // (0.6 m).
    let off_table = strong.bodies.iter().filter(|p| p[1] < 0.6).count();
    assert_eq!(off_table, 3, "{strong:?}");

    let weak = play("topple", "weak.log", 400, &boxes);
    assert_eq!(outcome(&weak), ("lost", 0.0));
    assert_eq!((weak.values["score"], weak.values["taken"]), (0.0, 2.0));
    // The weak shots leave the tower as it was built.
    for (i, p) in weak.bodies.iter().enumerate() {
        assert!(
            (p[0] - 7.0).abs() < 0.01 && (p[1] - (0.8 + 0.4 * i as f32)).abs() < 0.01,
            "{weak:?}"
        );
    }
    // A third press of `fire` adds no third ball: the game has two shots.
    play("topple", "strong.log", 400, &[200, 201]);
    let third = live("topple", "strong.log", "step 400\nbody 202\nquit\n");
    assert!(third.contains("error there is no body 202"), "{third}");
}

/// Mostly interface: a cursor and three switches. The settings are values;
/// the knobs show them.
#[test]
fn menu_moves_a_cursor_and_sets_switches() {
    let menu = play("menu", "set.log", 300, &[10, 11, 12, 13]);
    // Closed with one switch on. A press of `on` after that changes nothing.
    assert_eq!(outcome(&menu), ("done", 1.0));
    let setting = |name: &str| menu.values[name];
    assert_eq!(
        (
            setting("sound"),
            setting("music"),
            setting("hints"),
            setting("row")
        ),
        (0.0, 0.0, 1.0, 0.0)
    );
    // The pieces are where the values say: the cursor beside row 0, each
    // knob at the left end of its rail (0.75) if off and at the right end
    // (2.25) if on.
    let b = &menu.bodies;
    assert!(
        near(b[0], [-2.2, 2.0, 0.0]),
        "the cursor is on row 0: {b:?}"
    );
    assert!(
        near(b[1], [0.75, 2.0, 0.0]),
        "sound was set and unset: {b:?}"
    );
    assert!(near(b[2], [0.75, 1.0, 0.0]), "music was never set: {b:?}");
    assert!(near(b[3], [2.25, 0.0, 0.0]), "hints is on: {b:?}");

    // In the middle: sound is on at tick 30, and the cursor is on row 2 at
    // tick 100 (a third `down` at the last row is refused).
    let early = play("menu", "set.log", 30, &[11]);
    assert_eq!(early.values["sound"], 1.0);
    assert!(near(early.bodies[0], [2.25, 2.0, 0.0]), "{early:?}");
    let middle = play("menu", "set.log", 100, &[10]);
    assert_eq!(middle.values["row"], 2.0);
    assert!(near(middle.bodies[0], [-2.2, 0.0, 0.0]), "{middle:?}");
}

/// The workarounds of the first spread test are gone, and stay gone: no rule
/// file of a game writes down a size that the world file has, knows a body
/// by a range of IDs, or steers a body by hand to where it could be placed.
#[test]
fn the_games_use_the_api_and_not_workarounds() {
    for game in ["chase", "grid", "topple", "menu"] {
        let dir = format!("../../fixtures/{game}");
        let world = std::fs::read_to_string(format!("{dir}/game.world")).unwrap();
        assert!(
            !world.contains("bead") && !world.contains("# rail of the bead"),
            "{game}"
        );
        for file in std::fs::read_dir(format!("{dir}/rules")).unwrap() {
            let path = file.unwrap().path();
            let text = std::fs::read_to_string(&path).unwrap();
            // Every number a rule file names as a constant, with its name.
            for line in text.lines().filter(|l| l.starts_with("const ")) {
                let name = line["const ".len()..].split([' ', ':']).next().unwrap();
                for word in [
                    "RADIUS", "SIZE", "HALF", "TOUCH", "WIDTH", "HEIGHT", "WALLS",
                ] {
                    assert!(
                        !name.contains(word),
                        "{}: `{line}` repeats the world file",
                        path.display()
                    );
                }
            }
            for gone in ["world.input", ">= 100", "<= 199", "arrive("] {
                assert!(!text.contains(gone), "{}: uses `{gone}`", path.display());
            }
        }
    }
}

/// A fresh author made Skywire using just the guide and MCP. In particular,
/// winning the first five beats and leaving either end still must lose the sixth.
#[test]
fn skywire_needs_both_pilots_on_time() {
    let aligned = play("skywire", "duet.log", 179, &[111]);
    assert!(near(aligned.bodies[0], [0.0, 2.25, 0.0]));
    assert_eq!(aligned.values["caught"], 0.0);
    let last = play("skywire", "last.log", 180, &[]);
    assert_eq!(last.values["caught"], 1.0);
    assert!(last.outcome.is_none());
    for log in ["amber.log", "blue.log", "late.log"] {
        let lost = play("skywire", log, 180, &[]);
        assert_eq!(outcome(&lost), ("lost", 0.0), "{log}");
    }

    for log in ["partial.log", "amber-finish.log", "blue-finish.log"] {
        let lost = play("skywire", log, 1080, &[]);
        assert_eq!(outcome(&lost), ("lost", 5.0), "{log}");
    }
    let duet = play("skywire", "duet.log", 1080, &[10, 11]);
    let keyboard = play("skywire", "keyboard.log", 1080, &[10, 11]);
    assert_eq!(outcome(&duet), ("won", 6.0));
    assert_eq!(outcome(&keyboard), outcome(&duet));
    assert_eq!(keyboard.values, duet.values);
    assert_eq!(keyboard.bodies, duet.bodies);
}

#[test]
fn menu_clicks_buttons_and_switches_and_edits_a_name() {
    let editing = live(
        "menu",
        "pointer.log",
        "step 96\nstatus\nstep 6\nstatus\nquit\n",
    );
    assert!(
        editing.contains("field profile \"ROMAN\" focused true"),
        "{editing}"
    );
    assert!(
        editing.contains("field profile \"ROMAN\" focused false"),
        "{editing}"
    );
    assert!(
        !editing.contains("outcome"),
        "submitting text must not exit the menu"
    );
    let end = play("menu", "pointer.log", 150, &[11, 12, 13]);
    assert_eq!(outcome(&end), ("done", 2.));
    assert_eq!(end.values["letters"], 5.);
    for (pos, want) in end
        .bodies
        .iter()
        .zip([[2.25, 2., 0.], [0.75, 1., 0.], [2.25, 0., 0.]])
    {
        assert!(near(*pos, want), "{end:?}");
    }
}
