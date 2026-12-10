//! The spread test: four small games that are deliberately unlike each other,
//! each made of a world file, rule files in TypeScript and input logs, and
//! nothing else (`games/`). Nothing in the core crates was changed for them;
//! what they could not do is listed in docs/milestones/spread-report.md.
//!
//! Each test plays a game through `eng live` with a recorded input log and
//! reads how it ended from where the bodies are.

use std::{
    io::Write,
    process::{Command, Stdio},
};

/// How far a body may be from where the game should have put it, in metres.
const NEAR: f32 = 0.001;

/// Plays `games/<game>` with one input log for some ticks and returns the
/// position of each body asked for. Plays it twice: the two runs must agree to
/// the last bit.
fn play(game: &str, log: &str, ticks: u32, bodies: &[u64]) -> Vec<[f32; 3]> {
    let dir = format!("../../games/{game}");
    let run = || {
        let mut child = Command::new(env!("CARGO_BIN_EXE_eng"))
            .arg("live")
            .arg(format!("{dir}/game.world"))
            .args(["--rules", &format!("{dir}/rules")])
            .args(["--inputs", &format!("{dir}/{log}")])
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        let mut commands = format!("step {ticks}\n");
        for id in bodies {
            commands += &format!("body {id}\n");
        }
        commands += "quit\n";
        (child.stdin.take().unwrap())
            .write_all(commands.as_bytes())
            .unwrap();
        let out = child.wait_with_output().unwrap();
        String::from_utf8(out.stdout).unwrap()
    };
    let (first, second) = (run(), run());
    assert!(!first.contains("\nerror"), "{game} {log}:\n{first}");
    assert_eq!(first, second, "{game} {log}: two runs differ");
    let positions: Vec<[f32; 3]> = first
        .lines()
        .filter_map(|l| l.strip_prefix("position ["))
        .map(|l| {
            let v: Vec<f32> = (l.trim_end_matches(']').split(", "))
                .map(|n| n.parse().unwrap())
                .collect();
            [v[0], v[1], v[2]]
        })
        .collect();
    assert_eq!(positions.len(), bodies.len(), "{game} {log}:\n{first}");
    positions
}

fn near(a: [f32; 3], b: [f32; 3]) -> bool {
    a.iter().zip(&b).all(|(a, b)| (a - b).abs() <= NEAR)
}

/// Real time, 3D: steer a ball round a wall to the goal while another hunts it.
#[test]
fn chase_is_won_by_steering_and_lost_by_standing_still() {
    // Won: the player rests on the goal plate (0.6 m each way from its
    // centre at 10, 0), and the chaser never reached it.
    let p = play("chase", "win.log", 420, &[10, 20]);
    assert!((p[0][0] - 10.0).abs() < 0.6 && p[0][2].abs() < 0.6, "{p:?}");
    let apart = |p: &[[f32; 3]]| {
        ((p[0][0] - p[1][0]).powi(2) + (p[0][1] - p[1][1]).powi(2) + (p[0][2] - p[1][2]).powi(2))
            .sqrt()
    };
    assert!(
        apart(&p) > 2.0,
        "the chaser is held when the game is won: {p:?}"
    );
    // The world has stopped: 100 ticks later nothing has moved.
    assert_eq!(p, play("chase", "win.log", 520, &[10, 20]));

    // Lost: with no input the player is where it started and the chaser
    // touches it (radii 0.4 and 0.45).
    let p = play("chase", "still.log", 420, &[10, 20]);
    assert!(near(p[0], [0.0, 0.4, 0.0]), "{p:?}");
    assert!(apart(&p) < 0.4 + 0.45 + 0.03, "{p:?}");
}

/// Turn-based, on a grid: one cell per turn, walls refuse a move, a bead
/// counts the turns.
#[test]
fn grid_takes_one_cell_per_turn_and_counts_the_turns() {
    // Twelve turns from (0, 0) to the exit at (4, 4); the bead is 12 cells on.
    let p = play("grid", "solve.log", 400, &[10, 20]);
    assert!(near(p[0], [4.0, 0.35, 4.0]), "{p:?}");
    assert!(near(p[1], [12.0, 0.2, -2.0]), "{p:?}");

    // Six input records, of which two are turns: one is into a wall, one
    // arrives while the token moves, one is off the board, one is diagonal.
    let p = play("grid", "refused.log", 100, &[10, 20]);
    assert!(near(p[0], [0.0, 0.35, 2.0]), "{p:?}");
    assert!(near(p[1], [2.0, 0.2, -2.0]), "{p:?}");

    // Turns five seconds apart: the pieces have gone to sleep in between.
    let p = play("grid", "slow.log", 700, &[10, 20]);
    assert!(near(p[0], [1.0, 0.35, 2.0]), "{p:?}");
    assert!(near(p[1], [3.0, 0.2, -2.0]), "{p:?}");
}

/// Physics-driven: one shot at a tower; the score is the boxes off the table.
#[test]
fn topple_scores_a_strong_shot_and_not_a_weak_one() {
    let boxes = [100, 101, 102, 103, 104, 105];
    // The table top is at 0.6 m, so a box on it has its centre at 0.8 m or
    // more, and a box on the floor at 0.2 m.
    let off_table = |p: &[[f32; 3]]| p.iter().filter(|p| p[1] < 0.5).count();
    let strong = play("topple", "strong.log", 400, &boxes);
    assert_eq!(off_table(&strong), 4, "{strong:?}");
    let weak = play("topple", "weak.log", 400, &boxes);
    assert_eq!(off_table(&weak), 0, "{weak:?}");
    // The weak shot leaves the tower as it was built.
    for (i, p) in weak.iter().enumerate() {
        assert!(
            (p[0] - 7.0).abs() < 0.01 && (p[1] - (0.8 + 0.4 * i as f32)).abs() < 0.01,
            "{weak:?}"
        );
    }
}

/// Mostly interface: a cursor and three switches; the settings are where the
/// knobs are.
#[test]
fn menu_moves_a_cursor_and_sets_switches() {
    let p = play("menu", "set.log", 300, &[10, 11, 12, 13]);
    assert!(
        near(p[0], [-1.2, 2.0, 0.0]),
        "the cursor is on row 0: {p:?}"
    );
    assert!(
        near(p[1], [0.0, 2.0, 0.0]),
        "row 0 was set and unset: {p:?}"
    );
    assert!(near(p[2], [0.0, 1.0, 0.0]), "row 1 was never set: {p:?}");
    assert!(near(p[3], [1.0, 0.0, 0.0]), "row 2 is on: {p:?}");
}
