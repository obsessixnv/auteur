//! F2: the world drawn off-screen and saved as a film.
//!
//! These tests need a graphics adapter. On a machine with none, `eng film`
//! says so, and each test prints `SKIPPED` and passes without having checked
//! anything.

use std::{
    path::{Path, PathBuf},
    process::Command,
};

const WORLD: &str = "../../scenes/m4_handle.world";
const CHAOS: &str = "../../scenes/m1_chaos.scene";
const INPUTS: &str = "../../scenes/m1_inputs_a.log";

fn tmp(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join(name)
}

/// Runs `eng`. `None` if it said that this machine cannot draw.
fn eng(args: &[&str]) -> Option<String> {
    let out = Command::new(env!("CARGO_BIN_EXE_eng"))
        .args(args)
        .output()
        .unwrap();
    let err = String::from_utf8_lossy(&out.stderr);
    if err.contains("this machine cannot draw") {
        println!("SKIPPED: no graphics adapter on this machine, nothing was drawn or checked");
        return None;
    }
    assert!(out.status.success(), "eng {args:?}: {err}");
    Some(String::from_utf8(out.stdout).unwrap() + &err)
}

fn film(world: &str, ticks: &str, out: &Path, more: &[&str]) -> Option<String> {
    let _ = std::fs::remove_dir_all(out);
    let mut args = vec![
        "film",
        world,
        "--ticks",
        ticks,
        "--out",
        out.to_str().unwrap(),
    ];
    args.extend(more);
    eng(&args)
}

fn pictures(dir: &Path) -> Vec<(String, Vec<u8>)> {
    let mut files: Vec<_> = (std::fs::read_dir(dir).unwrap())
        .map(|f| f.unwrap().path())
        .filter(|p| p.extension().is_some_and(|e| e == "png"))
        .collect();
    files.sort();
    let name = |p: &PathBuf| p.file_name().unwrap().to_str().unwrap().to_string();
    files
        .iter()
        .map(|p| (name(p), std::fs::read(p).unwrap()))
        .collect()
}

/// Pass test 1: the state hashes with rendering on are those with rendering
/// off, at every tick.
#[test]
fn f2_drawing_does_not_change_one_hash() {
    // A world file made from the chaos scene, with a view added.
    let world = tmp("film_chaos.world");
    eng(&["convert", CHAOS, "--out", world.to_str().unwrap()]).unwrap();
    let text = std::fs::read_to_string(&world).unwrap();
    std::fs::write(
        &world,
        format!("900.view 50\n900.position 14 9 16\n900.target 0 2 0\n{text}"),
    )
    .unwrap();
    let (drawn, plain) = (tmp("film_hashes_drawn"), tmp("film_hashes_plain"));
    let more = [
        "--inputs",
        INPUTS,
        "--hashes",
        drawn.to_str().unwrap(),
        "--size",
        "320x180",
    ];
    let Some(said) = film(world.to_str().unwrap(), "240", &tmp("film_chaos"), &more) else {
        return;
    };
    eng(&[
        "run",
        world.to_str().unwrap(),
        "--ticks",
        "240",
        "--inputs",
        INPUTS,
        "--hashes",
        plain.to_str().unwrap(),
    ])
    .unwrap();
    let (drawn, plain) = (
        std::fs::read_to_string(drawn).unwrap(),
        std::fs::read_to_string(plain).unwrap(),
    );
    assert_eq!(drawn.lines().count(), 241);
    assert!(drawn == plain, "hashes differ with rendering on");
    assert!(
        said.contains(&format!(
            "ok tick 240 hash {}",
            &plain.lines().last().unwrap()[4..]
        )),
        "{said}"
    );
    assert_eq!(pictures(&tmp("film_chaos")).len(), 241);
}

/// Pass test 2: the same world and inputs give identical image files twice.
#[test]
fn f2_the_same_film_twice_is_the_same_files() {
    let (a, b) = (tmp("film_twice_a"), tmp("film_twice_b"));
    let Some(_) = film(WORLD, "90", &a, &[]) else {
        return;
    };
    film(WORLD, "90", &b, &[]).unwrap();
    let (a, b) = (pictures(&a), pictures(&b));
    assert_eq!(a.len(), 91);
    assert_eq!(a[0].0, "tick_000000.png");
    assert_eq!(a[90].0, "tick_000090.png");
    for ((name, first), (_, second)) in a.iter().zip(&b) {
        assert!(first == second, "{name} differs between two runs");
    }
    // The film is of something that moves.
    assert!(a[0].1 != a[90].1);
}

