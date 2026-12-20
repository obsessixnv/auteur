//! Exercise the real campaign mixer without a renderer or a sound device.
use mcp::mix::{BLOCK, wav};
use std::{fs, path::Path, process::Command};

fn fixture(root: &Path) {
    fs::create_dir_all(root.join("rules")).unwrap();
    let write = |path: &str, text: &str| fs::write(root.join(path), text).unwrap();
    write(
        "scene.world",
        "1.view 40\n1.position 0 0 1\n1.target 0 0 0\nsound.old old.wav\nsound.next next.wav\nsound.pulse pulse.wav\nsound.absent next.wav\nworld.complete\n",
    );
    write(
        "game.levels",
        "levels 1\nlevel room scene.world\nlevels.complete\n",
    );
    write(
        "rules/test.ts",
        r#"
rule("song", w => {
    if (w.tick === 0) {
        w.music("old");
        w.soundAt("pulse", {x:6,y:0,z:0});
    }
    if (w.tick === 1) w.music("next");
    if (w.tick === 2) w.view(1)!.look({x:0,y:0,z:-1}, {x:0,y:0,z:0});
    if (w.tick === 3) w.music(null);
});
"#,
    );
    // Each bed is a single sample. The spatial note lasts through the cut.
    for (name, samples, amplitude) in [
        ("old", 1, 1000),
        ("next", 1, 30000),
        ("pulse", 5 * BLOCK, 10000),
    ] {
        let mut bytes = wav::header(samples as u64).unwrap();
        wav::samples(&mut bytes, &vec![amplitude; 2 * samples]).unwrap();
        fs::write(root.join(format!("{name}.wav")), bytes).unwrap();
    }
}

fn run(root: &Path, first: u32, steps: u32, options: &[&str], error: Option<&str>) -> Vec<u8> {
    let output = Command::new(env!("CARGO_BIN_EXE_eng"))
        .current_dir(root)
        .args([
            "run",
            "scene.world",
            "--levels",
            "game.levels",
            "--rules",
            "rules",
            "--hashes",
            "hashes",
            "--trace",
            "trace",
            "--from",
            &first.to_string(),
            "--ticks",
            &steps.to_string(),
        ])
        .args(options)
        .output()
        .unwrap();
    let message = String::from_utf8_lossy(&output.stderr);
    if let Some(reason) = error {
        assert!(
            !output.status.success() && message.contains(reason),
            "{options:?} {message}"
        );
    } else {
        assert!(output.status.success(), "{options:?} {message}");
    }
    output.stdout
}

#[test]
fn full_soundtrack_matches_the_mix_without_a_picture_list() {
    let root = Path::new(env!("CARGO_TARGET_TMPDIR")).join(format!("whole-{}", std::process::id()));
    fixture(&root);
    let replay = |ticks: u64, output: &[&str]| {
        Command::new(env!("CARGO_BIN_EXE_eng"))
            .current_dir(&root)
            .args([
                "run",
                "scene.world",
                "--levels",
                "game.levels",
                "--rules",
                "rules",
                "--hashes",
                "hashes",
                "--ticks",
                &ticks.to_string(),
            ])
            .args(output)
            .output()
            .unwrap()
    };
    let before = replay(8, &["--mix", "reference"]);
    assert!(
        before.status.success(),
        "reference mix exited with {}: {}",
        before.status,
        String::from_utf8_lossy(&before.stderr)
    );
    let read = |file: &str| fs::read(root.join(file)).unwrap();
    let expected = read("hashes");
    let compare = replay(8, &["--soundtrack", "track"]);
    assert!(
        compare.status.success(),
        "{}",
        String::from_utf8_lossy(&compare.stderr)
    );
    assert_eq!(compare.stdout, before.stdout);
    assert_eq!(expected, read("hashes"));
    let track = read("track/timeline.wav");
    assert_eq!(track, read("reference/timeline.wav"));
    assert_eq!(fs::read_dir(root.join("track")).unwrap().count(), 1);
    for (n, opts) in [
        (216_001, vec!["--soundtrack", "bad"]),
        (1, vec!["--soundtrack", "bad", "--mix", "other"]),
        (1, vec!["--soundtrack", "bad", "--cuts", "0:0"]),
        (1, vec!["--soundtrack", "bad", "--stream", "rgba"]),
        (1, vec!["--soundtrack", "bad", "--from", "1"]),
        (1, vec!["--soundtrack", "track"]),
    ] {
        assert!(!replay(n, &opts).status.success(), "{opts:?}");
        assert!(!root.join("bad").exists());
        assert!(!root.join("other").exists());
        assert_eq!(track, read("track/timeline.wav"));
    }
    fs::remove_dir_all(root).unwrap();
}

