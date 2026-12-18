"""An artist's priorities live in a versioned project file, outside the engine."""
import math
import re

from ..project import name, require


# Where a percentage is used the unit is always 0–100.
LIMITS = {
    "min_samples": (1,524288),
    "min_area_pct": (0,100),
    "max_area_pct": (0,100),
    "min_visible_pct": (0,100),
    "min_textured_pct": (0,100),
    "min_colour_texels": (0,1e6),
    "min_normal_texels": (0,1e6),
    "min_edge_luma": (0,255),
    "max_dark_pct": (0,100),
    "max_bright_pct": (0,100),
    "max_rival_luma": (0,255),
    "max_copies": (1,1e6),
}


def fields(obj, required, optional=()):
    require(isinstance(obj,dict) and set(required)<=obj.keys()<=set(required)|set(optional),
            f"Expected fields {', '.join(required)} and optional {', '.join(optional)}")


def words(value):
    require(isinstance(value,str) and value.strip() and len(value)<=320,
            "Give the art direction in 1–320 characters")


def bounded(n, lo, hi, label):
    require(type(n) in (int,float) and lo<=n<=hi and math.isfinite(n), f"Invalid {label} ({lo}–{hi})")


def rectangle(n, key):
    require(isinstance(n,list) and len(n)==4,f"Use [left,top,right,bottom] for {key}")
    for x in n:
        bounded(x,0,1,key)
    require(n[0]<n[2] and n[1]<n[3],f"Empty {key} window")


def intervals(text):
    require(isinstance(text,str) and 1<=len(text)<=12288, "Expected stable IDs or ID intervals")
    spans = []
    for field in text.split(","):
        require(re.fullmatch(r"[0-9]{1,20}(:[0-9]{1,20})?",field), f"Invalid ID interval {field!r}")
        a, b = field.split(":") if ":" in field else (field,field)
        a,b = int(a),int(b)
        require(a<=b<1<<64, "Use increasing unsigned ID intervals")
        spans.append((a,b))
    return spans


def validate(data, ticks):
    fields(data, ["format","place","intent","subjects","views"],["history","motif","size","step","render"])
    require(type(data["format"]) is int and data["format"]==1, "Expected art direction format 1")
    for field in ("place","intent","history","motif"):
        if field in data:
            words(data[field])
    size=data.get("size",[1280,720])
    step=data.get("step",3)
    require(isinstance(size,list) and len(size)==2 and all(type(n)is int and 0<n<=8192 for n in size)
            and math.prod(size)<=8_388_608,"Invalid art direction picture size")
    require(type(step)is int and step in range(1,16,2)
            and math.prod((n+step-1)//step for n in size)<=524288,"Use an odd step in 1–15 and at most 524288 samples")
    profile=data.get("render","pbr")
    require(profile in ("geometry","pbr","balanced","judge","rays"),"Invalid art direction render profile")
    subjects=data["subjects"]
    require(isinstance(subjects,dict) and 1<=len(subjects)<=32,"Name 1–32 subjects")
    spans=[]
    for key, desc in subjects.items():
        name(key)
        fields(desc,["ids","purpose"],["material","construction","wear"])
        spans.append(intervals(desc["ids"]))
        for attr in desc.keys()-{"ids"}:
            words(desc[attr])
    require(sum(map(len,spans))<=256, "Use at most 256 ID intervals")
    views=data["views"]
    require(isinstance(views,list) and 1<=len(views)<=6,"Give 1–6 views")
    previous=-1
    used=set()
    for v in views:
        fields(v,["tick","read","focus","checks"],["level","exclude"])
        t=v["tick"]
        require(type(t)is int and previous<t<=min(ticks,216000),
                "View ticks must increase within the recording through tick 216000")
        previous=t
        if "level" in v:
            name(v["level"])
        if "exclude" in v:
            require(isinstance(v["exclude"],list) and len(v["exclude"])<=8, "Use up to eight exclusion rectangles")
            for rect in v["exclude"]:
                rectangle(rect,"exclude")
        words(v["read"])
        checks=v["checks"]
        require(isinstance(checks,dict) and 1<=len(checks)<=8 and checks.keys()<=subjects.keys()
                and isinstance(v["focus"],str) and v["focus"] in checks,
                "Give checks for the focus and up to seven other named subjects")
        used.update(checks)
        for obj in checks.values():
            fields(obj,[],[*LIMITS,"centre"])
            require(obj,"Each subject needs a limit")
            for key,n in obj.items():
                if key=="centre":
                    rectangle(n,key)
                else:
                    bounded(n,*LIMITS[key],key)
                    if key in ("min_samples","max_copies"):
                        require(type(n)is int, f"Use an integer for {key}")
            require(obj.get("min_area_pct",0)<=obj.get("max_area_pct",100),"Inverted screen area limits")
    require(used==subjects.keys(),"Unused subjects in the brief")
    return spans
