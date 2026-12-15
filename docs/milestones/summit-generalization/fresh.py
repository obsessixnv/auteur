"""One-shot paired Sprint generalization test. Run from the repository root."""
import argparse
from contextlib import chdir
import csv
from hashlib import sha256
from io import StringIO
import os
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd()
NIGHT = ROOT / "docs/milestones/night-5"
BALANCE = ROOT / "docs/milestones/summit-balance"
sys.dont_write_bytecode = True
sys.path.insert(0, str(BALANCE))
import check

from courses import demand, observe, replay
from interruptions import actions, grade, stage
from plant import stances
from starts import more, selected

FAMILIES = (("pause", 164291, 48), ("hold", 165291, 16), ("pad", 166291, 16))
ARMS = ("original", "candidate")
FILES = ("fresh.py", "PROTOCOL.md", "inputs.tsv")
COLUMNS = ("group", "seed", "ticks", "final", "trace", "grip_mm", "start", "side",
           "grip", "balance", "movement", "sprint", "combined", "up", "height",
           "anchor", "torque", "x", "z")


def generated():
    previous = [tuple(play) for _, play in more.inputs()]
    previous.extend(tuple(play) for _, play in selected())
    previous.extend(tuple(actions(group, n)) for group, _, _ in FAMILIES
                    for start in (91781, 94622) for n in range(start, start + 20))
    previous.extend(tuple(actions("pause", n)) for n in range(98720, 98740))
    seen = set(previous)
    used = {play[:3] for play in previous if len(play) == 4 and play[1][1] == "-forward"}
    for group, start, target in FAMILIES:
        count = 0
        for n in range(start, start + 1000):
            play = tuple(actions(group, n))
            if play in seen or play[1][0] < play[0][0]:
                continue
            if group == "pause":
                if play[:3] in used:
                    continue
                used.add(play[:3])
            seen.add(play)
            yield group, n, play
            count += 1
            if count == target:
                break
        demand(count == target, "sampling exhausted")


def controls(play):
    return "".join(f"{tick} 1 {action}\n" for tick, action in play)


def manifest():
    text = StringIO()
    write = csv.writer(text, delimiter="\t", lineterminator="\n")
    write.writerow(("group", "seed", "input lines separated by |", "ticks"))
    for family, n, play in generated():
        write.writerow((family, n, "|".join(controls(play).splitlines()), play[-1][0] + 190))
    return text.getvalue().encode()


def seal():
    import courses, interruptions, measure, plant, starts
    files = [(HERE / name, name) for name in FILES]
    base = ROOT / "scenes/body"
    fixtures = [base / name for name in ("footwork.ts", "helm/game.world",
                "summit/sprint/game.world", "summit/sprint/game.director", "summit/sprint/rules/run.ts")]
    fixtures.extend([BALANCE / "controller.diff", NIGHT / "round-3/critique/stride/extra.tsv"])
    fixtures.extend(Path(mod.__file__) for mod in (check, courses, interruptions, measure, more, plant, starts))
    files.extend((path, str(path.relative_to(ROOT))) for path in fixtures)
    return "".join(f"{sha256(path.read_bytes()).hexdigest()}  {name}\n" for path, name in files).encode()


def verify():
    demand((HERE / "inputs.tsv").read_bytes() == manifest(), "sample changed")
    demand((HERE / "seal.sha256").read_bytes() == seal(), "protocol or fixtures changed")


def score(trial, group, boards):
    rows, stats = observe([trial], jobs=1)[trial.seed]
    _, repeated = replay(trial)
    demand((stats["hash"], stats["trace"]) == repeated, "replay mismatch")
    mm, tick, foot = "inf", "-", "-"
    try:
        metres, tick, foot = max((sum(parts), start, side) for side in ("left", "right")
                                for start, parts, _ in stances(rows, side)
                                if start <= 312 and start + len(parts) >= 144)
        mm = f"{1000 * metres:.6f}"
        grip = "pass" if metres <= .05 else "slide"
    except ValueError as exc:
        grip = str(exc)
    try:
        balance = more.grade(trial, rows, stats)
    except ValueError as exc:
        balance = f"FAIL {exc}"
    try:
        grade(group, trial, rows, stats, boards)
        movement = "pass"
    except ValueError as exc:
        movement = f"FAIL {exc}"
    ok = grip == "pass" and balance.startswith("stopped ")
    return (group, trial.seed, trial.ticks, *repeated, mm, tick, foot, grip, balance, movement,
            "pass" if ok else "fail", "pass" if ok and movement == "pass" else "fail",
            stats["up"], stats["height"], stats["anchor"], stats["torque"], rows[-1]["px"], rows[-1]["pz"])