#[test]
fn sparse_cuts_record_the_final_values_even_after_the_last_picture() {
    let root = Path::new(env!("CARGO_TARGET_TMPDIR")).join(format!("end-{}", std::process::id()));
    fixture(&root);
    let world = root.join("scene.world");
    let text = fs::read_to_string(&world).unwrap().replace(
        "world.complete",
        "value.first 0\nvalue.last 0\nvalue.old 1\nvalue.close 0.99999\nworld.complete",
    );
    fs::write(world, text).unwrap();
    fs::write(
        root.join("rules/test.ts"),
        r#"rule("flags", w => {
            if (w.tick === 4) {
                w.set("last", 1)
                w.set("old", 0)
                w.set("first", 1)
            }
        })"#,
    )
    .unwrap();
    let status = Command::new(env!("CARGO_BIN_EXE_eng"))
        .current_dir(&root)
        .args([
            "run",
            "scene.world",
            "--levels",
            "game.levels",
            "--rules",
            "rules",
            "--cuts",
            "0:1",
            "--mix",
            "clip",
            "--hashes",
            "states",
            "--ticks",
            "5",
        ])
        .output()
        .unwrap();
    assert!(
        status.status.success(),
        "{}",
        String::from_utf8_lossy(&status.stderr)
    );
    let states = fs::read_to_string(root.join("states")).unwrap();
    let hash = states.lines().last().unwrap().strip_prefix("5 ").unwrap();
    assert_eq!(
        fs::read_to_string(root.join("clip/final.tsv")).unwrap(),
        format!("5\t{hash}\t2\nfirst\nlast\n")
    );
    assert!(!String::from_utf8_lossy(&status.stdout).contains("outcome "));
    fs::remove_dir_all(root).unwrap();
}

#[test]
fn muted_replacement_still_stops_the_old_loop_and_keeps_moving_sound_tails() {
    let root = Path::new(env!("CARGO_TARGET_TMPDIR")).join(format!("mix-{}", std::process::id()));
    fixture(&root);
    let read = |file: &str| fs::read(root.join(file)).unwrap();
    let pcm = |dir: &str| {
        store::sound::load(&root.join(dir), "timeline.wav")
            .unwrap()
            .samples
    };
    let ordinary = run(&root, 0, 6, &[], None);
    let evidence = [read("hashes"), read("trace")];
    let full = run(&root, 0, 6, &["--mix", "full", "--without", "next"], None);
    assert_eq!(ordinary, full);
    assert_eq!(evidence, [read("hashes"), read("trace")]);
    assert_eq!(fs::read_dir(root.join("full")).unwrap().count(), 2);
    let all = pcm("full");
    let muted = pcm("full/without");
    const STEP: usize = BLOCK * 2;
    assert_eq!(all.len(), 7 * STEP);
    assert_eq!(all[..2 * STEP], muted[..2 * STEP]);
    assert_eq!(all[4 * STEP..], muted[4 * STEP..]);
    assert!(all[..STEP].iter().chain(&all[6 * STEP..]).all(|x| *x == 0));
    // The listener turns around at picture 3. Check both channels, clipping
    // and that removing the music doesn't accidentally resurrect 'old'.
    let (left, right) = (muted[2 * STEP], muted[2 * STEP + 1]);
    assert!(left > 0 && left < right);
    assert_eq!([muted[3 * STEP], muted[3 * STEP + 1]], [right, left]);
    assert_eq!([all[STEP], all[STEP + 1]], [left + 1000, right + 1000]);
    assert_eq!([all[2 * STEP], all[2 * STEP + 1]], [left + 30000, i16::MAX]);
    assert_eq!([all[3 * STEP], all[3 * STEP + 1]], [i16::MAX, left + 30000]);

    run(&root, 2, 2, &["--mix", "cut", "--without", "next"], None);
    assert_eq!(pcm("cut"), all[2 * STEP..5 * STEP]);
    assert_eq!(pcm("cut/without"), muted[2 * STEP..5 * STEP]);
    run(&root, 2, 0, &["--mix", "one", "--without", "absent"], None);
    assert_eq!(pcm("one"), all[2 * STEP..3 * STEP]);
    assert_eq!(read("one/timeline.wav"), read("one/without/timeline.wav"));

    run(&root, 0, 1, &["--without", "pulse"], Some("--mix"));
    run(
        &root,
        0,
        1,
        &["--mix", "full"],
        Some("cannot create mix directory"),
    );
    assert_eq!(pcm("full"), all);
    run(
        &root,
        0,
        1,
        &["--mix", "bad", "--without", "typo"],
        Some("unknown sound typo"),
    );
    run(&root, 0, 36000, &["--mix", "bad"], Some("36000 frames"));
    assert!(!root.join("bad").exists());
    fs::remove_dir_all(root).unwrap();
}
