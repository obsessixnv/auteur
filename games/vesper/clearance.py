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
    # Only the middle clock stands between two playable walks. The arm
    # can enter its arches from either side. The two piers, the dial,
    # the maintenance gallery and the moving weight have separate stops.
    "keep_clock_masonry2": [
        *((s*12.531,z,-39,23,1.81) for s in (-1,1) for z in (-2.482,-1.301,.163)),
        *((s*10.79,-3.548,-6.8,5.11,.732) for s in (-1,1)),
        *((s*14.29,-3.123,-32.,5.11,.949) for s in (-1,1)),
        *((2*k,.464,-10.97,10.82,1.713) for k in range(-5,6)),
        *((2*k,-2.047,-1.859,2.638,1.486) for k in range(-5,6)),
        *((1.52*k,2.057,-11.682,1.177,.937) for k in range(-2,3)),
    ],
    # At full combat zoom the western pendulum can swing into the
    # last few centimetres of the arm when the traveller hugs the rail.
    "keep_clock_masonry1": [(x,2.411,-6.12,1.4,.74) for x in (-1.75,0,1.75)],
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
            # At shoulder height only the pole is solid. Above it the brocade
            # and spar project almost two metres over the lane.
            strips=[(0,0,.26,9.43,.225),(.39,.17,4.2,9.35,.49),
                    (1.11,.17,4.2,9.35,.61),(1.72,.1,8.35,9.43,.32)]
        elif model.startswith("keep_march_elm"):
            # A walk blocker stops at the stone planter. Include the
            # trunk as far as the first fork, high above the kerb.
            strips=[(0,0,.47,4.77,.524)]
        elif model.startswith("keep_house") and model.endswith("_1"):
            # Projecting gallery on houses with the deep upper storey.
            width=int(model.removeprefix("keep_house").split("_")[0])
            strips=[(j-(width-1)/2,1.02,3.33,5.29,.657)for j in range(width)]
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
