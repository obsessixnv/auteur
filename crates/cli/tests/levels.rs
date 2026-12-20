//! Check every caption at game resolution. Change only the menu choice
//! in a winning log and require actual losses on the harder course.
use kernel::{InputLog, Kernel, Scene};
use std::path::Path;

fn legible(scene: &Scene) {
    for (name, c) in &scene.controls {
        let [x, y, w, h] = c.rect;
        assert!(x + w <= 640 && y + h <= 360 && h >= 20);
        // 5x7 bitmap, 6-dot advance, two logical pixels per dot.
        let s = &c.label;
        assert!(
            s.chars().all(|l| l.is_ascii_uppercase()
                || l.is_ascii_digit()
                || " :.,-+=/!%()<>".contains(l)),
            "{name} unsupported {s}"
        );
        assert!(
            !s.is_empty() && s.len() * 12 + 8 <= w as usize,
            "{name} cuts off {s}"
        );
        for (other, panel) in &scene.controls {
            if name >= other {
                continue;
            }
            let [l, t, a, b] = panel.rect;
            assert!(
                l >= x + w || x >= l + a || t >= y + h || y >= t + b,
                "{name} overlaps {other}"
            );
        }
    }
}

fn games(game: &str, work: &Path) {
    let dir = Path::new("../../fixtures").join(game);
    let world = store::load(&dir.join("game.world")).unwrap();
    let code = script::compile(&dir.join("rules"), &work.join(game)).unwrap();
    {
        let mut k = Kernel::new(&world.scene);
        let mut rules = script::Rules::load(&code).unwrap();
        for (button, level, crew) in [
            ("", 1, 2),
            ("team", 1, 3),
            ("prev", 3, 3),
            ("next", 1, 3),
            ("next", 2, 3),
            ("ready", 2, 3),
        ] {
            let mut input = kernel::Input::default();
            if !button.is_empty() {
                let [x, y, w, h] = k.structure().controls[button].rect;
                input.hold(1, "pointer_x", i32::from(x + w / 2));
                input.hold(1, "pointer_y", i32::from(y + h / 2));
                input.hold(1, "pointer_inside", 1);
                input.hold(1, "pointer_click", 1);
            }
            rules
                .run_with_sounds(&mut k, &input, |s| world.sounds.contains_key(s))
                .unwrap();
            k.step(input);
            let scene = k.structure();
            legible(scene);
            assert_eq!(scene.values["level"], f64::from(level));
            assert_eq!(scene.values["crew"], f64::from(crew));
            assert_eq!(scene.values["start"] >= 0., button == "ready");
        }
    }
    let courses = ["team4.log", "level2.log", "level3.log"]
        .map(|file| InputLog::load(&dir.join(file)).unwrap());
    for (level, chosen) in courses.iter().enumerate() {
        for strategy in level.saturating_sub(1)..=level {
            let win = strategy == level;
            let mut k = Kernel::new(&world.scene);
            let mut rules = script::Rules::load(&code).unwrap();
            let mut audio = Vec::new();
            let mut final_cue = false;
            for t in 0..3000 {
                let input = if t < 30 {
                    chosen.at(t)
                } else {
                    courses[strategy].at(t)
                };
                let last_throw = game == "sundae"
                    && win
                    && k.structure().values["tosses"] == [4., 8., 16.][level];
                let sounds = rules
                    .run_with_sounds(&mut k, &input, |s| world.sounds.contains_key(s))
                    .unwrap();
                for s in sounds {
                    assert_eq!(s.tick, t);
                    audio.push(s.name);
                }
                k.step(input);
                let scene = k.structure();
                legible(scene);
                if t == 28 {
                    assert!(
                        scene.controls["course"]
                            .label
                            .starts_with(&format!("LEVEL {}/3", level + 1))
                    );
                    assert!(scene.controls.contains_key("ready"));
                }
                if t >= 30 {
                    assert_eq!(scene.values["level"], (level + 1) as f64);
                }
                if last_throw && scene.outcome.is_none() {
                    let goal = if level == 0 {
                        "AIM FOR THE CUP"
                    } else {
                        "HOME!"
                    };
                    assert_eq!(scene.controls["cue"].label, goal);
                    final_cue = true;
                }
                if scene.controls.contains_key("ending") {
                    let end = scene.outcome.as_ref().unwrap();
                    assert!(
                        scene.controls["tally"]
                            .label
                            .contains(&end.result.to_uppercase())
                    );
                    break;
                }
            }
            let scene = k.structure();
            assert!(scene.controls.contains_key("ending"));
            if game == "sundae" && win {
                assert!(final_cue);
            }
            let out = scene.outcome.as_ref().unwrap();
            println!(
                "{game} course {} with route {} {} {} at {} ticks, {} cues",
                level + 1,
                strategy + 1,
                out.result,
                out.score,
                k.tick(),
                audio.len()
            );
            assert_eq!(out.result, if win { "won" } else { "lost" });
            assert_eq!(audio.last().unwrap(), if win { "win" } else { "lose" });
            assert!(audio.iter().any(|s| s == "change"));
            if win {
                for side in ["left", "right"] {
                    assert!(audio.iter().any(|s| s == side));
                }
                let index = match game {
                    "sundae" => ("tosses", [4., 8., 16.]),
                    "piggy" => ("wave", [4., 8., 16.]),
                    "tub" => ("washed", [4., 12., 32.]),
                    _ => unreachable!(),
                };
                assert_eq!(scene.values[index.0], index.1[level]);
            }
        }
    }
}

