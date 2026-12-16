"""Case budgets for motion observed by the solver, independent of rule values."""
import math

from .project import require


# Trace columns are in this order. A joint's ID is the subject of anchor_error.
UNITS = {"speed": "m/s", "spin": "rad/s", "anchor_error": "m"}


def validate(limits, case):
    require(isinstance(limits, dict) and limits and limits.keys() <= UNITS.keys(),
            f"Choose physics limits from {', '.join(UNITS)} in {case}")
    for name, value in limits.items():
        require(type(value) in (float, int) and value >= 0 and (type(value) is int or math.isfinite(value)),
                f"Expected a finite nonnegative physics limit for {name} in {case}")


def begin(limits):
    return {name: dict(limit=limit, unit=UNITS[name], samples=0, peak=None,
                       first_failure=None, passed=False)
            for name, limit in limits.items()}


def samples(row):
    require("physics" in row, "This case requires an engine with --physics peaks")
    for name, column in zip(UNITS, row["physics"].split(), strict=True):
        count, subject, value = column.split(":")
        count, subject, value = int(count), int(subject), float(value)
        require(count >= 0 and math.isfinite(value) and value >= 0, "Invalid physics measurement")
        if count:
            yield name, dict(subject=subject, value=value, samples=count, unit=UNITS[name])


def measurements(row, limits):
    return {name:dict(sample,limit=limits[name],exceeded=sample["value"]>limits[name])
            for name,sample in samples(row) if name in limits}


def crossing(row, previous, metric, limits):
    require(metric in limits, f"Set the {metric} physics limit on this case first")
    def exceeds(frame):
        sample = dict(samples(frame)).get(metric)
        return sample is not None and sample["value"] > limits[metric]
    return exceeds(row) and (not previous or row["local"] == 0 or
                             row["level"] != previous["level"] or not exceeds(previous))


def observe(budgets, row):
    for name, sample in samples(row):
        if name not in budgets:
            continue
        count, subject, value = sample["samples"], sample["subject"], sample["value"]
        result = budgets[name]
        result["samples"] += count
        failed = value > result["limit"]
        if result["peak"] is None or value > result["peak"]["value"]:
            result["peak"] = dict(level=row["level"], tick=row["tick"], local=row["local"],
                                  subject=subject, value=value)
        if failed and result["first_failure"] is None:
            result["first_failure"] = result["peak"]
        result["passed"] = result["first_failure"] is None
