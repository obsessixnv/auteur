//! A visible wall can have no collision at all. The camera test must
//! still report that wall, match every sampled hash, and follow exits.
use std::{fs, path::PathBuf, process::Command};

struct Fixture(PathBuf);
impl Drop for Fixture {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.0).unwrap();
    }
}
impl Fixture {
    fn new(name: &str) -> Self {
        let path = PathBuf::from(env!("CARGO_TARGET_TMPDIR"))
            .join(format!("framing-{name}-{}", std::process::id()));
        fs::create_dir(&path).unwrap();
        let f = Self(path);
        let art = f.0.join("art");
        fs::create_dir(&art).unwrap();
        for file in [
            "gable.gltf",
            "gable.recipe",
            "inks.png",
            "normal.png",
            "matte.png",
        ] {
            fs::copy(
                format!("../../scenes/look/stylised/models/{file}"),
                art.join(file),
            )
            .unwrap();
        }
        let scene = "20.view 47\n20.position -2 1 0\n20.target 2 1 0\nvalue.film 0\nvalue.leave 0\n1.body static\n1.shape ball .001\n1.position 2 0 0\n";
        fs::write(f.0.join("start.world"),format!("{scene}2.body static\n2.position 0 0 0\n2.shape ball .001\n2.collision off\n2.model art/gable.gltf\nworld.complete\n")).unwrap();
        fs::write(f.0.join("end.world"), format!("{scene}world.complete\n")).unwrap();
        f
    }
    fn execute(&self, command: &str, args: &[&str], ok: bool) {
        let out = Command::new(env!("CARGO_BIN_EXE_eng"))
            .current_dir(&self.0)
            .args([command, "start.world"])
            .args(args)
            .output()
            .unwrap();
        assert_eq!(
            out.status.success(),
            ok,
            "{args:?} {}",
            String::from_utf8_lossy(&out.stderr)
        );
    }
    fn check(&self, common: &[&str]) -> Vec<Vec<String>> {
        fn join<'a>(common: &[&'a str], opts: &[&'a str]) -> Vec<&'a str> {
            [common, opts].concat()
        }
        self.execute("run", &join(common, &["--hashes", "ref"]), true);
        self.execute(
            "framing",
            &join(
                common,
                &[
                    "--target",
                    "body:1@0,1,0",
                    "--stride",
                    "3",
                    "--when-zero",
                    "film",
                    "--out",
                    "beam",
                ],
            ),
            true,
        );
        let expected = fs::read_to_string(self.0.join("ref")).unwrap();
        let rows = fs::read_to_string(self.0.join("beam")).unwrap();
        let mut result = vec![];
        for line in rows.lines().skip(1) {
            let row = line.split('\t').map(String::from).collect::<Vec<_>>();
            assert_eq!(row.len(), 17);
            assert!(
                expected
                    .lines()
                    .any(|e| e == format!("{} {}", row[0], row[1]))
            );
            result.push(row);
        }
        result
    }
}

#[test]
fn rigid_mesh_follows_replay_and_refuses_a_bad_probe() {
    let f = Fixture::new("basic");
    let rows = f.check(&["--ticks", "7"]);
    assert_eq!(
        rows.iter().map(|r| r[0].as_str()).collect::<Vec<_>>(),
        ["0", "3", "6", "7"]
    );
    for row in rows {
        assert_eq!(&row[4..12], ["20", "-2", "1", "0", "2", "1", "0", "47"]);
        assert_eq!(&row[12..16], ["1", "sample", "0.5", "0.5"]);
        let centre = row[16]
            .split(',')
            .nth(7)
            .unwrap()
            .strip_prefix("2:")
            .unwrap();
        assert!((centre.parse::<f32>().unwrap() - 1.737).abs() < 0.0001);
    }
    let old = fs::read(f.0.join("beam")).unwrap();
    f.execute("framing", &["--ticks", "0", "--out", "beam"], false);
    assert_eq!(fs::read(f.0.join("beam")).unwrap(), old);
    for (i, pair) in [
        ["--target", "body:1@1,2"],
        ["--target", "body:4"],
        ["--also", "  "],
        ["--also", "look"],
        ["--also", "body:1 body:1@0,0.0,0"],
        ["--also", "body:1 garbage"],
        ["--also", "body:1 body:999"],
        [
            "--also",
            "body:1 body:2 body:1@0,0,1 body:1@0,0,2 body:1@0,0,3 body:1@0,0,4",
        ],
        ["--reach", "inf"],
        ["--only", "9:2"],
        ["--when-zero", "missing"],
        ["--margin", "NaN"],
        ["--from", "216001"],
        ["--stride", "0"],
        ["--window", "0:1"],
        ["--window", "1:0"],
        ["--window", "x:0"],
    ]
    .iter()
    .enumerate()
    {
        f.execute(
            "framing",
            &[
                "--ticks",
                "0",
                "--out",
                &format!("error{i}"),
                pair[0],
                pair[1],
            ],
            false,
        );
    }
}

