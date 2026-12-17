//! A sweep must produce the exact evidence of independent `eng run` processes.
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
            .join(format!("trials-{name}-{}", std::process::id()));
        fs::create_dir(&path).unwrap();
        let f = Self(path);
        fs::create_dir(f.0.join("rules")).unwrap();
        fs::create_dir(f.0.join("takes")).unwrap();
        let common = "20.view 47\n20.position -2 1 0\n20.target 2 1 0\n1.body static\n1.shape ball .2\n1.position 2 0 0\nvalue.leave 0\nvalue.total 0\n";
        for (n, file) in ["a.world", "b.world"].iter().enumerate() {
            fs::write(
                f.0.join(file),
                format!("{common}value.second {n}\nworld.complete\n"),
            )
            .unwrap();
        }
        fs::write(f.0.join("game.levels"),"levels 1\nlevel lane a.world\nlevel room b.world\nexit lane leave room\ncarry total\nlevels.complete\n").unwrap();
        fs::write(
            f.0.join("rules/move.ts"),
            r#"rule("move", w=>{
          const p=w.player(1);
          if(p.held("step")) w.set("total", w.value("total")+p.value("step"));
          if(p.pressed("enter")) w.set("leave",1);
          if(w.tick===2 && w.value("second")) w.report("won",w.value("total"));
        });"#,
        )
        .unwrap();
        for (i, take) in [
            "0 1 +step=8\n2 1 +enter\n3 1 -step -enter\n",
            "1 1 +step\n",
            "0 1 +step=8\n2 1 +enter\n3 1 -step -enter\n",
            "",
        ]
        .iter()
        .enumerate()
        {
            fs::write(f.0.join(format!("takes/{i}.log")), take).unwrap();
        }
        f
    }

    fn execute(&self, action: &str, options: &[&str], ok: bool) -> Vec<u8> {
        let out = Command::new(env!("CARGO_BIN_EXE_eng"))
            .current_dir(&self.0)
            .args([
                action,
                "a.world",
                "--rules",
                "rules",
                "--levels",
                "game.levels",
                "--ticks",
                "7",
                "--details",
                "mounted",
                "--physics",
                "peaks",
            ])
            .args(options)
            .output()
            .unwrap();
        assert_eq!(
            out.status.success(),
            ok,
            "{options:?} {}",
            String::from_utf8_lossy(&out.stderr)
        );
        if ok { out.stdout } else { out.stderr }
    }
}

#[test]
fn parallel_and_serial_trials_match_standalone_on_both_sides_of_an_exit() {
    let f = Fixture::new("evidence");
    for jobs in ["1", "3"] {
        let output = f.execute(
            "trials",
            &[
                "--inputs", "takes", "--count", "4", "--jobs", jobs, "--out", jobs,
            ],
            true,
        );
        let rows = std::str::from_utf8(&output)
            .unwrap()
            .lines()
            .map(|line| line.split_ascii_whitespace().collect::<Vec<_>>())
            .collect::<Vec<_>>();
        assert_eq!(rows.len(), 4);
        for (i, row) in rows.iter().enumerate() {
            assert_eq!(row[0], "trial");
            assert_eq!(row[1], i.to_string());
            assert!(row[2].parse::<f64>().unwrap() >= 0.);
            let folder = f.0.join(format!("{jobs}/{i}"));
            if jobs == "1" {
                let log = f.execute(
                    "run",
                    &[
                        "--inputs",
                        &format!("takes/{i}.log"),
                        "--trace",
                        "trace",
                        "--hashes",
                        "states",
                    ],
                    true,
                );
                assert_eq!(log, fs::read(folder.join("events")).unwrap());
                let text = String::from_utf8(log).unwrap();
                assert_eq!(text.contains("exit lane leave room"), i % 2 == 0);
                assert_eq!(text.contains("outcome won 24"), i % 2 == 0);
                for name in ["trace", "states"] {
                    assert_eq!(
                        fs::read(f.0.join(name)).unwrap(),
                        fs::read(folder.join(name)).unwrap()
                    );
                }
            } else {
                for name in ["trace", "states", "events"] {
                    assert_eq!(
                        fs::read(f.0.join(format!("1/{i}/{name}"))).unwrap(),
                        fs::read(folder.join(name)).unwrap()
                    );
                }
            }
        }
    }
}

#[test]
fn refuse_an_existing_destination_invalid_bounds_or_an_incomplete_set() {
    let f = Fixture::new("refuse");
    for (count, jobs, out, reason) in [
        ("0", "1", "none", "--count"),
        ("65", "1", "many", "--count"),
        ("4", "0", "zero", "--jobs"),
        ("1", "5", "extra", "--jobs"),
        ("4", "1", "takes", "takes"),
        ("5", "1", "missing", "4.log"),
    ] {
        let error = f.execute(
            "trials",
            &[
                "--inputs", "takes", "--count", count, "--jobs", jobs, "--out", out,
            ],
            false,
        );
        assert!(
            String::from_utf8_lossy(&error).contains(reason),
            "{:?}",
            String::from_utf8_lossy(&error)
        );
        if out != "takes" {
            assert!(!f.0.join(out).exists());
        }
    }
    assert_eq!(fs::read_dir(f.0.join("takes")).unwrap().count(), 4);
}

#[test]
fn check_the_complete_program_and_input_set_before_starting_any_trial() {
    let f = Fixture::new("invalid");
    let args = [
        "--inputs", "takes", "--count", "4", "--jobs", "2", "--out", "result",
    ];
    fs::write(f.0.join("takes/3.log"), "bad tick\n").unwrap();
    let err = f.execute("trials", &args, false);
    assert!(String::from_utf8_lossy(&err).contains("3.log"));
    assert!(!f.0.join("result").exists());
    fs::write(f.0.join("takes/3.log"), "").unwrap();
    fs::write(f.0.join("rules/move.ts"), "rule('broken', w => {").unwrap();
    let err = f.execute("trials", &args, false);
    assert!(String::from_utf8_lossy(&err).contains("move.ts"));
    assert!(!f.0.join("result").exists());
}

#[test]
fn identify_the_failing_take_even_if_a_different_worker_finishes_first() {
    let f = Fixture::new("exception");
    fs::write(
        f.0.join("rules/move.ts"),
        r#"rule("move", w => {
            if (w.player(1).value("step") === 1) throw Error("failure at one")
        })"#,
    )
    .unwrap();
    for jobs in ["1", "4"] {
        let err = f.execute(
            "trials",
            &[
                "--inputs", "takes", "--count", "4", "--jobs", jobs, "--out", jobs,
            ],
            false,
        );
        let text = String::from_utf8_lossy(&err);
        assert!(
            text.contains("trial 1:") && text.contains("failure at one"),
            "{text}"
        );
    }
}
