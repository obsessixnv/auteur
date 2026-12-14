mod isolation;

use super::*;
use crate::{Options, Session};
use kernel::{InputLog, Kernel, Snapshot};
use rmcp::model::ContentBlock;
use std::{env, fs, path::PathBuf, process::Command};

// Run the real project-root discovery in a child. Changing this process's
// working directory could send another test's writes into a different project.
#[test]
fn saved_pauses() -> Result<()> {
    const CHILD: &str = "AUTEUR_TEST_NOTES_PROJECT";
    if let Some(dir) = env::var_os(CHILD) {
        let project = PathBuf::from(dir).canonicalize()?;
        assert_eq!(project, review::record::root()?.canonicalize()?);
        assert_eq!(
            project.parent(),
            Some(env::temp_dir().canonicalize()?.as_path())
        );
        assert!(project.join(".git").is_dir());
        return exercise();
    }
    let project = env::temp_dir().join(format!("eng-notes-{}", std::process::id()));
    fs::create_dir(&project)?;
    fs::create_dir(project.join(".git"))?;
    let result = Command::new(env::current_exe()?)
        .args(["--exact", "notes::tests::saved_pauses", "--nocapture"])
        .env(CHILD, &project)
        .current_dir(&project)
        .output()?;
    let log = String::from_utf8_lossy(&result.stdout);
    assert!(
        result.status.success() && log.contains("20/20"),
        "{log}\n{}",
        String::from_utf8_lossy(&result.stderr)
    );
    print!("{log}");
    fs::remove_dir_all(project)?;
    Ok(())
}

const WORLD: &str = "1.body dynamic\n1.shape box 1 1 1\n1.position 3 2 1\n7.view 40\n7.position 3 4 5\n7.target 0 0 0\nworld.complete\n";

fn session(path: &Path) -> Result<Session> {
    Session::new(Options {
        world: path.to_path_buf(),
        inputs: InputLog::default(),
        rules: None,
        dialogue: None,
        epoch: 0,
        mode: render::RenderMode::Judge,
    })
}

