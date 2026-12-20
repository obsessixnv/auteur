"""Audit rigid and posed geometry against every view in a verified replay."""
from collections import Counter
import csv
from hashlib import sha256
from io import BytesIO
from math import asin, atan2, degrees, dist, hypot, isfinite
from pathlib import Path
import tempfile

from .evidence import frames, timeline_cues
from .index import lines
from .project import digest, inventory, require
from .trace import fingerprint, recorded


HEADER = "tick hash level local view x y z tx ty tz fov parts state u v rays".split()
OPTICS = "depth_m focus_m pupil_mm blur_px".split()
GRID_RAYS = 15


def check_focus(record, moment, optics, first):
    cells = [record[k] for k in OPTICS]
    if record["state"] != "sample":
        require(cells == ["-"]*4, "Unexpected focus measurement without a target")
        return
    require(all(v not in (None, "-") for v in cells), "Missing optical sample")
    depth, distance, pupil, blur = map(float, cells)
    require(isfinite(depth) and depth > 0 and 0 <= distance <= 10000 and 0 <= pupil <= 64
            and 0 <= blur <= 22 and (pupil > 0 or blur == 0) and (distance > 0 or pupil == 0),
            "Invalid optical sample")
    optics["samples"] += 1
    optics["open"] += int(pupil > 0)
    sample = dict(**moment, depth_m=depth, focus_m=distance, pupil_mm=pupil, blur_px=blur)
    if optics["worst"] is None or blur > optics["worst"]["blur_px"]:
        optics["worst"] = sample
    if optics["max_blur_px"] is not None and blur > optics["max_blur_px"]:
        first.setdefault("blur",sample)
        optics["over"] += 1


def location(game, level, owner):
    path = game.worlds[level]
    fields = {}
    for number, (field, *data) in lines(path, world=True):
        key, _, name = field.partition(".")
        if key == str(owner) and name in ("model", "deform", "mount", "body", "position"):
            fields[name] = dict(line=number, value=" ".join(data))
    return dict(file=path.relative_to(game.root).as_posix(), fields=fields)


def rays(row):
    cells = row["rays"].split(",")
    require(len(cells) == GRID_RAYS, "Incomplete framing sample")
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
    return hits, GRID_RAYS-cells.count("-")


def lens(row):
    eye = tuple(float(row[k]) for k in ("x", "y", "z"))
    aim = tuple(float(row[k])-p for k, p in zip(("tx", "ty", "tz"), eye))
    span = hypot(*aim)
    require(isfinite(span) and span > 0, "Expected a finite view with a direction")
    pitch = round(degrees(atan2(aim[1], hypot(aim[0], aim[2]))), 9)
    return eye, tuple(v/span for v in aim), pitch


class Subject:
    """Accumulate one point's evidence. The view and replay clock are shared."""

    def __init__(self, lens_height, max_blur_px, min_clear_rays):
        self.clearance = (dict(min_clear_rays=min_clear_rays, under=0, worst=None)
                          if min_clear_rays is not None else None)
        self.groups = {}
        self.counts = Counter()
        self.centres = Counter()
        self.first = {}
        self.sampled = self.intersections = self.blocked = self.major = self.outside = 0
        self.optics = dict(height_px=lens_height, max_blur_px=max_blur_px, samples=0,
                           open=0, over=0, worst=None) if lens_height else None

    def observe(self, record, moment, skip):
        stage = moment["level"]
        require((record["state"] == "skip") == skip, f"Wrong filter at tick {moment['tick']}")
        if self.optics:
            check_focus(record, moment, self.optics, self.first)
        if skip:
            require(record["rays"] == "-", "Unexpected samples on a skipped view")
            return
        group = self.groups.setdefault(stage, dict(parts=int(record["parts"]),
                                                   frames=0, blocked=0, majority=0, outside=0))
        group["frames"] += 1
        hits, n = rays(record)
        cloud = [p for p in hits if p]
        if self.clearance:
            # Off-screen samples never establish a clear margin. Compare
            # one picture at a time so good views cannot mask a bad one.
            grid = self.clearance
            clear = n-len(cloud)
            sample = dict(**moment, clear=clear, outside=GRID_RAYS-n, hits=len(cloud))
            if grid["worst"] is None or clear < grid["worst"]["clear"]:
                grid["worst"] = sample
            if clear < grid["min_clear_rays"]:
                grid["under"] += 1
                self.first.setdefault("clearance", sample)
        if not n:
            self.first.setdefault("outside", moment)
            self.outside += 1
            group["outside"] += 1
            return
        self.sampled += n
        self.intersections += len(cloud)
        self.counts.update((stage, p[0]) for p in cloud)
        if hit := hits[7]:
            self.blocked += 1
            group["blocked"] += 1
            self.centres[stage, hit[0]] += 1
            self.first.setdefault("blocked", dict(**moment, owner=hit[0], distance=hit[1]))
        if len(cloud)*2 > n:
            self.major += 1
            group["majority"] += 1
            self.first.setdefault("majority", dict(**moment, hits=len(cloud), rays=n))

    def result(self, game, max_blocked, max_outside):
        # Keep agent replies bounded even on hour-long routes.
        obstacles = []
        order = sorted(self.counts, key=lambda k: (-self.centres[k], -self.counts[k], k))
        for key in order[:8]:
            stage, owner = key
            obstacles.append(dict(level=stage, owner=owner, centre=self.centres[key], rays=self.counts[key],
                                  authored=location(game, stage, owner)))
        coverage = any(g["parts"] for g in self.groups.values()) and self.sampled > 0
        passed = (coverage and self.blocked <= max_blocked and self.outside <= max_outside and
                  (self.clearance is None or self.clearance["under"] == 0) and
                  (self.optics is None or self.optics["over"] == 0))
        return dict(passed=passed, coverage=coverage, rays=self.sampled, hits=self.intersections,
                    blocked=self.blocked, majority=self.major, outside=self.outside, first=self.first,
                    obstacles=obstacles, levels=self.groups,
                    **({"clearance": self.clearance} if self.clearance else {}),
                    **({"optics": self.optics} if self.optics else {}))


