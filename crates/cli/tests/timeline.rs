//! A seek must recover the same camera, words, cue boundaries, held
//! input and physical history, including on the very first selected frame.
use std::{fs, path::Path, process::Command};

fn replay(root: &Path, mode: &str, first: u32, steps: u32) -> (String, String, String) {
    let mut cmd = Command::new(env!("CARGO_BIN_EXE_eng"));
    cmd.current_dir(root).args([
        "run",
        "game.world",
        "--inputs",
        "keys.log",
        "--ticks",
        &steps.to_string(),
        "--hashes",
        "run.hashes",
    ]);
    if mode != "plain" {
        cmd.args([
            "--timeline",
            "intro.timeline",
            "--from",
            &first.to_string(),
            "--trace",
            "story.tsv",
        ]);
    }
    let out = cmd.output().unwrap();
    assert!(
        out.status.success(),
        "{mode} start {first} {}",
        String::from_utf8_lossy(&out.stderr)
    );
    let hashes = fs::read_to_string(root.join("run.hashes")).unwrap();
    let trace = if mode == "plain" {
        String::new()
    } else {
        fs::read_to_string(root.join("story.tsv")).unwrap()
    };
    (hashes, trace, String::from_utf8(out.stdout).unwrap())
}

#[test]
fn twenty_directed_runs_and_seeks_keep_every_tick_and_change_no_physics() {
    let root = Path::new(env!("CARGO_TARGET_TMPDIR")).join("timeline-cli");
    fs::create_dir_all(&root).unwrap();
    for file in ["high.wav", "low.wav"] {
        fs::copy(Path::new("../../scenes/sound").join(file), root.join(file)).unwrap();
    }
    let text = include_str!("../../../scenes/sound/game.world").replace(
        "world.complete",
        concat!(
            "10.driven 0.06\n",
            "21.view 50\n21.position 0 0 4\n21.target 0 0 0\n",
            "22.view 60\n22.position 2 0 4\n22.target 0 0 0\nworld.complete"
        ),
    );
    fs::write(root.join("game.world"), text).unwrap();
    let mut totals = 0;
    for seed in 52301u32..=52320 {
        let n = seed.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
        let turn = 4 + (n >> 11) % 21;
        let half = 3 + (n >> 8) % 9;
        let mid = turn + half;
        let end = mid + half;
        let stop = end + 5;
        let first = match seed % 5 {
            0 => 0,
            1 => turn - 1,
            2 => mid,
            3 => end,
            _ => turn + (n % half),
        };
        let direction = if seed.is_multiple_of(2) { 1 } else { -1 };
        fs::write(
            root.join("keys.log"),
            format!("0 1 +x={direction}\n{mid} 1 -x +z\n{end} 1 -z\n"),
        )
        .unwrap();
        fs::write(
            root.join("intro.strings"),
            format!("line Last car for {seed}.\n"),
        )
        .unwrap();
        fs::write(root.join("intro.timeline"),format!("timeline 1\ncut 0 21\nsound 0 high\nsound {mid} low\nsound {end} high\nsubtitle {turn} {end} line\nmove {turn} {end} 21 22\nrelease {}\ntimeline.complete\n",end+2)).unwrap();
        let (unseen, _, _) = replay(&root, "plain", 0, stop);
        let (full, all, sounds) = replay(&root, "full", 0, stop);
        assert_eq!(
            unseen, full,
            "drawing instructions changed physical state at seed {seed}"
        );
        assert_eq!(
            sounds.lines().collect::<Vec<_>>(),
            [
                "sound 0 high",
                &format!("sound {mid} low"),
                &format!("sound {end} high")
            ]
        );
        let (hashes, trace, heard) = replay(&root, "seek", first, stop - first);
        assert_eq!(
            hashes.lines().collect::<Vec<_>>(),
            full.lines().skip(first as usize).collect::<Vec<_>>()
        );
        let present: Vec<_> = sounds
            .lines()
            .filter(|s| s.split_whitespace().nth(1).unwrap().parse::<u32>().unwrap() >= first)
            .collect();
        assert_eq!(heard.lines().collect::<Vec<_>>(), present);
        assert_eq!(trace.lines().next(), all.lines().next());
        let selected = trace.lines().skip(1).collect::<Vec<_>>();
        assert_eq!(
            selected,
            all.lines().skip(1 + first as usize).collect::<Vec<_>>(),
            "seed {seed}"
        );
        assert_eq!(selected.len(), (stop - first + 1) as usize);
        totals += selected.len();
        let mut last_position = String::new();
        for (tick, row) in all.lines().skip(1).enumerate() {
            let tick = tick as u32;
            let fields: Vec<_> = row.split('\t').collect();
            assert_eq!(fields.len(), 7);
            assert_eq!(fields[0], tick.to_string());
            assert_eq!(
                fields[1],
                full.lines()
                    .nth(tick as usize)
                    .unwrap()
                    .split_whitespace()
                    .nth(1)
                    .unwrap()
            );
            if tick == mid {
                assert_eq!(fields[2], "21 1 0 4 0 0 0 55");
            }
            if tick == end {
                assert_eq!(fields[2], "22 2 0 4 0 0 0 60");
            }
            if tick >= end + 2 {
                assert_eq!(fields[2], "20 0 0 6 0 0 0 40");
            }
            let caption = if (turn..end).contains(&tick) {
                format!("Last car for {seed}.")
            } else {
                String::new()
            };
            assert_eq!(fields[3], caption);
            assert_eq!(
                fields[4],
                if tick == 0 || tick == end {
                    "high"
                } else if tick == mid {
                    "low"
                } else {
                    ""
                }
            );
            if tick == first && tick > 0 {
                assert!(!fields[5].is_empty());
            }
            if tick == 0 {
                last_position = fields[6].into();
            }
            if tick == stop {
                assert_ne!(fields[6], last_position);
            }
        }
    }
    println!(
        "20/20 continuous replays and seeks matched {totals} selected frames, 20/20 unchanged by presentation"
    );
}
