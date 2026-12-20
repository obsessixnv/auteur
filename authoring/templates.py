"""Generate ordinary editable worlds, rules, inputs and project-local extensions."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCENES = ROOT / "scenes"
BELLS = ROOT / "authoring/bells"


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2) + "\n")


def extension(project, name, description, code, requires=None, tools=None):
    folder = project / "extensions" / name
    folder.mkdir(parents=True)
    (folder / f"{name}.ts").write_text(code)
    meta = dict(name=name, api=2, version=1, description=description, requires=requires or {})
    if tools:
        meta["tools"] = tools
    write_json(folder / "extension.json", meta)


def case(name, ticks, expect, stage=None):
    obj = dict(inputs=f"takes/{name}.log", ticks=ticks, expect=expect)
    if stage:
        obj["stage"] = stage
    return obj


def empty(dest):
    (dest/"rules").mkdir()
    (dest/"rules/main.ts").write_text('rule("main", w => {\n  // One tick at 60 Hz.\n});\n')
    (dest/"scene.world").write_text(
        "1.view 48\n1.position 0 4 8\n1.target 0 0 0\nworld.complete\n")
    (dest/"game.levels").write_text("levels 1\nlevel scene scene.world\nlevels.complete\n")
    (dest/"play.keys").write_text("# key action [player]\n")
    (dest/"takes/smoke.log").write_text("# No input\n")
    (dest/"PLAY.md").write_text(
        "# Untitled\n\nStart with scene.world and rules/main.ts. View 1 looks at the origin. "
        "Add bodies, controls and a goal. Run `./game check` to simulate one second. "
        "Before shipping, replace the smoke test with real paths and expected results.\n\n"
        "Optional walkthrough · [Stop on mint](#stop-on-mint)\n\n"
        + (ROOT/"authoring/FIRST.md").read_text())
    return "Untitled", {}, {"smoke":case("smoke",60,"unfinished")}


def switchback(dest):
    src = SCENES / "story/switchback"
    for folder in ("models", "rules", "sounds"):
        shutil.copytree(src / folder, dest / folder)
    for f in [*src.glob("*.world"), src / "game.levels", src / "play.keys"]:
        shutil.copy(f, dest)
    for name in ("win", "fail"):
        shutil.copy(src / f"{name}.log", dest / "takes")
    (dest / "PLAY.md").write_text("# Switchback\n\n" + (src / "README.md").read_text().split("Follow the")[0].split("\n\n",1)[1] +
        "\nUse WASD to roll, Space to jump. Stamp the letter at blue flags. Deliver at green flags.\n")
    return "Switchback", {}, {"win": case("win",1800,"won"), "fail": case("fail",1800,"lost")}


def scenery(dest):
    missing = [tool for tool in ("node", "ffmpeg") if not shutil.which(tool)]
    if missing:
        raise ValueError(f"Alpine scenery needs {', '.join(missing)} on PATH. See {ROOT/'BUILD.md'}.")
    # dispatch checks its output against the working directory's target.
    # Give each generation a private target on the configured temp volume.
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()/"target"/"post"
        base.parent.mkdir()
        subprocess.run([sys.executable, "-B", SCENES/"last-post/dispatch.py", "--out", base],
                       cwd=tmp, check=True, stdout=sys.stderr)
        copy_scene(base, dest)


def copy_scene(base, dest):
    for sub in ("alps", "audio", "cast", "goods", "models", "post", "tower"):
        shutil.copytree(base / sub, dest / sub)
    for world in base.glob("*.world"):
        shutil.copy(world, dest)
    keys = (base / "play.keys").read_text().rstrip() + "\n" + (BELLS / "extra.keys").read_text()
    (dest / "play.keys").write_text(keys)


def bells(dest):
    scenery(dest)
    opening = SCENES / "body/post"
    shutil.copytree(opening / "models", dest / "platform")
    for clip in ("air.wav", "bell.wav"):
        shutil.copy(opening / clip, dest / "platform")
    text = (opening / "game.world").read_text().replace(" models/", " platform/")
    text = text.replace("sound.air air.wav", "sound.air platform/air.wav")
    text = text.replace("sound.bell bell.wav", "sound.answer platform/bell.wav")
    (dest / "platform.world").write_text(text)
    (dest / "dawn.timeline").write_text((opening / "intro.timeline").read_text().replace(" bell", " answer"))
    for name in ["game.levels", "freight.levels", "dawn.strings", "PLAY.md"]:
        shutil.copy(BELLS / name, dest)
    extra = {
        "platform": "value.stage 0\nvalue.order 0\nvalue.posted 0\nvalue.depart 0",
        "yard": "value.retry 0",
        "freight": "value.retry 0\nvalue.dropped 0",
        "tower": "value.sent 0\nsound.answer platform/bell.wav",
    }
    for stage, values in extra.items():
        path = dest / f"{stage}.world"
        path.write_text(path.read_text().replace("world.complete",
            f"value.solo 0\nvalue.guided 0\n{values}\nworld.complete"))
    shutil.copytree(BELLS / "rules", dest / "rules")
    for name, src, about, deps in [
        ("footwork", SCENES/"body/footwork.ts", "Physics-based footsteps and balance", {}),
        ("steer", SCENES/"body/helm/steer.ts", "Plan footsteps from player input", {"footwork":1}),
        ("burden", SCENES/"body/burden.ts", "Reach for and lower a shared load", {"footwork":1}),
        ("porters", SCENES/"last-post/porters.ts", "Balance a parcel and soften footfalls", {"burden":1}),
        ("belfry", SCENES/"echo/belfry.ts", "Playable bells and moving cable car", {}),
        ("grip", BELLS/"grip.ts", "One sample of release forgiveness", {}),
    ]:
        code = "\n".join(line for line in src.read_text().splitlines() if not line.startswith("/// <reference"))
        tools = json.loads((BELLS/"grip-tools.json").read_text()) if name=="grip" else None
        extension(dest, name, about, code.strip()+"\n", deps, tools)
    inputs = subprocess.check_output([sys.executable, "-B", SCENES/"last-post/players.py","0"], text=True)
    duo = "".join(f"{660+int(t)} {rest}\n" for t,rest in (s.split(" ",1) for s in inputs.splitlines()))
    (dest/"takes/duo.log").write_text(duo)
    cases = {"duo":case("duo",3820,"won")}
    shutil.copy(BELLS/"solo.log", dest/"takes")
    cases["solo"] = case("solo",4391,"won")
    for key, check in json.loads((BELLS/"checks.json").read_text()).items():
        cases[key].update(check)
    for seed, tick, player in [("00",720,1), ("01",830,2), ("19",830,2)]:
        src = ROOT / f"docs/milestones/night-5/round-5/post/controls/{seed}.log"
        clean = src.read_text()
        events = clean.splitlines() + [f"{tick} {player} -grab -fire", f"{tick+1} {player} +grab +fire"]
        for suffix, data in [("clean",clean), ("slip","\n".join(sorted(events,key=lambda e:int(e.split()[0])))+"\n")]:
            name = f"lift-{seed}-{suffix}"
            (dest/f"takes/{name}.log").write_text(data)
            cases[name] = dict(case(name,2020,"delivered","freight"), outcomes=["dropped","delivered"])
    return "Two Bells Home", dict(steer=1, porters=1, belfry=1, grip=1), cases


BASIC = {"empty":empty, "bells":bells, "switchback":switchback}
EXAMPLES = {"comet-cafe":"comet", "firefly-junction":"signal", "fogline":"fogline",
            "night-crossing":"crossing", "slipstream":"deck", "willow-mill":"mill"}
CAMPAIGNS = ("night-service","lantern-run")
TEMPLATES = (*BASIC,*EXAMPLES,*CAMPAIGNS,"lantern-line")


def example(dest, template):
    """Run the same game authors' generators as the step-by-step guides."""
    from .project import copy_source, inventory, require
    def build(script,*args):
        subprocess.run([sys.executable,"-B",ROOT/"starters"/script,*args],check=True,
                       stdout=subprocess.DEVNULL,timeout=300)
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp).resolve()
        result=root/"game"
        if template in CAMPAIGNS:
            # Keep all intermediate games private, including their histories.
            base=root/"base"
            base.mkdir()
            generate(base,"bells")
            build("relay/make.py",base,root/"relay")
            build("switchyard/make.py",root/"relay",root/"yard")
            build("switchyard/counterstep.py",root/"yard",root/"counterstep")
            build("crossing/make.py",root/"crossing")
            build("clocktower/make.py",root/"counterstep",result,
                  "--night-service",root/"crossing","--performance",
                  *(["--lantern-run"] if template=="lantern-run" else []))
        else:
            build("mill/line.py" if template=="lantern-line" else EXAMPLES[template]+"/make.py",result)
        files=inventory(result)
        copy_source(result,dest)
        require(inventory(dest)==files,"Incomplete starter project")


def generate(dest, template):
    if template not in BASIC:
        return example(dest, template)
    (dest/"takes").mkdir()
    title, extensions, cases = BASIC[template](dest)
    manifest = dict(format=1, title=title, extensions=extensions, cases=cases)
    if template == "bells":
        manifest["groups"] = {
            "parcel": dict(description="Shared load, grip and delivery in the freight yard",
                           members=["body:freight:4","action:grab","function:letGo","function:freight",
                                    "value:lower_at","value:delivered","value:dropped","sound:miss"])
        }
    write_json(dest/"auteur.json", manifest)
    shutil.copy(ROOT / "crates/script/api/engine.d.ts", dest)
    shutil.copy(ROOT / "authoring/game", dest)
    shutil.copy(ROOT / "authoring/PROJECT.md", dest/"AGENTS.md")
    shutil.copy(ROOT / "authoring/AGENT.md", dest/"GUIDE.md")
    (dest/"CLAUDE.md").write_text("@AGENTS.md\n")
    (dest/".gitignore").write_text(".auteur/\nreview/\n")
