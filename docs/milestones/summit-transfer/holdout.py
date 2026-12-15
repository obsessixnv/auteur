"""One fixed paired Summit holdout with an additional full-episode grip audit."""
import argparse
from contextlib import chdir
import csv
from hashlib import sha256
from io import StringIO
import os
from pathlib import Path
from random import Random
import sys
import tempfile

import repeat
from repeat import HERE, ROOT, fresh

SEED = 0xC70A8B92
POPULATION = (("pause", 30), ("hold", 9), ("pad", 9))
COLUMNS = (*fresh.COLUMNS, "whole_grip", "whole_combined", "max_mm", "max_start",
           "max_end", "max_shoe", "late_grip", "late_mm", "late_start",
           "late_end", "late_shoe", "stance_count", "sliding_stances", "late_slides")
STANDING = ROOT / "docs/milestones/summit-standing/independent.txt"


def generated():
    previous = [tuple(play) for _, play in fresh.more.inputs()]
    previous.extend(tuple(play) for _, play in fresh.selected())
    previous.extend(tuple(fresh.actions(g, n)) for g, _ in POPULATION
                    for start in (91781, 94622) for n in range(start, start + 20))
    previous.extend(tuple(fresh.actions("pause", n)) for n in range(98720, 98740))
    previous.extend(play for _, _, play in fresh.generated())
    for line in STANDING.read_text().splitlines():
        group, n, ticks, stream = line.split(maxsplit=3)
        play = tuple(fresh.actions(group, int(n)))
        assert stream == fresh.controls(play).replace("\n", "|")
        previous.append(play)
    seen = set(previous)
    used = {play[:3] for play in seen if len(play) == 4 and play[1][1] == "-forward"}
    rng = Random(SEED)
    for group, target in POPULATION:
        count = 0
        while count < target:
            seed = rng.randrange(1_000_000, 1_000_000_000)
            play = tuple(fresh.actions(group, seed))
            if play in seen or play[1][0] < play[0][0]:
                continue
            if group == "pause":
                if play[:3] in used:
                    continue
                used.add(play[:3])
            seen.add(play)
            yield group, seed, play
            count += 1


def manifest():
    buf = StringIO()
    write = csv.writer(buf, delimiter="\t", lineterminator="\n")
    write.writerow(("group", "seed", "input lines separated by |", "ticks"))
    for group, seed, play in generated():
        write.writerow((group, seed, fresh.controls(play).strip().replace("\n", "|"),
                        play[-1][0] + 190))
    return buf.getvalue().encode()


def seal():
    files = ("PROTOCOL.md", "inputs.tsv", "holdout.py", "repeat.py", "controller.patch",
             "../summit-standing/independent.txt", "../summit-generalization/seal.sha256")
    def digest(name):
        source = (ROOT / "docs/milestones" / name[3:]) if name.startswith("../") else HERE / name
        return sha256(source.read_bytes()).hexdigest()
    return "".join(f"{digest(name)}  {name}\n" for name in files).encode()


def verify():
    fresh.verify()
    assert manifest() == (HERE / "inputs.tsv").read_bytes()
    assert seal() == (HERE / "seal.sha256").read_bytes()


def episode(t, scored):
    rows, stats = fresh.observe([t], jobs=1)[t.seed]
    assert (stats["hash"], stats["trace"]) == scored[3:5]
    try:
        all_stances = [(sum(parts), start, start + len(parts), side)
                       for side in ("left", "right")
                       for start, parts, _ in fresh.stances(rows, side)]
    except ValueError as exc:
        assert str(exc) == scored[8]
        return (str(exc), "fail", "inf", "-", "-", "-", "invalid", "inf", "-", "-", "-", "-", "-", "-")
    included = [v for v in all_stances if v[1] <= 312 and v[2] >= 144]
    if included:
        assert scored[5] == f"{1000 * max(included)[0]:.6f}"
    late = [v for v in all_stances if v[1] > 312]

    def peak(poses):
        if not poses:
            return ("missing", "inf", "-", "-", "-")
        distance, start, end, side = max(poses)
        return ("pass" if distance <= .05 else "slide",
                f"{1000 * distance:.6f}", start, end, side)
    whole = peak(all_stances)
    after = peak(late)
    passed = scored[12] == "pass" and whole[0] == after[0] == "pass"
    return (whole[0], "pass" if passed else "fail", *whole[1:], *after,
            len(all_stances), sum(s[0] > .05 for s in all_stances),
            sum(s[0] > .05 for s in late))


def run(arm, where):
    verify()
    where.mkdir(parents=True, exist_ok=True)
    if "ENG_TSC" not in os.environ:
        os.environ["ENG_TSC"] = str(next(ROOT.glob("node_modules/@typescript/*/lib/tsc")))
    os.environ["ENG_TSC"] = str(Path(os.environ["ENG_TSC"]).resolve())
    failed = False
    with (where / (arm + ".tsv")).open("x") as f, tempfile.TemporaryDirectory() as work, chdir(work):
        os.environ["TMPDIR"] = work
        boards = fresh.check.stage(True) if arm == "stock" else repeat.stage()
        write = csv.writer(f, delimiter="\t", lineterminator="\n")
        write.writerow(COLUMNS)
        for group, seed, play in generated():
            t = fresh.stage(Path("sample"), group, seed)
            assert (t.path / "play.log").read_text() == fresh.controls(play)
            assert t.ticks == play[-1][0] + 190
            scored = fresh.score(t, group, boards)
            extra = episode(t, scored)
            assert len(scored) + len(extra) == len(COLUMNS)
            write.writerow((*scored, *extra))
            f.flush()
            if extra[1] != "pass":
                failed = True
    verify()
    return int(failed)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("arm", choices=("verify", "stock", "transfer"))
    cli.add_argument("output", nargs="?", type=Path)
    args = cli.parse_args()
    if args.arm == "verify":
        verify()
        print("Verified original protocol, fixtures, new holdout and patches.")
    elif args.output:
        sys.exit(run(args.arm, args.output.resolve()))
    else:
        cli.error("Supply an empty output directory")
