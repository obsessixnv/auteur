"""Repeat the critic's new low-bench waves in addition to the original 60 cases."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import csv
from itertools import count, groupby, islice
import os
from pathlib import Path
import subprocess
import sys

import seated
import standing


def starts():
    for seed in count(98451):
        req, begin = standing.starting(seed)
        if req["top"] <= .441 and req["back"] >= -.418:
            yield seed, req, begin


def make(root, group):
    duration = standing.KINDS["wave"]
    for seed, req, begin in islice(starts(), group * 20, (group + 1) * 20):
        where = root / f"{seed}-wave"
        stop = begin + duration
        cues = standing.build.DEFAULT + [(begin, stop, "wave")]
        standing.build.build(where, cues=cues, **req)
        yield where, stop + 180, begin


def observations(cases, file):
    with file.open() as f:
        groups = groupby(csv.DictReader(f, delimiter=" "), key=lambda r: int(r["id"]))
        for i, ((where, end, begin), (j, group)) in enumerate(zip(cases, groups, strict=True)):
            rows = list(group)
            assert i == j and len(rows) == end + 1
            impulses = [(float(r[f"impulse{k}"]), int(r["t"]), k)
                        for r in rows[755:] for k in (20, 22, 30, 32)]
            low, tick, part = min(impulses)
            misses = [(t, k) for impulse, t, k in impulses if impulse <= 0]
            print(where.name, "lowest impulse", low, "at", tick, "on", part,
                  "misses", misses, flush=True)
            observed = [r["t"] + " " + r["hash"] for r in rows]
            yield where, observed, [0, begin + 61]


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--group", type=int, default=0,
                        help="Zero repeats the critic's cases. Later groups use the next 20.")
    opt = parser.parse_args()
    root = opt.folder
    root.resolve().relative_to(Path("target").resolve())
    root.mkdir(parents=True)
    cases = list(make(root, opt.group))
    assert len({c[0] for c in cases}) == len(cases) == 20
    lines = "".join(f"{p} {end}\n" for p, end, _ in cases)
    jobs = int(os.environ.get("JOBS", "3"))
    rows = root / "rows.txt"
    with rows.open("w") as out:
        subprocess.run([standing.takes.OBSERVER, standing.takes.RULES],
                       input=lines, stdout=out, check=True, text=True, timeout=420,
                       env={**os.environ, "JOBS": str(jobs)})
    failed = standing.report(cases, rows)
    with ThreadPoolExecutor(jobs) as pool:
        replays = list(pool.map(seated.check, observations(cases, rows)))
    print(len(replays), "release replays,", sum(r[1] for r in replays), "states,",
          sum(r[2] for r in replays), "after seeking")
    return failed


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    sys.exit(main())
