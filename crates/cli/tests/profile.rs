use std::{fs, path::Path, process::Command};

#[test]
fn profiling_matches_an_ordinary_run_and_reports_each_sound_once() {
    let path = Path::new(env!("CARGO_TARGET_TMPDIR")).join("profile.hash");
    let run = |cmd, option, argument: &str| {
        let out = Command::new(env!("CARGO_BIN_EXE_eng"))
            .args([
                cmd,
                "../../scenes/sound/game.world",
                "--rules",
                "../../scenes/sound/rules",
                "--ticks",
                "90",
                option,
                argument,
            ])
            .output()
            .unwrap();
        assert!(
            out.status.success(),
            "{}",
            String::from_utf8_lossy(&out.stderr)
        );
        String::from_utf8(out.stdout).unwrap()
    };
    let ordinary = run("run", "--hashes", path.to_str().unwrap());
    let hash = fs::read_to_string(path)
        .unwrap()
        .split_whitespace()
        .last()
        .unwrap()
        .to_string();
    let profile = run("profile", "--frames", "0");
    assert!(profile.contains(&format!("ticks/s hash {hash}")));
    assert!(profile.contains("profile replays agree at tick 90"));
    let setup: Vec<_> = profile
        .lines()
        .filter(|s| s.starts_with("setup "))
        .collect();
    assert_eq!(setup.len(), 1);
    let ms: f64 = setup[0]
        .strip_prefix("setup import_ms ")
        .unwrap()
        .parse()
        .unwrap();
    assert!(ms.is_finite() && ms >= 0.0);
    assert!(!profile.contains("render "));
    assert!(profile.contains("system script/rules "));
    assert!(profile.contains("system avian/solver/"));
    let times: Vec<f64> = profile
        .lines()
        .filter(|l| l.starts_with("system "))
        .map(|l| l.split_whitespace().nth(2).unwrap().parse().unwrap())
        .collect();
    assert!(times.len() >= 3 && times.windows(2).all(|t| t[0] >= t[1]));
    let sounds = |text: &str| {
        text.lines()
            .filter(|l| l.starts_with("sound "))
            .collect::<Vec<_>>()
            .join("\n")
    };
    assert_eq!(sounds(&profile), sounds(&ordinary));
    assert_eq!(sounds(&profile).lines().count(), 4);
}

#[test]
fn profile_handles_legacy_scene_and_empty_sound_table() {
    let output = Command::new(env!("CARGO_BIN_EXE_eng"))
        .args([
            "profile",
            "../../scenes/m1_chaos.scene",
            "--ticks",
            "3",
            "--frames",
            "0",
        ])
        .output()
        .unwrap();
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    let report = String::from_utf8(output.stdout).unwrap();
    assert!(report.contains("profile replays agree at tick 3"));
    assert!(!report.contains("script/rules"));
}

#[test]
fn profile_rejects_empty_or_repeated_frame_samples() {
    for (ticks, frames) in [("0", "0"), ("1", "2")] {
        let out = Command::new(env!("CARGO_BIN_EXE_eng"))
            .args([
                "profile",
                "../../scenes/m1_chaos.scene",
                "--ticks",
                ticks,
                "--frames",
                frames,
            ])
            .output()
            .unwrap();
        assert!(!out.status.success());
        assert!(String::from_utf8_lossy(&out.stderr).contains("positive tick count"));
    }
}
