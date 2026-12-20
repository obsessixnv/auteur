"""Build, relocate and replay Topple on each native release runner.

From the repo root, pass the path to eng and a new folder below target.
The game stays in the runner's scratch directory. CI uploads only the
existing eng artifacts.
"""

from hashlib import sha256
import os
from pathlib import Path
from random import Random
import re
import subprocess as sp
import sys
import time

GAME = Path("fixtures/topple")
WORLD = GAME / "game.world"
RULES = GAME / "rules"
TICKS = 400
PLATFORM = "windows" if os.name == "nt" else "linux"
EXE = "game.exe" if os.name == "nt" else "game"
CONTROLS = {
    "strong": ("won 3", "108ea1b9793880f0"),
    "weak": ("lost 0", "79a6363fc40294cd"),
}


def cases():
    for label in ("strong", "weak"):
        yield label, (GAME / f"{label}.log").read_text(encoding="utf-8")
    for seed in range(50001, 50021):
        rng = Random(seed)
        start = rng.randint(4, 33)
        end = rng.randint(66, 94)
        power = rng.randint(103, 134) if seed % 2 else rng.randint(15, 50)
        lift = rng.randint(38, 53) if seed % 2 else rng.randint(2, 20)
        power2 = rng.randint(5, 65)
        lift2 = rng.randint(15, 135)
        yield str(seed), (
            f"{start} 1 +power={power} +lift={lift} +fire\n"
            f"{start+rng.randint(1,8)} 1 -fire -power -lift\n"
            f"{end} 1 +power={power2} +lift={lift2} +fire\n"
            f"{end+rng.randint(1,8)} 1 -fire -power -lift\n"
        )


def run(args, *, cwd=None, env=None, commands=""):
    result = sp.run(args, input=commands, capture_output=True, text=True, timeout=120,
                    cwd=cwd, env=env)
    if result.returncode:
        raise RuntimeError(f"{args} exited {result.returncode}\n{result.stderr}\n{result.stdout}")
    return result.stdout.splitlines()


def read_trace(file):
    rows = file.read_text(encoding="utf-8").splitlines()
    assert len(rows) == TICKS + 1, (file, len(rows))
    for tick, row in enumerate(rows):
        assert re.fullmatch(f"{tick} [0-9a-f]{{16}}", row), (file, tick, row)
    return rows


def outcome(lines):
    results = [line.removeprefix("outcome ") for line in lines if line.startswith("outcome ")]
    assert len(results) == 1, lines
    value = results[0]
    assert re.fullmatch(r"won [3-6]|lost [0-2]", value), value
    return value


def reference(eng, folder, label, log):
    inputs = folder / f"{label}.log"
    inputs.write_text(log, encoding="utf-8")
    hashes = folder / f"{label}.source"
    source = [WORLD, "--rules", RULES, "--inputs", inputs]
    run([eng, "run", *source, "--ticks", str(TICKS), "--hashes", hashes])
    expected = read_trace(hashes)
    final = expected[-1].split()[1]
    status = run([eng, "live", *source], commands=f"step {TICKS}\nquit\n")
    result = outcome(status)
    assert f"ok tick {TICKS} hash {final}" in status, (label, status)
    if label in CONTROLS:
        assert (result, final) == CONTROLS[label], (label, result, final)
    return inputs, expected, result


def build(eng, folder):
    source = folder / "first location"
    run([eng, "build", WORLD, "--rules", RULES, "--target", "native", "--out", source])
    output = folder / "deliver" / PLATFORM
    output.parent.mkdir()
    (source / PLATFORM).rename(output)
    game = output / EXE
    assert game.is_file() and os.access(game, os.X_OK), game
    # A missing key map could pass a headless replay but leave the
    # director unable to play. Topple needs exactly these two data files.
    data = output / "data"
    assets = {data / "world" / "game.world": WORLD, data / "play.keys": GAME / "play.keys"}
    contents = set(output.rglob("*"))
    assert contents == {game, data, data / "world", *assets}, contents
    assert not any(p.is_symlink() for p in contents), contents
    for file, original in assets.items():
        assert file.read_bytes() == original.read_bytes(), file
    return game


def receipt(folder):
    """Fingerprint every byte a player receives, including the native program."""
    rows = []
    for path in folder.rglob("*"):
        assert not path.is_symlink(), path
        if not path.is_dir():
            assert path.is_file(), path
            h = sha256()
            with path.open("rb") as stream:
                while block := stream.read(1024 * 1024):
                    h.update(block)
            rows.append((path.relative_to(folder).as_posix(), h.hexdigest()))
    return sorted(rows)


def verify(eng, folder):
    folder.relative_to(Path("target").resolve())
    folder.mkdir(parents=True)
    records = list(cases())
    assert len(records) == len({log for _, log in records}) == 22
    game = build(eng, folder)
    before_files = receipt(game.parent)
    for name, digest in before_files:
        print(PLATFORM, "file", name, digest, flush=True)
    stream = sha256()
    # No developer tool search path, home directory, installed package
    # hints or launch from the game directory. Keep Windows OS lookup.
    room = folder / "empty room"
    room.mkdir()
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
    env.update(PATH=str(room), TMPDIR=str(room), TEMP=str(room), TMP=str(room), HOME=str(room))
    wins = 0
    finals = set()
    for label, log in records:
        inputs, expected, result = reference(eng, folder, label, log)
        output = folder / f"{label}.portable"
        status = run([game, "--verify", str(TICKS), "--inputs", inputs, "--hashes", output],
                     cwd=room, env=env)
        actual = read_trace(output)
        stream.update((label+"\n"+"\n".join(actual)+"\n").encode("ascii"))
        for tick, (before, after) in enumerate(zip(expected, actual)):
            assert before == after, (label, tick, before, after)
        assert outcome(status) == result, (label, result, status)
        final = actual[-1].split()[1]
        assert final not in finals, (label, "repeated final state", final)
        finals.add(final)
        wins += int(result.startswith("won "))
        print(f"{PLATFORM} {label} {result} {len(actual)} hashes matched through {final}", flush=True)
    assert receipt(game.parent) == before_files, "the game directory changed during play"
    print(PLATFORM, "states", stream.hexdigest())
    assert wins == 12, (wins, "expected 12 wins and 10 losses")
    print(f"{PLATFORM} verified {len(records)} runs, {wins} wins, {len(records)-wins} losses, "
          f"{len(records)*(TICKS+1)} matching states")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    engine, new_folder = sys.argv[1:]
    start = time.monotonic()
    verify(Path(engine).resolve(strict=True), Path(new_folder).resolve())
    print(f"Finished in {time.monotonic()-start:.2f} seconds")
