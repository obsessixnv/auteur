"""Fit an upright side view to a pair of connected X-axis arm motors."""
import json
import math
import re

from .gestures import CONFIDENCE, annotation_page, pose_frames
from .index import lines
from .project import destination, digest, read, require, write_json


MAX_GAP_MS = 100


def duration(ticks):
    require(13<=ticks<=3600,"Use 13–3600 ticks for the arm performance")


def annotate_arm(game,ticks,out):
    duration(ticks)
    return annotation_page(game,dict(format=1,title=game.data["title"],case="Arm",ticks=ticks,
                                     arm=True,maxGapMs=MAX_GAP_MS,controls={}),out)


def hinges(world, joints):
    records = {}
    for _,(key,*fields) in lines(world,world=True):
        if key.partition(".")[0] in joints:
            require(key not in records,f"Duplicate {key}")
            records[key] = fields
    parent = None
    limits = []
    for key in joints:
        info = records.get(key+".joint",[])
        require(len(info)==3 and info[0]=="revolute" and records.get(key+".motor"),
                f"Expected a motorized revolute joint at {key}")
        require(parent is None or parent==info[1],"Elbow must be attached to the upper arm")
        parent = info[2]
        require(list(map(float,records.get(key+".axis",[])))==[1,0,0],f"Expected +X hinge at {key}")
        bounds = list(map(float,records.get(key+".limits",[])))
        require(len(bounds)==2 and -math.pi<=bounds[0]<=0<=bounds[1]<=math.pi,
                f"Expected limits including zero within ±π at {key}")
        limits.append(bounds)
    # A +X motor describes a rotation, not the direction of the bone at
    # zero. Infer that direction from the two pivots on the upper arm and
    # the proximal pivot of the centred forearm.
    def pivot(key):
        point = list(map(float,records.get(key,[])))
        require(len(point)==3 and all(map(math.isfinite,point)),f"Expected three coordinates at {key}")
        return point
    shoulder,elbow = joints
    top = pivot(shoulder+".anchor2")
    bottom = pivot(elbow+".anchor1")
    forearm = pivot(elbow+".anchor2")
    for x,y,z in ([a-b for a,b in zip(top,bottom)],forearm):
        require(y>0 and math.isfinite(y) and math.hypot(x,z)<=1e-6*y,
                "Expected both links hanging along local -Y at zero, with a centred forearm")
    return limits


def fit(frames, width, height, facing, ticks, limits):
    sign = 1 if facing=="right" else -1
    def orientation(a,b):
        x,y = sign*width*(b[0]-a[0]),height*(b[1]-a[1])
        require(math.hypot(x,y)>=1,"Arm segment shorter than one pixel")
        return -math.atan2(x,y)
    samples = []
    for frame in frames:
        ms = frame["ms"]
        require(ms*60<ticks*1000,"Pose falls outside the clip")
        points = [frame["joints"].get(k) for k in ("shoulder","elbow","wrist")]
        if not all(p and p[2]>=CONFIDENCE for p in points):
            continue
        shoulder,elbow,wrist = points
        upper = orientation(shoulder,elbow)
        relative = math.remainder(orientation(elbow,wrist)-upper,math.tau)
        for label,angle,(low,high) in zip(("shoulder","elbow"),(upper,relative),limits,strict=True):
            require(low<=angle<=high,
                    f"{label} at {ms} ms needs {angle:.4f} radians outside [{low}, {high}]")
        samples.append((ms,upper,relative))
    require(len(samples)>=2,"Need at least two confident shoulder, elbow and wrist observations")
    gaps = [b[0]-a[0] for a,b in zip(samples,samples[1:])]
    require(samples[0][0]==0,"Mark shoulder, elbow and wrist together at 0 ms")
    for (start,*_),gap in zip(samples,gaps):
        require(gap<=MAX_GAP_MS,
                f"Missing arm poses between {start} and {start+gap} ms. Keep gaps within {MAX_GAP_MS} ms")
    require((ticks-1)*1000<=60*(samples[-1][0]+MAX_GAP_MS),
            f"Last complete pose at {samples[-1][0]} ms. Mark all three joints within {MAX_GAP_MS} ms of the last tick")

    # Interpolate motor angles, preserving bone lengths. Offline playback can
    # use observations on both sides of a picture, unlike live controls.
    targets,weights = [],[]
    i = 0
    for tick in range(ticks):
        while i+2<len(samples) and samples[i+1][0]*60<tick*1000:
            i += 1
        a,b = samples[i:i+2]
        f = min(1,(tick*1000-60*a[0])/(60*(b[0]-a[0])))
        targets.append([round(a[k]+(b[k]-a[k])*f,7) for k in (1,2)])
        x = min(1,tick/6,(ticks-1-tick)/6)
        weights.append(round(x*x*(3-2*x),7))
    return dict(targets=targets,weights=weights,observed=len(samples),skipped=len(frames)-len(samples),
                largest_gap_ms=max(gaps),last_ms=samples[-1][0])


def helper(ids, table):
    values = [[*pair,w] for pair,w in zip(table["targets"],table["weights"],strict=True)]
    return f"""// 60 Hz. Shoulder and elbow motor targets in radians, then blend weight.
const armSamples = {json.dumps(values,separators=(',',':'))};
function armTarget(joint:number, age:number, original:number):number {{
  const row=armSamples[age];
  if(!row || (joint!=={ids[0]} && joint!=={ids[1]}))return original;
  return original+(row[joint==={ids[0]}?0:1]-original)*row[2];
}}
"""


def clip(game, poses, stage, joints, size, facing, ticks, out=None):
    require(stage in game.worlds,"Unknown stage")
    require(re.fullmatch(r"[1-9][0-9]{0,9},[1-9][0-9]{0,9}",joints),"Use two joint IDs separated by a comma")
    keys = joints.split(",")
    require(keys[0]!=keys[1],"Choose different joints for shoulder and elbow")
    require(re.fullmatch(r"[1-9][0-9]{0,4}x[1-9][0-9]{0,4}",size),"Supply source dimensions as WIDTHxHEIGHT")
    duration(ticks)
    require(facing in ("left","right"),"Use left or right for the facing direction")
    require(poses.is_file() and poses.stat().st_size<=16*1024*1024,"Use a local pose JSON file up to 16 MiB")
    world = game.worlds[stage]
    source,scene = digest(poses),digest(world)
    limits = hinges(world,keys)
    table = fit(pose_frames(read(poses)),*map(int,size.split("x")),facing,ticks,limits)
    ids = list(map(int,keys))
    report = dict(stage=stage,joints=ids,limits=limits,pose_sha256=source,world_sha256=scene,
                  size=size,facing=facing,ticks=ticks,confidence=CONFIDENCE,
                  ranges=[[min(v),max(v)] for v in zip(*table["targets"])],
                  **{k:v for k,v in table.items() if k not in ("targets","weights")})
    require(digest(poses)==source and digest(world)==scene,"Pose or arm changed during fitting")
    if out is not None:
        require(not out.resolve().is_relative_to(game.root),"Export the clip outside the project")
        with destination(out) as folder:
            (folder/"arm.ts").write_text(helper(ids,table),encoding="utf-8",newline="\n")
            report["helper_sha256"] = digest(folder/"arm.ts")
            write_json(folder/"arm.json",{**report,**table})
    return report
