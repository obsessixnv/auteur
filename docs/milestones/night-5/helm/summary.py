"""Verify the independently reconstructed CLI runs against all 40 judge traces."""
from pathlib import Path
import argparse
import re

FIRST, LAST = 50101, 50120


def compare(log, summary, group):
    lines = re.findall(rf"{group} seed (\d+) ticks (\d+) hash ([0-9a-f]{{16}}) trace ([0-9a-f]{{16}}) (.*)", log)
    replays = re.findall(r"^(\d+) hash ([0-9a-f]{16}) trace ([0-9a-f]{16}) sha256 ([0-9a-f]{64})$", summary, re.M)
    seeds = [str(n) for n in range(FIRST, LAST + 1)]
    if [r[0] for r in lines] != seeds or [r[0] for r in replays] != seeds:
        raise ValueError(f"{group} missing or repeated seed")
    totals, results = 0, []
    for (seed, ticks, end, trace, rest), (_, last, replay, _) in zip(lines, replays):
        if (end, trace) != (last, replay):
            raise ValueError(f"{group} seed {seed} disagrees with CLI")
        if " pass start_mm " not in rest:
            raise ValueError(f"{group} seed {seed} failed a judge")
        if group == "random" and ticks != "18000":
            raise ValueError(f"short trial at {seed}")
        totals += int(ticks)
        results.append(rest.split())
    print(f"{group} {len(results)} of 20 passed, {totals} ticks, {totals+len(lines)} states in matching traces")

    def field(name, offset=1):
        return [float(row[row.index(name) + offset]) for row in results]

    print("minimum chest height", min(field("low")), "up", min(field("up")),
          "maximum unsupported ticks", int(max(field("longest"))),
          "maximum torque fraction", max(field("torque_ratio")))
    print("minimum alternating landings", int(min(field("alternations"))),
          "total completed stops", int(sum(field("stops"))), "idle ticks after settling", int(sum(field("stop_ticks"))),
          "maximum speed", max(field("speed")), "maximum drift", max(field("drift")))
    print("worst sole slide per contact tick in mm", round(max(
          1000*s/d for i in [1, 2] for s,d in zip(field("skid", i),field("down", i))), 4),
          "worst accumulated per foot in m", max(field("skid")+field("skid",2)))
    if group == "directed":
        for name in ("fast", "slow", "turn", "forward", "back"):
            v = list(map(abs, field(name)))
            print(name, min(v), max(v))
        print("minimum ratio", round(min(f/s for f,s in zip(field("fast"),field("slow"))), 3))
    else:
        print("steering changes", int(sum(field("changes"))), "combined holds", int(sum(field("combined"))))
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=Path(__file__).parent)
    folder = parser.parse_args().folder
    log = (folder/"judges.txt").read_text()
    if "2 passed; 0 failed; 0 ignored" not in log:
        raise ValueError("unverified judge run")
    ticks = sum(compare(log,(folder/(name+".txt")).read_text(), name) for name in ["random","directed"])
    print("total", ticks, "ticks,", ticks+40, "states including initial states")


if __name__ == "__main__":
    main()
