"""Portable glTF performances as project-local Auteur rules."""
import json
import math
from pathlib import Path
import re
import shutil
import subprocess

from authoring.project import Project, copy_source, destination, inventory, require
from authoring.templates import extension, write_json

from .gltf import load

ROOT = Path(__file__).parent
MOTION = ROOT.parent/"combat"/"motion.ts"
CLIPS = ROOT/"clips.ts"


def literal(obj):
    return json.dumps(obj, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def _sample(clip, ticks, script, **options):
    """Only bundled math and trusted sampling functions execute here."""
    require(type(ticks) is int and 1 <= ticks <= 36000, "Use 1 to 36000 sampling intervals")
    code = MOTION.read_text() + "\n" + CLIPS.read_text()
    code += (f"\nconst data = {literal(clip)}\nconst intervals = {ticks}\n"
             f"const options = {literal(options)}\n" + script)
    try:
        output = subprocess.run(["node","--input-type=commonjs-typescript","-"],input=code,
                                capture_output=True,text=True,timeout=30,check=True)
    except (subprocess.CalledProcessError,subprocess.TimeoutExpired) as e:
        raise ValueError("Could not sample clip with the installed Node runtime") from e
    return json.loads(output.stdout)


def travel(clip, root, ticks, axis=(0,0,-1)):
    """Bake the same sampled motion the native rule will see.

    Run the two bundled math sources with a data literal. Never run project
    code or accept an expression as a joint or animation name.
    """
    require(isinstance(root,str) and root in {joint["name"] for joint in clip["nodes"]},
            f"Unknown travel node {root}")
    require(isinstance(axis,(tuple,list)) and len(axis) == 3
            and all(type(x) in (float,int) and abs(x) < 1e100 for x in axis)
            and math.hypot(*axis) >= 1e-8,
            "Expected a nonzero travel axis")
    script = "console.log(JSON.stringify(clipTravel(data,options.root,intervals,options.axis)))"
    distances = _sample(clip,ticks,script,root=root,axis=dict(zip("xyz",axis)))
    require(len(distances) == ticks+1 and all(type(d) in (int,float) for d in distances),
            "Invalid travel result")
    return distances


def data(file, key, *, animation=None, scale=1., root=None, ticks=None, axis=(0,0,-1)):
    """Compile one selected action into a frozen TypeScript data declaration."""
    require(isinstance(key,str) and re.fullmatch(r"[a-z][a-z0-9_]{0,40}", key),
            "Use a short lower-case clip identifier with letters, digits and underscores")
    require((root is None) == (ticks is None), "Choose both root and ticks for a travel track")
    clip = load(file, animation, scale=scale)
    text = f"const clip_{key}: MotionClip = {literal(clip)}\n"
    if root is not None:
        distances = travel(clip,root,ticks,axis)
        text += f"const travel_{key}: readonly number[] = {literal(distances)}\n"
    return text


def rules(folder, file, key, **options):
    """Emit a clip and its shared helpers beside other bare rules."""
    folder = Path(folder)
    text = data(file,key,**options)
    target = folder/f"clip_{key}.ts"
    folder.mkdir(parents=True,exist_ok=True)
    require(not target.exists() and not target.is_symlink(), f"Clip already present {key}")
    for source in (MOTION,CLIPS):
        item = folder/source.name
        require(not item.is_symlink() and (not item.exists() or item.read_bytes() == source.read_bytes()),
                f"Different helper already in use {item.name}")
    for source in (MOTION,CLIPS):
        if not (folder/source.name).exists():
            shutil.copyfile(source,folder/source.name)
    target.write_text(text)


def install(project, text, key):
    """Add the previously compiled action to an unpublished project copy."""
    game = Project(project)
    for name,file,description,deps in (
        ("motion",MOTION,"Pose transforms, reach and movement",{}),
        ("motionclips",CLIPS,"Sample local skeletal performances",{"motion":1}),
    ):
        if name in game.components:
            require(game.components[name]["version"] == 1, f"Expected {name} version 1")
            continue
        require(not (project/"extensions"/name).exists()
                and not (project/"rules"/(name+".ts")).exists(), f"Name in use {name}")
        extension(project,name,description,file.read_text(),deps)
    target = project/"rules"/f"clip_{key}.ts"
    require(not target.exists(), f"Clip already present {key}")
    target.write_text(text)
    game.data["extensions"]["motionclips"] = 1
    write_json(project/"auteur.json",game.data)
    return Project(project)


def create(out, file, key, *, source=None, **options):
    """Make a new bare rules folder or add the clip to a copy of a project."""
    require(not Path(out).is_symlink(), "Choose a new directory outside any existing link")
    out = Path(out).resolve()
    if source is not None:
        source = Path(source).resolve()
        require(not out.is_relative_to(source), "Keep output outside the source project")
    with destination(out) as folder:
        if source is None:
            rules(folder,file,key,**options)
        else:
            text = data(file,key,**options)
            old = inventory(source)
            copy_source(source,folder)
            require(inventory(folder) == old, "Source changed while copying")
            install(folder,text,key)
    return out
