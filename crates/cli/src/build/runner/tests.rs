//! Structural fixtures only. No test asks the OS to run a damaged image.
use super::{ABI, Features, LEVELS_ABI, PLAYER_KEYS_ABI, Result};
use std::io::{Cursor, Read, Seek};

fn compatible(file: &mut (impl Read + Seek), os: &str, levels: bool) -> Result<()> {
    super::compatible(
        file,
        os,
        Features {
            levels,
            numbered_keys: false,
            window_art: false,
        },
    )
}

const MARKER: usize = 0x240;
const CODE: usize = 4096;
const LENGTH: usize = CODE + 512;

fn put(dst: &mut [u8], at: usize, bytes: &[u8]) {
    dst[at..at + bytes.len()].copy_from_slice(bytes);
}

fn elf() -> Vec<u8> {
    // Two PT_LOADs with read-only data before code, like the CI build.
    let mut b = vec![0; LENGTH];
    put(&mut b, 0, b"\x7fELF\x02\x01\x01");
    put(&mut b, 16, &[2, 0, 62, 0, 1, 0, 0, 0]);
    put(&mut b, 24, &0x401010_u64.to_le_bytes());
    put(&mut b, 32, &64_u64.to_le_bytes());
    put(&mut b, 52, &[64, 0, 56, 0, 2, 0]);
    for (p, flags, offset, length, memory) in [
        (64, 4, 0_u64, 4096_u64, 4096_u64),
        (120, 5, 4096, 512, 1024),
    ] {
        b[p] = 1;
        b[p + 4] = flags;
        put(&mut b, p + 8, &offset.to_le_bytes());
        put(&mut b, p + 16, &(0x400000 + offset).to_le_bytes());
        put(&mut b, p + 32, &length.to_le_bytes());
        put(&mut b, p + 40, &memory.to_le_bytes());
        put(&mut b, p + 48, &4096_u64.to_le_bytes());
    }
    put(&mut b, MARKER, ABI);
    b
}

const OPTIONAL: usize = 128 + 24;
const TABLE: usize = OPTIONAL + 240;

fn pe() -> Vec<u8> {
    let mut b = vec![0; LENGTH];
    put(&mut b, 0, b"MZ");
    b[60] = 128;
    put(&mut b, 128, b"PE\0\0\x64\x86\x02\0");
    put(&mut b, 148, &[240, 0, 0x22, 0]);
    put(&mut b, OPTIONAL, &[11, 2]);
    put(&mut b, OPTIONAL + 16, &0x2010_u32.to_le_bytes());
    put(&mut b, OPTIONAL + 24, &0x140000000_u64.to_le_bytes());
    put(&mut b, OPTIONAL + 32, &4096_u32.to_le_bytes());
    put(&mut b, OPTIONAL + 36, &512_u32.to_le_bytes());
    put(&mut b, OPTIONAL + 56, &0x3000_u32.to_le_bytes());
    put(&mut b, OPTIONAL + 60, &512_u32.to_le_bytes());
    b[OPTIONAL + 68] = 3;
    b[OPTIONAL + 108] = 16;
    put(&mut b, TABLE, b".rdata");
    put(&mut b, TABLE + 40, b".text");
    for (p, memory, address, length, offset, flags) in [
        (TABLE, 3584_u32, 4096_u32, 3584_u32, 512_u32, 0x40000040_u32),
        (TABLE + 40, 256, 8192, 512, 4096, 0x60000020),
    ] {
        put(&mut b, p + 8, &memory.to_le_bytes());
        put(&mut b, p + 12, &address.to_le_bytes());
        put(&mut b, p + 16, &length.to_le_bytes());
        put(&mut b, p + 20, &offset.to_le_bytes());
        put(&mut b, p + 36, &flags.to_le_bytes());
    }
    put(&mut b, MARKER, ABI);
    b
}

fn rejects(bytes: &[u8], os: &str, reason: &str) {
    let err = compatible(&mut Cursor::new(bytes), os, false).unwrap_err();
    assert!(
        err.to_string().contains(reason),
        "{os} expected {reason}, got {err}"
    );
}

#[test]
fn only_level_games_need_both_markers_in_the_loaded_image() -> Result<()> {
    for (os, mut image) in [("linux", elf()), ("windows", pe())] {
        compatible(&mut Cursor::new(&image), os, false)?;
        let check = |bytes: &[u8]| compatible(&mut Cursor::new(bytes), os, true);
        let missing = "missing the --levels format marker";
        assert!(check(&image).unwrap_err().to_string().contains(missing));
        let mut older = image.clone();
        older.extend_from_slice(LEVELS_ABI);
        assert!(check(&older).unwrap_err().to_string().contains(missing));
        // A compiler can place the markers in different segments, in either order.
        put(&mut image, CODE + 64, LEVELS_ABI);
        check(&image)?;
        // Even a full copy in the trailer cannot repair one wrong loaded byte.
        for seed in 53101..53121 {
            let mut changed = image.clone();
            changed[CODE + 64 + (seed * 17) % LEVELS_ABI.len()] ^= 1;
            changed.extend_from_slice(LEVELS_ABI);
            compatible(&mut Cursor::new(&changed), os, false)?;
            assert!(check(&changed).unwrap_err().to_string().contains(missing));
        }
        image[MARKER] ^= 1;
        let err = check(&image).unwrap_err();
        assert!(err.to_string().contains("missing the game format marker"));
        put(&mut image, CODE + 128, ABI);
        check(&image)?;
        println!("{os}: 20/20 changed levels markers refused only for level games");
    }
    Ok(())
}

