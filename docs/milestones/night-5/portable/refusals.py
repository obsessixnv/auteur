"""Linux black-box checks. From the repo root, pass eng and a new folder below target.

Run a real game before and after the damaged copies. A crash, toolchain
failure or an error after the simulation starts cannot count as a refusal.
"""

import os
from pathlib import Path
from random import Random
import subprocess as sp
import sys

TOPPLE = Path("games/topple").resolve()
WORLD = TOPPLE / "game.world"
NATIVE = ("--target", "native")
TIMELINE = "timeline 1\nsubtitle 1 36 start\ntimeline.complete\n"
MISMATCH = "missing, changed or unexpected game data"
LINK = "expected a plain game file or folder"


def run(args, *, expect=None, cwd=None):
    child = sp.run(args, cwd=cwd, stdin=sp.DEVNULL, capture_output=True, text=True, timeout=90)
    if expect is None:
        assert child.returncode == 0, (args, child)
    else:
        assert child.returncode == 1, (args, child)
        assert "eng: " in child.stderr and expect in child.stderr, (args, expect, child)
        assert not any(line.startswith(("built ", "outcome ", "tick "))
                       for line in child.stdout.splitlines()), child
    return child.stdout.splitlines()


def refuse_builds(eng, folder, game):
    stage = folder / "stage"
    stage.mkdir()
    original = stage / "existing"
    original.mkdir()
    sentinel = original / "save.dat"
    sentinel.write_bytes(b"director's saved game\n")
    state = sentinel.stat()

    def reject(label, expected, *args, out=None):
        output = stage / label if out is None else out
        run([eng, "build", WORLD, "--out", output, *args], expect=expected)
        # Includes hidden staging folders and dangling symlinks. A late
        # Windows rejection must not leave the Linux half of a release.
        assert set(stage.rglob("*")) == {original, sentinel}, list(stage.rglob("*"))
        assert sentinel.read_bytes() == b"director's saved game\n"
        now = sentinel.stat()
        assert (now.st_ino, now.st_mtime_ns) == (state.st_ino, state.st_mtime_ns)
        print(f"build {label} refused ({expected}), no partial output")

    reject("occupied", "choose a new output folder", *NATIVE, out=original)
    reject("missing", "missing windows runner", "--target", "both", "--windows", folder / "absent.exe")
    reject("wrong-os", "expected windows runner, found linux", "--target", "both", "--windows", eng)
    with eng.open("rb") as source:
        header = bytearray(source.read(64))
    assert header[:6] == b"\x7fELF\x02\x01" and header[18:20] == b"\x3e\x00"
    header[18:20] = b"\xb7\x00"  # EM_AARCH64
    arm = folder / "arm64"
    arm.write_bytes(header)
    reject("wrong-cpu", "expected an x86-64", *NATIVE, "--linux", arm)
    reject("already-sealed", "already contains a game", *NATIVE, "--linux", game)

    timeline = folder / "broken.timeline"
    timeline.with_suffix(".strings").write_text("start Two shots.\n")
    timeline.write_text(TIMELINE.removesuffix("timeline.complete\n"))
    reject("cut-timeline", "missing `timeline.complete`", *NATIVE, "--timeline", timeline)
    timeline.write_text(TIMELINE.replace("1 36", "36 36"))
    reject("empty-interval", "end tick", *NATIVE, "--timeline", timeline)
    linked = folder / "linked.keys"
    linked.symlink_to(TOPPLE / "play.keys")
    reject("linked-keys", LINK, *NATIVE, "--keys", linked)

    for label, code, error in [
        ("time", "rule('clock', w => w.set('score', Date.now()));", "Date"),
        ("state", "const counter = {n: 0}; rule('score', w => { counter.n++; });", "outside state"),
        ("duplicate", "rule('a', w => {}); rule('a', w => {});", "defined twice"),
    ]:
        rules = folder / (label + ".rules")
        rules.mkdir()
        (rules / "bad.ts").write_text(code)
        run([eng, "run", WORLD, "--rules", rules, "--ticks", "1"], expect=error)
        reject(label, error, *NATIVE, "--rules", rules)


