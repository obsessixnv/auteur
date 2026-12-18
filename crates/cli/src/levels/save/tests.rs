use super::*;

fn entry(seed: u64) -> Record<'static> {
    Record {
        tick: 60 + seed,
        level: "pines",
        local: 60 + seed,
        state: seed.wrapping_mul(65539),
        event: "checkpoint stamped",
        evidence: " 97823c26751c5321",
        inputs: "0 1 +up\n32 1 -up\n",
    }
}

#[test]
fn no_shorter_file_is_a_checkpoint() {
    let mut cuts = 0;
    for seed in 0..20 {
        let slot = Slot {
            path: PathBuf::new(),
            game: seed,
            previous: None,
        };
        let data = slot.encode(entry(seed));
        let r = parse(&data, seed).unwrap();
        assert_eq!(r.tick, 60 + seed);
        assert!(parse(&data, seed + 1).is_err());
        for i in 0..data.len() {
            assert!(
                parse(&data[..i], seed).is_err(),
                "accepted {i}/{} bytes",
                data.len()
            );
            cuts += 1;
        }
    }
    println!("{cuts} incomplete files refused, all 20 full records accepted");
}

#[test]
fn window_writes_keep_the_earned_inputs_and_finish_in_order() {
    let dir = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../target")
        .join(format!("window-checkpoint-{}", std::process::id()));
    fs::create_dir_all(&dir).unwrap();
    let path = dir.join("progress.save");
    let slot = || Slot {
        path: path.clone(),
        previous: None,
        game: 9,
    };
    let mut saves = Progress::new(Some(slot()));
    saves.play();
    let mut inputs = String::new();
    for seed in 0..8 {
        inputs += &format!("{} 1 +up\n{} 1 -up\n", seed * 2, seed * 2 + 1);
        saves
            .commit(Record {
                inputs: &inputs,
                ..entry(seed)
            })
            .unwrap();
        assert!(saves.pending.is_some() && saves.idle.is_none());
    }
    let expected = slot().encode(Record {
        inputs: &inputs,
        ..entry(7)
    });
    inputs.clear();
    saves.finish().unwrap();
    assert_eq!(fs::read_to_string(&path).unwrap(), expected);
    saves.poll().unwrap();

    // A competing edit made before the next checkpoint must be preserved.
    fs::write(&path, "other session").unwrap();
    saves.commit(entry(8)).unwrap();
    let error = saves.finish().unwrap_err().to_string();
    assert!(
        error.contains("progress changed in another session"),
        "{error}"
    );
    assert_eq!(fs::read_to_string(&path).unwrap(), "other session");
    assert_eq!(fs::read_dir(&dir).unwrap().count(), 1);
    fs::remove_file(path).unwrap();
    fs::remove_dir(dir).unwrap();
}

#[test]
fn a_window_polls_without_waiting_and_surfaces_writer_errors() {
    use std::{sync::mpsc, time::Duration};
    let (release, gate) = mpsc::channel();
    let worker = thread::spawn(move || {
        gate.recv_timeout(Duration::from_secs(5))?;
        Err("checkpoint failed".into())
    });
    let mut saves = Progress::new(None);
    saves.pending = Some(worker);
    for _ in 0..120 {
        saves.poll().unwrap();
    }
    release.send(()).unwrap();
    let deadline = std::time::Instant::now() + Duration::from_secs(5);
    loop {
        if let Err(error) = saves.poll() {
            assert_eq!(error.to_string(), "checkpoint failed");
            break;
        }
        assert!(std::time::Instant::now() < deadline);
        thread::yield_now();
    }
}

#[test]
fn a_busy_staging_file_only_blocks_its_own_slot() {
    let dir = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../target")
        .join(format!("two-slots-{}", std::process::id()));
    fs::create_dir_all(&dir).unwrap();
    let slot = |name| Slot {
        path: dir.join(name),
        previous: None,
        game: 42,
    };
    let mut a = slot("north.save");
    let mut b = slot("south.save");
    let staging = a.staging(entry(0).tick);
    fs::write(&staging, "busy").unwrap();
    assert!(a.commit(entry(0)).is_err());
    b.commit(entry(0)).unwrap();
    assert_eq!(fs::read_to_string(&staging).unwrap(), "busy");
    assert!(!a.path.exists());
    assert_eq!(fs::read_to_string(&b.path).unwrap(), b.encode(entry(0)));
    fs::remove_file(staging).unwrap();
    fs::remove_file(b.path).unwrap();
    fs::remove_dir(dir).unwrap();
}

