//! Both outputs use the author's checked program. Native machine code
//! comes from two engines built at the same revision, never a download.
use super::Args;
use kernel::Result;
use script::package::{ABI, Program};
use std::{
    fs,
    io::{Read, Seek, SeekFrom},
    path::{Path, PathBuf},
};

// Older runners can read the same sealed rules but do not understand
// the levels setting. Keep single-world games compatible with them.
const LEVELS_ABI: &[u8] = b"AUTEUR|portable-levels|v1";
const PLAYER_KEYS_ABI: &[u8] = b"AUTEUR|player-key-bindings|v1";
const WINDOW_ABI: &[u8] = b"AUTEUR|opening-window|v1";

pub(super) struct Features {
    pub levels: bool,
    pub numbered_keys: bool,
    pub window_art: bool,
}

pub(super) struct Runner {
    pub os: &'static str,
    path: PathBuf,
    file: &'static str,
}

pub(super) fn select(args: &Args) -> Result<Vec<Runner>> {
    let host = std::env::consts::OS;
    let these = &["linux", "windows"];
    let targets: &[&'static str] = match args.opt("target").unwrap_or("both") {
        "both" => these,
        "native" if these.contains(&host) => std::slice::from_ref(&host),
        "native" => return Err("native game builds use Linux or Windows x86-64".into()),
        _ => return Err("--target expects both or native".into()),
    };
    let here = std::env::current_exe()?;
    let mut list = Vec::new();
    for os in ["linux", "windows"] {
        if !targets.contains(&os) {
            if args.opt(os).is_some() {
                return Err(format!("--{os} does not match --target native").into());
            }
            continue;
        }
        let peer = if os == "windows" { "eng.exe" } else { "eng" };
        let path = match args.opt(os) {
            Some(p) => PathBuf::from(p),
            None if os == host => here.clone(),
            None => here.with_file_name(peer),
        };
        if !path.is_file() {
            return Err(format!("missing {os} runner. Give --{os} <path-to-{peer}> from the matching engine build, or use --target native").into());
        }
        list.push(Runner {
            os,
            path,
            file: if os == "windows" { "game.exe" } else { "game" },
        });
    }
    Ok(list)
}

// Read fixed-size fields only from complete records. All variable ranges
// come from the file and must fit before we add, seek, or scan them.
type Regions = Vec<std::ops::Range<u64>>;
const FORMAT: &str = "expected an x86-64 Linux ELF or Windows PE32+ executable";

fn record<const N: usize>(file: &mut (impl Read + Seek), at: u64) -> Result<[u8; N]> {
    file.seek(SeekFrom::Start(at))?;
    let mut bytes = [0; N];
    file.read_exact(&mut bytes)?;
    Ok(bytes)
}

fn word(bytes: &[u8], at: usize) -> u64 {
    u16::from_le_bytes(bytes[at..at + 2].try_into().unwrap()).into()
}

fn dword(bytes: &[u8], at: usize) -> u64 {
    u32::from_le_bytes(bytes[at..at + 4].try_into().unwrap()).into()
}

fn quad(bytes: &[u8], at: usize) -> u64 {
    u64::from_le_bytes(bytes[at..at + 8].try_into().unwrap())
}

fn fits(offset: u64, size: u64, limit: u64, what: &str) -> Result<()> {
    if offset > limit || size > limit - offset {
        return Err(
            format!("truncated or invalid {what} at {offset}, size {size}, limit {limit}").into(),
        );
    }
    Ok(())
}

