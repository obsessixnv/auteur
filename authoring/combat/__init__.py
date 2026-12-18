"""Portable combat and motion extensions for Auteur's existing API 2."""
import json
from pathlib import Path
import shutil
import subprocess

from authoring.project import Project, copy_source, destination, inventory, require
from authoring.templates import extension, generate, write_json

ROOT = Path(__file__).parent
FILES = ("motion.ts", "combat.ts", "humanoid.ts")


def rules(folder):
    """Emit the same sources for a bare eng --rules directory."""
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    for name in FILES:
        item = folder / name
        require(not item.is_symlink(), f"Rule cannot be a symbolic link: {name}")
        shared = name == "motion.ts" and item.is_file() and item.read_bytes() == (ROOT / name).read_bytes()
        require(shared or not item.exists(), f"Rule already present: {name}")
    for name in FILES:
        if not (folder / name).exists():
            shutil.copyfile(ROOT / name, folder / name)


def declarations(ids):
    """Emit starting values from the very same field lists the rules use.

    Only the installed extension runs here. Project scripts are never executed.
    """
    ids = list(ids)
    require(ids and all(type(i) is int and 0 < i < 2**53 for i in ids),
            "Use positive safe integer actor IDs")
    require(len(ids) == len(set(ids)), "Actor IDs must be distinct")
    source = "\n".join((ROOT / filename).read_text() for filename in FILES)
    source += f"\nconst ids = {json.dumps(ids)}\nprocess.stdout.write(combatDeclarations(ids) + humanoidDeclarations(ids))\n"
    return subprocess.run(["node", "--input-type=commonjs-typescript", "-"],
                          input=source, text=True, timeout=15, check=True,
                          stdout=subprocess.PIPE).stdout


def install(project, ids, stage=None):
    """Supply extensions in an unpublished project created by a generator."""
    project = Path(project).resolve()
    game = Project(project)
    for key in ("motion", "combat", "humanoid"):
        if key == "motion" and key in game.components:
            helper = project/"extensions"/"motion"/"motion.ts"
            require(game.components[key]["version"] == 1 and
                    helper.read_bytes() == (ROOT/"motion.ts").read_bytes(),
                    "A different motion extension is already enabled")
            continue
        require(key not in game.components and not (project/"extensions"/key).exists()
                and not (project/"rules"/(key + ".ts")).exists(), f"Name in use: {key}")
    require(stage is None or stage in game.worlds, f"Unknown stage: {stage}")
    world = game.worlds[stage or game.first]
    before = world.read_text().rstrip()
    require(before.splitlines()[-1].strip() == "world.complete", "Expected world.complete")
    values = declarations(ids)
    existing = {line.split()[0] for line in before.splitlines() if line.strip()}
    require(not any(line.split()[0] in existing for line in values.splitlines()),
            "The stage already contains combat or motion state for this roster")
    if "motion" not in game.components:
        extension(project, "motion", "Poses, grounded movement and continuous capsule sweeps",
                  (ROOT/"motion.ts").read_text())
    extension(project, "combat", "Melee timing, resources, defences and impact reports",
              (ROOT/"combat.ts").read_text(), {"motion": 1})
    extension(project, "humanoid", "Terrain foot anchors and two-bone poses",
              (ROOT/"humanoid.ts").read_text(), {"motion": 1})
    game.data["extensions"].update({"combat": 1, "humanoid": 1})
    write_json(project/"auteur.json", game.data)
    world.write_text(before[:before.rfind("world.complete")] + values + "world.complete\n")
    return Project(project)


def create(project, ids, source=None, stage=None):
    """Create a new project or extend a source copy, preserving the original."""
    project = Path(project).resolve()
    if source:
        source = Path(source).resolve()
        require(not project.is_relative_to(source), "Keep output outside the source project")
    with destination(project) as out:
        if source:
            original = inventory(source)
            copy_source(source, out)
            require(inventory(out) == original, "Project changed while copying")
        else:
            generate(out, "empty")
        install(out, ids, stage)
    return Project(project)