// Pass test 3, the hand off the bar and then on it, is checked in the pixels
// by `the_film_shows_the_hand_off_the_bar_and_then_on_it` in
// crates/render/tests/render.rs. The two films are in docs/milestones/.

#[test]
fn the_gltf_star_is_in_the_film_but_not_in_the_physics_hash() {
    let gltf = "../../scenes/models.world";
    let plain = tmp("plain.world");
    let source = std::fs::read_to_string(gltf).unwrap();
    std::fs::write(&plain, source.replace("10.model models/star.gltf\n", "")).unwrap();
    let dir = tmp("gltf-film");
    let control = tmp("collider-film");
    let a = tmp("gltf-hashes");
    let b = tmp("collider-hashes");
    let Some(_) = film(gltf, "6", &dir, &["--hashes", a.to_str().unwrap()]) else {
        return;
    };
    film(
        plain.to_str().unwrap(),
        "6",
        &control,
        &["--hashes", b.to_str().unwrap()],
    )
    .unwrap();
    let drawn = pictures(&dir);
    assert_eq!(drawn.len(), 7);
    let plain = pictures(&control);
    assert_eq!(plain.len(), 7);
    for ((name, model), (_, collider)) in drawn.iter().zip(&plain) {
        assert!(model != collider, "missing model in {name}");
    }
    assert_eq!(std::fs::read(&a).unwrap(), std::fs::read(&b).unwrap());
    println!("7/7 film frames differ from the collider and 7/7 hashes match");
}

#[test]
fn the_highlight_of_a_recording_contains_the_fall_at_the_original_ticks() {
    let dir = tmp("topple-highlight");
    let _ = std::fs::remove_dir_all(&dir);
    let source = tmp("topple-full-hashes");
    let excerpt = tmp("topple-cut-hashes");
    let world = "../../fixtures/topple/game.world";
    let rules = "../../fixtures/topple/rules";
    let log = "../../fixtures/topple/session.log";
    eng(&[
        "run",
        world,
        "--rules",
        rules,
        "--ticks",
        "840",
        "--inputs",
        log,
        "--hashes",
        source.to_str().unwrap(),
    ])
    .unwrap();
    let Some(said) = eng(&[
        "highlight",
        world,
        "--rules",
        rules,
        "--inputs",
        log,
        "--out",
        dir.to_str().unwrap(),
        "--hashes",
        excerpt.to_str().unwrap(),
    ]) else {
        return;
    };
    let description = std::fs::read_to_string(dir.join("highlight.txt")).unwrap();
    println!("{description}");
    assert!(said.contains(&description));
    assert!(description.contains("300 frames, view 50"));
    let all = std::fs::read_to_string(source).unwrap();
    let selected = std::fs::read_to_string(excerpt).unwrap();
    let rows = selected.lines().collect::<Vec<_>>();
    assert_eq!(rows.len(), 300);
    let start: usize = rows[0].split_once(' ').unwrap().0.parse().unwrap();
    assert_eq!(rows, &all.lines().collect::<Vec<_>>()[start..start + 300]);
    // The top box is still stacked at 350 and has fallen by 425.
    // 300 preceding quiet ticks guard against always exporting the start.
    assert!(
        start > 300 && start <= 350 && start + 299 >= 425,
        "{description}"
    );
    let images = pictures(&dir);
    assert_eq!(images.len(), 300);
    for (i, (name, _)) in images.iter().enumerate() {
        assert_eq!(name, &format!("tick_{:06}.png", start + i));
    }
    assert!(images[350 - start].1 != images[425 - start].1);
    // Compare the damaged and intact tower in the source simulation too.
    let mut child = Command::new(env!("CARGO_BIN_EXE_eng"))
        .args(["live", world, "--rules", rules, "--inputs", log])
        .stdin(std::process::Stdio::piped())
        .stdout(std::process::Stdio::piped())
        .spawn()
        .unwrap();
    use std::io::Write;
    child
        .stdin
        .take()
        .unwrap()
        .write_all(b"step 350\nbody 105\nstep 75\nbody 105\nquit\n")
        .unwrap();
    let result = child.wait_with_output().unwrap();
    assert!(result.status.success());
    let out = String::from_utf8(result.stdout).unwrap();
    let heights: Vec<f32> = out
        .lines()
        .filter_map(|s| s.strip_prefix("position ["))
        .map(|s| s.split(", ").nth(1).unwrap().parse().unwrap())
        .collect();
    assert!(
        heights.len() == 2 && heights[0] > 2.7 && heights[1] < 1.0,
        "{out}"
    );
}