fn elf(file: &mut (impl Read + Seek), size: u64, h: &[u8; 64]) -> Result<Regions> {
    if !h.starts_with(b"\x7fELF\x02\x01\x01")
        || !matches!(h[7], 0 | 3)
        || !matches!(word(h, 16), 2 | 3)
        || word(h, 18) != 62
        || dword(h, 20) != 1
        || word(h, 52) != 64
        || word(h, 54) != 56
    {
        return Err(FORMAT.into());
    }
    let entry = quad(h, 24);
    let table = quad(h, 32);
    let count = word(h, 56);
    if table < 64 || count == 0 || count * 56 > 65536 {
        return Err("invalid ELF program header table".into());
    }
    fits(table, count * 56, size, "ELF program header table")?;
    let mut regions = Vec::new();
    let mut executable = false;
    let mut prior_end = 0;
    let mut prior_file_end = 0;
    for i in 0..count {
        let p = record::<56>(file, table + 56 * i)?;
        let kind = dword(&p, 0);
        let flags = dword(&p, 4);
        let offset = quad(&p, 8);
        let base = quad(&p, 16);
        let bytes = quad(&p, 32);
        let memory = quad(&p, 40);
        let align = quad(&p, 48);
        if kind != 0 && bytes > 0 {
            fits(offset, bytes, size, "ELF segment")?;
        }
        if kind != 1 {
            // PT_LOAD
            continue;
        }
        if bytes > memory
            || base < prior_end
            || base % 4096 != offset % 4096
            || (bytes > 0 && offset < prior_file_end)
            || (align > 1 && (!align.is_power_of_two() || base % align != offset % align))
        {
            return Err("invalid ELF load segment".into());
        }
        prior_end = base
            .checked_add(memory)
            .ok_or("overflow in ELF load address")?;
        if bytes == 0 {
            continue;
        }
        prior_file_end = offset + bytes;
        let headers = table + 56 * count;
        if flags & 1 != 0 && entry != 0 && (base..base + bytes).contains(&entry) {
            executable = offset + (entry - base) >= headers;
        }
        if flags & 4 != 0 && prior_file_end > headers {
            // PF_R
            regions.push(offset.max(headers)..prior_file_end);
        }
    }
    if !executable {
        return Err("ELF entry point is outside file-backed executable code".into());
    }

    // Stripped images may omit the section table. If present, require
    // every declared section except SHT_NULL and zero-filled SHT_NOBITS.
    let sections = quad(h, 40);
    let count = word(h, 60);
    let strings = word(h, 62);
    if sections == 0 && count == 0 && strings == 0 {
        return Ok(regions);
    }
    if sections < 64 || word(h, 58) != 64 || strings >= count {
        return Err("invalid ELF section table".into());
    }
    fits(sections, count * 64, size, "ELF section table")?;
    for i in 0..count {
        let section = record::<64>(file, sections + i * 64)?;
        if !matches!(dword(&section, 4), 0 | 8) {
            fits(quad(&section, 24), quad(&section, 32), size, "ELF section")?;
        }
    }
    Ok(regions)
}

fn pe(file: &mut (impl Read + Seek), size: u64, at: u64) -> Result<Regions> {
    fits(at, 24, size, "PE signature and COFF header")?;
    let coff = record::<24>(file, at)?;
    let count = word(&coff, 6);
    let optional = word(&coff, 20);
    let flags = word(&coff, 22);
    // Require an AMD64 executable image. A DLL can have an entry too.
    if at < 64
        || !coff.starts_with(b"PE\0\0\x64\x86")
        || !(1..=96).contains(&count)
        || optional < 112
        || flags & 0x2102 != 2
    {
        return Err(FORMAT.into());
    }
    let table = at + 24 + optional;
    fits(table, count * 40, size, "PE section table")?;
    let h = record::<112>(file, at + 24)?;
    let entry = dword(&h, 16);
    let page = dword(&h, 32);
    let block = dword(&h, 36);
    let image = dword(&h, 56);
    let headers = dword(&h, 60);
    if word(&h, 0) != 0x20b
        || !matches!(word(&h, 68), 2 | 3)
        || 112 + 8 * dword(&h, 108) > optional
        || !page.is_power_of_two()
        || !block.is_power_of_two()
        || !(512..=65536).contains(&block)
        || page < block
        || (page < 4096 && page != block)
        || !image.is_multiple_of(page)
        || !headers.is_multiple_of(block)
        || headers < table + count * 40
        || headers > size
    {
        return Err("invalid PE32+ optional header or image alignment".into());
    }

    let mut regions = Vec::new();
    let mut executable = false;
    let mut prior_end = headers;
    let mut prior_file_end = headers;
    for i in 0..count {
        let s = record::<40>(file, table + i * 40)?;
        let memory = dword(&s, 8);
        let base = dword(&s, 12);
        let bytes = dword(&s, 16);
        let offset = dword(&s, 20);
        let flags = dword(&s, 36);
        if base < prior_end || !base.is_multiple_of(page) {
            return Err("overlapping or unaligned PE section".into());
        }
        prior_end = base + memory.max(bytes);
        fits(base, memory.max(bytes), image, "PE virtual section")?;
        if bytes == 0 {
            continue;
        }
        if offset < prior_file_end || !offset.is_multiple_of(block) || !bytes.is_multiple_of(block)
        {
            return Err("overlapping or unaligned PE file section".into());
        }
        fits(offset, bytes, size, "PE raw section")?;
        prior_file_end = offset + bytes;
        // An entry in raw file padding or in virtual zero-fill cannot run.
        let backed = bytes.min(memory);
        if flags & 0x20000020 == 0x20000020 && (base..base + backed).contains(&entry) {
            executable = true;
        }
        if flags & 0x40000000 != 0 {
            // IMAGE_SCN_MEM_READ
            regions.push(offset..offset + backed);
        }
    }
    if !executable {
        return Err("PE entry point is outside file-backed executable code".into());
    }
    Ok(regions)
}

