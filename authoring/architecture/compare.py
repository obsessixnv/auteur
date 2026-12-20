"""Pair native PBR pictures at identical eyes, resolutions and sample locations."""

from collections import Counter
import json
from math import ceil
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from .project import build, read
from .space import count, scalar


def survey_views(world, output, cameras, *, size="1280x720", step=3, engine=None, faces=False):
    """Survey a still world from named cameras.

    cameras maps numeric view IDs to fresh leaf directories under output.
    Each result includes tick zero in PNG and survey format and the exact
    states.log. Existing names are never replaced. Pass faces=True to
    retain the winning mesh triangle for architecture.pick().
    """
    if engine is None:
        from ..project import ENGINE
        engine = ENGINE
    out = Path(output)
    ids = list(cameras)
    if not ids or any(type(v) is not int or v < 0 for v in ids):
        raise ValueError("use one or more numeric camera IDs")
    for name in cameras.values():
        if not isinstance(name, str) or not name or Path(name).name != name or name == "..":
            raise ValueError("use a leaf name for each camera")
        if (out/name).exists() or (out/name).is_symlink():
            raise FileExistsError(out/name)
    if len(set(cameras.values())) != len(ids):
        raise ValueError("choose a different name for each camera")

    def draw(dest, group):
        many = len(group) > 1
        command = [engine, "survey", world, "--pictures", "0", "--step", str(step),
                   "--size", size, "--render", "pbr", "--out", dest,
                   "--views" if many else "--view", ",".join(map(str, group))]
        if faces:
            command.extend(["--faces", "on"])
        result = subprocess.run(command, capture_output=True, text=True, timeout=180)
        if not result.returncode:
            return True
        if (many and not dest.exists() and not dest.is_symlink() and
                result.stderr.strip() == "eng: unknown option --views"):
            return False
        raise ValueError(f"{world} views {group} failed, {result.stderr.strip()}")

    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out, prefix=".views-") as work:
        root = Path(work)
        batch = True
        staged = {}
        for start in range(0, len(ids), 6):
            group = ids[start:start+6]
            dest = root/f"group_{start}"
            if batch and len(group) > 1:
                batch = draw(dest, group)
                if batch:
                    for v in group:
                        folder = dest/f"view_{v}"
                        shutil.copyfile(dest/"states.log", folder/"states.log")
                        staged[v] = folder
                    continue
            for v in group:
                folder = root/f"single_{v}"
                draw(folder, [v])
                staged[v] = folder
        state = (staged[ids[0]]/"states.log").read_bytes()
        for v, folder in staged.items():
            if not state or (folder/"states.log").read_bytes() != state:
                raise ValueError(f"view {v} has a different simulation state")
            for ext in ("png", "survey"):
                if not (folder/f"tick_000000.{ext}").is_file():
                    raise ValueError(f"missing {ext} for view {v}")
        for v, folder in staged.items():
            dest = out/cameras[v]
            if dest.exists() or dest.is_symlink():
                raise FileExistsError(dest)
            folder.rename(dest)


def _measure(root, variant, report, view, size, step):
    from ..art_direction.buffer import decode
    from ..project import digest

    folder = root/variant/f"view_{view}"
    pixels = folder/"tick_000000.png"
    survey = decode((folder/"tick_000000.survey").read_bytes())
    h = survey.header
    if (h["profile"] != "pbr" or h["view"] != str(view) or h["tick"] != 0 or
            f"{h['width']}x{h['height']}" != size or h["step"] != step or not survey.luma):
        raise ValueError("native capture does not match the requested view")
    visible = Counter(survey.slots)
    models = {str(m["id"]): m for m in report["models"]}
    coverage = Counter()
    for slot, owner in enumerate(survey.owners):
        if owner["kind"] != "model":
            continue
        model = models.pop(owner["id"])
        if model["model"] != owner["source"] or model["triangles"] != owner["triangles"]:
            raise ValueError(f"{variant} model mismatch on ID {owner['id']}")
        coverage[model["assembly"]] += visible[slot]
    if models or not sum(coverage.values()):
        raise ValueError(f"{variant} view {view} has missing or invisible architecture")
    row = dict(image=pixels.relative_to(root).as_posix(), sha256=digest(pixels),
               visible_samples=dict(coverage), state=h["state"])
    return row, {k: v for k, v in h.items() if k != "state"}, survey.luma


def compare(source, out, *, views=None, size="1280x720", step=3, minimum=.01, jobs=1, resolution=None):
    """Build both passes and retain the actual PNGs, survey data and paired differences.

    The minimum is a fraction of all samples changing by at least 8 encoded
    luma levels. This is a visibility control. The pictures need human review.
    """
    from ..project import ENGINE, digest

    source, out = Path(source), Path(out)
    source_hash = digest(source)
    engine_hash = digest(ENGINE)
    drawing = read(source)
    if out.exists() or out.is_symlink():
        raise FileExistsError(f"comparison requires a new output directory, got {out}")
    available = [v["id"] for v in drawing.get("views", ())]
    selected = available if views is None else list(views)
    if not 1 <= len(selected) <= 16 or len(set(selected)) != len(selected):
        raise ValueError("choose 1 to 16 different views")
    if any(v not in available for v in selected):
        raise ValueError(f"select a view from {available}")
    if count(step, 1, 15)%2 != 1:
        raise ValueError("use an odd sample step from 1 to 15")
    scalar(minimum, 0, 1)
    out.parent.mkdir(parents=True, exist_ok=True)
    variants = ("blockout", "finished")
    with TemporaryDirectory(dir=out.parent, prefix=".compare-") as work:
        root = Path(work)/"result"
        reports = {v: build(drawing, root/v, root=source.parent, blockout=v=="blockout",
                            jobs=jobs, resolution=resolution) for v in variants}
        data = dict(engine_sha256=engine_hash, drawing_sha256=source_hash,
                    triangles={v: r["triangles"] for v, r in reports.items()},
                    delta_luma=8, minimum_changed_fraction=minimum, views=[])
        for variant in variants:
            survey_views(root/variant/"scene.world", root/variant,
                         {v: f"view_{v}" for v in selected}, size=size, step=step, engine=ENGINE)
        states = {}
        for view in selected:
            row = {}
            lens, brightness = [], []
            for v in variants:
                picture, header, luma = _measure(root, v, reports[v], view, size, step)
                if states.setdefault(v, picture["state"]) != picture["state"]:
                    raise ValueError(f"{v} state changed between views")
                row[v] = picture
                lens.append(header)
                brightness.append(luma)
            if lens[0] != lens[1]:
                raise ValueError(f"unmatched cameras in pair {view}")
            delta = [abs(a-b) for a, b in zip(*brightness, strict=True)]
            changed = sum(d >= data["delta_luma"] for d in delta)
            threshold = max(1, ceil(len(delta)*minimum))
            row.update(camera=lens[0], samples=len(delta), changed=changed,
                       required=threshold, mean_absolute_luma=sum(delta)/len(delta),
                       passed=changed >= threshold)
            data["views"].append(row)
        if digest(ENGINE) != engine_hash or digest(source) != source_hash:
            raise ValueError("the engine or drawing changed during the comparison")
        data["passed"] = all(row["passed"] for row in data["views"])
        (root/"comparison.json").write_text(json.dumps(data, indent=2)+"\n", encoding="utf-8")
        if out.exists() or out.is_symlink():
            raise FileExistsError(f"output appeared during comparison at {out}")
        root.rename(out)
    return data
