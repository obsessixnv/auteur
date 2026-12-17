"""Read the rigid poses, glTF vertices and walkable surfaces from an exported Vesper game."""
import base64
import csv
import json
import math
import re
import struct


def points(model):
    a=json.loads(model.read_bytes())
    k=a["meshes"][0]["primitives"][0]["attributes"]["POSITION"]
    attr=a["accessors"][k]
    v=a["bufferViews"][attr["bufferView"]]
    buf=base64.b64decode(a["buffers"][v["buffer"]]["uri"].split(",",1)[1])
    start=attr.get("byteOffset",0)+v.get("byteOffset",0)
    stride=v.get("byteStride",12)
    assert attr["componentType"]==5126 and attr["type"]=="VEC3"
    p=set(struct.unpack_from("<3f",buf,start+i*stride)for i in range(attr["count"]))
    return max(math.hypot(*q)for q in p),p


def clearance(body,shape,ground):
    x,y,z,a,b,c,d=body
    r,mesh=shape
    patches=[g for g in ground if g[0]<=x+r and g[2]>=x-r and g[1]<=z+r and g[3]>=z-r]
    if not patches:
        raise ValueError(f"No ground for {body}")
    a0=2*(a*b+c*d)
    b0=1-2*(a*a+c*c)
    c0=2*(b*c-a*d)
    if len(patches)==1 and patches[0][4]==patches[0][5]:
        return y-patches[0][4]+min(a0*i+b0*j+c0*k for i,j,k in mesh)
    u=1-2*(b*b+c*c),2*(a*b-c*d),2*(a*c+b*d)
    w=2*(a*c-b*d),2*(b*c+a*d),1-2*(a*a+b*b)
    low=math.inf
    for i,j,k in mesh:
        p=x+u[0]*i+u[1]*j+u[2]*k
        q=z+w[0]*i+w[1]*j+w[2]*k
        for g in patches:
            if g[0]<=p<=g[2] and g[1]<=q<=g[3]:
                t=(q-g[1])/(g[3]-g[1])
                if len(g)>6:
                    t=(min(g[6]-1,math.floor(t*g[6]))+.5)/g[6]
                low=min(low,y+a0*i+b0*j+c0*k-g[4]-t*(g[5]-g[4]))
                break
    return low


def anchor(body,x,y,z):
    px,py,pz,a,b,c,d=body
    u,v,w=2*(b*z-c*y),2*(c*x-a*z),2*(a*y-b*x)
    return (px+x+d*u+b*w-c*v,py+y+d*v+c*u-a*w,pz+z+d*w+a*v-b*u)


def road_ground(game):
    script=(game/"rules/main.ts").read_text()
    areas=re.search(r"\bconst\s+areas\s*(?::\s*District\s*\[\s*\]\s*)?=\s*",script)
    if not areas:
        raise ValueError("No district table in the exported game")
    return json.JSONDecoder().raw_decode(script,areas.end())[0][0]["ground"]


def models(game,ids,world="scene.world"):
    lines=(game/world).read_text().splitlines()
    parts=dict(line.split(".model ")for line in lines if ".model " in line)
    names=[parts[str(i)]for i in ids]
    return names,{n:points(game/n)for n in set(names)}


def poses(trace,ids,start,end):
    """Yield the entire requested subset at each tick, accumulating sparse changes from tick one."""
    if not 0<=start<=end:
        raise ValueError("Expected 0 <= start <= end")
    ids=set(ids)
    pose={}
    expected=start
    csv.field_size_limit(8*1024*1024)
    with trace.open() as f:
        for row in csv.DictReader(f,delimiter="\t"):
            tick=int(row["tick"])
            if tick>end:
                break
            terms=row["static_updates"].split()
            for off in range(0,len(terms),8):
                idx=int(terms[off])
                if idx in ids:
                    pose[idx]=tuple(map(float,terms[off+1:off+8]))
            if tick<start:
                continue
            if tick!=expected or pose.keys()!=ids:
                raise ValueError(f"Expected tick {expected}, found {tick}, missing bodies {sorted(ids-pose.keys())}")
            yield tick,pose.copy(),row
            expected+=1
    if expected!=end+1:
        raise ValueError(f"Trace ended before tick {expected}")
