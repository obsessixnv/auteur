"""Engraved screen art for The Sable Orchard. All writing belongs to the project.

Sequences are numbered from one. Sparse positive integer keys select individual
lines, prompts or titles. Zero always hides an entry. The atlas and rules can
be generated once and shared across levels in the same project.
"""
from collections.abc import Mapping, Sequence
import json
from pathlib import Path
import shutil
import subprocess


Copy = Mapping[int, str] | Sequence[str]
COVER = "frontispiece.png"


def _indexed(copy: Copy, label: str) -> dict[int, str]:
    if isinstance(copy, str):
        raise TypeError(f"Provide {label} as a list of strings or ID-to-text mapping")
    items = copy.items() if isinstance(copy, Mapping) else enumerate(copy, 1)
    result = {}
    for key, text in items:
        if not isinstance(key, int) or isinstance(key, bool) or not 1 <= key < 2 ** 53:
            raise ValueError(f"{label} ID {key!r} must be a positive integer")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Missing text in {label} entry {key}")
        result[key] = text.strip().replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ")
        if label != "caption" and "\n" in result[key]:
            raise ValueError(f"{label} entry {key} must fit on one line")
    return result


def build(root: Path, *, draft: bool, name: str, lines: Copy = (), titles: Copy = (),
          prompts: Copy = ()) -> str:
    """Press the opening leaf, atlas and matching world records."""
    root = Path(root)
    here = Path(__file__).parent
    rules = root / "rules"
    rules.mkdir(exist_ok=True, parents=True)
    job = dict(draft=draft, name=name, cover=str(root / COVER),
               lines=_indexed(lines, "caption"), titles=_indexed(titles, "title"),
               prompts=_indexed(prompts, "prompt"), out=str(root / "front.png"))
    result = subprocess.run(["node", here / "plates.mjs"], input=json.dumps(job),
                            stdout=subprocess.PIPE, text=True, check=True, timeout=120)
    for source in sorted(here.glob("*.ts")):
        shutil.copyfile(source, rules / source.name)
    return result.stdout
