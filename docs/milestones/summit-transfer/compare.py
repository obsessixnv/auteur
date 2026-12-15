"""Summarize paired stock and transfer holdout transcripts and check a re-run."""
from argparse import ArgumentParser
import csv
from pathlib import Path
from statistics import median

import holdout

HERE = holdout.HERE
ENDPOINTS = ("grip", "balance", "sprint", "movement", "combined",
             "whole_grip", "late_grip", "whole_combined")


def read(path):
    with path.open() as stream:
        table = csv.DictReader(stream, delimiter="\t")
        assert tuple(table.fieldnames) == holdout.COLUMNS, path
        rows = list(table)
    expected = [(group, seed, play[-1][0] + 190) for group, seed, play in holdout.generated()]
    assert len(expected) == 48
    assert [(r["group"], int(r["seed"]), int(r["ticks"])) for r in rows] == expected
    for row in rows:
        assert len(row["trace"]) == len(row["final"]) == 16
        assert passed(row, "sprint") == all(passed(row, k) for k in ("grip", "balance"))
        assert passed(row, "combined") == all(passed(row, k) for k in ("sprint", "movement"))
        assert passed(row, "whole_combined") == all(
            passed(row, k) for k in ("combined", "whole_grip", "late_grip"))
        if row["stance_count"] != "-":
            assert int(row["stance_count"]) > 0
            assert passed(row, "whole_grip") == (int(row["sliding_stances"]) == 0)
            assert float(row["max_mm"]) >= max(float(row["grip_mm"]), float(row["late_mm"]))
    return rows


def passed(row, key):
    return row[key].startswith("stopped ") if key == "balance" else row[key] == "pass"


def compare(folder):
    a, b = [read(folder / f"{arm}.tsv") for arm in ("stock", "transfer")]
    print("States per arm including tick zero", sum(int(r["ticks"]) + 1 for r in a))
    print("metric family n stock transfer gained lost both_pass both_fail")
    for key in ENDPOINTS:
        for group in ("all", "pause", "hold", "pad"):
            pairs = [(passed(x, key), passed(y, key)) for x, y in zip(a, b, strict=True)
                     if group in ("all", x["group"])]
            win, drop = pairs.count((False, True)), pairs.count((True, False))
            shared = pairs.count((True, True))
            print(key, group, len(pairs), shared + drop, shared + win, win, drop, shared,
                  pairs.count((False, False)))
    for label, rows in (("stock", a), ("transfer", b)):
        print(label)
        print("median grip/whole/late mm including invalid as infinity",
              *(f"{median(float(r[k]) for r in rows):.6f}" for k in ("grip_mm", "max_mm", "late_mm")))
        valid = [r for r in rows if r["stance_count"] != "-"]
        print("valid episodes", len(valid), "stances / violations / late violations",
              *(sum(int(r[k]) for r in valid) for k in ("stance_count", "sliding_stances", "late_slides")))
        missed = [r for r in rows if passed(r, "combined") and not passed(r, "whole_combined")]
        print("original pass and whole fail", len(missed),
              "of which late failure", sum(not passed(r, "late_grip") for r in missed))
        for key in ("grip_mm", "max_mm", "late_mm"):
            worst = max(valid, key=lambda r: float(r[key]))
            print("largest finite", key, worst[key], worst["group"], worst["seed"])
    print("Cases, mm. stock and transfer, followed by any failed endpoints")
    print("family seed stock_grip transfer_grip stock_full transfer_full stock_late transfer_late stock_misses transfer_misses")
    for x, y in zip(a, b, strict=True):
        print(x["group"], x["seed"], *(r[k] for k in ("grip_mm", "max_mm", "late_mm") for r in (x, y)),
              *(",".join(key for key in ENDPOINTS if not passed(r, key)) or "-" for r in (x, y)))
    if folder.resolve() != HERE:
        for arm in ("stock", "transfer"):
            name = f"{arm}.tsv"
            assert (folder / name).read_bytes() == (HERE / name).read_bytes(), f"Mismatch in {name}"
    return int(any(not passed(r, "whole_combined") for r in b))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", nargs="?", type=Path, default=HERE)
    holdout.verify()
    raise SystemExit(compare(cli.parse_args().folder))