#[test]
fn a_rule_can_cut_to_a_narrow_lens_and_restore_the_wide_view() {
    let f = Fixture::new("lens");
    fs::create_dir(f.0.join("rules")).unwrap();
    fs::write(
        f.0.join("rules/camera.ts"),
        "rule('lens', w => {
            const v = w.view(20)!
            const target = { x: 2, y: 2, z: 0 }
            if (w.tick === 0) v.look(v.position, target, 18)
            else if (w.tick < 6) v.look(v.position, target)
            else v.look(v.position, target, 47)
        })",
    )
    .unwrap();
    let rows = f.check(&["--ticks", "7", "--rules", "rules"]);
    assert_eq!(
        rows.iter()
            .map(|r| (r[0].as_str(), r[11].as_str(), r[13].as_str()))
            .collect::<Vec<_>>(),
        [
            ("0", "47", "sample"),
            ("3", "18", "outside"),
            ("6", "18", "outside"),
            ("7", "47", "sample")
        ]
    );
    assert_eq!(&rows[2][4..11], &rows[3][4..11]);
}

#[test]
fn shared_geometry_excludes_only_the_current_subject() {
    let f = Fixture::new("group");
    let targets = ["body:1@0,1,0", "body:2@0,1,0", "body:1@0,8,2", "look"];
    let sample = |out: &str, target: &str, extra: &[&str]| {
        let mut args = vec![
            "--ticks",
            "3",
            "--target",
            target,
            "--lens-height",
            "1080",
            "--window",
            "1:2",
            "--out",
            out,
        ];
        args.extend_from_slice(extra);
        f.execute("framing", &args, true);
        fs::read_to_string(f.0.join(out))
            .unwrap()
            .lines()
            .map(|r| r.split('\t').map(String::from).collect::<Vec<_>>())
            .collect::<Vec<_>>()
    };
    let group = sample("group", targets[0], &["--also", &targets[1..].join(" ")]);
    assert_eq!(group.len(), 5);
    assert_eq!(&group[0][21..23], ["parts_1", "state_1"]);
    assert_eq!(&group[2][12..14], ["1", "sample"]);
    assert_eq!(&group[2][21..23], ["0", "sample"]);
    assert_eq!(&group[2][30..32], ["1", "outside"]);
    assert!(group[2][16].contains("2:"));
    assert!(!group[2][25].contains("2:"));
    for (i, t) in targets.iter().enumerate() {
        let start = 12 + i * 9;
        let solo = sample(&format!("solo{i}"), t, &[]);
        assert_eq!(group.len(), solo.len());
        for (row, expected) in group.iter().zip(solo.iter()).skip(1) {
            assert_eq!(row.len(), 12 + 9 * targets.len());
            assert_eq!(row[..12], expected[..12]);
            assert_eq!(row[start..start + 9], expected[12..]);
        }
    }
}

#[test]
fn level_exit_replaces_the_geometry_at_the_first_new_picture() {
    let f = Fixture::new("campaign");
    fs::write(f.0.join("game.levels"),"levels 1\nlevel lane start.world\nlevel room end.world\nexit lane leave room\nlevels.complete\n").unwrap();
    fs::create_dir(f.0.join("rules")).unwrap();
    fs::write(
        f.0.join("rules/walk.ts"),
        r#"rule("walk", w=>{ if (w.tick===4) w.set("leave",1); });"#,
    )
    .unwrap();
    let rows = f.check(&[
        "--ticks",
        "7",
        "--levels",
        "game.levels",
        "--rules",
        "rules",
    ]);
    assert_eq!(rows.len(), 4);
    assert_eq!(rows[1][2], "lane");
    assert_eq!(rows[1][12], "1");
    assert_eq!(rows[2][2], "room");
    assert_eq!(rows[2][12], "0");
    assert_eq!(rows[2][16].split(',').filter(|s| *s == ".").count(), 15);
    // Body 2 disappears at the exit. Every hash still reaches the caller.
    f.execute(
        "framing",
        &[
            "--ticks",
            "7",
            "--levels",
            "game.levels",
            "--rules",
            "rules",
            "--window",
            "2:3",
            "--target",
            "body:2@0,1,0",
            "--also",
            "body:2@0,1.1,0 body:1@0,1,0",
            "--out",
            "segment",
        ],
        true,
    );
    let segment = fs::read_to_string(f.0.join("segment")).unwrap();
    let expected = fs::read_to_string(f.0.join("ref")).unwrap();
    assert_eq!(segment.lines().skip(1).count(), 8);
    for (tick, line) in segment.lines().skip(1).enumerate() {
        let row: Vec<_> = line.split('\t').collect();
        assert_eq!(row[0], tick.to_string());
        assert_eq!(row[13], row[18]);
        assert_eq!(row[13], row[23]);
        if (2..=3).contains(&tick) {
            assert!(!row[21].contains("2:"));
            assert!(row[26].contains("2:"));
        }
        assert_eq!(
            row[13],
            if (2..=3).contains(&tick) {
                "sample"
            } else {
                "skip"
            }
        );
        assert!(expected.lines().any(|e| e == format!("{tick} {}", row[1])));
    }
}