def audit(game, path, reference, *, max_blocked, max_outside, max_step_mm,
          max_pitch_deg=None, max_turn_deg=None, lens_height=None, max_blur_px=None,
          min_clear_rays=None, also=()):
    """Match the entire reference interval, including deliberately skipped views."""
    seen = skipped = steep = abrupt = 0
    previous = largest = steepest = sharpest = None
    primary = Subject(lens_height, max_blur_px, min_clear_rays)
    first = primary.first
    fields = HEADER[12:] + (OPTICS if lens_height else [])
    additional = [(target, Subject(lens_height, max_blur_px, min_clear_rays), [f"{key}_{i}" for key in fields])
                  for i, target in enumerate(also, 1)]
    columns = HEADER[:12] + fields + [key for _, _, names in additional for key in names]
    with path.open(newline="") as stream:
        table = csv.DictReader(stream, delimiter="\t")
        require(table.fieldnames == columns, "Unexpected framing columns")
        for record, (tick, expected, level, local, skip, view) in zip(table, reference, strict=True):
            require(None not in record and record[columns[-1]] is not None, "Missing framing data")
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
            filtered = record["state"] == "skip"
            require(skip is None or filtered == skip, f"Wrong filter at tick {tick}")
            primary.observe(record, moment, filtered)
            for _, subject, names in additional:
                subject.observe({k: record[name] for k, name in zip(fields, names)}, moment, filtered)
            seen += 1
            if filtered:
                skipped += 1
                previous = None
                continue
            pos, aim, pitch = lens(record)
            if steepest is None or abs(pitch) > abs(steepest["degrees"]):
                steepest = dict(**moment, degrees=pitch)
            if max_pitch_deg is not None and abs(pitch) > max_pitch_deg:
                first.setdefault("pitch", dict(**moment, degrees=pitch))
                steep += 1
            if previous and previous[:2] == (stage, record["view"]):
                step = 1000*dist(pos, previous[2])
                if largest is None or step > largest["millimetres"]:
                    largest = dict(**moment, millimetres=step)
                if max_step_mm is not None and step > max_step_mm:
                    first.setdefault("step", dict(**moment, millimetres=step))
                # The chord between unit vectors gives the shorter rotation,
                # including turns across the yaw wrap or near a vertical view.
                turn = round(degrees(2*asin(min(1, dist(aim, previous[3])/2))), 9)
                if sharpest is None or turn > sharpest["degrees"]:
                    sharpest = dict(**moment, degrees=turn)
                if max_turn_deg is not None and turn > max_turn_deg:
                    first.setdefault("turn", dict(**moment, degrees=turn))
                    abrupt += 1
            previous = (stage, record["view"], pos, aim)
    require(seen > skipped, "No views qualified for this check")
    require(max_step_mm is None or largest, "Need adjacent views to measure a camera step")
    require(max_turn_deg is None or sharpest, "Need adjacent views to measure a camera turn")
    report = primary.result(game, max_blocked, max_outside)
    if additional:
        report["primary_passed"] = report["passed"]
        report["also"] = [dict(target=name, **subject.result(game, max_blocked, max_outside))
                          for name, subject, _ in additional]
        report["passed"] &= all(other["passed"] for other in report["also"])
    report["passed"] &= not steep and not abrupt and (max_step_mm is None or largest["millimetres"] <= max_step_mm)
    return dict(**report, matched=seen, frames=seen-skipped, skipped=skipped, largest_step=largest,
                steepest_pitch=steepest, largest_turn=sharpest, over_pitch=steep, over_turn=abrupt,
                limits=dict(blocked=max_blocked, outside=max_outside, step_mm=max_step_mm,
                            pitch_deg=max_pitch_deg, turn_deg=max_turn_deg))