#[test]
fn a_highlight_needs_five_seconds_and_a_known_recording_length() {
    for (extra, expected) in [
        (vec![], "supply --ticks"),
        (vec!["--ticks", "299"], "at least 300 ticks"),
    ] {
        let out = Command::new(env!("CARGO_BIN_EXE_eng"))
            .args([
                "highlight",
                "../../fixtures/topple/game.world",
                "--inputs",
                "../../fixtures/topple/strong.log",
                "--out",
            ])
            .arg(tmp("short-highlight"))
            .args(extra)
            .output()
            .unwrap();
        assert!(!out.status.success());
        let err = String::from_utf8(out.stderr).unwrap();
        assert!(err.contains(expected), "{err}");
    }
}

/// Check the two ways a source can run out before the requested cut.
/// These errors are detected before an adapter or a film is needed.
#[test]
fn explicit_ticks_can_never_add_frames_to_a_recorded_highlight() {
    let root = tmp("highlight-duration");
    std::fs::create_dir_all(&root).unwrap();
    let source = root.join("game.log");
    let out = root.join("pictures");
    for (recorded, requested, seconds) in [(1799, 1800, 30), (291, 351, 5)] {
        for command in ["host", "play"] {
            std::fs::write(
                &source,
                format!("# note\n# played with `eng {command} game.world`: {recorded} ticks\n"),
            )
            .unwrap();
            let response = Command::new(env!("CARGO_BIN_EXE_eng"))
                .args(["highlight", WORLD, "--inputs"])
                .arg(&source)
                .arg("--out")
                .arg(&out)
                .args([
                    "--include",
                    "result",
                    "--seconds",
                    &seconds.to_string(),
                    "--ticks",
                    &requested.to_string(),
                ])
                .output()
                .unwrap();
            let err = String::from_utf8_lossy(&response.stderr);
            assert!(!response.status.success());
            assert!(
                err.contains(&format!(
                    "exceeds the recorded duration of {recorded} ticks"
                )),
                "{err}"
            );
            assert!(!out.exists());
        }
    }
}

#[test]
fn a_replay_during_the_reading_time_invalidates_the_result_cut() {
    let root = tmp("erased-highlight");
    let rules = root.join("rules");
    std::fs::create_dir_all(&rules).unwrap();
    let log = root.join("session.log");
    std::fs::write(&log, "# played with `eng play game.world`: 120 ticks\n").unwrap();
    let out = root.join("pictures");
    for (at, change) in [
        (60, "w.report('playing')"),
        (90, "w.report('lost', 1)"),
        (119, "w.report('won', 2)"),
    ] {
        std::fs::write(rules.join("end.ts"),format!(
            "rule('end', w => {{ if (w.tick === 59) w.report('won',1); if (w.tick === {at}) {change}; }});\n"
        )).unwrap();
        let response = Command::new(env!("CARGO_BIN_EXE_eng"))
            .args(["highlight", WORLD, "--inputs"])
            .arg(&log)
            .arg("--rules")
            .arg(&rules)
            .arg("--out")
            .arg(&out)
            .args(["--seconds", "2", "--include", "result"])
            .output()
            .unwrap();
        let err = String::from_utf8_lossy(&response.stderr);
        assert!(!response.status.success());
        assert!(
            err.contains("same result and score for a full second"),
            "{err}"
        );
        assert!(!out.exists());
    }
}
