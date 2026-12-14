"""Measure the support margin in the five sets of wave observations."""

import csv
from itertools import groupby
import math
from pathlib import Path
import sys


def check(directory, sizes):
    directory.resolve().relative_to(Path("target").resolve())
    times = pulses = 0
    impulse = (math.inf,)
    avg = {k: math.inf for k in (22, 32, 20, 30)}
    error = 0
    with (directory / "rows.txt").open() as source:
        series = groupby(csv.DictReader(source, delimiter=" "), lambda row: int(row["id"]))
        for index, ((i, take), size) in enumerate(zip(series, sizes, strict=True)):
            rows = list(take)
            assert index == i and len(rows) == size
            assert all(int(row["t"]) == j for j, row in enumerate(rows))
            times += size
            windows = []
            for part in avg:
                values = [float(r[f"impulse{part}"]) for r in rows[755:]]
                assert len(values) >= 60 and all(math.isfinite(x) and x > 0 for x in values)
                impulse = min(impulse, (min(values), i, 755 + values.index(min(values)), part))
                # At 60 Hz a 60-tick sum in N s gives the one-second average in N.
                rolling = [sum(values[j:j+60]) for j in range(len(values)-59)]
                avg[part] = min(avg[part], min(rolling))
                windows.append(rolling)
            for forces in zip(*windows, strict=True):
                error = max(error, abs(sum(forces) - 70 * 9.81))
                pulses += 1
    assert min(avg[22], avg[32]) > 10 and min(avg[20], avg[30]) > 100 and error < 15
    print(directory.name, times, "states,", pulses, "rolling seconds, minimum N s, take, tick, body",
          impulse, "minimum averages N", avg, "maximum total load error N", error)
    return times, pulses


def main(base, low0, low1, low2, extra):
    import corners
    from corners import standing, low_bench
    from itertools import islice

    def lengths(starts, kinds):
        return [begin + standing.KINDS[kind] + 181 for _, _, begin in starts for kind in kinds]

    canonical = [(seed, *standing.starting(seed)) for seed in standing.SEEDS]
    runs = [check(base, lengths(canonical, standing.KINDS))]
    lows = low_bench.starts()
    for folder in (low0, low1, low2):
        runs.append(check(folder, lengths(islice(lows, 20), ["wave"])))
    runs.append(check(extra, lengths(corners.starts(), ["wave"])))
    totals = tuple(map(sum, zip(*runs, strict=True)))
    assert totals == (214768, 68248)
    print("180 performances,", totals[0], "states,", totals[1], "complete one-second windows")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main(*map(Path, sys.argv[1:]))
