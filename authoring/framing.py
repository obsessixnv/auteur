"""Audit rigid geometry against every view in a verified replay."""
from collections import Counter
import csv
from hashlib import sha256
from io import BytesIO
from math import dist, isfinite
from pathlib import Path
import tempfile

from .evidence import frames, timeline_cues
from .index import lines
from .project import digest, inventory, require
from .trace import fingerprint, recorded


HEADER = "tick hash level local view x y z tx ty tz fov parts state u v rays".split()


def location(game, level, owner):
    path = game.worlds[level]
    fields = {}
    for number, (field, *data) in lines(path, world=True):
        key, _, name = field.partition(".")
        if key == str(owner) and name in ("model", "mount", "body", "position"):
            fields[name] = dict(line=number, value=" ".join(data))
    return dict(file=path.relative_to(game.root).as_posix(), fields=fields)


def rays(row):
    cells = row["rays"].split(",")
    require(len(cells) == 15, "Incomplete framing sample")
    hits = []
    for cell in cells:
        if cell in ("-", "."):
            hits.append(None)
            continue
        owner, distance = cell.split(":")
        distance = float(distance)
        require(owner.isascii() and owner.isdecimal() and isfinite(distance) and distance > 0,
                "Invalid mesh crossing")
        hits.append((int(owner), distance))
    require((row["state"] == "sample" and cells[7] != "-") or
            (row["state"] == "outside" and all(c == "-" for c in cells)), "Invalid framing status")
    return hits, 15-cells.count("-")


def audit(game, path, reference, *, max_blocked, max_outside, max_step_mm):
    """Match the entire reference interval, including deliberately skipped views."""
    groups = {}
    counts, centres = Counter(), Counter()
    seen = blocked = major = outside = skipped = sampled = intersections = 0
    first = {}
    previous = largest = None
    with path.open(newline="") as stream:
        table = csv.DictReader(stream, delimiter="\t")
        require(table.fieldnames == HEADER, "Unexpected framing columns")
        for record, (tick, expected, level, local, skip, view) in zip(table, reference, strict=True):
            require(None not in record and record["rays"] is not None, "Missing framing data")
            stage = record["level"]
            require(stage in game.worlds and (level is None or level == stage) and
                    (local is None or int(record["local"]) == local) and
                    int(record["tick"]) == tick and record["hash"] == expected,
                    f"Framing replay diverged at tick {tick}")
            # Views can change without altering a simulation hash. The case
            # trace supplies the exact lens, eye and aim for this picture.
            if view is not None:
                require(" ".join(record[k] for k in HEADER[4:12]) == view,
                        f"Framing camera diverged at tick {tick}")
            moment = dict(tick=tick, level=stage, local=int(record["local"]), hash=expected)
            state = record["state"]
            require(skip is None or (state == "skip") == skip, f"Wrong filter at tick {tick}")
            seen += 1
            if state == "skip":
                require(record["rays"] == "-", "Unexpected samples on a skipped view")
                skipped += 1
                previous = None
                continue
            group = groups.setdefault(stage, dict(parts=int(record["parts"]),
                                                  frames=0, blocked=0, majority=0, outside=0))
            group["frames"] += 1
            pos = tuple(float(record[k]) for k in ("x", "y", "z"))
            require(all(map(isfinite, pos)), "Nonfinite eye position")
            if previous and previous[:2] == (stage, record["view"]):
                step = 1000*dist(pos, previous[2])
                if largest is None or step > largest["millimetres"]:
                    largest = dict(**moment, millimetres=step)
            previous = (stage, record["view"], pos)
            hits, n = rays(record)
            if not n:
                first.setdefault("outside", moment)
                outside += 1
                group["outside"] += 1
                continue
            cloud = [p for p in hits if p]
            sampled += n
            intersections += len(cloud)
            counts.update((stage, p[0]) for p in cloud)
            if hit := hits[7]:
                blocked += 1
                group["blocked"] += 1
                centres[stage, hit[0]] += 1
                first.setdefault("blocked", dict(**moment, owner=hit[0], distance=hit[1]))
            if len(cloud)*2 > n:
                major += 1
                group["majority"] += 1
                first.setdefault("majority", dict(**moment, hits=len(cloud), rays=n))
    require(seen > skipped, "No views qualified for this check")
    require(max_step_mm is None or largest, "Need adjacent views to measure a camera step")
    # Keep agent replies bounded even on hour-long routes.
    obstacles = []
    for key in sorted(counts, key=lambda k: (-centres[k], -counts[k], k))[:8]:
        stage, owner = key
        obstacles.append(dict(level=stage, owner=owner, centre=centres[key], rays=counts[key],
                              authored=location(game, stage, owner)))
    coverage = any(g["parts"] for g in groups.values()) and sampled > 0
    passed = (coverage and blocked <= max_blocked and outside <= max_outside and
              (max_step_mm is None or largest["millimetres"] <= max_step_mm))
    return dict(passed=passed, coverage=coverage, matched=seen, frames=seen-skipped, skipped=skipped,
                rays=sampled, hits=intersections, blocked=blocked, majority=major, outside=outside,
                largest_step=largest, first=first, obstacles=obstacles, levels=groups,
                limits=dict(blocked=max_blocked, outside=max_outside, step_mm=max_step_mm))


