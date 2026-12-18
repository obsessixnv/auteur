"""Audit an art brief against project sources and native camera samples."""
from contextlib import nullcontext
from pathlib import Path
import shutil
import tempfile

from .brief import validate
from .buffer import decode, sources
from .metrics import assess
from ..journey import states
from ..project import destination, digest, inventory, read, require, require_engine, version, write_json
from ..trace import fingerprint


def summary(report):
    """Keep the original authoring fields on findings, including the blocker."""
    shots = []
    for frame in report["views"]:
        row = {key:frame[key] for key in ("tick","level","state","focus","read","passed")}
        row["subjects"] = {key:dict(passed=item["passed"], measured=item["measured"],
                                   findings=item["findings"]) for key,item in frame["subjects"].items()}
        shots.append(row)
    data = {key:value for key,value in report.items() if key not in ("views","brief")}
    data["intent"] = report["brief"]["intent"]
    data["views"] = shots
    data["summary"] = "Request view=full for the brief, camera, sample counts, blockers and source lines."
    return data


def process(game, data, spans, capture, hashes, *, export=None):
    """Read only the native output of this run, before publishing any files."""
    tables, rows, layers = {}, [], []
    for request in data["views"]:
        tick = request["tick"]
        path = capture/f"tick_{tick:06}.survey"
        s = decode(path.read_bytes())
        h = s.header
        level = h["level"]
        require(level in game.worlds and level==request.get("level",level),
                f"Unexpected level {level} at picture {tick}")
        require(s.groups==spans and h["tick"]==tick and h["state"]==hashes[tick]
                and h["local"]<=tick and h["profile"]==data.get("render","pbr")
                and [h["width"],h["height"]]==data.get("size",[1280,720])
                and h["step"]==data.get("step",3),f"Survey diverged at picture {tick}")
        if level not in tables:
            tables[level] = sources(game.worlds[level],game.root)
        row = assess(s, data, request, tables[level])
        row["survey_sha256"]=digest(path)
        png = path.with_suffix(".png")
        if s.luma:
            row["image_sha256"]=digest(png)
            if export is not None:
                # The scratch and export directories may be on different disks.
                shutil.copyfile(png, export/png.name)
                row["image"]=png.name
        if export is not None:
            from .review import layer
            layers.append(layer(s, tables[level], row))
        rows.append(row)
    return rows, layers


def art_direction(project, case, brief="art-direction.json", baseline=None, view=None, *, out=None):
    require(view in (None,"full","brief"),"Use view=brief or full")
    game, files = version(project.root, baseline,engine=project.engine) if baseline else (project,inventory(project.root))
    require_engine(game.engine)
    require(case in game.cases,f"Unknown case {case}")
    spec=game.cases[case]
    path=game.local(brief)
    relative=path.relative_to(game.root).as_posix()
    require(relative in files and path.suffix==".json" and path.stat().st_size<=262144,
            "Use a project JSON art brief of at most 256 KiB")
    data=read(path)
    spans=validate(data,spec["ticks"])
    if out is not None:
        require(not out.resolve().is_relative_to(project.root) and
                not out.resolve().is_relative_to(game.root),"Export the review outside the project")
    step=data.get("step",3)
    w,h=data.get("size",[1280,720])
    profile=data.get("render","pbr")
    requested=",".join(str(shot["tick"]) for shot in data["views"])
    groups="/".join(s["ids"] for s in data["subjects"].values())
    end=data["views"][-1]["tick"]
    inputs=game.local(spec["inputs"])
    stage=spec.get("stage")
    opts=["--inputs",inputs]
    if stage:
        opts+=["--levels",game.local(stage+".levels")]
    stamp=dict(engine=digest(game.engine),source=fingerprint(files),inputs=digest(inputs),brief=files[relative])
    with tempfile.TemporaryDirectory() as work, (destination(out) if out is not None else nullcontext()) as export:
        tmp=Path(work)
        before=tmp/"reference.log"
        folder=tmp/"data"
        timeout=300+end/60
        # The independent ordinary run is also the control for any change
        # in hashes on frames between the requested pictures.
        game.run("run",[*opts,"--ticks",str(end),"--hashes",before],
                 stage,capture_output=True,text=True,timeout=timeout)
        game.run("survey",[*opts,"--pictures",requested,"--subjects",groups,
                           "--step",str(step),"--size",f"{w}x{h}","--render",profile,"--out",folder],
                 stage,capture_output=True,text=True,timeout=timeout)
        path2=folder/"states.log"
        hashes=[]
        with before.open("rb") as a,path2.open("rb") as b:
            for t,(one,two) in enumerate(zip(states(a,end,"reference"),states(b,end,"survey"),strict=True)):
                require(one==two,f"Survey state diverged from the reference at tick {t}")
                hashes.append(one)
        stamp["states"]=digest(path2)
        rows,layers=process(game,data,spans,folder,hashes,export=export)
        require(inventory(game.root)==files and digest(game.engine)==stamp["engine"],
                "Source or engine changed during the art review. Retry.")
        report=dict(passed=all(row["passed"] for row in rows),case=case,baseline=baseline,stamp=stamp,
                    verified_states=len(hashes),file=relative,brief=data,views=rows)
        if export is not None:
            from .review import publish
            write_json(export/"report.json",report)
            publish(export,report,layers)
    return summary(report) if view=="brief" else report