def trial(game, folder, label, error=None, *options):
    hashes = folder / (label + ".hashes")
    trace = folder / (label + ".trace")
    args = [game, "--verify", "400", "--inputs", TOPPLE / "strong.log",
            "--hashes", hashes, "--trace", trace, *options]
    lines = run(args, expect=error, cwd=folder)
    if error is not None:
        assert not os.path.lexists(hashes) and not os.path.lexists(trace), label
        print(f"launch {label} refused ({error}), no hashes or trace")
        return
    states = hashes.read_text().splitlines()
    assert len(states) == 401 and states[-1] == "400 108ea1b9793880f0", states[-3:]
    assert "outcome won 3" in lines and b"2 shots to topple three boxes." in trace.read_bytes(), lines
    print(f"control {label} won 3, 401 states, {states[-1]}")
    return states, trace.read_bytes()


def refuse_launches(game, folder):
    data = game.parent / "data"
    # Change one ASCII digit in a real setting, keeping each file valid.
    # A parser rejecting malformed text would prove less.
    fields = {
        "world/game.world": b"value.goal 3",
        "play.keys": b"space power=110",
        "story/show.timeline": b"subtitle 1",
        "story/show.strings": b"start 2",
    }
    assert {str(p.relative_to(data)) for p in data.rglob("*") if p.is_file()} == set(fields)
    used = set()
    for i, seed in enumerate(range(53001, 53021)):
        filename = list(fields)[i % len(fields)]
        path = data / filename
        original = path.read_bytes()
        field = fields[filename]
        assert original.count(field) == 1
        index = original.index(field) + len(field) - 1
        choices = [n for n in b"123456789" if n != original[index] and (path, n) not in used]
        digit = Random(seed).choice(choices)
        used.add((path, digit))
        changed = bytearray(original)
        changed[index] = digit
        try:
            path.write_bytes(changed)
            trial(game, folder, f"{seed}-{path.name}-digit-{chr(digit)}", MISMATCH)
        finally:
            path.write_bytes(original)
    assert len(used) == 20

    extra = data / "world" / "game.director"
    extra.write_text("# Unlisted companion file\n")
    trial(game, folder, "extra", MISMATCH)
    extra.unlink()
    keys = data / "play.keys"
    saved = keys.rename(folder / "same-keys")
    trial(game, folder, "missing", MISMATCH)
    keys.symlink_to(saved)
    trial(game, folder, "linked-file", LINK)
    keys.unlink()
    saved.rename(keys)
    world = data / "world"
    saved = world.rename(folder / "same-world")
    world.symlink_to(saved, target_is_directory=True)
    trial(game, folder, "linked-folder", LINK)
    world.unlink()
    saved.rename(world)
    trial(game, folder, "change-rules", "unknown option --rules", "--rules", TOPPLE / "rules")

    # Locate a known setting in this game's appended manifest and damage
    # exactly one byte. Never write into the original engine executable.
    with game.open("rb") as src:
        src.seek(-65536, os.SEEK_END)
        start = src.tell()
        offset = start + src.read().rindex(b"auteur 1\nworld world/game.world\n")
    try:
        with game.open("r+b") as dst:
            dst.seek(offset)
            dst.write(b"A")
        trial(game, folder, "manifest", "damaged game program or manifest")
    finally:
        with game.open("r+b") as dst:
            dst.seek(offset)
            dst.write(b"a")


def main(eng, folder):
    assert sys.platform == "linux"
    folder.relative_to(Path("target").resolve())
    folder.mkdir(parents=True)
    os.environ["TMPDIR"] = str(folder)
    track = folder / "intro.timeline"
    track.write_text(TIMELINE)
    track.with_suffix(".strings").write_text("start 2 shots to topple three boxes.\n")
    output = folder / "release"
    run([eng, "build", WORLD, "--rules", TOPPLE / "rules", "--timeline", track,
         *NATIVE, "--out", output])
    game = output / "linux" / "game"
    assert not game.samefile(eng)
    before = trial(game, folder, "before")
    refuse_builds(eng, folder, game)
    refuse_launches(game, folder)
    assert trial(game, folder, "after") == before
    print("20/20 distinct data edits, 6 other launches and 11 builds refused. Both controls matched.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    binary, new_folder = sys.argv[1:]
    main(Path(binary).resolve(strict=True), Path(new_folder).resolve())
