"""Exercise difficult interrupted starts, original turns and new stick positions.

Build the summit example first. Keep the 276-trial exam separate. This
check uses full body traces. It collects new simultaneous failures and
does not replace the two-process comparisons of the main exam.
"""
from argparse import ArgumentParser
import csv
from math import inf
from pathlib import Path
import sys
import tempfile

STRIDE = Path(__file__).resolve().parents[2] / "round-3/critique/stride"
sys.path.insert(0, str(STRIDE))
import more


def selected():
    with (STRIDE / "extra.tsv").open() as f:
        previous = {r["case"]: r["worst_slide_mm"] for r in csv.DictReader(f, delimiter="\t")}
    for tag, play in more.inputs():
        if tag.startswith("pause-") or float(previous[tag]) > 45:
            yield tag, play
    for group in ["pause", "pad", "hold"]:
        for seed in range(94622, 94642):
            yield f"{group}-{seed}", more.actions(group, seed)


def stage(folder):
    for i, (tag, play) in enumerate(selected()):
        root = folder / tag
        root.mkdir()
        for name in ("game.world", "game.director"):
            (root / name).write_bytes((more.ROOT / "sprint" / name).read_bytes())
        (root / "play.log").write_text("".join(f"{t} 1 {a}\n" for t, a in play))
        release = play[-1][0]
        yield more.Trial("sprint", i, root, release+190, play[0][0], release, [], (0.,0.,0.))


def check(folder, jobs):
    cases = list(stage(folder))
    assert len(cases) == 161
    assert len({c.path.name for c in cases}) == len(cases)
    bad, slips = set(), set()
    for i in range(0, len(cases), jobs):
        batch = cases[i:i+jobs]
        data = more.observe(batch, jobs=jobs)
        for t in batch:
            tag = t.path.name
            rows, stats = data[t.seed]
            worst, tick = inf, 0
            try:
                worst, tick = max(((sum(parts), start) for side in ["left","right"]
                    for start, parts, _ in more.stances(rows, side)
                    if start<=312 and start+len(parts)>=144), default=(0.,0))
                status = more.grade(t, rows, stats)
            except ValueError as ex:
                bad.add(tag)
                status = f"FAIL {ex}"
            if worst > .05:
                slips.add(tag)
            print(tag, round(worst*1000,3), tick, stats['up'], stats['anchor'],
                  stats['trace'], status, flush=True)
    print("balance and stop misses", len(bad), "slides or inverted", len(slips),
          "both checks held", len(cases)-len(bad|slips), "of", len(cases))
    return bool(bad or slips)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--jobs", type=int, default=4, choices=range(1,17))
    with tempfile.TemporaryDirectory(dir="target") as folder:
        sys.exit(check(Path(folder), cli.parse_args().jobs))
