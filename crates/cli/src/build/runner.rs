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

fn architecture(file: &mut fs::File) -> Result<&'static str> {
    let mut head = [0; 64];
    file.read_exact(&mut head)?;
    if head.starts_with(b"\x7fELF\x02\x01")
        && head[18..20] == [62, 0]
        && matches!(u16::from_le_bytes([head[16], head[17]]), 2 | 3)
    {
        return Ok("linux");
    }
    if head.starts_with(b"MZ") {
        let pe = u32::from_le_bytes(head[60..64].try_into().unwrap());
        file.seek(SeekFrom::Start(u64::from(pe)))?;
        let mut signature = [0; 26];
        file.read_exact(&mut signature)?;
        if signature.starts_with(b"PE\0\0\x64\x86") && signature[24..26] == [11, 2] {
            return Ok("windows");
        }
    }
    Err("expected an x86-64 Linux ELF or Windows PE32+ executable".into())
}

fn compatible(path: &Path, os: &str) -> Result<()> {
    let mut exe = fs::File::open(path)?;
    let found = architecture(&mut exe)?;
    if found != os {
        return Err(format!("expected {os} runner, found {found}").into());
    }
    exe.rewind()?;
    let mut buf = vec![0; 1024 * 1024];
    let mut rest = 0;
    loop {
        let n = exe.read(&mut buf[rest..])?;
        if n == 0 {
            break;
        }
        let end = rest + n;
        if buf[..end].windows(ABI.len()).any(|s| s == ABI) {
            return Ok(());
        }
        rest = end.min(ABI.len() - 1);
        buf.copy_within(end - rest..end, 0);
    }
    Err("incompatible eng build, missing the game format marker".into())
}

impl Runner {
    pub fn write(&self, dir: &Path, rules: &Program, manifest: &str) -> Result<()> {
        let path = dir.join(self.file);
        let mut output = fs::File::create_new(&path)?;
        std::io::copy(&mut fs::File::open(&self.path)?, &mut output)?;
        drop(output);
        compatible(&path, self.os).map_err(|e| format!("{}: {e}", self.path.display()))?;
        rules.append(&path, manifest.as_bytes())?;
        #[cfg(unix)]
        if self.os == "linux" {
            use std::os::unix::fs::PermissionsExt;
            fs::set_permissions(&path, fs::Permissions::from_mode(0o755))?;
        }
        Ok(())
    }
}
