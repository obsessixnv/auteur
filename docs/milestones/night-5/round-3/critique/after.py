"""Keep the simulation running after Signal's last directed pose.

From the repo root, pass an unused folder below target. The test reuses
the exact 40 actor starts and all cues from the two Signal checks.
"""
from concurrent.futures import ThreadPoolExecutor
import csv
from itertools import groupby
import os
from pathlib import Path
import subprocess as sp
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "signal"))
import takes
from score import seated, matching

SEEDS = [*range(53761, 53781), *range(85031, 85051)]
TAIL = 180


def prepare(root):
    for seed in SEEDS:
        path = root / str(seed) / "actor"
        cues, start, pitch, dip, _ = takes.script(seed)
        takes.build(path, cues=cues, clips=takes.gestures(pitch, dip), **start)
        yield path, cues[-1][1] + TAIL


def measure(cases, file):
    commands = "".join(f"{path} {end}\n" for path, end in cases)
    with ThreadPoolExecutor(2) as pool, file.open("w") as out:
        replay = [pool.submit(takes.playback, path, ticks) for path, ticks in cases]
        sp.run([takes.OBSERVER, takes.RULES], input=commands, text=True, stdout=out,
               env=dict(os.environ, JOBS=os.getenv("JOBS", "3")), check=True, timeout=360)
        for job in replay:
            job.result()


def supported(rows):
    contacts = (22, 32, 20, 30)
    loads = [sum(r[f"impulse{n}"] for r in rows) for n in contacts]
    return (len(rows) == 60 and min(loads[:2]) > 10 and min(loads[2:]) > 100
            and abs(sum(loads)-70*9.81) < 15)


def check(cases, file):
    errors = []
    seek = count = 0
    with file.open() as stream:
        groups = groupby(csv.DictReader(stream, delimiter=" "), lambda row: int(row["id"]))
        for index, (seed, (folder, last)) in enumerate(zip(SEEDS, cases, strict=True)):
            group, raw = next(groups)
            rows = [{k: v if k == "hash" else float(v) for k, v in row.items()} for row in raw]
            assert group == index and len(rows) == last+1
            cue = takes.script(seed)[0][-1]
            first, end, _ = cue
            assert end == last - TAIL
            count += len(rows)
            seek += matching(folder, rows)
            tail = rows[end+1:]
            height = rows[first]["b12y"]
            bad = [int(r["t"]) for r in rows[end-59:] if not seated(r, height)]
            lost = [int(r["t"]) for r in tail if r["b10y"] < .5]
            load = sum(supported(tail[i:i+60]) for i in range(TAIL-59))
            motors = all(r["t"] == i and r["goals"] == (12 if i else 0)
                         and 0 <= r["joint"] <= r["tolerance"] <= .01
                         and 0 <= r["torque"] <= 1 and 0 <= r["anchor"] <= .005
                         for i, r in enumerate(rows))
            ok = not bad and not lost and load == TAIL-59 and motors
            if not ok:
                errors.append(seed)
            print(seed, "end", end, "first unsupported", next(iter(bad), "-"),
                  "chest below 0.5 m", next(iter(lost), "-"),
                  "chest range", *(round(f(r["b10y"] for r in tail), 5) for f in (min, max)),
                  "load windows", load, "motors", motors, "pass" if ok else "FAIL", flush=True)
        assert next(groups, None) is None
    print(len(SEEDS)-len(errors), "of", len(SEEDS), "remained seated for", TAIL,
          "extra ticks,", count, "states and", seek, "states from seek matched", flush=True)
    assert not errors, errors


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    root = Path(sys.argv[1])
    root.resolve().relative_to(Path("target").resolve())
    root.mkdir(parents=True)
    cases = list(prepare(root))
    file = root / "contact.csv"
    measure(cases, file)
    check(cases, file)