def run(arm, output):
    if "ENG_TSC" not in os.environ:
        os.environ["ENG_TSC"] = str(next(ROOT.glob("node_modules/@typescript/*/lib/tsc")))
    os.environ["ENG_TSC"] = str(Path(os.environ["ENG_TSC"]).resolve())
    output.mkdir(parents=True, exist_ok=True)
    with (output / (arm + ".tsv")).open("x") as out, tempfile.TemporaryDirectory() as loc, chdir(loc):
        os.environ["TMPDIR"] = str(Path.cwd())
        boards = check.stage(arm == "original")
        write = csv.writer(out, delimiter="\t", lineterminator="\n")
        write.writerow(COLUMNS)
        for group, n, play in generated():
            t = stage(Path("test"), group, n)
            demand((t.path / "play.log").read_text() == controls(play), "wrong input")
            demand(t.ticks == play[-1][0] + 190, "wrong duration")
            write.writerow(score(t, group, boards))
            out.flush()
    verify()


def compare(output):
    trials = list(generated())
    def read(arm):
        path = output / (arm + ".tsv")
        with path.open() as f:
            table = csv.DictReader(f, delimiter="\t")
            demand(tuple(table.fieldnames) == COLUMNS, "unexpected transcript")
            rows = list(table)
        keys = [(r["group"], int(r["seed"]), int(r["ticks"])) for r in rows]
        demand(keys == [(g, n, p[-1][0] + 190) for g, n, p in trials], "missing result")
        return rows
    a, b = map(read, ARMS)
    print("verified states including tick zero", 2 * sum(int(r["ticks"]) + 1 for r in a))
    print("endpoint family n original candidate gained lost both_pass both_fail")
    failed = False
    for metric in ("sprint", "movement", "combined"):
        for group in [g for g, _, _ in FAMILIES] + ["all"]:
            pairs = [(old[metric] == "pass", new[metric] == "pass")
                     for old, new in zip(a, b) if group in ("all", old["group"])]
            both = pairs.count((True, True))
            wins, losses = pairs.count((False, True)), pairs.count((True, False))
            print(metric, group, len(pairs), both + losses, both + wins, wins, losses,
                  both, pairs.count((False, False)))
    for old, new in zip(a, b):
        if old["combined"] == new["combined"] == "pass":
            continue
        def reason(r):
            items = [r["grip_mm"] + " mm"]
            if r["grip"] != "pass":
                items.append(r["grip"])
            if r["balance"].startswith("FAIL"):
                items.append(r["balance"])
            if r["movement"] != "pass":
                items.append(r["movement"])
            return ", ".join(items)
        change = "lost" if old["combined"] == "pass" else "gained" if new["combined"] == "pass" else "both failed"
        print(old["group"], old["seed"], change, "|", reason(old), "|", reason(new))
        failed |= new["combined"] != "pass"
    for arm in ARMS:
        expected = HERE / (arm + ".tsv")
        if expected.exists():
            demand((output / expected.name).read_bytes() == expected.read_bytes(), "transcript mismatch")
    return int(failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("freeze", *ARMS, "compare"))
    parser.add_argument("output", nargs="?", type=Path, default=HERE)
    args = parser.parse_args()
    if not __debug__:
        parser.error("assertions required")
    if args.step == "freeze":
        with (HERE / "inputs.tsv").open("xb") as f:
            f.write(manifest())
        with (HERE / "seal.sha256").open("xb") as f:
            f.write(seal())
    verify()
    if args.step in ARMS:
        run(args.step, args.output.resolve())
    if args.step == "compare":
        return compare(args.output.resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
