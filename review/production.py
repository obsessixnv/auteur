"""Measure evidence separately from the reviewer's judgment."""

import json
import math
from pathlib import Path

from core import project

from . import keep

PLAN = project.HOME / "plan.json"
AREAS = ("motion", "sound", "play")


def plan():
    config = json.loads(project.local(PLAN).read_text(encoding="utf-8"))
    keep.need(
        isinstance(config, dict) and isinstance(config.get("actions"), dict),
        "Expected an actions object in Auteur/plan.json",
    )
    return config


def motion(rows, mark, start=0, stop=None):
    """World-space samples. Stop is exclusive. Never interpolate missing poses."""
    stop = len(rows) if stop is None else stop
    keep.need(0 <= start < stop - 1 and stop <= len(rows), "Provide at least two consecutive ticks")
    points = []
    for row in rows[start:stop]:
        pose = row["pose"].get(mark)
        keep.need(pose is not None, f"Missing {mark} at tick {row['tick']}")
        xyz = [pose[axis] for axis in "xyz"]
        keep.need(all(math.isfinite(x) for x in xyz), "Invalid joint position")
        points.append(xyz)
    jumps = [math.dist(a, b) for a, b in zip(points, points[1:])]
    peak = max(jumps)
    return dict(
        mark=mark,
        start=start,
        stop=stop,
        displacement_cm=round(math.dist(points[0], points[-1]), 4),
        travel_cm=round(sum(jumps), 4),
        max_step_cm=peak,
        peak_tick=start + jumps.index(peak) + 1,
        horizontal_drift_cm=max(math.dist(points[0][:2], p[:2]) for p in points),
    )


def actions(rows, specs):
    """A delivered button and a subsequent state transition, never a held state alone."""
    keep.need(isinstance(specs, dict), "actions must be an object")
    presses = {}
    for row in rows:
        for key, down, _ in row["keys"]:
            if down:
                presses.setdefault(key.lower(), []).append(row["tick"])
    result = {}
    for name, spec in specs.items():
        keep.need(
            isinstance(spec, dict)
            and isinstance(spec.get("key"), str)
            and isinstance(spec.get("event"), str),
            "Each action needs a key and event",
        )
        key = spec["key"]
        signal, target = keep.selector(spec["event"])
        window = spec["within_ticks"]
        keep.need(
            target is not None and type(window) is int and 0 <= window <= 18000,
            "Expected event=value and within_ticks between 0 and 18000",
        )
        inputs = presses.get(key.lower(), [])
        changes = [
            r["tick"]
            for prev, r in zip(rows, rows[1:])
            if signal in prev["read"]
            and prev["read"][signal] != target
            and r["read"].get(signal) == target
        ]
        first = next(([p, t] for p in inputs for t in changes if p <= t <= p + window), None)
        result[name] = dict(presses=len(inputs), transitions=len(changes), first_match=first)
    return result


def normal(meta):
    return meta.get("scenario") == dict(name="normal", settings={})


def coverage(root):
    specs = plan()["actions"]
    found = {name: [] for name in specs}
    errors = {}
    counts = {"ordinary": 0, "staged": 0, "legacy": 0}
    keys = set()
    for folder in sorted(project.local(root).iterdir()):
        if not folder.is_dir():
            continue
        try:
            _, meta, rows = keep.receipt(project.local(folder))
            kind = "ordinary" if normal(meta) else "staged" if "scenario" in meta else "legacy"
            counts[kind] += 1
            keys.update(k for row in rows for k, down, _ in row["keys"] if down)
            if kind == "ordinary":
                for name, r in actions(rows, specs).items():
                    if r["first_match"]:
                        found[name].append(folder.name)
        except (ValueError, OSError, KeyError, TypeError) as err:
            errors[folder.name] = str(err)
    return dict(
        takes=counts,
        keys_all_takes=sorted(keys),
        ordinary_evidence=found,
        invalid=errors,
        missing=[k for k, v in found.items() if not v],
        configured=bool(specs),
    )


def evidence_id(folder):
    return dict(receipt=keep.sha(folder / "receipt.json"), plan=keep.sha(project.local(PLAN)))


