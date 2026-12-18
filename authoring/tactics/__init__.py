"""Install the optional decision layer alongside authored combat actors."""
import json
from pathlib import Path
import shutil
import subprocess

from authoring.project import Project, copy_source, destination, inventory, require
from authoring.templates import extension, write_json

SOURCE = Path(__file__).with_name("tactics.ts")


def rules(folder):
    """Add the decision helper to a bare rules directory with combat and motion."""
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    file = folder / SOURCE.name
    require(not file.exists() and not file.is_symlink(), "Tactics rule already present")
    shutil.copyfile(SOURCE, file)


def declarations(ids):
    """Write all pending observations and decision state into the world."""
    ids = list(ids)
    require(ids and all(type(i) is int and 0 < i < 2**53 for i in ids)
            and len(ids) == len(set(ids)), "Use distinct positive safe integer actor IDs")
    code = SOURCE.read_text() + "\nprocess.stdout.write(tacticsDeclarations(" + json.dumps(ids) + "))\n"
    return subprocess.run(["node", "--input-type=commonjs-typescript", "-"], input=code,
                          text=True, timeout=10, check=True, stdout=subprocess.PIPE).stdout


def install(project, ids, stage=None):
    """Install in an unpublished copy of a project that already supplies combat."""
    root = Path(project).resolve()
    game = Project(root)
    require("tactics" not in game.components and not (root/"extensions/tactics").exists()
            and not (root/"rules/tactics.ts").exists(), "Tactics already installed")
    require("combat" in game.components and game.components["combat"]["version"] == 1,
            "Install combat version 1 first")
    require(stage is None or stage in game.worlds, f"Unknown stage {stage}")
    ids = list(ids)
    fields = declarations(ids)
    world = game.worlds[stage or game.first]
    before = world.read_text().rstrip()
    require(before.splitlines()[-1].strip() == "world.complete", "Expected world.complete")
    existing = {line.split()[0] for line in before.splitlines() if line.strip()}
    require(all(f"value.cb{i}_ready" in existing for i in ids), "Declare these combat actors first")
    require(not any(line.split()[0] in existing for line in fields.splitlines()),
            "The stage already contains tactics state")
    extension(root, "tactics", "Delayed perception, spacing and coordinated attacks", SOURCE.read_text(),
              {"combat": 1})
    game.data["extensions"]["tactics"] = 1
    write_json(root/"auteur.json", game.data)
    world.write_text(before[:before.rfind("world.complete")] + fields + "world.complete\n")
    return Project(root)


def create(out, source, ids, stage=None):
    """Enable decisions in a new editable project, preserving the original."""
    require(not Path(out).is_symlink(), "Choose a new directory")
    source, out = Path(source).resolve(), Path(out).resolve()
    require(not out.is_relative_to(source), "Keep output outside the source project")
    with destination(out) as folder:
        old = inventory(source)
        copy_source(source, folder)
        require(inventory(folder) == old, "Source changed while copying")
        install(folder, ids, stage)
    return Project(out)
