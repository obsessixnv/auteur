"""Replay 60 additional seated waves near the limits of the bench dimensions."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from random import Random
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import low_bench
import seated
import standing


def starts():
    for i in range(60):
        seed = 8201000 + i
        rng = Random(seed + 10000000)
        if i < 4:
            top = [.440, .468][i // 2]
            back = [.412, .444][i % 2]
        elif i < 24:
            top = rng.uniform(.440, .444)
            back = rng.uniform(.412, .4135)
        elif i < 44:
            top = .440 + .028 * ((i - 24) + rng.random()) / 20
            back = rng.uniform(.412, .413)
        else:
            top = (.440 if i % 2 else .4675) + rng.uniform(0, .0005)
            back = (.412 if i % 4 < 2 else .4435) + rng.uniform(0, .0005)
        req, begin = standing.starting(seed)
        req.update(top=top, back=-back)
        yield seed, req, begin


def run(root):
    root.resolve().relative_to(Path("target").resolve())
    root.mkdir(parents=True)
    cases = []
    for seed, req, begin in starts():
        where = root / f"{seed}-wave"
        stop = begin + standing.KINDS["wave"]
        cues = standing.build.DEFAULT + [(begin, stop, "wave")]
        standing.build.build(where, cues=cues, **req)
        cases.append((where, stop + 180, begin))
    assert len({c[0] for c in cases}) == len(cases) == 60
    lines = "".join(f"{p} {end}\n" for p, end, _ in cases)
    jobs = int(os.environ.get("JOBS", "3"))
    rows = root / "rows.txt"
    with rows.open("w") as out:
        subprocess.run([standing.takes.OBSERVER, standing.takes.RULES],
                       input=lines, stdout=out, check=True, text=True, timeout=420,
                       env={**os.environ, "JOBS": str(jobs)})
    failed = standing.report(cases, rows)
    with ThreadPoolExecutor(jobs) as pool:
        replays = list(pool.map(seated.check, low_bench.observations(cases, rows)))
    print(len(replays), "release replays,", sum(r[1] for r in replays), "states,",
          sum(r[2] for r in replays), "after seeking")
    return failed


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    sys.exit(run(Path(sys.argv[1])))
