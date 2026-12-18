"""Reconstruct a short, read-only view of one visit to a level."""
from pathlib import Path
import tempfile

from . import physics
from .evidence import frames, timeline_cues
from .index import lines
from .project import Project, copy_source, digest, inventory, require
from .trace import fingerprint, recorded


def camera(text):
    """The recorded eye, target and vertical field of view of the active camera."""
    parts = text.split()
    require(len(parts)==8, "Missing camera in spatial observation")
    return dict(id=parts[0],position=list(map(float,parts[1:4])),target=" ".join(parts[4:7]),
                fov=float(parts[7]))


def poses(row):
    return _poses(row["bodies"]+" "+row["static_updates"])


def _poses(text):
    words=text.split()
    require(len(words)%8==0,"Incomplete spatial observation")
    return [[words[i],*map(float,words[i+1:i+8])] for i in range(0,len(words),8)]


def window(game,case,at,radius,files):
    """Match the spatial rerun to a normal replay, including transitions and resets."""
    spec=game.cases[case]
    require(0<=at<=spec["ticks"],"Picture is outside the recording")
    require(0<=radius<=120,"Choose a radius of 0–120 pictures")
    first=max(0,at-radius)
    end=min(at+radius,spec["ticks"])
    cues=timeline_cues(game,spec)
    with recorded(game,case) as (_,stream,report):
        stamp=report["stamp"]
        require(stamp["source"]==fingerprint(files),"Source changed before replay")
        expected, motion = {}, {}
        for row in frames(stream,cues):
            if row["tick"]>end:
                break
            if row["tick"]>=first:
                expected[row["tick"]]=(row["level"],row["local"],row["hash"],row["view"])
                if "physics" in spec:
                    motion[row["tick"]]=physics.measurements(row,spec["physics"])
        stage,local,_,_=expected[at]
        first=max(first,at-local)
        while end>at and expected[end][:2]!=(stage,local+end-at):
            end-=1
        samples=verified_samples(game,case,first,end,files,expected,cues)
    clip=dict(case=case,at=at,stage=stage,stamp=stamp,frames=samples)
    if motion:
        clip["limits"]=spec["physics"]
        for sample in samples:
            sample["physics"]=motion[sample["picture"]]
    return clip


def verified_samples(game,case,first,end,files,expected,cues,inputs=None):
    """Replay a bounded spatial span against already verified campaign observations."""
    spec=game.cases[case]
    require(0<=first<=end<=spec["ticks"] and end-first<=240,"Invalid spatial span")
    with tempfile.TemporaryDirectory() as work:
        tmp=Path(work)
        copy_source(game.root,tmp/"game")
        copy=Project(tmp/"game",engine=game.engine)
        require(inventory(copy.root)==files,"Source changed before spatial run")
        start=spec.get("stage")
        mounted=any(field.endswith((".mount",".panel")) for path in copy.worlds.values()
                    for _,(field,*_) in lines(path,world=True))
        args=["--inputs",inputs if inputs is not None else copy.local(spec["inputs"]),"--from",str(first),"--ticks",str(end-first),
              "--details","mounted" if mounted else "spatial","--hashes",tmp/"states","--trace",tmp/"frames"]
        if start:
            args.extend(["--levels",copy.local(start+".levels")])
        copy.run("run",args,start,timeout=300,capture_output=True,text=True)
        require((tmp/"frames").stat().st_size<=64*1024*1024,
                "Spatial window exceeds 64 MiB. Reduce the radius.")
        samples=[]
        with (tmp/"frames").open() as stream:
            for row in frames(stream,cues,first):
                tick=row["tick"]
                require(expected[tick]==(row["level"],row["local"],row["hash"],row["view"]),
                        f"Replay differs at picture {tick}")
                samples.append(dict(picture=tick,local=row["local"],hash=row["hash"],
                    updates=poses(row),contacts=row["contacts"].split(),
                    camera=camera(row["view"]),
                    event=row["event"],sounds=[s["name"] for s in row["sounds"]],
                    controls=row["controls"].split()))
                if mounted:
                    require("mounts" in row,"Missing mounted poses in spatial observation")
                    samples[-1]["mounts"]=_poses(row["mounts"])
                    if row.get("stretch"):
                        samples[-1]["stretch"]={k:float(v) for k,v in
                            (pair.split("=",1) for pair in row["stretch"].split())}
                    if row.get("panels"):
                        parts=row["panels"].split()
                        require(len(parts)%10==0,"Incomplete screen artwork observation")
                        samples[-1]["panels"]=[[parts[i],*map(float,parts[i+1:i+10])]
                                               for i in range(0,len(parts),10)]
        require(len(samples)==end-first+1,"Missing pictures in spatial replay")
    return samples


def moment(game,case,at,query="",limit=20):
    """Report source and observed positions for a stable ID, model or body kind."""
    from .scene import source
    from .sightline import screen_center
    require(1<=limit<=100,"Use limit 1–100")
    files=inventory(game.root)
    clip=window(game,case,at,0,files)
    row=clip["frames"][0]
    world=source(game,clip["stage"])
    lookup={o["id"]:o for o in world["objects"]}
    contacts={}
    for pair in row["contacts"]:
        a,b=pair.split(":")
        contacts.setdefault(a,[]).append(b)
        contacts.setdefault(b,[]).append(a)
    results=[]
    for key,*v in row["updates"]:
        obj=lookup.get(key,{})
        if query.isdigit() and key!=query:
            continue
        if not any(query.casefold() in obj.get(k,"").casefold() for k in ("kind","model","shape","skin","deform")) and query not in key:
            continue
        results.append(dict(id=key,authored=obj or None,position=v[:3],quaternion=v[3:],touching=contacts.get(key,[])))
    results.sort(key=lambda o:(o["id"]!=query,int(o["id"])))
    for body in results[:limit]:
        body["screen_center"]=screen_center(row["camera"],body["position"])
    if "mounts" in row:
        fields=dict((key,args[0]) for _,(key,*args) in lines(game.worlds[clip["stage"]],world=True)
                    if key.endswith((".model",".mount",".span")))
        visible=[]
        stretch=row.pop("stretch",{})
        for key,*v in row["mounts"]:
            model=fields[key+".model"]
            if query.isdigit() and key!=query:
                continue
            if query not in key and query.casefold() not in ("mount "+model).casefold():
                continue
            visible.append(dict(id=key,parent=fields[key+".mount"],model=model,position=v[:3],
                                quaternion=v[3:],screen_center=screen_center(row["camera"],v[:3])))
            if key in stretch:
                visible[-1].update(target=fields[key+".span"],length=stretch[key])
        row["mounts"]=visible[:limit]
        row["total_mounts"]=len(visible)
    if "panels" in row:
        panels={}
        for key,*v in row["panels"]:
            if query not in key and query.casefold()!="panel":
                continue
            panels.setdefault(key,[]).append(dict(rect=v[:4],crop=v[4:8],opacity=v[8]))
        row["panels"]=[dict(id=k,quads=q) for k,q in list(panels.items())[:limit]]
        row["total_panels"]=len(panels)
    require(inventory(game.root)==files and digest(game.engine)==clip["stamp"]["engine"],
            "Source or engine changed during inspection")
    return dict(case=case,stage=clip["stage"],stamp=clip["stamp"],total=len(results),bodies=results[:limit],
                file=world["file"],projection="16:9 center, normalized from top left. Null outside. No occlusion test.",
                **{k:v for k,v in row.items() if k not in ("updates","contacts")})
