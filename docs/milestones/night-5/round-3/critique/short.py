"""A cut copy of a native runner must not yield an install directory.

Test the Linux builder against the same 20 lengths as the critic. Inspect
only the build result. Never start a partial file.
"""
from pathlib import Path
from random import Random
import subprocess as sp
import sys
import tempfile


def check(eng, source, root):
    game = root / "install"
    marker = b"AUTEUR|sealed-rules|"
    with source.open("rb") as stream:
        buffer = stream.read(28_000_000)
    assert len(buffer) == 28_000_000
    short = root / "partial"
    for seed in range(52201,52221):
        cut = Random(seed).randint(18_000_000,28_000_000)
        assert marker in buffer[:cut]
        short.write_bytes(buffer[:cut])
        result = sp.run([eng,"build","games/topple/game.world","--target","native",
                         "--linux",short,"--out",game],timeout=45,text=True,capture_output=True)
        assert result.returncode and not game.exists(), (seed,result.stdout)
        assert "ELF" in result.stderr, result.stderr
        print(seed,cut,"refused",result.stderr.strip().split(": ")[-1])
    print("20/20 marker-bearing cuts refused. No output folders.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with tempfile.TemporaryDirectory(dir="target") as folder:
        check(Path(sys.argv[1]), Path(sys.argv[2]), Path(folder))