#[test]
fn three_courses_per_game() {
    // Limit simultaneous physics solves on the small hosted runners.
    for game in ["sundae", "piggy", "tub"] {
        games(game, &Path::new(env!("CARGO_TARGET_TMPDIR")).join("levels"));
    }
}

#[test]
fn a_pilot_can_follow_the_cue_without_anticipating_the_next_gust() {
    let dir = Path::new("../../fixtures/piggy");
    let world = store::load(&dir.join("game.world")).unwrap();
    let code = script::compile(
        &dir.join("rules"),
        &Path::new(env!("CARGO_TARGET_TMPDIR")).join("pilots"),
    )
    .unwrap();
    let replay = InputLog::load(&dir.join("level3.log")).unwrap();
    for delay in [1, 15, 0] {
        let mut k = Kernel::new(&world.scene);
        let mut rules = script::Rules::load(&code).unwrap();
        let mut seen: Vec<kernel::Input> = Vec::new();
        for t in 0..2100 {
            let mut input = if delay == 0 || t <= 33 {
                replay.at(t)
            } else {
                kernel::Input::default()
            };
            if delay == 0 && t > 33 {
                // The critic also moved just the releases one tick later.
                for (player, key, value) in replay.at(t - 1).iter() {
                    input.hold(player, key, value);
                }
            } else if delay != 0 && t >= 32 {
                // Keep the start button as recorded. Only the displayed
                // cue, read with a delay, can drive the four pilots.
                for (player, key, value) in seen[seen.len() - delay].iter() {
                    input.hold(player, key, value);
                }
            }
            rules
                .run_with_sounds(&mut k, &input, |s| world.sounds.contains_key(s))
                .unwrap();
            k.step(input);
            if k.structure().outcome.is_some() {
                break;
            }
            let mut response = kernel::Input::default();
            if t >= 31 {
                let cue = &k.structure().controls["trim"].label;
                let key = if cue.starts_with("< LEFT") {
                    "left"
                } else {
                    assert!(cue.starts_with("RIGHT >"));
                    "right"
                };
                for p in 1..=4 {
                    response.hold(p, key, 1);
                }
            }
            seen.push(response);
        }
        let result = k.structure().outcome.as_ref().unwrap();
        println!(
            "storm reaction {delay} (0 is delayed release), {} {} at {}",
            result.result,
            result.score,
            k.tick()
        );
        assert_eq!(result.result, "won");
        assert_eq!(k.structure().values["wave"], 16.);
    }
}
