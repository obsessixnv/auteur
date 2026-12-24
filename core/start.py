"""Start the production workspace without generating engine-specific game code."""

import json
import tempfile
from pathlib import Path

from .project import PLAN, ROLES

GUIDE = """# Production agreement

Read Auteur/brief.md and Auteur/plan.json before editing. Run `auteur context` and
`auteur notes` at each handoff. The director owns acceptance. State assumptions.

## First milestone
Build one uninterrupted, playable interaction in a finished space. Demonstrate
a success, a mistake and a retry. Keep normal play separate from staged shots.
Replace the empty actions in Auteur/plan.json with real inputs and observable
state transitions. A game with different controls should change this plan.

For example, one action entry can be
`"jump": {"key":"SpaceBar","event":"state=air","within_ticks":12}`.
Maintain the state with an Unreal actor tag such as `Read.state=ground` on
every tick and change it when the jump occurs. Use `Mark.left_foot` tags for
tracked joints. Add `ObserveParts` to the owning actor for component tags.

## Work in parallel
- Lead owns integration and the playable build. Assign named files in Design/Owners.md.
- Motion owns source performances. Test captured or licensed motion alongside generated
  or keyed alternatives. Inspect the entire body at normal speed with sound muted.
  Include anticipation, misses, interruptions, recovery, fatigue and transitions.
  Measure contacts only after the performance reads. Watch the other character too.
- Sound owns original sources and imports. Compare credible alternatives for frequent
  effects, including Higgsfield when available and authorized, recorded Foley and layered
  designs. Use `auteur audition` to compare anonymized, level-matched versions.
  Listen in context. Record cost and rights. Never assume a credit budget.
- World and look own set dressing, materials and lighting. Check moving gameplay views.
- A separate reviewer watches and listens before reading builder explanations.
  Mention the actual take, tick and problem. Keep verdicts independent. A reviewer's
  pass only means the work is ready to show the director.

## Before expanding
Register sources with `auteur asset`. Use `auteur handoff` with evidence. Coordinate
custom heavy jobs via `auteur lock gpu -- COMMAND`. Build and record already lock
their own resources. Never wrap those commands in another lock. Record a regular take without shortcuts, run `auteur gate`,
and pin a regression case for the most important change. Never claim controller play
or a human playtest from a keyboard tape. Never discard failed evidence to improve a score.

## First review
Use the actual builder name and your own reviewer name. Adapt these paths and timings.

```sh
auteur build
auteur record Auteur/Cases/intro.keys Takes/intro --by lead --ticks 1800 --frames 0:1800 --audio --timeout 720
auteur coverage
auteur board Reports/intro.html
auteur gate Takes/intro
```

Open the board, inspect the original footage and review motion, sound and play
separately. For each area use `auteur review TAKE AREA pass|fail --by NAME --tick N --note TEXT`.
Run the gate again and generate a new board for the director. A new game starts on
the engine's blank Entry map. Set the real game map in Config/DefaultEngine.ini.

"""


def create(path, idea, setup=None):
    if isinstance(idea, Path):
        if not idea.is_file():
            raise ValueError(f"Expected a game brief file at {idea}")
        brief = idea.read_bytes().decode("utf-8")
        if "\x00" in brief or not brief.lstrip("\ufeff").strip():
            raise ValueError("Provide a nonempty UTF-8 text or Markdown brief")
    elif idea.strip():
        brief = f"# {path.name}\n\n{idea.strip()}\n\n## Player experience\n\n## References and rights\n\n## What must survive changes\n\n## Director decisions\n"
    else:
        raise ValueError("Provide the core game idea")
    path = path.absolute()
    if path.exists() or path.is_symlink():
        raise ValueError("Choose a new directory. Use init for an existing game.")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        base = Path(tmp) / "game"
        for folder in ("Auteur/Cases", "Design", "Art", "References", "Reports", "Takes"):
            (base / folder).mkdir(parents=True)
        files = {
            "Auteur/brief.md": brief,
            "Auteur/plan.json": json.dumps(PLAN, indent=2) + "\n",
            "Design/Owners.md": "# Responsibilities\n\n| Role | Agent | Owned files | Next handoff |\n|---|---|---|---|\n"
            + "".join(f"| {role} | | | |\n" for role in ROLES),
            "AGENTS.md": GUIDE,
            "CLAUDE.md": "Read and follow AGENTS.md in this directory before starting work.\n",
            ".gitignore": "/Saved/\n/Intermediate/\n/Binaries/\n/DerivedDataCache/\n/Plugins/*/Binaries/\n/Plugins/*/Intermediate/\n/Takes/\n/Reports/\n*.blend1\n",
        }
        for name, body in files.items():
            (base / name).write_text(body, encoding="utf-8", newline="")
        if setup:
            setup(base)
        base.rename(path)
    return path
