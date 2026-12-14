"""Small game-defined parameter panels backed by real headless replays."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile

from . import evidence
from .index import lines
from .project import ENGINE, Project, copy_source, digest, inventory, name, require
from .scene import locks
from .trace import fingerprint


def numeric(word):
    require(isinstance(word,str) and re.fullmatch(r"[+0-9eE.-]{1,48}",word)
            and math.isfinite(float(word)), "Expected a finite world number")
    return float(word)


def parameters(game):
    result={}
    for extension,meta in game.components.items():
        specs=meta.get("parameters",{})
        require(isinstance(specs,dict) and len(specs)<=16, "Use up to 16 parameters per extension")
        for key,spec in specs.items():
            ident=extension+"."+name(key)
            require(isinstance(spec,dict) and set(spec)=={"label","stage","value","options","cases"},
                    f"{ident} needs label, stage, value, options and cases")
            label=spec["label"]
            require(isinstance(label,str) and 1<=len(label)<=96,"Give the parameter a short label")
            stage=name(spec["stage"])
            world=game.worlds[stage]
            field="value."+name(spec["value"])
            entries=[(i,row) for i,row in lines(world) if row[0]==field]
            require(len(entries)==1 and len(entries[0][1])==2, f"Expected exactly one {field} in {world.name}")
            line,(_,original)=entries[0]
            current=numeric(original)
            options=spec["options"]
            require(isinstance(options,list) and 2<=len(options)<=8 and
                    all(type(x) in (float,int) for x in options),
                    "Use 2–8 finite numeric options")
            choices=[numeric(str(x)) for x in options]
            require(len(set(choices))==len(options) and current in choices,
                    f"Choose distinct options including the current value of {field}")
            cases=spec["cases"]
            require(isinstance(cases,list) and cases and all(k in game.cases for k in cases)
                    and len(set(cases))==len(cases) and len(cases)*len(options)<=32,
                    "Use distinct known cases and at most 32 replays per parameter")
            fixed=locks(world)
            result[ident]=dict(label=label,extension=extension,version=meta["version"],
                stage=stage,levels=[s for s,p in game.worlds.items() if p==world],
                file=world.relative_to(game.root).as_posix(),field=field,line=line,
                original=original,options=options,cases=cases,lock=fixed.get(field) or fixed.get("value"),
                ticks=len(options)*sum(game.cases[c]["ticks"] for c in cases))
    return result


def update(world,spec,to):
    require(not spec["lock"],f"Fixed by director {spec['lock']}")
    desired=numeric(to)
    require(desired!=numeric(spec["original"]) and any(desired==float(v) for v in spec["options"]),
            "Choose a different declared option")
    rows=world.read_bytes().decode().splitlines(keepends=True)
    i=spec["line"]-1
    match=re.fullmatch(r"([ \t]*"+re.escape(spec["field"])+r"[ \t]+)"+
                       re.escape(spec["original"])+r"([ \t]*(?:#.*)?(?:\r?\n)?)",rows[i])
    require(match is not None, "Value changed, read the parameter again")
    rows[i]=match[1]+to+match[2]
    return "".join(rows).encode()


def change(game,patch,files):
    require(set(patch)=={"format","parameter","file","from","to","engine","source"} and patch["format"]==1,
            "Expected an Auteur parameter change")
    spec=parameters(game)[patch["parameter"]]
    require(patch["file"]==spec["file"] and patch["from"]==spec["original"] and
            patch["source"]==fingerprint(files) and patch["engine"]==digest(ENGINE),
            "Measurements are stale. Run tune again")
    world=game.worlds[spec["stage"]]
    output=update(world,spec,patch["to"])
    after=dict(files)
    after[spec["file"]]=hashlib.sha256(output).hexdigest()
    reverse={**patch,"from":patch["to"],"to":spec["original"],"source":fingerprint(after)}
    return world,output,reverse


def tune(game,key,jobs=2):
    require(1<=jobs<=4,"Use 1–4 workers")
    files=inventory(game.root)
    binary=digest(ENGINE)
    source=fingerprint(files)
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)/"game"
        copy_source(game.root,root)
        require(inventory(root)==files,"Source changed during copy")
        ref=Project(root)
        spec=parameters(ref)[key]
        require(not spec["lock"], "This value is fixed by the director")
        def evaluate(pair):
            i,option=pair
            original=spec["original"]
            same=float(option)==numeric(original)
            proposal=None
            candidate=ref
            if not same:
                dest=Path(work)/str(i)
                copy_source(root,dest)
                world=dest/spec["file"]
                world.write_bytes(update(world,spec,str(option)))
                candidate=Project(dest)
                proposal={"format":1,"parameter":key,"file":spec["file"],"from":original,"to":str(option),
                          "source":source,"engine":binary}
            checks=[evidence.check(candidate,c) for c in spec["cases"]]
            return dict(option=option,current=same,patch=proposal,checks=checks,
                        passed=all(r["passed"] for r in checks))
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            rows=list(pool.map(evaluate,enumerate(spec["options"])))
        require(inventory(game.root)==inventory(root)==files and digest(ENGINE)==binary,
                "Source or engine changed during measurement")
        return dict(parameter=key,title=game.data["title"],spec=spec,source=source,engine=binary,
                    inputs={c:files[ref.cases[c]["inputs"]] for c in spec["cases"]},rows=rows)


def panel(game,key,out,jobs=2):
    require(not out.exists() and not out.resolve().is_relative_to(game.root),
            "Export to a new file outside the game")
    result=tune(game,key,jobs)
    data=json.dumps(result,separators=(",",":")).replace("<","\\u003c")
    html=Path(__file__).with_name("panel.html").read_text()
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("x") as f:
        f.write(html.replace("__PANEL_DATA__",data))
    return dict(file=str(out.absolute()),parameter=key,source=result["source"],engine=result["engine"])
