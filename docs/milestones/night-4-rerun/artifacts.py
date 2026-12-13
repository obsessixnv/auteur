"""Check both artifacts from each archived run before comparing their Linux binaries.

Under target/night4/e3/hosted/<run> place the untouched GitHub artifact ZIPs and
the lines from the artifacts API in 'list' (id, name, size_in_bytes and digest,
tab-separated). The directory is local to this checkout.
"""
import hashlib
import io
from pathlib import Path
import struct
import tarfile
import zipfile

from states import ROOT, compare

RUNS = {
    "48967345607": {
        "eng-linux-x86_64": "34cec3762353d439c8d6dab3a607d9f78aa7773ff97499cf5a00e72c2b686c96",
        "eng-windows-x86_64": "d37b43ecd8be0d449c2f6a036a6c6e781291258a68aa69972bce7d89f1ca248d",
    },
    "49070337527": {
        "eng-linux-x86_64": "ffb293d34a264c970da069e9b974281c7686308a2d8ab4ceb1ea80b8236c1ea0",
        "eng-windows-x86_64": "6e482cabc3ef0c425b844f9e1e8770662e7f21d617bf7a2f282c26ae2a8d4411",
    },
}


def check_zip(folder, artifact):
    data = (folder / (artifact + ".zip")).read_bytes()
    [(ident, name, size, digest)] = [
        row.split("\t") for row in (folder / "list").read_text().splitlines()
        if row.split("\t")[1] == artifact
    ]
    assert digest == "sha256:" + RUNS[folder.name][artifact]
    assert len(data) == int(size)
    assert "sha256:" + hashlib.sha256(data).hexdigest() == digest
    print(folder.name, ident, name, size, digest, flush=True)
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        [member] = archive.namelist()
        content = archive.read(member)
    if artifact == "eng-linux-x86_64":
        assert member == artifact + ".tar.gz"
        with tarfile.open(fileobj=io.BytesIO(content)) as tar:
            [item] = tar.getmembers()
            assert item.isfile() and item.name == "eng" and item.mode == 0o755
            content = tar.extractfile(item).read()
        assert content[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", content, 18)[0] == 62
    else:
        assert member == "eng.exe" and content.startswith(b"MZ")
        pe = struct.unpack_from("<I", content, 60)[0]
        assert content[pe:pe+6] == b"PE\0\0\x64\x86"
        assert b"XInputGetState" in content and b"xinput1_4.dll" in content.lower()
    print("executable", len(content), hashlib.sha256(content).hexdigest())
    return content


def binaries():
    for run in RUNS:
        folder = ROOT / "target/night4/e3/hosted" / run
        check_zip(folder, "eng-windows-x86_64")
        data = check_zip(folder, "eng-linux-x86_64")
        path = folder / "eng"
        assert not path.is_symlink() and folder.resolve() == folder
        if path.exists():
            assert path.read_bytes() == data
        else:
            with path.open("xb") as stream:
                stream.write(data)
            path.chmod(0o755)
        yield path


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with Python assertions enabled")
    compare(list(binaries()))
