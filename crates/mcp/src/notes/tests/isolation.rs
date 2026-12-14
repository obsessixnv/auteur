//! Both games have real saved notes in the same disposable project.
use super::*;

pub(super) fn exercise(path: &Path, other: &Path, saved: &[Value]) -> Result<()> {
    let mut game = session(path)?;
    let mut peer = session(other)?;
    let healthy = for_review(other, other)?;
    let peer_id = healthy[0]["id"].as_str().unwrap();
    let command = format!("note {peer_id}");
    let listing = peer.execute("notes").text();
    let detail = peer.execute(&command).into_tool_result().content;
    assert!(listing.contains(peer_id));
    assert_eq!(detail.len(), 2);

    let mut damaged = |id: &str| -> Result<()> {
        for cmd in ["notes", &format!("note {id}")] {
            let reply = game.execute(cmd);
            assert!(!reply.ok && reply.text().contains(id));
            assert_eq!(reply.lines.len(), 1);
            assert_eq!(reply.into_tool_result().content.len(), 1);
        }
        for (old, new) in [(path, path), (path, other), (other, path)] {
            assert!(for_review(old, new).unwrap_err().to_string().contains(id));
        }
        assert_eq!(peer.execute("notes").text(), listing);
        assert_eq!(peer.execute(&command).into_tool_result().content, detail);
        assert!(!peer.execute(&format!("note {id}")).ok);
        assert_eq!(for_review(other, other)?, healthy);
        Ok(())
    };

    let notes = Path::new("review/notes");
    for row in saved {
        let id = row["id"].as_str().unwrap();
        let file = notes.join(id).join(MANIFEST);
        let original = fs::read(&file)?;
        assert_eq!(files::digest(&original), id);
        let mut bad = original.clone();
        let index = u64::from_str_radix(id, 16)? % bad.len() as u64;
        bad[index as usize] ^= 1;
        fs::write(&file, bad)?;
        damaged(id)?;
        fs::write(file, original)?;
    }

    // The second game's large snapshot test reuses one picture. Pick
    // another so exchanging any one file really does change the bytes.
    let row = saved
        .iter()
        .find(|r| r["picture"] != healthy[0]["picture"])
        .unwrap();
    let id = row["id"].as_str().unwrap();
    let dir = notes.join(id);
    let manifest = dir.join(MANIFEST);
    let original = fs::read(&manifest)?;
    for i in 0..original.len() {
        let mut bad = original.clone();
        bad[i] ^= 1;
        fs::write(&manifest, bad)?;
        damaged(id)?;
    }
    for bad in [b"{".to_vec(), vec![b' '; 65537], vec![0xff]] {
        fs::write(&manifest, bad)?;
        damaged(id)?;
    }
    fs::write(&manifest, &original)?;
    for name in [MANIFEST, PICTURE, SNAPSHOT, INPUTS] {
        let file = dir.join(name);
        let bytes = fs::read(&file)?;
        let swapped = fs::read(notes.join(peer_id).join(name))?;
        assert!(!bytes.is_empty() && swapped != bytes);
        fs::remove_file(&file)?;
        damaged(id)?;
        fs::write(&file, [])?;
        damaged(id)?;
        fs::write(&file, swapped)?;
        damaged(id)?;
        fs::write(&file, bytes)?;
    }

    // A missing hint is normal for legacy captures. Never rebuild it on a
    // read, trust a swapped hint or guess ownership after a second fault.
    let hints = Path::new("review/note-worlds");
    let hint = hints.join(id);
    let binding = fs::read(&hint)?;
    fs::remove_file(&hint)?;
    assert_eq!(for_review(path, path)?, saved);
    assert!(game.execute("notes").ok && !hint.exists());
    fs::write(&manifest, b"{")?;
    let unscoped = || {
        for world in [path, other] {
            let err = for_review(world, world).unwrap_err().to_string();
            assert!(err.contains(id) && err.contains("cannot verify its world"));
        }
    };
    unscoped();
    fs::write(&hint, fs::read(hints.join(peer_id))?)?;
    unscoped();
    for i in 0..binding.len() {
        let mut bad = binding.clone();
        bad[i] ^= 1;
        fs::write(&hint, bad)?;
        unscoped();
    }
    fs::write(&hint, &binding)?;
    #[cfg(unix)]
    for link in [hint.as_path(), hints] {
        let real = link.with_extension("original");
        fs::rename(link, &real)?;
        std::os::unix::fs::symlink(real.canonicalize()?, link)?;
        unscoped();
        fs::remove_file(link)?;
        fs::rename(real, link)?;
    }
    fs::write(manifest, &original)?;
    assert_eq!(for_review(path, path)?, saved);
    assert_eq!(for_review(other, other)?, healthy);
    println!(
        "Isolated all {} seeded notes and all {} manifest byte positions. Missing, empty and swapped files refused. All {} damaged hint bytes refused.",
        saved.len(),
        original.len(),
        binding.len()
    );
    Ok(())
}
