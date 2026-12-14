"""Compare every standing.py observation to the game and seek into each seated wave."""
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "round-4/critique"))
from standing import KINDS, SEEDS, starting, takes


def recordings(folder):
    expected = [(seed, kind) for seed in SEEDS for kind in KINDS]
    with (folder / "rows.txt").open() as source:
        assert next(source).startswith("id t hash ")
        groups = groupby(source, key=lambda row: int(row.split(" ", 1)[0]))
        for (index, group), (seed, kind) in zip(groups, expected, strict=True):
            where = folder / f"{seed}-{kind}"
            assert index == (seed - SEEDS.start) * len(KINDS) + list(KINDS).index(kind)
            start = starting(seed)[1]
            rows = [" ".join(line.split(" ", 3)[1:3]) for line in group]
            assert len(rows) == start + KINDS[kind] + 181, where
            yield where, rows, [0, start + 61] if kind == "wave" else [0]


def check(case):
    where, observed, seeks = case
    for first in seeks:
        hashes = where / f"replay-{first}.hash"
        command = [
            takes.ENG, "run", where / "game.world", "--rules", takes.RULES,
            "--timeline", where / "show.timeline", "--inputs", where / "play.log",
            "--ticks", str(len(observed) - first - 1), "--from", str(first),
            "--hashes", hashes,
        ]
        subprocess.run(command, capture_output=True, text=True, timeout=140, check=True)
        assert hashes.read_text().splitlines() == observed[first:], (where, first)
    return where.name, len(observed), sum(len(observed) - start for start in seeks[1:])


def main(folder):
    folder.resolve().relative_to(Path("target").resolve())
    with ThreadPoolExecutor(max_workers=int(os.environ.get("JOBS", "2"))) as pool:
        results = list(pool.map(check, recordings(folder)))
    for name, states, resumed in results:
        print(name, states, resumed)
    print(len(results), "replays,", sum(n for _, n, _ in results), "exact states,",
          sum(n for _, _, n in results), "more after seeking into the wave")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main(Path(sys.argv[1]))