fn compatible(file: &mut (impl Read + Seek), os: &str, features: Features) -> Result<()> {
    let size = file.seek(SeekFrom::End(0))?;
    fits(0, 64, size, "runner header")?;
    let head = record::<64>(file, 0)?;
    let (found, regions) = if head.starts_with(b"\x7fELF") {
        ("linux", elf(file, size, &head)?)
    } else if head.starts_with(b"MZ") {
        ("windows", pe(file, size, dword(&head, 60))?)
    } else {
        return Err(FORMAT.into());
    };
    if found != os {
        return Err(format!("expected {os} runner, found {found}").into());
    }

    // A marker can survive truncation, or appear in an unrelated trailer.
    // Only search loaded bytes and only after checking the whole image.
    // Keep each advertised marker contiguous in the optimised runner.
    let mut missing = vec![(ABI, "game")];
    if features.levels {
        missing.push((std::hint::black_box(LEVELS_ABI), "--levels"));
    }
    if features.numbered_keys {
        missing.push((std::hint::black_box(PLAYER_KEYS_ABI), "numbered keys"));
    }
    if features.window_art {
        missing.push((std::hint::black_box(WINDOW_ABI), "window art"));
    }
    let overlap = missing
        .iter()
        .map(|(marker, _)| marker.len())
        .max()
        .unwrap()
        - 1;
    let mut buf = vec![0; 1024 * 1024];
    for region in regions {
        file.seek(SeekFrom::Start(region.start))?;
        let mut loaded = file.by_ref().take(region.end - region.start);
        let mut rest = 0;
        loop {
            let n = loaded.read(&mut buf[rest..])?;
            if n == 0 {
                break;
            }
            let end = rest + n;
            missing.retain(|(marker, _)| {
                !buf[..end]
                    .windows(marker.len())
                    .any(|bytes| bytes == *marker)
            });
            if missing.is_empty() {
                return Ok(());
            }
            rest = end.min(overlap);
            buf.copy_within(end - rest..end, 0);
        }
    }
    Err(format!(
        "incompatible eng build, missing the {} format marker",
        missing[0].1
    )
    .into())
}

impl Runner {
    pub fn write(
        &self,
        dir: &Path,
        rules: &Program,
        manifest: &str,
        features: Features,
    ) -> Result<()> {
        let path = dir.join(self.file);
        let mut output = fs::File::create_new(&path)?;
        std::io::copy(&mut fs::File::open(&self.path)?, &mut output)?;
        compatible(&mut output, self.os, features)
            .map_err(|e| format!("{}: {e}", self.path.display()))?;
        rules.append_to(&mut output, manifest.as_bytes())?;
        #[cfg(unix)]
        if self.os == "linux" {
            use std::os::unix::fs::PermissionsExt;
            output.set_permissions(fs::Permissions::from_mode(0o755))?;
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests;