fn exercise() -> Result<()> {
    let path = Path::new("one/level.world");
    let other = Path::new("two/level.world");
    for world in [path, other] {
        fs::create_dir(world.parent().unwrap())?;
        fs::write(world, WORLD)?;
    }
    let mut game = session(path)?;
    let mut second = session(other)?;
    let status = game.execute("status").text();
    let unchanged = status.lines().last().unwrap();
    assert_eq!(game.execute("notes").text(), unchanged);
    for cmd in [
        "note",
        "note ../secret",
        "note 0000000000000000",
        "notes file",
        "note id text",
    ] {
        assert!(!game.execute(cmd).ok);
    }
    assert!(!Path::new("review").exists());

    let scene = store::load(path)?.scene;
    let mut previous = None;
    for seed in 61301_u64..=61320 {
        let tick = 1 + seed * 7 % 23;
        let inputs = format!("0 1 +turn={seed}\n");
        let log = InputLog::parse(&inputs)?;
        let mut sim = Kernel::new(&scene);
        for at in 0..tick {
            sim.step(log.at(at));
        }
        let hash = sim.state_hash();
        let snapshot = sim.snapshot().to_text();
        let pixel = seed as u8;
        let picture = render::Picture {
            size: render::Size {
                width: 3,
                height: 2,
            },
            rgba: [pixel, !pixel, 138, 255].repeat(6),
        }
        .png()?;
        let text = format!("  Žlutý 🪂 \"{seed}\" \\ </script><script>1</script>  ");
        let capture = || Capture {
            world: path,
            tick,
            hash,
            text: &text,
            view: 7,
            mode: if seed % 2 == 0 { "judge" } else { "pbr" },
            rehearsal: seed % 3 == 0,
            picture: &picture,
            snapshot: &snapshot,
            inputs: &inputs,
        };
        let id = save(capture())?;
        assert!(is_id(&id));
        assert_eq!(
            save(Capture {
                world: &path.canonicalize()?,
                ..capture()
            })?,
            id
        );
        let folder = Path::new("review/notes").join(&id);
        assert_eq!(fs::read_dir(&folder)?.count(), 4);
        let answer = game.execute(&format!("note {id}"));
        assert!(answer.ok && !answer.text().contains("</script>"));
        assert_eq!(answer.lines.len(), 2);
        assert_eq!(answer.lines[1], unchanged);
        let summary: Value = serde_json::from_str(answer.lines[0].strip_prefix("note ").unwrap())?;
        assert_eq!(
            summary,
            json!({
                "text": text, "id": id, "world":"one/level.world", "tick":tick,
                "hash":format!("{hash:016x}"), "view":7, "mode":capture().mode,
                "rehearsal":capture().rehearsal, "picture":format!("review/notes/{id}/picture.png"),
                "snapshot":format!("review/notes/{id}/state.snapshot"),
                "inputs":format!("review/notes/{id}/inputs.log")
            })
        );
        let evidence = |key: &str| Path::new(summary[key].as_str().unwrap());
        assert_eq!(fs::read(evidence("picture"))?, picture);
        assert_eq!(fs::read_to_string(evidence("inputs"))?, inputs);
        let mut restored = Kernel::restore(&Snapshot::load(evidence("snapshot"))?)?;
        assert_eq!((restored.tick(), restored.state_hash()), (tick, hash));
        let content = vec![
            ContentBlock::text(answer.text()),
            ContentBlock::image(review::base64(&picture), "image/png"),
        ];
        assert_eq!(answer.into_tool_result().content, content);

        // A same-named world in another directory is a different identity.
        assert!(!second.execute(&format!("note {id}")).ok);
        assert!(for_review(other, other)?.is_empty());
        let shown = for_review(path, path)?;
        let item = shown.iter().find(|row| row["id"] == id).unwrap();
        assert_eq!(
            item["picture"],
            format!("data:image/png;base64,{}", review::base64(&picture))
        );
        assert_eq!(item["text"], text);
        assert_eq!(item["tick"], tick);

        if let Some(before) = &previous {
            for name in [MANIFEST, PICTURE, SNAPSHOT, INPUTS] {
                let file = folder.join(name);
                let good = fs::read(&file)?;
                let swapped = fs::read(Path::new("review/notes").join(before).join(name))?;
                assert_ne!(good, swapped);
                fs::write(&file, &swapped)?;
                let bad = game.execute(&format!("note {id}"));
                assert!(!bad.ok && bad.into_tool_result().content.len() == 1);
                assert!(!game.execute("notes").ok);
                assert!(for_review(path, other).is_err());
                assert!(save(capture()).is_err());
                assert_eq!(fs::read(&file)?, swapped);
                fs::write(&file, good)?;
            }
        }
        previous = Some(id);
    }

    let listed = game.execute("notes");
    assert_eq!(listed.lines.len(), 21);
    assert!(!listed.text().contains("base64"));
    assert_eq!(listed.lines[20], unchanged);
    assert_eq!(listed.into_tool_result().content.len(), 1);
    let shown = for_review(path, other)?;
    assert_eq!(shown.len(), 20);
    assert!(
        shown
            .windows(2)
            .all(|pair| pair[0]["tick"].as_u64() < pair[1]["tick"].as_u64())
    );

    fs::write(path, WORLD.replace("3 2 1", "3 12 1"))?;
    assert_eq!(for_review(path, path)?, shown);
    assert_eq!(session(path)?.execute("notes").lines.len(), 21);
    assert_eq!(game.execute("status").text(), status);
    special_cases(other)?;
    assert_eq!(for_review(path, path)?, shown);
    assert_eq!(for_review(path, other)?.len(), 21);
    #[cfg(unix)]
    for (old, new) in [(path, other), (Path::new("one"), Path::new("two"))] {
        let backup = old.with_extension("backup");
        fs::rename(old, &backup)?;
        std::os::unix::fs::symlink(new.canonicalize()?, old)?;
        assert_eq!(game.execute("notes").text(), unchanged);
        assert!(for_review(path, path)?.is_empty());
        fs::remove_file(old)?;
        fs::rename(backup, old)?;
    }
    assert_eq!(for_review(path, path)?, shown);
    isolation::exercise(path, other, &shown)?;
    println!(
        "20/20 seeded snapshots restored, notes matched live and MCP. Swaps refused for each evidence file."
    );
    Ok(())
}

