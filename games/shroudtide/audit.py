"""Audit an unedited native --details story trace for the Shroudtide input routes."""
from argparse import ArgumentParser
import csv
import json
from math import dist, isfinite
from pathlib import Path

from shoal import chapters
from sitecraft import DIVER_LIFE, height


SAMPLE=["chapter","hp","flags","phase","slain","action","escapes","hooks","attempts",
        "crossed","paralysed","film","choice","x","z"]


def require(ok,message):
    if not ok:
        raise ValueError(message)


def evidence(trace,route,comparison=None):
    levels=chapters()
    samples={}
    if comparison:
        for row in comparison.read_text().splitlines():
            tick,*values=map(float,row.split())
            samples[int(tick)]=dict(zip(SAMPLE,values,strict=True))
    previous={}
    visited=set()
    scenes=set()
    milestones=[]
    successes=set()
    tick=-1
    worst=0
    worst_plant=0
    end_tick=None
    compared=0
    counts=dict(tow=0,crossing=0,held=0,wave=0,sever=0)
    span_error=0
    csv.field_size_limit(2**26)
    with trace.open() as stream:
        for row in csv.DictReader(stream,delimiter="\t"):
            tick+=1
            require(int(row["tick"])==tick,f"missing frame {tick}")
            d={key:float(v)for pair in row["values"].split() if not pair.startswith("foe")
                for key,v in [pair.split("=",1)]}
            stage=int(d["chapter"])
            scene=levels[stage]
            require(row["level"]==scene["level"],f"wrong district at {tick}")
            visited.add(stage)
            if d["film"]:
                scenes.add(int(d["film"]))
                require(d["freeze"]==0,f"hit-stop leaked into film at {tick}")
            if int(d["flags"]):
                successes.add((stage,int(d["flags"])))
            require(all(isfinite(n) for n in d.values()),f"nonfinite state at {tick}")
            tier=1 if int(d["carried"])&2 else 0
            require(0<=d["hp"]<=DIVER_LIFE[tier],f"life at {tick}")
            if "ui_heart" in d:
                require(d["ui_heart"]==(tier+1 if d["ui_play"] else 0),f"health frame at {tick}")
                if stage!=previous.get("chapter"):
                    # On the entry picture the world has loaded its defaults.
                    # The first rule step consumes the carried upgrade.
                    require(not d["clock"] and not d["ui_play"] and d["ui_hp"]==1 and
                            d["hp"]==DIVER_LIFE[0],f"initial life at {tick}")
                else:
                    require(abs(d["ui_hp"]-d["hp"]/DIVER_LIFE[tier])<.00001,f"life bar at {tick}")
            require(0<=d["breath"]<=100 and 0<=d["flasks"]<=d["vials"],f"supply at {tick}")
            if d["action"]!=7:
                ground=height(scene,d["x"],d["z"])
                require(abs(ground-d["y"])<.00001,f"stance at {tick}")
                worst_plant=max(worst_plant,abs(ground-d["y"]))
                for wall in scene["walls"]+scene["fixtures"]:
                    require(not (wall["x0"]<d["x"]<wall["x1"] and wall["z0"]<d["z"]<wall["z1"]),
                            f"entered {wall['style']} at {tick}")
            if "pay_show" in d:
                if d.get("surf_show"):counts["wave"]+=1
                if d["film"]==6 and d["elapsed"] in (25,26):
                    require(d["pay_show"]==(d["elapsed"]==25),f"stay release at {tick}")
                    counts["sever"]+=1
                if d["pay_show"]:
                    n=int(d["pay_count"])
                    require(1<=n<=40,f"spans at {tick}")
                    points=[tuple(d[f"pay{i}_{a}"]for a in "xyz")for i in range(n+1)]
                    lengths=[dist(p,q)for p,q in zip(points,points[1:])]
                    require(abs(sum(lengths)-d["chain_length"])<.00001,f"paid length at {tick}")
                    require(0<min(lengths) and max(lengths)<.8,f"broken span at {tick}")
                    if d["hooked"]==2:
                        span_error=max(span_error,max(abs(v-sum(lengths)/n)for v in lengths))
                        require(span_error<.025,f"uneven haul at {tick}")
                        counts["crossing" if d["action"]==7 else "tow"]+=1
                    if previous.get("freeze") and previous.get("pay_show"):
                        require(all(d[f"pay{i}_{a}"]==previous[f"pay{i}_{a}"]
                                    for i in range(n+1)for a in "xyz"),f"chain drift at {tick}")
                        counts["held"]+=1
            if d["checkpoint"]:
                require(not previous.get("checkpoint") and d["rest_index"]>=0,f"checkpoint at {tick}")
                milestones.append([tick,"save",scene["level"]])
            if previous.get("chapter")!=stage:
                milestones.append([tick,"area",scene["level"]])
            if d["attempts"]>previous.get("attempts",0):milestones.append([tick,"death"])
            if d["hp"] and previous.get("hp")==0:milestones.append([tick,"recovered"])
            if d["spills"]>previous.get("spills",0):milestones.append([tick,"shield"])
            if d["crossed"]>previous.get("crossed",0):milestones.append([tick,"landing"])
            if d["paralysed"]>previous.get("paralysed",0):milestones.append([tick,"heart"])
            if d["film"] and d["film"]!=previous.get("film"):milestones.append([tick,"film",int(d["film"])])
            if row["outcome"].startswith("won ") and end_tick is None:end_tick=tick
            if tick in samples:
                compared+=1
                for field,target in samples[tick].items():
                    error=abs(d[field]-target)
                    require(error<=(.00051 if field in ("x","z") else 0),
                            f"input plan diverged at {tick}, {field} expected {target}, got {d[field]}")
                    worst=max(worst,error)
            previous=d
    require(tick>0,"empty trace")
    require(compared==len(samples),"missing planned frames")
    if route in ("sever","bind"):
        choice=1 if route=="sever" else 2
        require(visited=={0,1,2,3} and scenes=={1,2,3,4,5,choice+5},"district or film missing")
        require({(0,3),(1,7),(2,15)}<=successes,"side route, key or shortcut missing")
        require(d["choice"]==choice and d["win"]==1 and end_tick,"missing ending")
        require(d["tide"]==(6.4 if choice==1 else 0),"ending water level")
        require(d["phase"]==2 and d["paralysed"]>=1 and d["spills"]>=1,"missing counter")
        require(d["crossed"]>=3 and d["carried"]==7 and d["escapes"]>=1,"missing action")
        require(d["rested"]>=6 and d["attempts"]==0,"missing rest or unexpected death")
        if "pay_show" in d:
            require(min(counts[k] for k in ("tow","crossing","held","wave"))>0,
                    f"missing moving iron or brine evidence {counts}")
            require(counts["sever"]==(2 if choice==1 else 0),"missing cut or release")
    elif route=="fall":
        require(not end_tick and d["attempts"]==1 and d["hp"]==DIVER_LIFE[0] and d["action"]==0,"recovery")
        require(any(tag=="recovered" for _,tag,*_ in milestones),"missing recovery")
    return dict(route=route,ticks=tick,seconds=round(tick/60,3),outcome=row["outcome"],won_at=end_tick,
                final_hash=row["hash"],compared=compared,max_position_error=round(worst,7),
                max_floor_error=round(worst_plant,8),
                totals={key:int(d[key])for key in ("slain","wounds","attempts","escapes","spills",
                                                "crossed","paralysed","hooks","rested","active")},
                events=milestones,spans=counts if "pay_show" in d else None,
                max_haul_error=round(span_error,7) if "pay_show" in d else None)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("trace",type=Path)
    p.add_argument("--route",choices=("sever","bind","fall"))
    p.add_argument("--compare",type=Path)
    a=p.parse_args()
    print(json.dumps(evidence(a.trace,a.route or a.trace.stem,a.compare),indent=2))
