//! A lighting study must match separately authored renders of the same replay.
use std::{fs, path::PathBuf, process::Command};

struct Fixture(PathBuf);
impl Drop for Fixture {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.0).unwrap();
    }
}

#[test]
fn light_each_pose_again_without_advancing_or_changing_the_camera() {
    let dir = Fixture(
        PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join(format!("relight-{}", std::process::id())),
    );
    let root = &dir.0;
    fs::create_dir(root).unwrap();
    fs::create_dir(root.join("rules")).unwrap();
    fs::write(
        root.join("rules/pulse.ts"),
        r#"rule("pulse",w=>w.set("count",w.tick))"#,
    )
    .unwrap();
    fs::write(
        root.join("game.levels"),
        "levels 1\nlevel dock scene.world\nlevels.complete\n",
    )
    .unwrap();
    let scene = "20.view 54
20.position 0 1 4
20.target 0 1 0
value.film 0
value.count 0
1.body static
1.shape box 6 6 1
1.position 0 1 -1
1.colour .54 .56 .52
world.ambient .2 .3 .4 50
10.spot .9 .45 .17 8500 10 5 31 .1
10.position 0 2 3
10.target 0 0 -1
11.mist_volume 1 .8 .46 .31 1 2 1 1
11.position 0 1 1
world.complete\n";
    let run = |out: &str, world: &str, takes: &[&str]| {
        fs::write(root.join("scene.world"), world).unwrap();
        Command::new(env!("CARGO_BIN_EXE_eng"))
            .current_dir(root)
            .args([
                "run",
                "scene.world",
                "--levels",
                "game.levels",
                "--rules",
                "rules",
                "--ticks",
                "2",
                "--hashes",
                &format!("{out}.txt"),
                "--pictures",
                "0,2",
                "--out",
                out,
                "--render",
                "balanced",
                "--size",
                "320x180",
            ])
            .args(takes)
            .output()
            .unwrap()
    };
    fs::write(
        root.join("bad.plan"),
        "level dock\ntake other\n1.position 0 1 -2\n",
    )
    .unwrap();
    let refused = run("bad", scene, &["--relight", "bad.plan"]);
    assert!(!refused.status.success());
    assert!(String::from_utf8_lossy(&refused.stderr).contains("no matching lighting record"));
    assert!(!root.join("bad").exists());
    let warm = "10.spot 1 .48 .23 112500 10 5 31 .1";
    let mist = "11.position 1.3 2 1";
    fs::write(
        root.join("lights.plan"),
        format!("level dock\ntake red\n{warm}\ntake haze\n{mist}\n"),
    )
    .unwrap();
    let take = run("takes", scene, &["--relight", "lights.plan"]);
    let err = String::from_utf8_lossy(&take.stderr);
    if err.contains("no graphics adapter for pictures") {
        println!("SKIPPED: no graphics adapter for lighting study");
        return;
    }
    assert!(take.status.success(), "{err}");
    let record = fs::read_to_string(root.join("takes/relight.tsv")).unwrap();
    let rows: Vec<_> = record
        .lines()
        .skip(1)
        .map(|s| s.split('\t').collect::<Vec<_>>())
        .collect();
    assert_eq!(rows.len(), 4);
    for (row, (tick, take)) in
        rows.iter()
            .zip([("0", "red"), ("0", "haze"), ("2", "red"), ("2", "haze")])
    {
        assert_eq!(&row[..3], &[tick, "dock", tick]);
        assert_eq!(row[4], "20 0 1 4 0 1 0 54");
        assert_eq!(&row[5..7], &[take, "57600"]);
        assert!(row[7].parse::<usize>().unwrap() > 0);
        assert!(row[8].parse::<usize>().unwrap() >= 8 * row[7].parse::<usize>().unwrap());
    }
    let read = |file: &str| fs::read(root.join(file)).unwrap();
    for (name, suffix, world) in [
        ("start", "", scene.to_owned()),
        (
            "red",
            "_red",
            scene.replace("10.spot .9 .45 .17 8500 10 5 31 .1", warm),
        ),
        ("haze", "_haze", scene.replace("11.position 0 1 1", mist)),
    ] {
        let control = run(name, &world, &[]);
        assert!(
            control.status.success(),
            "{}",
            String::from_utf8_lossy(&control.stderr)
        );
        assert_eq!(read("takes.txt"), read(&format!("{name}.txt")));
        for frame in ["tick_000000", "tick_000002"] {
            let picture = read(&format!("takes/{frame}{suffix}.png"));
            assert!(
                picture == read(&format!("{name}/{frame}.png")),
                "{name} differs from independently loaded world at {frame}"
            );
            if !suffix.is_empty() {
                assert!(
                    picture != read(&format!("takes/{frame}.png")),
                    "{name} had no visible effect"
                );
            }
        }
    }
}
