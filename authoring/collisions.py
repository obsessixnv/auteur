"""Replay a failed motion check with one nearby static collider disabled per trial."""
from math import hypot
from pathlib import Path
import tempfile

from . import evidence, geometry, physics, scene, spatial
from .index import lines
from .project import Project, copy_source, digest, inventory, require, version
from .sightline import local, sub
from .trace import fingerprint


def distance_bound(a, pose, b, other):
    """Distance from b's centre to a's primitive, less b's enclosing radius."""
    x,y,z = map(abs,local(sub(other[:3],pose[:3]),pose[3:]))
    u,v,w = a["dims"]
    if a["collider"]==0:
        distance = hypot(max(0,x-u/2),max(0,y-v/2),max(0,z-w/2))
    elif a["collider"]==1:
        distance = hypot(x,y,z)-u
    else:
        distance = hypot(x,max(0,y-v/2),z)-u
    u,v,w = b["dims"]
    radius = (hypot(u,v,w)/2,u,u+v/2)[b["collider"]]
    return distance-radius


def nearby(game, files, metric, breach, samples):
    stage, subject = breach["level"], str(breach["subject"])
    data = scene.source(game,stage)
    shapes = geometry.preview(game,data,files,meshes=False)
    objects = {o["id"]:o for o in data["objects"]+shapes["implicit"] if "collider" in o}
    path = game.worlds[stage]
    fixed = scene.locks(path)
    fields = {key:(n,values) for n,(key,*values) in lines(path,world=True)}
    targets = [subject]
    if metric=="anchor_error":
        require(subject+".joint" in fields,"Missing joint declaration")
        targets = fields[subject+".joint"][1][1:3]
    require(targets and all(k in objects for k in targets),"Missing motion subject")
    candidates = []
    skipped = {"fixed":0,"disabled":0}
    for key,obj in objects.items():
        if obj["kind"]!="static":
            continue
        field = key+".collision"
        if key in fixed or field in fixed:
            skipped["fixed"]+=1
        elif fields.get(field,(None,[]))[1]==["off"]:
            skipped["disabled"]+=1
        else:
            require(key+".body" in fields,"Missing static body declaration")
            candidates.append(key)
    poses, nearest = {}, {}
    for sample in samples:
        poses.update({k:v for k,*v in sample["updates"]})
        for key in candidates:
            for target in targets:
                if key==target or objects[target]["kind"]!="dynamic":
                    continue
                a,b = objects[key],objects[target]
                p,q = poses[key],poses[target]
                gap = max(0.,distance_bound(a,p,b,q),distance_bound(b,q,a,p))
                rank = (gap,sample["picture"],int(target))
                if key not in nearest or rank<nearest[key]:
                    nearest[key]=rank
    ranked = []
    for key in sorted(nearest,key=lambda k:(nearest[k][0],int(k))):
        gap,tick,target = nearest[key]
        line = fields[key+".body"][0]
        ranked.append(dict(body=int(key),declaration=line,model=objects[key].get("model"),
                           field=key+".collision",existing_line=fields.get(key+".collision",(None,))[0],
                           near_body=target,picture=tick,gap_bound_m=gap))
    return dict(file=data["file"],levels=data["levels"],skipped=skipped), ranked


def modified(text, change):
    rows = text.splitlines(keepends=True)
    field = change["field"]
    if change["existing_line"]:
        i = change["existing_line"]-1
        head,sep,comment = rows[i].partition("#")
        require(head.split()==[field,"on"],"Expected an enabled collider")
        rows[i] = field+" off"+(" #"+comment if sep else "\n")
    else:
        rows.insert(change["declaration"],field+" off\n")
    return "".join(rows)


def sample_at(path, tick, metric):
    with path.open() as stream:
        for row in evidence.frames(stream,{}):
            if row["tick"]==tick:
                return dict(level=row["level"],local=row["local"],sample=dict(physics.samples(row)).get(metric))
    raise ValueError("Missing picture in trial")


def divergence(states, hashes, tick):
    first, count = None, 0
    for i,(before,after) in enumerate(zip(states,hashes,strict=True)):
        if before!=after:
            if first is None:
                first=i
            count+=1
    timing="none"
    if first is not None:
        timing = "at_breach" if first==tick else "before_breach" if first<tick else "after_breach"
    return dict(first=first,different_states=count,divergence=timing)


def collisions(project, case, metric=None, baseline=None, budget=3):
    require(1<=budget<=8,"Use a budget of 1–8 colliders")
    binary = digest(project.engine)
    game, files = (version(project.root,baseline,engine=project.engine) if baseline else
                   (project,inventory(project.root)))
    spec = game.cases[case]
    limits = spec.get("physics",{})
    require(limits and (metric is None or metric in limits),"Set a matching physics limit on this case first")
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        copy_source(game.root,tmp/"game")
        clone = Project(tmp/"game",engine=project.engine)
        require(inventory(clone.root)==files,"Source changed before replay")
        original = digest(clone.local(spec["inputs"]))
        control, states, _ = evidence.replay(clone,case,tmp)
        failures = [(r["first_failure"]["tick"],k) for k,r in control["physics"].items()
                    if r["first_failure"] and (metric is None or k==metric)]
        result = dict(case=case,baseline=baseline,source=fingerprint(files),engine=binary,
                      input_sha256=original,control=control,metric=metric,budget=budget,trials=[])
        if failures:
            tick,metric = min(failures)
            breach = control["physics"][metric]["first_failure"]
            first = tick-min(2,breach["local"])
            cues = evidence.timeline_cues(clone,spec)
            with (tmp/"trace").open() as stream:
                expected = {r["tick"]:(r["level"],r["local"],r["hash"],r["view"])
                            for r in evidence.frames(stream,cues) if first<=r["tick"]<=tick}
            samples = spatial.verified_samples(clone,case,first,tick,files,expected,cues)
            source, ranked = nearby(clone,files,metric,breach,samples)
            result.update(metric=metric,breach=breach,world=source,candidates=len(ranked),
                          truncated=len(ranked)>budget)
            world = clone.worlds[breach["level"]]
            text = world.read_text()
            for i,change in enumerate(ranked[:budget]):
                folder = tmp/str(i)
                folder.mkdir()
                world.write_text(modified(text,change))
                require(digest(clone.local(spec["inputs"]))==original,"Trial modified inputs")
                trial, hashes, _ = evidence.replay(clone,case,folder)
                changed = {k:dict(before=v,after=trial["peaks"].get(k)) for k,v in control["peaks"].items()
                           if v!=trial["peaks"].get(k)}
                result["trials"].append(dict(disabled=change,**divergence(states,hashes,tick),
                    changed_peaks=changed,at_breach=sample_at(folder/"trace",tick,metric),
                    result=trial,restored_check=trial["physics"][metric]["passed"]))
        require(inventory(game.root)==files and digest(game.engine)==binary,"Source or engine changed during trials")
    return result
