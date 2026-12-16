"""Vary the driver's reaction time to the brake warning using recorded approaches."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from authoring.project import Project
from games.saltline.line_check import SECTIONS, cable, clearance
from games.saltline.route import SLIP

APPROACHES = [HERE/"rescue.log", HERE/"drives/first.log", HERE/"drives/partner.log"]
REACTIONS = (0, 6, 12, 18, 24, 30, 36)
HELD_OUT = [HERE/"drives/arrows.log", HERE/"drives/clean.log"]
OTHER_REACTIONS = (0, 3, 7, 11, 15, 20, 23, 27, 31, 34, 36)
SETTLE = 155
PULL = 60


def approach(take):
    """Use only the original controls up to the first application of the brake."""
    text, braking = take.read_text().split(" 1 -gas +brake\n", 1)
    if not braking:
        raise ValueError(f"{take} has no recorded pull")
    prefix, tick = text.rsplit("\n", 1)
    # The fourth driver turned off the HUD. Enable it for cue timing
    # without changing their steering, throttle or start time.
    prefix = prefix.replace(" +hud", "").replace(" -hud", "")
    return prefix + "\n", int(tick)


def measure(game, root, inputs, ticks, first=0):
    root.mkdir()
    take = root/"take.log"
    take.write_text(inputs)
    trace = root/"trace.tsv"
    details = ["--details", "mounted"] if first else []
    game.run("run", ["--inputs", take, "--ticks", str(ticks-first), "--from", str(first),
                     "--trace", trace, *details,
                     "--hashes", root/"hashes"], capture_output=True, timeout=60)
    with trace.open() as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            data = dict(pair.split("=") for pair in row["values"].split())
            values = {k:float(data[k]) for k in ("prompt","ready","route","end","contact","hooked")}
            if first and values["hooked"]:
                spans = list(cable(row))
                if [s[0] for s in spans] != SECTIONS:
                    raise ValueError(f"{root.name} missing cable at tick {row['tick']}")
                values["clearance"] = min(min(clearance(a,b)) for _,a,b in spans)
            yield int(row["tick"]), values


def warning(game, root, take):
    prefix, brake = approach(take)
    rows = measure(game, root/(take.stem+"-approach"), prefix, brake+110)
    for tick, data in rows:
        if data["prompt"] == 5:
            return tick
    raise ValueError(f"{take.stem} never showed the brake prompt")


def stop(game, root, take, warning_tick, lag):
    prefix, _ = approach(take)
    brake = warning_tick + lag
    inputs = prefix + f"{brake} 1 -gas +brake\n{brake+SETTLE} 1 +reel\n"
    folder = root/f"{take.stem}-{lag:02}"
    rows = dict(measure(game, folder, inputs, brake+SETTLE+PULL, warning_tick))
    last = rows[brake+SETTLE]
    # The instructions must not switch back to throttle during the stop.
    wrong = [t for t, d in rows.items() if brake < t <= brake+SETTLE and d["prompt"] in {7, 19}]
    ready = next((t for t, d in rows.items() if d["ready"]), None)
    gaps = [v["clearance"] for t,v in rows.items() if t > brake+SETTLE and "clearance" in v]
    passed = (last["ready"] == 1 and last["contact"] == 4 and last["end"] == 0
              and last["route"] <= SLIP and not wrong and rows[warning_tick]["prompt"] == 5
              and len(gaps) == PULL and min(gaps) > .03)
    return dict(approach=take.stem, warning=warning_tick, delay=lag, brake=brake,
                ready=ready, stop=last["route"], conflict=wrong[0] if wrong else None,
                inputs=hashlib.sha256(inputs.encode()).hexdigest(), clearance=min(gaps,default=None),
                passed=passed)


def check(game, root, jobs):
    with ThreadPoolExecutor(jobs) as pool:
        takes = APPROACHES + HELD_OUT
        warnings = list(pool.map(lambda take: warning(game, root, take), takes))
        tests = [(take, tick, lag) for take, tick in zip(takes, warnings)
                 for lag in (OTHER_REACTIONS if take in HELD_OUT else REACTIONS)]
        return list(pool.map(lambda case: stop(game, root, *case), tests))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--jobs", type=int, default=3, choices=range(1, 5))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as work:
        reports = check(Project(args.project.absolute()), Path(work), args.jobs)
    print(json.dumps(reports, indent=2))
    return not reports or any(not row["passed"] for row in reports)


if __name__ == "__main__":
    raise SystemExit(main())
