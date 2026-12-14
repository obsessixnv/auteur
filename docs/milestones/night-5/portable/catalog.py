"""Replay 12 complete games and eight different asset and story workloads.

Run from the root with a matching pair of native eng binaries in one folder.
--native does just the Linux half. Both modes keep the deliverables.
"""
import argparse
from hashlib import sha256
import os
from pathlib import Path
from random import Random
import subprocess as sp


GAMES = {
    "chase": ("win", 420), "crossfade": ("solve", 260),
    "echo": ("perfect", 420), "grid": ("solve", 400),
    "hoist": ("duet", 450), "menu": ("pointer", 150),
    "piggy": ("final", 2160), "sift": ("harvest", 480),
    "skywire": ("duet", 1080), "sundae": ("final", 2010),
    "topple": ("strong", 400), "tub": ("final", 2100),
}


def catalog():
    for name, (log, ticks) in GAMES.items():
        folder = Path("games", name)
        yield name, folder / "game.world", folder / "rules", folder / f"{log}.log", ticks, []
    base = Path("scenes")
    for game in ["materials", "models"]:
        yield game, base / f"{game}.world", None, None, 100, []
    yield "effects", base/"effects/drop.world", base/"effects/rules", base/"effects/both.log", 180, []
    yield "enamel", base/"enamel/show.world", base/"enamel/rules", None, 150, []
    for name, take, ticks in [("post", "intro", 654), ("signal", "show", 755), ("porter", None, 1050)]:
        here = base/"body"/name
        extra = ["--timeline", here/f"{take}.timeline"] if take else []
        yield name, here/"game.world", here/"rules", None if take else here/"play.log", ticks, extra
    port = base/"look/crossing/dispatch"
    yield ("dispatch", port.with_suffix(".world"), port/"rules", port/"pasture.log", 1020,
           ["--dialogue", port/"dispatch.dialogue", "--strings", port/"cs.strings"])


def digest(path):
    return sha256(path.read_bytes()).digest()


def inventory(path):
    return {p.relative_to(path): digest(p) for p in path.rglob("*") if p.is_file()}


def game_bytes(runner, game):
    """Compare every native byte, then return the whole overlay after it."""
    with runner.open("rb") as src, game.open("rb") as exe:
        while block := src.read(1048576):
            assert exe.read(len(block)) == block, game
        extra = exe.read()
    assert extra.startswith(b"AUTEUR|sealed-rules|") and extra.endswith(b"Auteur/EndRules!")
    return extra


def run(cmd, **opts):
    result = sp.run(cmd, text=True, capture_output=True, timeout=180, **opts)
    if result.returncode:
        raise ValueError(cmd, result.stdout[-800:], result.stderr[-800:])
    return result.stdout.splitlines()


def check(eng, folder, native):
    folder.relative_to(Path("target").resolve())
    folder.mkdir(parents=True)
    room = folder / "test" / "empty room"
    room.mkdir(parents=True)
    exe = eng.with_name("eng.exe")
    if not native:
        assert exe.is_file(), exe
    for runner in [eng] if native else [eng, exe]:
        print("runner", runner.name, digest(runner).hex(), flush=True)
    seen = set()
    states = 0
    for i, (name, world, rules, inputs, last, story) in enumerate(catalog()):
        seed = 79401 + i
        stop = last + Random(seed).randint(1, 26)
        src = [world] + (["--rules", rules] if rules else []) + story
        log = ["--inputs", inputs.resolve()] if inputs else []
        title = folder / name
        cmd = [eng, "build", *src, "--out", title]
        run(cmd + (["--target", "native"] if native else []))
        linux = title / "linux"
        files = inventory(linux / "data")
        code = game_bytes(eng, linux / "game")
        if not native:
            win = title / "windows"
            assert inventory(win / "data") == files
            assert game_bytes(exe, win / "game.exe") == code
        before = room.parent / (name + ".author")
        after = room.parent / (name + ".game")
        run([eng, "run", *src, *log, "--ticks", str(stop), "--hashes", before])
        actual = run([linux / "game", "--verify", str(stop), *log, "--hashes", after],
                     cwd=room, env=dict(PATH=str(room), TMPDIR=str(room), HOME=str(room)))
        rows = before.read_text().splitlines()
        assert len(rows) == stop+1 and rows[-1].startswith(str(stop)+" ")
        assert before.read_bytes() == after.read_bytes(), name
        result = [s for s in actual if s.startswith("outcome ")]
        if name in GAMES:
            assert len(result) == 1, (name, actual[-5:])
        seen.add(digest(after))
        states += len(rows)
        print(seed, name, len(files), "files", len(code), "embedded bytes",
              "tick", rows[-1], *result, sha256(code).hexdigest(), flush=True)
    assert len(seen) == 20
    print(len(seen), "Linux games matched", states, "states.",
          "Linux only." if native else "All 20 pairs matched in data and embedded code.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("eng", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--native", action="store_true")
    args = cli.parse_args()
    check(args.eng.resolve(strict=True), args.output.resolve(), args.native)