#[test]
fn survey_pairs_the_camera_and_projected_owner_table_with_every_replay_state() {
    let f = Fixture::new("surfaces");
    f.execute("run", &["--ticks", "7", "--hashes", "ref"], true);
    let common = [
        "--pictures",
        "0,3,7",
        "--size",
        "160x90",
        "--step",
        "3",
        "--subjects",
        "1,2/2",
        "--out",
        "survey",
    ];
    f.execute("survey", &common, true);
    assert_eq!(
        fs::read(f.0.join("ref")).unwrap(),
        fs::read(f.0.join("survey/states.log")).unwrap()
    );
    for tick in [0_u64, 3, 7] {
        let bytes = fs::read(f.0.join(format!("survey/tick_{tick:06}.survey"))).unwrap();
        assert_eq!(&bytes[..8], b"AUTVIS01");
        let u = |i: usize| u32::from_le_bytes(bytes[i..i + 4].try_into().unwrap());
        assert_eq!([u(8), u(12), u(16), u(20), u(24)], [160, 90, 3, 54, 30]);
        assert_eq!([u(28), u(32), u(36)], [2, 2, 0]);
        assert_eq!(u64::from_le_bytes(bytes[40..48].try_into().unwrap()), tick);
        assert!(bytes.windows(14).any(|s| s == b"art/gable.gltf"));
        let start = bytes.len() - 54 * 30 * 32;
        let mut visible = 0;
        for i in (start..bytes.len()).step_by(32) {
            if u(i) == 2 {
                visible += 1;
                assert_eq!(u(i + 4), 3);
            }
            assert_eq!(u(i + 28), 0);
        }
        assert!(visible > 100);
    }
    f.execute("survey", &common, false);
    let at = common.len() - 1;
    let capture = |folder: &str, mode: &str| {
        f.execute(
            "survey",
            &[&common[..at], &[folder, "--faces", mode]].concat(),
            true,
        );
        fs::read(f.0.join(folder).join("tick_000003.survey")).unwrap()
    };
    let old = fs::read(f.0.join("survey/tick_000003.survey")).unwrap();
    assert_eq!(capture("legacy", "off"), old);
    let annotated = capture("faces", "on");
    assert_eq!(&annotated[..8], b"AUTVIS02");
    assert_eq!(&annotated[8..old.len()], &old[8..]);
    assert_eq!(annotated.len(), old.len() + 54 * 30 * 4);
    // The gable facing this eye is triangle zero. Keep it distinct
    // from the background by reading the corresponding sample slot.
    for (sample, face) in old[old.len() - 54 * 30 * 32..]
        .chunks_exact(32)
        .zip(annotated[old.len()..].chunks_exact(4))
    {
        let index = u32::from_le_bytes(face.try_into().unwrap());
        let slot = u32::from_le_bytes(sample[..4].try_into().unwrap());
        if slot == 0 || slot == 2 {
            assert_eq!(index, 0);
        }
    }
    // A front-facing cube has two different visible triangle numbers.
    let world = f.0.join("start.world");
    let text = fs::read_to_string(&world).unwrap().replace(
        "world.complete",
        "3.body static\n3.position -1 1 0\n3.shape box .2 .43 .43\nworld.complete",
    );
    fs::write(world, text).unwrap();
    let cube = capture("cube", "on");
    let end = cube.len() - 54 * 30 * 4;
    let mut indices = std::collections::BTreeSet::new();
    for (sample, face) in cube[end - 54 * 30 * 32..end]
        .chunks_exact(32)
        .zip(cube[end..].chunks_exact(4))
    {
        if u32::from_le_bytes(sample[..4].try_into().unwrap()) == 3 {
            indices.insert(u32::from_le_bytes(face.try_into().unwrap()));
        }
    }
    assert_eq!(indices.len(), 2);
    assert!(indices.last().unwrap() < &12);
    for opts in [
        ["--step", "2"],
        ["--step", "16"],
        ["--faces", "maybe"],
        ["--subjects", "15:4"],
        ["--subjects", "1/"],
        ["--view", "72"],
        ["--size", "8192x8192"],
        ["--render", "movie"],
    ] {
        f.execute(
            "survey",
            &["--pictures", "0", "--out", "bad", opts[0], opts[1]],
            false,
        );
        assert!(!f.0.join("bad").exists());
    }
    for list in ["0,1,1", "7,4", "216001", "0,1,2,3,4,5,6"] {
        f.execute("survey", &["--pictures", list, "--out", "bad"], false);
    }
}

