"""Light a single campaign level several ways in one native replay."""
from hashlib import sha256
from io import BytesIO
from math import isfinite
from pathlib import Path
import re
import subprocess
import tempfile

from .art_direction.pairs import _read, write_page
from .journey import states, status
from .journey_reel import input_source, read_states
from .margins import inflated
from .project import Project, copy_source, destination, digest, inventory, require
from .recording import recording_file
from .reel import movie_size
from .trace import fingerprint


def _groups(plan):
    lines = [row.split("#",1)[0].strip() for row in plan.decode().splitlines()]
    headers = [line[6:].strip() for line in lines if line.startswith("level ")]
    names = [line[5:].strip() for line in lines if line.startswith("take ")]
    require(len(headers)==1 and 1<=len(names)<=16 and len(set(names))==len(names),
            "Use one level and 1–16 distinct takes")
    require(all(re.fullmatch("[a-z_][a-z0-9_]{0,47}",name) for name in names),
            "Use short lower-case take names")
    return headers[0], names


def _pairs(source, folder, report, selected, track):
    """Match the native observations with every requested camera and label."""
    level, names = report["level"], report["takes"]
    w, h = report["width"], report["height"]
    rows = _read(source/"relight.tsv",1<<20).decode().splitlines()
    require(rows and rows[0]=="tick\tlevel\tlocal\tstate\tview\ttake\tpixels\tchanged\tluma_delta"
            and len(rows)==len(selected)*len(names)+1,"Incomplete lighting report")
    result = []
    for tick in selected:
        def shot(suffix):
            name = f"tick_{tick:06}{suffix}.png"
            png = _read(source/name,40<<20)
            inflated(png,w,h)
            (folder/name).write_bytes(png)
            return dict(image=name,sha256=sha256(png).hexdigest(),level=level,local=local,
                        state=track[tick],profile=report["render"])
        for i,name in enumerate(names):
            fields = rows[len(result)+1].split("\t")
            require(len(fields)==9,f"Incomplete lighting record at {tick}")
            number,place,age,key,view,label,pixels,difference,total = fields
            require((number,place,key,label,pixels)==(str(tick),level,track[tick],name,str(w*h)),
                    f"Lighting record does not match replay at {tick} for {name}")
            changed,delta = int(difference),int(total)
            require(0<=changed<=w*h and 8*changed<=delta<=255*changed+7*(w*h-changed),
                    f"Invalid luma totals at {tick}")
            if not i:
                local,pose = int(age),view
                lens = pose.split()
                require(0<=local<=tick and len(lens)==8 and lens[0].isdecimal() and
                        all(isfinite(float(v)) for v in lens[1:]) and 0<float(lens[-1])<180,
                        f"Invalid camera at {tick}")
                camera = dict(width=w,height=h,tick=tick,view=int(lens[0]),fov=float(lens[-1]),pose=pose)
                original = shot("")
            require((str(local),pose)==(age,view),f"Camera changed during take {name}")
            result.append(dict(name=name,camera=camera,before=original,after=shot("_"+name),
                               same_state=True,samples=w*h,changed=changed,mean_absolute_luma=delta/(w*h)))
    return result


def relight(project, plan, pictures, out, *, case=None, recording=None, hashes=None,
            size="1280x720", render="pbr"):
    require(not out.resolve().is_relative_to(project.root),"Choose a folder outside the game")
    require(render in ("balanced","pbr","rays"),"Use a physically lit rendering mode")
    require(re.fullmatch(r"[0-9]{1,6}(?:,[0-9]{1,6}){0,5}",pictures),
            "Choose 1–6 comma-separated picture numbers")
    selected = list(map(int,pictures.split(",")))
    plan_bytes = _read(plan,65536)
    level,names = _groups(plan_bytes)
    width,height = movie_size(size,still=True)
    recording,ticks,raw,controls = input_source(project,recording,case)
    require(selected==sorted(set(selected)) and selected[-1]<=ticks,
            "Choose increasing picture numbers within this campaign")
    expected = recording_file(hashes) if hashes is not None else None
    recorded = list(states(BytesIO(expected),ticks,"recorded")) if expected is not None else None
    files,engine = inventory(project.root),digest(project.engine)
    report = dict(kind="lighting",title=project.data["title"]+" · Lighting", labels=["Original","Take"],
                  source=fingerprint(files),engine=engine,level=level,takes=names,render=render,
                  width=width,height=height,ticks=ticks,case=case,recording=sha256(raw).hexdigest(),
                  inputs=sha256(controls).hexdigest(),plan=sha256(plan_bytes).hexdigest())
    with destination(out) as folder, tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        copy_source(project.root,work/"source")
        game = Project(work/"source",engine=project.engine)
        require(inventory(game.root)==files,"Game changed while preparing the lighting study")
        if case is not None:
            require(game.cases.get(case)==project.cases[case] and
                    recording_file(game.local(game.cases[case]["inputs"]))==controls,
                    "Case changed while preparing the lighting study")
        (work/"take.log").write_bytes(controls)
        (work/"lights.plan").write_bytes(plan_bytes)
        with (work/"run.log").open("wb") as log:
            game.run("run",["--inputs",work/"take.log","--ticks",str(ticks),"--hashes",work/"states",
                            "--pictures",pictures,"--out",work/"frames","--render",render,"--size",size,
                            "--relight",work/"lights.plan"],
                     stdout=log,stderr=subprocess.PIPE,text=True,timeout=300+ticks/60+len(selected)*len(names)*3)
        end = status(work/"run.log",ticks)
        track = read_states(work/"states",ticks,end,recorded)
        report.update(end=end,states_sha256=digest(work/"states"),events_sha256=digest(work/"run.log"),
                      matched_states=len(track) if recorded is not None else 0)
        pairs = _pairs(work/"frames",folder,report,selected,track)
        require(inventory(project.root)==files==inventory(game.root) and digest(project.engine)==engine,
                "The game or engine changed during the lighting study")
        require(recording_file(recording)==raw and (hashes is None or recording_file(hashes)==expected)
                and _read(plan,65536)==plan_bytes, "The lighting plan or recording changed")
        (folder/"lights.plan").write_bytes(plan_bytes)
        write_page(folder,dict(report,pairs=pairs))
    return dict(report,comparisons=len(pairs),page=str(out/"index.html"))
