use super::*;
use std::{fs, io::Cursor};

#[test]
fn seal_on_the_copy_handle_after_a_runner_check() -> Result<()> {
    let dir = std::env::temp_dir().join(format!("script-runner-{}", std::process::id()));
    fs::create_dir_all(&dir)?;
    let program = freeze(None, &dir)?;
    let exe = dir.join("runner");
    let mut copy = File::create_new(&exe)?;
    assert!(program.append_to(&mut copy, b"game").is_err());
    // Both checking the executable and looking for a format marker can
    // leave the cursor in the middle of the file.
    let original = [0x67; 113];
    copy.write_all(&original)?;
    copy.seek(SeekFrom::Start(17))?;
    program.append_to(&mut copy, b"game")?;
    assert!(program.append_to(&mut copy, b"twice").is_err());
    assert_eq!(read(&mut copy)?.unwrap().manifest, b"game");
    copy.rewind()?;
    let mut prefix = [0; 113];
    copy.read_exact(&mut prefix)?;
    assert_eq!(prefix, original);
    drop(copy);
    fs::remove_dir_all(dir)?;
    Ok(())
}

#[test]
fn every_program_and_manifest_byte_is_covered() -> Result<()> {
    let dir = std::env::temp_dir().join(format!("script-package-{}", std::process::id()));
    fs::create_dir_all(&dir)?;
    let exe = dir.join("runner");
    let empty = freeze(None, &dir)?;
    assert!(!empty.has_rules());
    assert!(manifest()?.is_none());
    assert!(embedded_rules().is_err());

    let program = freeze(Some(Path::new("../../scenes/m3_rules")), &dir.join("ts"))?;
    assert!(program.has_rules());
    let mut flips = 0;
    let (mut damaged, mut plain) = (0, 0);
    for seed in 1u32..=20 {
        let mut state = seed;
        let mut next = || {
            state = state.wrapping_mul(1664525).wrapping_add(1013904223);
            (state >> 24) as u8
        };
        let runner: Vec<_> = (0..next() as usize + 1).map(|_| next()).collect();
        let data: Vec<_> = (0..next()).map(|_| next()).collect();
        fs::write(&exe, &runner)?;
        let p = if seed % 4 == 0 { &empty } else { &program };
        p.append(&exe, &data)?;
        let mut image = fs::read(&exe)?;
        assert_eq!(&image[..runner.len()], &runner);
        assert!(p.append(&exe, b"other game").is_err());
        assert_eq!(fs::read(&exe)?, image);
        let game = read(&mut Cursor::new(&image))?.unwrap();
        assert_eq!(game.manifest, data);
        let mut loaded = RuleDir::embedded(Rules::checked(&game.files, &game.bindings)?);
        assert!(loaded.prepare()?.is_none());
        assert!(loaded.sync()?.is_empty());
        if p.has_rules() {
            assert_eq!(loaded.rules().names(), ["drive", "sway"]);
        } else {
            assert!(loaded.rules().names().is_empty());
        }

        // Every possible single-byte location, including both magic strings,
        // sizes and checksum. No truncated copy can load a partial game.
        for i in runner.len()..image.len() {
            let bit = 1 << (next() % 8);
            image[i] ^= bit;
            assert!(
                read(&mut Cursor::new(&image)).is_err(),
                "seed {seed}, byte {i}"
            );
            image[i] ^= bit;
            flips += 1;
            let truncated = read(&mut Cursor::new(&image[..i]));
            assert!(!matches!(truncated, Ok(Some(_))));
            if truncated.is_err() {
                damaged += 1;
            } else {
                // With neither magic suffix left the file resembles a
                // plain authoring engine. No game was loaded in this case.
                plain += 1;
            }
        }
    }
    fs::remove_dir_all(dir)?;
    assert_eq!(damaged + plain, flips);
    println!(
        "20/20 games recovered, {flips} byte flips rejected, {flips} truncations loaded no game ({damaged} errors, {plain} plain engines)"
    );
    Ok(())
}

#[test]
fn inner_layout_is_checked_even_with_a_valid_checksum() -> Result<()> {
    let program = freeze(None, Path::new("unused"))?;
    let mut good = program.bytes;
    field(&mut good, b"")?;
    let rejects = |bytes: &[u8]| {
        let mut image = vec![0];
        image.extend_from_slice(bytes);
        image.extend_from_slice(START);
        image.extend_from_slice(&(bytes.len() as u64).to_le_bytes());
        image.extend_from_slice(&checksum(bytes).to_le_bytes());
        image.extend_from_slice(END);
        assert!(read(&mut Cursor::new(image)).is_err());
    };
    for end in 0..good.len() {
        rejects(&good[..end]);
    }
    for i in [0, ABI.len(), ABI.len() + 4, ABI.len() + 8] {
        let mut bad = good.clone();
        bad[i..i + 4].fill(0xff);
        rejects(&bad);
    }
    good.push(0);
    rejects(&good);
    Ok(())
}