#[test]
fn the_marker_survives_a_cut_but_the_build_must_fail() -> Result<()> {
    for (os, good, what) in [
        ("linux", elf(), "ELF segment"),
        ("windows", pe(), "PE raw section"),
    ] {
        compatible(&mut Cursor::new(&good), os, false)?;
        for seed in 52201..52221 {
            // Odd multiplier gives 20 distinct cuts in the final 512 bytes.
            let cut = CODE + (seed * 137 + 17) % 512;
            assert_eq!(&good[MARKER..MARKER + ABI.len()], ABI);
            rejects(&good[..cut], os, what);
            let mut wrong_entry = good.clone();
            let delta = (seed * 97) % 512;
            if os == "linux" {
                // In the zero-filled end of the executable PT_LOAD.
                put(
                    &mut wrong_entry,
                    24,
                    &(0x401200 + delta as u64).to_le_bytes(),
                );
            } else {
                // Inside the readable data section, outside the code section.
                put(
                    &mut wrong_entry,
                    OPTIONAL + 16,
                    &(0x1000 + delta as u32).to_le_bytes(),
                );
            }
            rejects(&wrong_entry, os, "entry point");
        }
        let mut trailer = good;
        trailer[MARKER] ^= 1;
        trailer.extend_from_slice(ABI);
        rejects(&trailer, os, "missing the game format marker");
        println!(
            "{os}: 20/20 marker-bearing cuts, 20/20 invalid entries and an overlay-only marker refused"
        );
    }
    Ok(())
}

#[test]
fn elf_checks_headers_addresses_and_declared_sections() -> Result<()> {
    let mut image = elf();
    image[124] = 4;
    rejects(&image, "linux", "entry point");
    image[124] = 5;
    put(&mut image, 128, &(u64::MAX - 4095).to_le_bytes());
    rejects(&image, "linux", "ELF segment");
    let mut image = elf();
    put(&mut image, 40, &(LENGTH as u64).to_le_bytes());
    put(&mut image, 58, &[64, 0, 2, 0]);
    rejects(&image, "linux", "section table");
    image.resize(LENGTH + 128, 0);
    image[LENGTH + 64 + 4] = 1;
    put(
        &mut image,
        LENGTH + 64 + 24,
        &((LENGTH + 128) as u64).to_le_bytes(),
    );
    put(&mut image, LENGTH + 64 + 32, &32_u64.to_le_bytes());
    rejects(&image, "linux", "ELF section");
    image[LENGTH + 64 + 4] = 8; // Zero-filled SHT_NOBITS has no file content.
    compatible(&mut Cursor::new(image), "linux", false)
}

#[test]
fn pe_checks_dll_flag_header_sizes_and_section_padding() {
    let mut image = pe();
    image[151] = 0x20;
    rejects(&image, "windows", "x86-64");
    image[151] = 0;
    image[OPTIONAL + 108] = 17;
    rejects(&image, "windows", "optional header");
    image[OPTIONAL + 108] = 16;
    put(&mut image, OPTIONAL + 16, &0x2100_u32.to_le_bytes());
    rejects(&image, "windows", "entry point");
    put(&mut image, TABLE + 40 + 20, &512_u32.to_le_bytes());
    rejects(&image, "windows", "overlapping");
}

#[test]
fn shared_keys_require_a_readable_marker_with_or_without_levels() -> Result<()> {
    for (os, mut image) in [("linux", elf()), ("windows", pe())] {
        let run = |bytes: &[u8], levels| {
            super::compatible(
                &mut Cursor::new(bytes),
                os,
                Features {
                    levels,
                    numbered_keys: true,
                    window_art: false,
                },
            )
        };
        let missing = "missing the numbered keys format marker";
        assert!(
            run(&image, false)
                .unwrap_err()
                .to_string()
                .contains(missing)
        );
        let before = image.clone();
        put(&mut image, CODE + 128, PLAYER_KEYS_ABI);
        run(&image, false)?;
        assert!(
            run(&image, true)
                .unwrap_err()
                .to_string()
                .contains("missing the --levels format marker")
        );
        put(&mut image, CODE + 64, LEVELS_ABI);
        run(&image, true)?;
        for seed in 54101..54121 {
            let mut changed = image.clone();
            changed[CODE + 128 + seed % PLAYER_KEYS_ABI.len()] ^= 1;
            changed.extend_from_slice(PLAYER_KEYS_ABI);
            for levels in [false, true] {
                compatible(&mut Cursor::new(&changed), os, levels)?;
                assert!(
                    run(&changed, levels)
                        .unwrap_err()
                        .to_string()
                        .contains(missing)
                );
            }
        }
        let mut trailer = before;
        trailer.extend_from_slice(PLAYER_KEYS_ABI);
        assert!(
            run(&trailer, false)
                .unwrap_err()
                .to_string()
                .contains(missing)
        );
        println!(
            "{os}: 20/20 changed numbered-keys markers refused, ordinary keys still accepted in both modes"
        );
    }
    Ok(())
}

#[test]
fn a_cover_requires_support_in_the_loaded_runner() -> Result<()> {
    for (os, mut image) in [("linux", elf()), ("windows", pe())] {
        let run = |bytes: &[u8]| {
            super::compatible(
                &mut Cursor::new(bytes),
                os,
                Features {
                    levels: false,
                    numbered_keys: false,
                    window_art: true,
                },
            )
        };
        compatible(&mut Cursor::new(&image), os, false)?;
        image.extend_from_slice(super::WINDOW_ABI);
        assert!(
            run(&image)
                .unwrap_err()
                .to_string()
                .contains("missing the window art format marker")
        );
        put(&mut image, CODE + 64, super::WINDOW_ABI);
        run(&image)?;
    }
    Ok(())
}
