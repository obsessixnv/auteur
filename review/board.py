"""A local review index with tick-accurate links into the source videos."""

import os
from pathlib import Path
from urllib.parse import quote

from core import project

from . import keep, production, viewer


def build(root, output):
    output = output.resolve()
    data = []
    for folder in sorted(
        project.local(root).iterdir(), key=lambda d: d.stat().st_mtime, reverse=True
    ):
        if not folder.is_dir():
            continue
        row = dict(name=folder.name)
        data.append(row)
        try:
            take = keep.receipt(project.local(folder))
            _, meta, _ = take
            result = production.evaluate(take)
            frames = meta["frames"]
            row.update(
                kind=meta.get("scenario", {}).get("name", "legacy"),
                frames=frames,
                audio=bool(meta.get("audio")),
                issues=result["issues"],
                reviews=result["reviews"],
                actions=result["actions"],
                commit=(meta.get("build", {}).get("commit") or "unknown")[:10],
                map=meta.get("runtime", {}).get("map") or "unknown",
                movie=quote(Path(os.path.relpath(folder / "take.mp4", output.parent)).as_posix())
                if frames
                else None,
            )
        except (OSError, ValueError, TypeError, KeyError) as err:
            row.update(kind="incomplete", issues=[str(err)], frames=[], reviews={}, actions={})
    template = Path(__file__).with_name("board.html").read_text(encoding="utf-8")
    page = template.replace("@@TAKES@@", viewer.safe(data))
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open("x", encoding="utf-8") as file:
        file.write(page)
    return output
