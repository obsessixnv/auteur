"""Group the original pauses by the first new drive accepted after braking."""
from collections import defaultdict
import csv
from math import floor
from pathlib import Path
import sys

previous = Path(__file__).resolve().parents[2] / "round-4/sprint"
sys.path.insert(0,str(previous))
import starts


def wait(play):
    _, off, on, end = [t for t, _ in play]
    # The preceding interval is a full run. Each row in this group
    # requests full throttle, releases it, resumes and finally releases.
    values = {}
    for line in (starts.more.ROOT/"sprint/game.world").read_text().splitlines():
        if line.startswith("value."):
            name, number = line.split()
            values[name[6:]] = float(number)
    period = values["period"]
    rate = values["release"] * values["brake"] / (period * values["travel"])
    drive = 1.
    first = None
    for tick in range(off, end):
        phase = (tick + values["lead"] - values["ready"]) / period
        fraction = phase - floor(phase)
        if first is None:
            if tick >= on:
                return -1
            if fraction * period >= 1:
                continue
            first = tick
        elif tick >= on and fraction <= .45 and (fraction >= .4 or drive == 0):
            return tick - first
        drive = max(0., drive-rate)
    raise RuntimeError("no second drive")


def main():
    with (previous/"measurements.tsv").open() as f:
        scores={r["case"]: r for r in csv.DictReader(f, delimiter="\t")
                if r["version"]=="origin"}
    grouped = defaultdict(list)
    for tag, play in starts.selected():
        if tag.startswith("pause-"):
            grouped[wait(play)].append(scores[tag])
    for gap, rows in sorted(grouped.items()):
        print(gap, len(rows), sum(float(r["max_mm"])>50 for r in rows),
              sum(r["result"].startswith("FAIL") for r in rows))


if __name__=="__main__":
    main()