#[test]
fn stale_writers_cannot_clobber_a_new_checkpoint() {
    let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../target");
    fs::create_dir_all(&dir).unwrap();
    let path = dir.join(format!("stale-{}.save", std::process::id()));
    for seed in 0..20 {
        let mut a = Slot {
            path: path.clone(),
            game: seed,
            previous: None,
        };
        let mut b = Slot {
            path: path.clone(),
            game: seed,
            previous: None,
        };
        a.commit(entry(seed)).unwrap();
        assert!(b.commit(entry(seed + 1)).is_err());
        b.previous = a.previous.clone();
        a.commit(entry(seed + 1)).unwrap();
        // Both would write the same number of bytes.
        assert!(b.commit(entry(seed + 2)).is_err());
        let present = fs::read_to_string(&path).unwrap();
        assert_eq!(present, a.encode(entry(seed + 1)));
        assert!(b.verify(entry(seed + 2)).is_err());
        a.verify(entry(seed + 1)).unwrap();
        assert!(
            a.verify(Record {
                event: "",
                ..entry(seed + 1)
            })
            .is_err()
        );
        fs::remove_file(&path).unwrap();
    }
}

#[cfg(unix)]
#[test]
fn an_output_cannot_be_a_dangling_alias_for_a_future_save() {
    use std::os::unix::fs::symlink;
    let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../target");
    fs::create_dir_all(&dir).unwrap();
    let dir = dir.canonicalize().unwrap();
    let hash = dir.join(format!("pending-{}.hash", std::process::id()));
    let save = dir.join(format!("pending-{}.save", std::process::id()));
    symlink(&save, &hash).unwrap();
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../scenes/story/switchback");
    let file = root.join("pines.world");
    let map = Manifest::load(&file, &root.join("game.levels")).unwrap();
    let args = Args::parse(&[
        file.display().to_string(),
        "--progress".to_string(),
        save.display().to_string(),
        "--hashes".to_string(),
        hash.display().to_string(),
    ])
    .unwrap();
    let result = Slot::open(&args, &map, 0);
    fs::remove_file(hash).unwrap();
    assert!(matches!(result,Err(error) if error.to_string().contains("--hashes")));
    assert!(!save.exists());
}

#[test]
fn a_progress_argument_with_directory_syntax_never_opens_a_save() {
    let dir = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../target");
    fs::create_dir_all(&dir).unwrap();
    let path = dir.join(format!("literal-{}.save", std::process::id()));
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../scenes/story/switchback");
    let file = root.join("pines.world");
    let map = Manifest::load(&file, &root.join("game.levels")).unwrap();
    let open = |suffix: &str| {
        let args = Args::parse(&[
            file.display().to_string(),
            "--progress".to_string(),
            format!("{}{suffix}", path.display()),
        ])
        .unwrap();
        Slot::open(&args, &map, 0)
    };
    for existing in [false, true] {
        let (slot, resume) = open("").unwrap();
        assert!(resume.is_none());
        if existing {
            slot.unwrap().commit(entry(0)).unwrap();
            assert_eq!(open("").unwrap().1.unwrap().tick, 60);
        }
        let before = fs::read(&path).ok();
        for suffix in crate::levels::tests::DIRECTORY_SUFFIXES {
            assert!(
                matches!(open(suffix), Err(e) if e.to_string().contains("expected a file path")),
                "suffix {suffix:?}, existing={existing}"
            );
            assert_eq!(fs::read(&path).ok(), before);
        }
    }
    fs::remove_file(path).unwrap();
    println!("20/20 malformed progress arguments refused before creation or resume");
}