def measure(game, controls, stage, ticks, reference, *, target="look", only=None, when_zero=None,
            reach_mm=5000, margin_mm=240, start=0, end=None, max_blocked=0, max_outside=0,
            max_step_mm=None):
    end = ticks if end is None else end
    require(0 <= start <= end <= ticks, "Framing interval exceeds the recording")
    require(max_blocked >= 0 and max_outside >= 0 and (max_step_mm is None or max_step_mm >= 0),
            "Use nonnegative framing limits")
    require(100 <= reach_mm <= 10_000_000 and 0 <= margin_mm <= 10_000_000,
            "Use a reach of 100–10000000 mm and a margin of 0–10000000 mm")
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)/"views.tsv"
        args = ["--inputs", controls, "--target", target, "--out", path, "--from", str(start),
                "--ticks", str(end-start), "--reach", str(reach_mm/1000), "--margin", str(margin_mm/1000)]
        if stage:
            args += ["--levels", game.local(stage+".levels")]
        if only is not None:
            args += ["--only", only]
        if when_zero is not None:
            args += ["--when-zero", when_zero]
        game.run("framing", args, stage, capture_output=True, text=True, timeout=300+end/60)
        result = audit(game, path, reference, max_blocked=max_blocked, max_outside=max_outside,
                       max_step_mm=max_step_mm)
    return dict(**result, start=start, end=end, target=target, only=only, when_zero=when_zero,
                reach_mm=reach_mm, margin_mm=margin_mm)


def framing(project, case, baseline=None, **options):
    with recorded(project, case, baseline) as (game, stream, meta):
        spec = game.cases[case]
        begin, end = options.get("start", 0), options.get("end", spec["ticks"])
        key = options.get("when_zero")

        def history():
            for row in frames(stream, timeline_cues(game, spec)):
                if begin <= row["tick"] <= end:
                    skip = key is not None and float(row["values"][key]) != 0
                    yield row["tick"], row["hash"], row["level"], row["local"], skip, row["view"]

        data = measure(game, game.local(spec["inputs"]), spec.get("stage"), spec["ticks"], history(), **options)
        require(data["matched"] == end-begin+1, "Incomplete reference interval")
        return dict(**data, stamp=meta["stamp"], baseline=baseline, case=case)


def journey_framing(game, recording, hashes, **options):
    """CLI only. Long native recordings use a state log instead of caching a large spatial trace."""
    from .journey import LIMIT, states
    from .recording import parse_recording, recording_file
    require("baseline" not in options, "Use a project case for --baseline")
    raw, track = recording_file(recording), recording_file(hashes)
    ticks, controls = parse_recording(raw, limit=LIMIT)
    reference = list(states(BytesIO(track), ticks, "recorded"))
    require("start" not in options and "end" not in options, "Use the full interval for --recording")
    stamp = dict(source=fingerprint(inventory(game.root)), engine=digest(game.engine),
                 recording=sha256(raw).hexdigest(), states=sha256(track).hexdigest())
    rows = ((i, h, None, None, None, None) for i, h in enumerate(reference))
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)/"take.log"
        path.write_bytes(controls)
        data = measure(game, path, None, ticks, rows, **options)
        require(path.read_bytes()==controls and recording_file(recording)==raw and recording_file(hashes)==track
                and digest(game.engine)==stamp["engine"] and fingerprint(inventory(game.root))==stamp["source"],
                "Source, input, engine or states changed during replay")
    return dict(**data, stamp=stamp)
