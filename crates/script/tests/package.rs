//! A standalone game must clear every gate used by an editable project.
use kernel::Result;
use script::package::freeze;
use std::{fs, path::Path};

#[test]
fn freezing_checks_types_state_and_registration() -> Result<()> {
    let dir = Path::new(env!("CARGO_TARGET_TMPDIR")).join("package-gates");
    let work = dir.join("compiler");
    fs::create_dir_all(&dir)?;
    fs::write(dir.join("helper.ts"), "const shared = { turns: 2 };")?;
    assert!(!freeze(Some(&dir), &work)?.has_rules());
    let src = dir.join("rules.ts");
    for (code, expected) in [
        ("rule('time', w => w.set('t', Date.now()));", "Date"),
        ("rule('bad', w => { shared.turns++; });", "outside state"),
        ("rule('a', w => {}); rule('a', w => {});", "defined twice"),
    ] {
        fs::write(&src, code)?;
        let Err(error) = freeze(Some(&dir), &work) else {
            panic!("built a game with {code}");
        };
        assert!(error.to_string().contains(expected), "{error}");
    }
    fs::write(&src, "rule('ok', w => w.set('turns', shared.turns));")?;
    assert!(freeze(Some(&dir), &work)?.has_rules());
    fs::remove_dir_all(dir)?;
    Ok(())
}

// ELF and PE are the supported native game formats. Execute a real packaged
// test runner after removing all project sources and compiler outputs.
#[cfg(any(target_os = "linux", windows))]
#[test]
fn copied_native_game_needs_no_author_tools() -> Result<()> {
    use kernel::{Input, Kernel, Scene};
    use script::package::{embedded_rules, manifest};
    use std::{env, process::Command};

    const CHILD: &str = "SCRIPT_TEST_COPIED_GAME";
    const MARKER: &[u8] = b"standalone\x00\xff";
    if env::var_os(CHILD).is_some() {
        assert_eq!(manifest()?.as_deref(), Some(MARKER));
        let scene = Scene::parse("value turns 0\n")?;
        for seed in 1..=20 {
            let mut k = Kernel::new(&scene);
            let mut dir = embedded_rules()?;
            assert!(dir.prepare()?.is_none());
            assert!(dir.sync()?.is_empty());
            let mut expected = 0;
            for step in 0..10 {
                let x = (seed * (step + 1)) % 23 - 11;
                let input = Input::xyz(x, 0, 0);
                dir.rules().run(&mut k, &input)?;
                k.step(input);
                expected += x * 7;
                assert_eq!(k.structure().values["turns"], f64::from(expected));
            }
        }
        println!("20/20 sealed sessions ran without author tools");
        return Ok(());
    }

    let dir = Path::new(env!("CARGO_TARGET_TMPDIR")).join(format!("game-{}", std::process::id()));
    let source = dir.join("src");
    fs::create_dir_all(&source)?;
    fs::write(source.join("z.ts"), "const shared = { scale: 7 };")?;
    fs::write(
        source.join("a.ts"),
        r#"/// <reference path="z.ts" />
const rate = shared;
rule("play", w => w.set("turns", Object.isFrozen(shared)
    ? w.value("turns") + w.input.x * rate.scale : -1000));
"#,
    )?;
    let program = freeze(Some(&source), &source.join("out"))?;
    fs::remove_dir_all(&source)?;
    let exe = dir.join(format!("play{}", env::consts::EXE_SUFFIX));
    {
        let mut original = fs::File::open(env::current_exe()?)?;
        let mut copy = fs::File::create_new(&exe)?;
        std::io::copy(&mut original, &mut copy)?;
        program.append_to(&mut copy, MARKER)?;
        #[cfg(unix)]
        copy.set_permissions(original.metadata()?.permissions())?;
    }
    let result = Command::new(&exe)
        .current_dir(&dir)
        .env("PATH", &dir)
        .env("ENG_TSC", dir.join("absent"))
        .env(CHILD, "1")
        .args([
            "--exact",
            "copied_native_game_needs_no_author_tools",
            "--nocapture",
        ])
        .output()
        .map_err(|e| format!("launch copied game {}: {e}", exe.display()))?;
    fs::remove_dir_all(&dir).map_err(|e| format!("remove test game {}: {e}", dir.display()))?;
    let output = String::from_utf8_lossy(&result.stdout);
    assert!(
        result.status.success() && output.contains("20/20 sealed sessions"),
        "{output}\n{}",
        String::from_utf8_lossy(&result.stderr)
    );
    print!("{output}");
    Ok(())
}