#[test]
fn the_irradiance_bake_follows_static_art_and_refuses_a_stale_link() {
    let f = Fixture::new("irradiance");
    f.execute("bounce", &[], false);
    let common = [
        "--include",
        "2",
        "--min",
        "-3,0,-2",
        "--max",
        "2,2,2",
        "--grid",
        "5,2,3",
        "--samples",
        "64",
    ];
    let command = |out: &str, jobs: &str, ok| {
        f.execute(
            "bounce",
            &[&common[..], &["--out", out, "--jobs", jobs]].concat(),
            ok,
        )
    };
    command("art/a.irr", "1", true);
    command("art/b.irr", "3", true);
    command("art/a.irr", "1", false);
    command("art/invalid.bin", "1", false);
    command("art/invalid.irr", "0", false);
    let a = fs::read(f.0.join("art/a.irr")).unwrap();
    assert_eq!(a, fs::read(f.0.join("art/b.irr")).unwrap());
    assert_eq!(&a[..8], b"AUTIRR01");
    assert_eq!(a.len(), 68 + 16 + 72 * 30);
    let path = f.0.join("start.world");
    let base = fs::read_to_string(&path).unwrap();
    let linked = format!("world.irradiance art/a.irr 1\n{base}");
    f.execute("run", &["--ticks", "3", "--hashes", "plain.txt"], true);
    fs::write(&path, &linked).unwrap();
    f.execute("bounce", &[], true);
    if cfg!(any(target_os = "linux", target_os = "windows")) {
        f.execute("build", &["--out", "delivered", "--target", "native"], true);
        let os = std::env::consts::OS;
        assert_eq!(
            fs::read(f.0.join(format!("delivered/{os}/data/world/art/a.irr"))).unwrap(),
            a
        );
    }
    f.execute("run", &["--ticks", "3", "--hashes", "baked.txt"], true);
    assert_eq!(
        fs::read(f.0.join("plain.txt")).unwrap(),
        fs::read(f.0.join("baked.txt")).unwrap()
    );
    fs::write(&path, linked.replace("20.view 47", "20.view 49")).unwrap();
    f.execute("bounce", &[], true);
    fs::write(&path, linked.replace("1.position 2", "1.position 4")).unwrap();
    f.execute("bounce", &[], true);
    fs::write(&path, linked.replace("2.position 0", "2.position 1")).unwrap();
    f.execute("bounce", &[], false);
    if cfg!(any(target_os = "linux", target_os = "windows")) {
        f.execute("build", &["--out", "stale", "--target", "native"], false);
        assert!(!f.0.join("stale").exists());
    }
    fs::write(&path, &linked).unwrap();
    fs::write(f.0.join("art/a.irr"), &a[..a.len() - 1]).unwrap();
    f.execute("bounce", &[], false);
    fs::write(&path, &base).unwrap();
    for (index, value) in [
        (1, "3"),
        (1, "2/3"),
        (1, "2,1"),
        (1, "2:3,2"),
        (3, "bad"),
        (5, "NaN,1,1"),
        (7, "1,1"),
        (7, "999,1,4"),
        (9, "7"),
    ] {
        let mut bad = common;
        bad[index] = value;
        f.execute(
            "bounce",
            &[&bad[..], &["--out", "art/bad.irr"]].concat(),
            false,
        );
        assert!(!f.0.join("art/bad.irr").exists());
    }
}

