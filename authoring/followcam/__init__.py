"""Portable follow camera for Auteur API 2. State lives in the chosen stage."""
import json
from pathlib import Path
import shutil
import subprocess

from authoring.project import Project, copy_source, destination, inventory, require
from authoring.templates import extension, write_json

SOURCE = Path(__file__).with_name("followcam.ts")


def rules(folder):
    """Emit the helper into a directory used by eng --rules."""
    folder = Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    file = folder/SOURCE.name
    require(not file.exists() and not file.is_symlink(), "Camera rule already present")
    shutil.copyfile(SOURCE,file)


def _read(data, expr):
    # Evaluate our own helper with data only. Project rules never execute.
    script = SOURCE.read_text()+"\nconst payload = "+json.dumps(data,allow_nan=False)
    script += "\nconsole.log(JSON.stringify("+expr+"))\n"
    result = subprocess.run(["node","--input-type=commonjs-typescript","-"],input=script,
                            text=True,capture_output=True,timeout=10,check=True)
    return json.loads(result.stdout)


def declarations(views):
    """Insert before world.complete, once per controlled view."""
    views = list(views)
    require(views and all(type(i) is int and 0<i<2**53 for i in views)
            and len(views)==len(set(views)), "Use distinct positive safe integer view IDs")
    return _read(views,"followDeclarations(payload)")


def start(subject, options=None):
    """Return the initial unobstructed view for a spawn in world metres."""
    return _read([subject,options or {}],"followStart(payload[0],payload[1])")


def install(project, views, stage=None):
    """Enable the camera in an unpublished copy of a project."""
    root = Path(project).resolve()
    game = Project(root)
    require("followcam" not in game.components and not (root/"extensions/followcam").exists()
            and not (root/"rules/followcam.ts").exists(),"Camera already installed")
    require(stage is None or stage in game.worlds, f"Unknown stage {stage}")
    views = list(views)
    fields = declarations(views)
    world = game.worlds[stage or game.first]
    before = world.read_text().rstrip()
    require(before.splitlines()[-1].strip()=="world.complete","Expected world.complete")
    existing = {line.split()[0] for line in before.splitlines() if line.strip()}
    require(all(f"{i}.view" in existing for i in views),"Declare each view in the selected stage")
    require(not any(line.split()[0] in existing for line in fields.splitlines()),
            "The stage already contains camera state")
    extension(root,"followcam","Following view, target selection and occlusion",SOURCE.read_text())
    game.data["extensions"]["followcam"]=1
    write_json(root/"auteur.json",game.data)
    world.write_text(before[:before.rfind("world.complete")]+fields+"world.complete\n")
    return Project(root)


def create(out, source, views=(1,), stage=None):
    """Preserve the current source, writing a fresh editable project."""
    require(not Path(out).is_symlink(),"Choose a new directory")
    source,out=Path(source).resolve(),Path(out).resolve()
    require(not out.is_relative_to(source),"Keep output outside the source project")
    with destination(out) as folder:
        old=inventory(source)
        copy_source(source,folder)
        require(inventory(folder)==old,"Source changed while copying")
        install(folder,views,stage)
    return Project(out)
