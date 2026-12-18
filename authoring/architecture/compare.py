"""Pair native PBR pictures at identical eyes, resolutions and sample locations."""

from collections import Counter
import json
from math import ceil
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from .project import build, read
from .space import count, scalar


def _capture(root, variant, report, view, size, step):
    from ..art_direction.buffer import decode
    from ..project import ENGINE, digest

    folder = root/variant/f"view_{view}"
    command = [ENGINE, "survey", root/variant/"scene.world", "--pictures", "0",
               "--out", folder, "--step", str(step), "--size", size,
               "--render", "pbr", "--view", str(view)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=180)
    if result.returncode:
        raise ValueError(f"{variant} view {view} failed, {result.stderr.strip()}")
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
        states = {}
        for view in selected:
            row = {}
            lens, brightness = [], []
            for v in variants:
                picture, header, luma = _capture(root, v, reports[v], view, size, step)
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
