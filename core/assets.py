"""Keep source, rights and delivery together without copying game content."""

import wave

from .project import append, fingerprint, local


def audio(path):
    with wave.open(str(path)) as clip:
        return dict(
            rate=clip.getframerate(),
            channels=clip.getnchannels(),
            frames=clip.getnframes(),
            bits=clip.getsampwidth() * 8,
        )


def register(source, rights, delivery=None, inspect_scene=None):
    if not rights.strip():
        raise ValueError("Provide the origin and usage rights")
    path = local(source)
    entry = dict(source=fingerprint(path), rights=rights)
    if path.suffix.lower() == ".wav":
        entry["audio"] = audio(path)
    if inspect_scene:
        entry["scene"] = inspect_scene(path)
    if delivery:
        entry["delivery"] = fingerprint(delivery)
    return append("Assets", entry)


def audit():
    import json

    from .project import HOME, require_project

    require_project()
    latest = {}
    for file in sorted((HOME / "Assets").glob("*.json")):
        record = json.loads(local(file).read_text(encoding="utf-8"))
        latest[record["source"]["path"]] = record
    changed = []
    for item in latest.values():
        for key in ("source", "delivery"):
            if key in item:
                old = item[key]
                try:
                    if fingerprint(old["path"]) != old:
                        changed.append(old["path"])
                except (OSError, ValueError):
                    changed.append(old["path"])
    return dict(assets=len(latest), changed=sorted(set(changed)))