def measure(game, controls, stage, ticks, reference, *, target="look", only=None, when_zero=None,
            reach_mm=5000, margin_mm=240, start=0, end=None, max_blocked=0, max_outside=0,
            max_step_mm=None, max_pitch_deg=None, max_turn_deg=None, lens_height=None, max_blur_px=None,
            min_clear_rays=None, verify_whole=False, also=None):
    end = ticks if end is None else end
    require(0 <= start <= end <= ticks, "Framing interval exceeds the recording")
    require(max_blocked >= 0 and max_outside >= 0 and (max_step_mm is None or max_step_mm >= 0),
            "Use nonnegative framing limits")
    require(min_clear_rays is None or type(min_clear_rays) is int and 1 <= min_clear_rays <= GRID_RAYS,
            f"Require 1–{GRID_RAYS} clear rays per view")
    require(max_pitch_deg is None or 0 <= max_pitch_deg <= 90, "Use a pitch limit of 0–90 degrees")
    require(max_turn_deg is None or 0 <= max_turn_deg <= 180, "Use a turn limit of 0–180 degrees")
    require(max_blur_px is None or 0 <= max_blur_px <= 22, "Use a blur radius of 0–22 pixels")
    if lens_height is None and max_blur_px is not None:
        lens_height = 1080
    require(lens_height is None or 1 <= lens_height <= 16384, "Use a lens height of 1–16384 pixels")
    require(100 <= reach_mm <= 10_000_000 and 0 <= margin_mm <= 10_000_000,
            "Use a reach of 100–10000000 mm and a margin of 0–10000000 mm")
    require(also is None or (isinstance(also, str) and 1 <= len(also.split()) <= 5),
            "Use one to five space-separated additional subjects")
    extra = also.split() if also is not None else []
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)/"views.tsv"
        lower, upper = (0,ticks) if verify_whole else (start,end)
        args = ["--inputs", controls, "--target", target, "--out", path, "--from", str(lower),
                "--ticks", str(upper-lower), "--reach", str(reach_mm/1000), "--margin", str(margin_mm/1000)]
        if verify_whole and (start,end) != (0,ticks):
            args += ["--window", f"{start}:{end}"]
        if stage:
            args += ["--levels", game.local(stage+".levels")]
        if only is not None:
            args += ["--only", only]
        if extra:
            args += ["--also", " ".join(extra)]
        if when_zero is not None:
            args += ["--when-zero", when_zero]
        if lens_height is not None:
            args += ["--lens-height", str(lens_height)]
        game.run("framing", args, stage, capture_output=True, text=True, timeout=300+upper/60)
        result = audit(game, path, reference, max_blocked=max_blocked, max_outside=max_outside,
                       max_step_mm=max_step_mm, max_pitch_deg=max_pitch_deg, max_turn_deg=max_turn_deg,
                       lens_height=lens_height, max_blur_px=max_blur_px,
                       min_clear_rays=min_clear_rays, also=extra)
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
    start,end=options.get("start",0),options.get("end",ticks)
    stamp = dict(source=fingerprint(inventory(game.root)), engine=digest(game.engine),
                 recording=sha256(raw).hexdigest(), states=sha256(track).hexdigest())
    # Hashes alone cannot predict a value filter. Outside the requested
    # interval, however, every native row must be marked as skipped.
    filtered = None if options.get("when_zero") is not None else False
    rows = ((i, h, None, None, filtered if start <= i <= end else True, None)
            for i, h in enumerate(reference))
    with tempfile.TemporaryDirectory() as work:
        path = Path(work)/"take.log"
        path.write_bytes(controls)
        data = measure(game, path, None, ticks, rows, verify_whole=True, **options)
        require(data["matched"] == ticks+1, "Incomplete campaign framing replay")
        require(path.read_bytes()==controls and recording_file(recording)==raw and recording_file(hashes)==track
                and digest(game.engine)==stamp["engine"] and fingerprint(inventory(game.root))==stamp["source"],
                "Source, input, engine or states changed during replay")
    return dict(**data, stamp=stamp)
