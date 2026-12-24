"""Small game-side records shared by any number of local tools."""

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

PLAN = dict(min_seconds=30, actions={}, required_marks=[], max_jump_cm={}, scenarios={})
HOME = Path("Auteur")
BRIEF = HOME / "brief.md"
ROLES = ("builder", "reviewer", "director", "lead", "world", "motion", "sound", "look")


def init():
    HOME.mkdir(exist_ok=True)
    if not BRIEF.exists():
        with BRIEF.open("x", encoding="utf-8") as file:
            file.write(
                "# Game direction\n\n## Player experience\n\n## Visual and sound references\n\n## What must survive changes\n\n## Open questions\n"
            )
    config = HOME / "plan.json"
    if not config.exists():
        with config.open("x", encoding="utf-8") as file:
            file.write(json.dumps(PLAN, indent=2) + "\n")
    return BRIEF.resolve()


def require_project():
    if not BRIEF.is_file():
        raise ValueError("Select the game with --project and run init first")


def local(path):
    resolved = Path(path).resolve(strict=True)
    if not resolved.is_relative_to(Path.cwd().resolve(strict=True)):
        raise ValueError("Path must be inside the selected project")
    return resolved


def fingerprint(path):
    file = local(path)
    with file.open("rb") as stream:
        return dict(
            path=file.relative_to(Path.cwd().resolve(strict=True)).as_posix(),
            sha256=hashlib.file_digest(stream, "sha256").hexdigest(),
            bytes=file.stat().st_size,
        )


def append(folder, data):
    require_project()
    directory = HOME / folder
    directory.mkdir(exist_ok=True)
    now = datetime.now(timezone.utc)
    path = directory / f"{now:%Y%m%dT%H%M%S%f}-{uuid4().hex}.json"
    # Readers only glob .json, so concurrent agents never see a partial record.
    pending = path.with_suffix(".tmp")
    try:
        with pending.open("x", encoding="utf-8") as file:
            json.dump(
                dict(time=now.isoformat(), **data),
                file,
                indent=2,
                ensure_ascii=False,
                allow_nan=False,
            )
            file.write("\n")
        pending.rename(path)
    finally:
        pending.unlink(missing_ok=True)
    return path


def handoff(sender, to, message, evidence):
    if sender == to or not message.strip():
        raise ValueError("Choose different roles and a nonempty message")
    return append(
        "Handoffs",
        dict(sender=sender, to=to, message=message, evidence=[fingerprint(p) for p in evidence]),
    )


def context():
    require_project()

    def recent(folder):
        files = sorted((HOME / folder).glob("*.json"))[-20:]
        return [json.loads(local(p).read_text(encoding="utf-8")) for p in files]

    return dict(
        brief=local(BRIEF).read_text(encoding="utf-8"),
        handoffs=recent("Handoffs"),
        assets=recent("Assets"),
        reviews=recent("Reviews"),
        plan=json.loads(local(HOME / "plan.json").read_text(encoding="utf-8"))
        if (HOME / "plan.json").exists()
        else None,
    )
