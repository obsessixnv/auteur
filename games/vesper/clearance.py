"""Camera clearance for tall visual parts that have low or no walking colliders."""
from math import hypot
from pathlib import Path


# Each post bounds a vertical strip of one model. Keep the two columns
# and the suspended bell separate so the camera can look over a low part.
# Local X, Z, bottom, top and radius in metres.
POSTS = {
    "keep_stand": [(-.61,0,.25,3.54,.212),(.61,0,.25,3.54,.212),(0,0,1.42,2.88,.515)],
    "keep_lamp": [(0,0,.21,2.71,.491)],
    "keep_lamplighter": [(0,0,.26,3.226,.218),(-.528,0,2.04,3.011,.218),(.528,0,1.87,3.011,.218)],
    "keep_cresset": [(0,0,-.982,.689,.389)],
    "keep_finial": [(0,0,.22,2.21,.244)],
}


def posts(lines):
    elements={}
    for line in lines:
        name,_,value=line.partition(" ")
        key,_,field=name.partition(".")
        if field in {"body","model","position","rotation"} and key.isdigit():
            elements.setdefault(int(key),{})[field]=value
    result=[]
    for _,obj in sorted(elements.items()):
        if obj.get("body")!="static" or "model" not in obj:
            continue
        model=Path(obj["model"]).stem
        if model.startswith("keep_rag_"):
            strips=[(0,0,.31,9.23,.106)]
        elif model in POSTS:
            strips=POSTS[model]
        else:
            continue
        x,y,z=map(float,obj["position"].split())
        a,b,c,d=map(float,obj.get("rotation","0 0 0 1").split())
        if a or c:
            raise ValueError(f"{model} needs an upright camera volume")
        n=hypot(b,d)
        sine=2*b*d/(n*n)
        cosine=(d*d-b*b)/(n*n)
        for u,v,low,high,r in strips:
            result.append([round(x+cosine*u+sine*v,4),round(z+cosine*v-sine*u,4),
                           round(y+low,4),round(y+high,4),r])
    return result