fn special_cases(world: &Path) -> Result<()> {
    let snapshot = "0123456789".repeat(80_000);
    let picture = fs::read(
        fs::read_dir("review/notes")?
            .next()
            .unwrap()?
            .path()
            .join(PICTURE),
    )?;
    let text = "🪂".repeat(render::MAX_NOTE_CHARS);
    let capture = || Capture {
        world,
        tick: 0,
        hash: u64::MAX,
        text: &text,
        view: 7,
        mode: "pbr",
        rehearsal: true,
        picture: &picture,
        snapshot: &snapshot,
        inputs: "",
    };
    for bad in [
        "",
        "  ",
        "\t",
        "abc\rdef",
        "a\nb",
        "a\u{2028}b",
        "\0",
        &format!("{text}x"),
    ] {
        assert!(
            save(Capture {
                text: bad,
                ..capture()
            })
            .is_err()
        );
    }
    assert!(
        save(Capture {
            mode: "invalid",
            ..capture()
        })
        .is_err()
    );
    assert!(
        save(Capture {
            picture: b"bad",
            ..capture()
        })
        .is_err()
    );
    let id = std::thread::scope(|scope| {
        let writers: Vec<_> = (0..6)
            .map(|_| scope.spawn(|| save(capture()).unwrap()))
            .collect();
        let ids: Vec<_> = writers.into_iter().map(|w| w.join().unwrap()).collect();
        assert!(ids.iter().all(|id| id == &ids[0]));
        ids[0].clone()
    });
    let dir = Path::new("review/notes").join(&id);
    let file = dir.join(SNAPSHOT);
    let mut changed = snapshot.clone();
    changed.pop();
    changed.push('!');
    fs::write(&file, &changed)?;
    assert!(for_review(world, world).is_err());
    assert!(save(capture()).is_err());
    fs::write(&file, &snapshot)?;
    assert_eq!(save(capture())?, id);

    #[cfg(unix)]
    for path in [file, dir, "review/notes".into(), "review".into()] {
        let real = path.with_extension("original");
        fs::rename(&path, &real)?;
        std::os::unix::fs::symlink(real.canonicalize()?, &path)?;
        assert!(save(capture()).is_err());
        assert!(for_review(world, world).is_err());
        fs::remove_file(&path)?;
        fs::rename(real, path)?;
    }
    assert_eq!(for_review(world, world)?.len(), 1);

    // Interrupt publication between the hint and the capture. A retry
    // must accept the identical hint without following links to it.
    let staging = Path::new("review/notes/.pending-retry");
    let dir = Path::new("review/notes").join(&id);
    fs::rename(&dir, staging)?;
    assert!(for_review(world, world)?.is_empty());
    #[cfg(unix)]
    for path in [
        Path::new("review/note-worlds").join(&id),
        "review/note-worlds".into(),
    ] {
        let real = path.with_extension("original");
        fs::rename(&path, &real)?;
        std::os::unix::fs::symlink(real.canonicalize()?, &path)?;
        assert!(save(capture()).is_err());
        assert!(!dir.exists());
        fs::remove_file(&path)?;
        fs::rename(real, path)?;
    }
    assert_eq!(save(capture())?, id);
    for name in [MANIFEST, PICTURE, SNAPSHOT, INPUTS] {
        assert_eq!(fs::read(dir.join(name))?, fs::read(staging.join(name))?);
    }
    fs::remove_dir_all(staging)?;
    Ok(())
}