#[test]
fn the_clearance_volume_tracks_a_non_solid_gable_and_rejects_stale_data() {
    let f = Fixture::new("clearance");
    let common = [
        "--include",
        "2",
        "--min",
        "-3,0,-2",
        "--max",
        "3,2,2",
        "--cell",
        ".0625",
    ];
    let run = |extra: &[&str], ok| f.execute("clearance", &[&common[..], extra].concat(), ok);
    run(&[], false);
    for args in [
        &["--out", "first.ts", "--check", "first.ts"][..],
        &["--out", "first.ts", "--cell", ".1"],
        &["--out", "start.world"],
        &["--check", "missing.ts"],
    ] {
        run(args, false)
    }
    run(&["--out", "first.ts"], true);
    run(&["--out", "first.ts"], false);
    run(&["--check", "first.ts"], true);
    let code = fs::read_to_string(f.0.join("first.ts")).unwrap();
    assert!(code.contains("const bakedClearance = {"));
    assert!(code.contains("nx:96, ny:32, nz:64"));
    fs::write(f.0.join("changed.ts"), format!("{code} ")).unwrap();
    run(&["--check", "changed.ts"], false);
    let path = f.0.join("start.world");
    let scene = fs::read_to_string(&path).unwrap();
    fs::write(&path, scene.replace("2.position 0", "2.position .25")).unwrap();
    run(&["--check", "first.ts"], false);
    run(&["--out", "moved.ts"], true);
    let moved = fs::read_to_string(f.0.join("moved.ts")).unwrap();
    assert_ne!(code, moved);
    assert_eq!(fs::read_to_string(f.0.join("first.ts")).unwrap(), code);
    for selection in ["2/1", "2:1", "2,2", "3", "1,5"] {
        let mut bad = common;
        bad[1] = selection;
        f.execute(
            "clearance",
            &[&bad[..], &["--out", "bad.ts"]].concat(),
            false,
        );
    }
    assert!(!f.0.join("bad.ts").exists());
}

#[test]
fn survey_shares_one_replay_across_moving_views() {
    let f = Fixture::new("views");
    let file = f.0.join("start.world");
    let original = fs::read_to_string(&file).unwrap();
    fs::write(
        &file,
        format!("41.view 59\n41.position 4 2 -1\n41.target 0 1 0\n{original}"),
    )
    .unwrap();
    fs::create_dir(f.0.join("rules")).unwrap();
    fs::write(
        f.0.join("rules/camera.ts"),
        "rule('lens', w => {
        const a=w.view(20)!, b=w.view(41)!
        a.look(a.position,a.target,47+w.tick)
        b.look({x:4,y:2,z:-1-w.tick},b.target)
    })",
    )
    .unwrap();
    let common = [
        "--pictures",
        "0,3,7",
        "--size",
        "160x90",
        "--step",
        "3",
        "--rules",
        "rules",
    ];
    let pair = [&common[..], &["--views", "41,20", "--out", "paired"]].concat();
    f.execute("survey", &pair, true);
    let states = fs::read(f.0.join("paired/states.log")).unwrap();
    assert_eq!(states.iter().filter(|&&c| c == b'\n').count(), 8);
    for id in ["20", "41"] {
        let single = [&common[..], &["--view", id, "--out", id]].concat();
        f.execute("survey", &single, true);
        assert_eq!(states, fs::read(f.0.join(id).join("states.log")).unwrap());
        for tick in [0, 3, 7] {
            let frame = format!("tick_{tick:06}.survey");
            let expected = fs::read(f.0.join(id).join(&frame)).unwrap();
            let measured =
                fs::read(f.0.join("paired").join(format!("view_{id}")).join(frame)).unwrap();
            assert!(
                measured == expected,
                "different survey for view {id} at {tick}"
            );
        }
    }
    f.execute("survey", &pair, false);
    for list in [
        "",
        "41,",
        "20,41,20",
        "20,020",
        "-20",
        "+20",
        "20,0x29",
        "20,77",
        "18446744073709551616",
    ] {
        f.execute(
            "survey",
            &["--views", list, "--pictures", "0", "--out", "invalid"],
            false,
        );
        assert!(!f.0.join("invalid").exists());
    }
    for option in [
        ["--view", "20"],
        ["--levels", "test.levels"],
        ["--views", "20"],
        ["--pictures", "0,1,2,3"],
    ] {
        let mut args = vec!["--views", "41,20", "--out", "invalid"];
        if option[0] != "--pictures" {
            args.extend(["--pictures", "0"]);
        }
        args.extend(option);
        f.execute("survey", &args, false);
        assert!(!f.0.join("invalid").exists());
    }
}