def verdict(a):
    folder, meta, _ = keep.receipt(project.local(a.take))
    keep.need(a.tick in meta["frames"], "Review a captured tick")
    keep.need(a.area != "sound" or meta.get("audio"), "The take has no recorded audio")
    keep.need(a.note.strip() and a.by.strip(), "Identify the reviewer and describe the evidence")
    return project.append(
        "Reviews",
        dict(
            **evidence_id(folder),
            area=a.area,
            by=a.by.strip(),
            result=a.result,
            tick=a.tick,
            note=a.note,
            take=folder.relative_to(Path.cwd().resolve()).as_posix(),
        ),
    )


def gate(take):
    return evaluate(keep.receipt(project.local(take)))


def evaluate(take):
    folder, meta, rows = take
    config = plan()
    issues = []
    if not normal(meta):
        issues.append("Requires an ordinary take with recorded setup")
    frames = meta["frames"]
    seconds = config["min_seconds"]
    keep.need(
        isinstance(seconds, (int, float)) and math.isfinite(seconds) and seconds > 0,
        "Invalid min_seconds",
    )
    if len(frames) < seconds * meta["hz"] or frames != list(range(len(rows))):
        issues.append(f"Need the entire take at 60 Hz for at least {seconds} seconds")
    if not meta.get("audio"):
        issues.append("Missing recorded mix")
    elif meta["audio"].get("peak") == 0:
        issues.append("Recorded mix is silent")
    runtime = meta.get("runtime", {})
    if not runtime.get("map") or not runtime.get("scalability"):
        issues.append("Missing runtime map or quality settings. Rebuild the recorder.")
    if runtime.get("material_warnings"):
        issues.append("Material usage warnings")
    measures = actions(rows, config["actions"])
    if not measures:
        issues.append("Define actions in Auteur/plan.json")
    for name, check in measures.items():
        if not check["first_match"]:
            issues.append(f"No confirmed input and transition for {name}")
    stats = {}
    limits = config.get("max_jump_cm", {})
    for mark in sorted(set(config.get("required_marks", [])) | set(limits)):
        try:
            stats[mark] = motion(rows, mark)
            if mark in limits:
                limit = limits[mark]
                keep.need(math.isfinite(limit) and limit >= 0, "Invalid motion budget")
                if stats[mark]["max_step_cm"] > limit:
                    issues.append(
                        f"{mark} exceeds {limit} cm per tick at {stats[mark]['peak_tick']}"
                    )
        except ValueError as exc:
            issues.append(str(exc))
    ident = evidence_id(folder)
    decisions = {}
    for f in sorted((project.HOME / "Reviews").glob("*.json")):
        v = json.loads(project.local(f).read_text(encoding="utf-8"))
        if all(v[k] == value for k, value in ident.items()):
            decisions[v["area"]] = v
    for area in AREAS:
        verdict = decisions.get(area, {})
        if verdict.get("result") != "pass":
            issues.append(f"{area} review {verdict.get('result', 'missing')}")
        elif verdict["by"].casefold() == meta.get("builder", "").casefold():
            issues.append(f"{area} needs an independent reviewer")
    if not meta.get("builder"):
        issues.append("Missing builder name")
    return dict(
        ready_for_director=not issues,
        issues=issues,
        actions=measures,
        motion=stats,
        reviews=decisions,
        build=meta.get("build"),
        runtime=meta.get("runtime"),
    )


def commands(sub):
    p = sub.add_parser("motion", help="Measure a marked joint over [start, stop) ticks")
    p.add_argument("take")
    p.add_argument("mark")
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--stop", type=int)
    p = sub.add_parser("coverage", help="Find play actions absent from ordinary takes")
    p.add_argument("root", nargs="?", default="Takes")
    p = sub.add_parser("review", help="Record a timecoded independent verdict")
    p.add_argument("take")
    p.add_argument("area", choices=AREAS)
    p.add_argument("result", choices=("pass", "fail"))
    p.add_argument("--tick", required=True, type=int)
    p.add_argument("--by", required=True)
    p.add_argument("--note", required=True)
    p = sub.add_parser("gate", help="Check a continuous take before showing the director")
    p.add_argument("take")
