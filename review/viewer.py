"""Write a self-contained, local A/B inspection page using the two actual movies."""

import html
import json
import re
import shutil
from pathlib import Path


def safe(data):
    # A tag name, state or written intention can contain arbitrary user text.
    return (
        json.dumps(data, allow_nan=False, separators=(",", ":"), ensure_ascii=True)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def witness(rows, size, anchor, view):
    track = []
    if not view:
        return track
    for sample in view:
        t = sample["tick"]
        p = rows[t]["pose"].get(anchor)
        point = None
        if p and p.get("projected") and size:
            x, y = p["sx"] / size[0], p["sy"] / size[1]
            if 0 <= x < 1 and 0 <= y < 1:
                point = [round(x, 6), round(y, 6)]
        track.append([t, sample.get("gap_cm"), sample.get("issue"), point])
    return track


def movie(directory, take, slug, watch):
    root, receipt, rows = take
    ticks = receipt["frames"]
    width = receipt.get("size")
    local = slug + ".mp4"
    if ticks:
        shutil.copyfile(root / "take.mp4", directory / local)
    return dict(
        frames=ticks,
        name=local if ticks else None,
        sound=bool(receipt.get("audio")),
        steps=len(rows),
        size=width,
        tracks=[witness(rows, width, rule["anchor"], rule[slug]) for rule in watch],
    )


def pieces(watch):
    for item in watch:
        mark = dict(anchor=item["anchor"], when=item["when"], limit=item["limit"])
        for side in ("before", "after"):
            samples = item[side]
            issues = [v for v in samples if "issue" in v]
            gaps = [v["gap_cm"] for v in samples if "gap_cm" in v]
            mark[side] = dict(
                frames=len(samples),
                problems=len(issues),
                worst=max(gaps, default=None),
                reason=item.get(side + "_error"),
            )
        yield mark


def write_report(directory, intent, before, after, checks, changed, watch):
    films = [
        movie(directory, take, name, watch) for take, name in ((before, "before"), (after, "after"))
    ]
    common = sorted(set(films[0]["frames"]) & set(films[1]["frames"]))
    payload = dict(
        films=films, common=common, checks=checks, watch=list(pieces(watch)), changes=changed
    )
    template = Path(__file__).with_name("compare.html").read_text()
    values = {"INTENT": html.escape(intent, quote=True), "DATA": safe(payload)}
    page = re.sub(r"@@(INTENT|DATA)@@", lambda m: values[m[1]], template)
    (directory / "index.html").write_text(page)
