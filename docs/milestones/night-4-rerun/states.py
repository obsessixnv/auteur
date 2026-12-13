"""Compare two engine binaries on the same recorded inputs at every tick.

Build the binaries from night/3 and the current branch independently.
Generate the scale and walking fixtures in this checkout first with
cargo test --workspace --locked --test scale --test walk.
From the root run this script with two executable paths, older first.
"""
from pathlib import Path
import re
import runpy
import subprocess as sp
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[3]
DOCS = ROOT / "docs/milestones"


def published():
    expected = {}
    for family in ["performance", "games-performance", "scale", "walk"]:
        lines = (DOCS / f"night-3-{family}.txt").read_text().splitlines()
        for i, line in enumerate(lines):
            if line.startswith("simulation "):
                assert lines[i-1].startswith("$ target/debug/eng profile ")
                name = lines[i-2]
                expected["keyboard" if name == "menu" else name] = line.split()[-1]
    assert len(expected) == 21
    expected.update(menu="9d4b4939f74fe262", stand="563c927f1f21bc6a")
    return expected


def fixtures(directory):
    cases = runpy.run_path(str(DOCS / "night-3-perf.py"))["CASES"]
    for size in (500, 2000, 5000):
        cases[str(size)] = (f"target/scale/{size}.scene", 600, None, None)
    cases["walk"] = ("target/walk/walk.world", 1260, None, "scenes/walk/rules")
    # The original performance log predates the pointer menu.
    for rel in ("game.world", "rules/menu.ts", "set.log"):
        file = directory / rel
        file.parent.mkdir(exist_ok=True, parents=True)
        file.write_bytes(sp.check_output(["git", "show", "4657f2a:games/menu/" + rel], cwd=ROOT))
    cases["keyboard"] = (directory / "game.world", 300, directory / "set.log", directory / "rules")
    return cases


def run(binary, world, ticks, inputs, rules, dest):
    command = [binary, "run", world, "--ticks", str(ticks), "--hashes", dest]
    if inputs:
        command.extend(["--inputs", inputs])
    if rules:
        command.extend(["--rules", rules])
    sp.run(command, cwd=ROOT, timeout=300, check=True, stdout=sp.DEVNULL)
    rows = [line.split() for line in dest.read_text().splitlines()]
    assert len(rows) == ticks + 1
    assert all(t == str(i) and re.fullmatch("[a-f0-9]{16}", h) for i, (t, h) in enumerate(rows))
    return [h for _, h in rows]


def compare(binaries):
    if not __debug__ or len(binaries) != 2:
        raise SystemExit("Supply two binaries with Python assertions enabled")
    a, b = [Path(p).resolve(strict=True) for p in binaries]
    assert not a.samefile(b)
    expected = published()
    errors = comparisons = 0
    with tempfile.TemporaryDirectory(dir=ROOT / "target") as tmp:
        folder = Path(tmp)
        games = fixtures(folder / "keyboard")
        assert set(games) == set(expected) | {"recipes"}
        for game, args in games.items():
            first = run(a, *args, folder / (game + "-first.txt"))
            second = run(b, *args, folder / (game + "-second.txt"))
            mismatches = [i for i, pair in enumerate(zip(first, second)) if pair[0] != pair[1]]
            bad_end = game in expected and first[-1] != expected[game]
            comparisons += len(first)
            print(f"{game:10} {len(first):4} states  {first[-1]}  {second[-1]}",
                  "published " + expected.get(game, "no final hash"), flush=True)
            if mismatches or bad_end:
                errors += 1
                print("  disagreement at ticks", mismatches[:8], "published value differs", bad_end)
    print(len(games), "cases", comparisons, "pairs of states", errors, "disagreements")
    assert not errors


if __name__ == "__main__":
    compare(sys.argv[1:])
