"""Measure rule cue origins against dynamic body positions on the decision tick."""
import math

from .evidence import frames, timeline_cues
from .project import require
from .trace import position, recorded


def emitters(project, case, body, sounds, tolerance_mm=1, stage=None, baseline=None, limit=8):
    names = list(dict.fromkeys(k.strip() for k in sounds.split(",")))
    require(1<=len(names)<=16 and all(names),"Choose 1–16 comma-separated sounds")
    require(body>=0 and 0<=tolerance_mm<=100000,"Use a body ID and a tolerance of 0–100000 mm")
    require(1<=limit<=100,"Show 1–100 samples")
    counts = dict.fromkeys(names,0)
    worst = None
    samples = failed = 0
    examples = []
    first_error = None
    with recorded(project,case,baseline) as (game, stream, info):
        require(stage is None or stage in game.worlds, "Unknown stage")
        spec = game.cases[case]
        previous = None
        for row in frames(stream,timeline_cues(game,spec)):
            for cue in row["sounds"]:
                name = cue["name"]
                if name not in counts:
                    continue
                # A rule firing on a cut belongs to the stage before the cut.
                decision = cue["decision_tick"]
                source = previous if decision is not None else row
                if stage is not None and source["level"]!=stage:
                    continue
                counts[name]+=1
                entry = dict(sound=name,picture=row["tick"],decision_tick=decision,stage=source["level"],
                             pcm_frame=row["tick"]*800)
                params = cue["params"]
                if decision is None:
                    entry["error"]="timeline cue"
                elif len(params)<4 or params[0]!="at":
                    entry["error"]="no spatial origin"
                else:
                    pose = position(source["bodies"],body)
                    if pose is None:
                        entry["error"]="no recorded body position"
                    else:
                        samples+=1
                        mm = list(map(int,params[1:4]))
                        center = pose["position"]
                        offset = math.dist(mm,[1000*v for v in center])
                        entry.update(origin_mm=mm, position=center, error_mm=offset)
                        if worst is None or offset>worst["error_mm"]:
                            worst=entry
                        if offset>tolerance_mm:
                            entry["error"]="outside tolerance"
                if "error" in entry:
                    first_error = first_error or entry
                    failed+=1
                if len(examples)<limit:
                    examples.append(entry)
            previous=row
        absent = [name for name,n in counts.items() if not n]
        return dict(case=case,baseline=baseline,stamp=info["stamp"],body=body,stage=stage,
                    tolerance_mm=tolerance_mm,counts=counts,missing=absent,samples=samples,
                    failures=failed,first_error=first_error,worst=worst,examples=examples,
                    passed=not absent and samples>0 and failed==0)
