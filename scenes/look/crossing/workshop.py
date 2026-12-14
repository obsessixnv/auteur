"""Joinery in metres. Use the tarn hut's frame, mesh and PNG writers."""
import base64
import json
from math import hypot, sin, cos, pi, tau
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
MODELS = HERE/"models"
MODELS.mkdir(exist_ok=True)
sys.path.insert(0,str(HERE.parent/"semi-realistic"))
sys.path.insert(0,str(HERE.parent/"realistic"))
import forms
import paint
from forms import (IDENTITY, Frame, Mesh, RGB, add, sub, mul, mix, norm,
                   cross, product, turn_x, turn_y, turn_z, vec, world, bodies)

SEED = 51027
forms.MODELS = paint.MODELS = MODELS
forms.SEED = paint.SEED = SEED
paint.N = paint.Noise(1)
N = paint.N
world[0] = "# Cima Alta. Rebuild with python3 -B scenes/look/crossing/build.py."
parts = {}


def dot(a,b):
    return sum(i*j for i,j in zip(a,b))


def point(axis,v,u=0,w=0):
    a = [0]*3
    a[axis] = v
    a[(axis+1)%3] = u
    a[(axis+2)%3] = w
    return tuple(a)


def face(mesh,points,normal,uv=None):
    """Orient an outside face after mirroring the left and right parts."""
    a,b,c = points[:3]
    if dot(cross(sub(b,a),sub(c,a)),normal) < 0:
        points = points[::-1]
        if uv:
            uv = uv[::-1]
    mesh.face(points,uv)


def save(m,name,finish,what):
    # The glTF writer's output is identical either way. Keep the vertex
    # bytes in a sibling file to make git diffs on these props legible.
    m.save(name,finish)
    path = MODELS/(name+".gltf")
    data = json.loads(path.read_text())
    payload = data["buffers"][0]
    content = base64.b64decode(payload["uri"].split(",")[1])
    payload["uri"] = name+".bin"
    (MODELS/payload["uri"]).write_bytes(content)
    path.write_text(json.dumps(data,indent=2)+"\n")
    (MODELS/(name+".recipe")).write_text(
        f"provider fixture\nprompt Cima Alta, {what}, {finish} surface\nseed {SEED}\n"
        f"scale 1\ntriangles {len(m.indices)//3}\ncost 0\n")
    return name


# Texture extent in metres. Signs are laid out once per facing instead.
EXTENT = {
    "ivory":(1.47,.38), "cherry":(2.7,.73), "varnish":(1.7,.38), "spruce":(2.2,.37),
    "water":(19.,11.), "rail":(1.3,.24), "brass":(.87,.41), "steel":(1.2,.48),
    "pane":(.62,.85), "copper":(2.5,1.52), "granite":(2.9,1.6)
}


def board(size,finish,bevel=.004):
    """A plank, with separately mapped arrises, end grain and lettering."""
    key = size,finish,bevel
    if key in parts:
        return parts[key]
    m = Mesh()
    radius = mul(size,.5)
    b = min(bevel,min(radius)*.60)
    inside = [x-b for x in radius]
    s,t = EXTENT.get(finish,(1,.25))
    for k in range(3):
        i,j=(k+1)%3,(k+2)%3
        for sign in (-1,1):
            points=[]
            uv=[]
            for a,c in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                p=point(k,radius[k]*sign,a*inside[i],sign*c*inside[j])
                points.append(p)
                if finish not in EXTENT:
                    # Side panel text faces out on both sides of the coach.
                    uv.append((.5+.493*a*sign,.5-.493*c*sign) if k==2 else
                              (.02+.01*a,.02+.01*c))
                else:
                    u,v = (i,j) if size[i]>=size[j] else (j,i)
                    uv.append((.5+p[u]/s,.5-p[v]/t))
            m.face(points,uv)
            if not b:
                continue
            for other in (-1,1):
                def edge(x,cap):
                    return point(k,x*inside[k],sign*(radius[i] if cap else inside[i]),
                                 other*(inside[j] if cap else radius[j]))
                pts = [edge(-1,1),edge(1,1),edge(1,0),edge(-1,0)]
                surf = [(.5+x*inside[k]/s,.042+c*b/t) for x,c in
                        [(-1,0),(1,0),(1,1),(-1,1)]]
                face(m,pts,point(k,0,sign,other),surf)
    if b:
        for i in range(8):
            signs = [1 if i & (1<<j) else -1 for j in range(3)]
            pts=[tuple(signs[j]*(radius[j] if j==k else inside[j]) for j in range(3))
                for k in range(3)]
            face(m,pts,signs,[(.01,.07),(.02,.07),(.02,.08)])
    name = f"{finish}-{len(parts)+1:02d}"
    parts[key] = save(m,name,finish,"bevelled board "+vec(size)+" m")
    return name


def turned(name,finish,profile,steps=24,radial=False):
    """Revolve a section around local Z. Start and end inside the hub."""
    m=Mesh()
    rings=[]
    limit=max(r for r,z in profile)
    for r,z in profile:
        rings.append([(r*cos(i*tau/steps),r*sin(i*tau/steps),z) for i in range(steps)])
    arcs=[0.]
    for a,b in zip(profile,profile[1:]):
        arcs.append(arcs[-1]+hypot(*sub(a,b)))
    for k,(a,b) in enumerate(zip(rings,rings[1:])):
        for j in range(steps):
            i=(j+1)%steps
            corners=[(a[j],j,k),(a[i],j+1,k),(b[i],j+1,k+1),(b[j],j,k+1)]
            if profile[k][0]==0:
                corners.pop(1)
            elif profile[k+1][0]==0:
                corners.pop(2)
            points=[p for p,_,_ in corners]
            if radial and profile[k][0]!=profile[k+1][0]:
                uv=[(.5+.47*x/limit,.5-.47*y/limit) for x,y,z in points]
            else:
                uv=[(step/steps,arcs[index]/arcs[-1]) for _,step,index in corners]
            m.face(points,uv)
    return save(m,name,finish,"turned "+name.replace("-"," "))


def tube(length,radius,finish,bevel=None):
    key="round",finish,length,radius,bevel
    if key not in parts:
        cap=min(length/4,radius/3,bevel if bevel is not None else radius*.18)
        a=length*.5
        profile=[(0,-a),(radius-cap,-a),(radius,-a+cap),(radius,a-cap),(radius-cap,a),(0,a)]
        name=f"{finish}-round-{len(parts)+1:02d}"
        parts[key]=turned(name,finish,profile,16 if radius<.04 else 32)
    return parts[key]


class Bench(Frame):
    def child(self,p,q=IDENTITY):
        return Bench(self.at(p),product(self.q,q))

    def plank(self,p,size,finish,tint=None,q=IDENTITY,bevel=.004):
        return self.body(p,size,tint,q,board(size,finish,bevel))

    def post(self,a,b,width,depth,finish,tint=None,bevel=.004):
        v=sub(b,a)
        delta=norm(v)
        q=norm((*cross((1,0,0),delta),1+delta[0])) if delta[0]>-.99999 else turn_y(pi)
        length=round(hypot(*v),6)
        return self.plank(mix(a,b,.5),(length,width,depth),finish,tint,q,bevel)

    def pin(self,p,r,length,finish,tint=None,q=IDENTITY):
        return self.body(p,(2*r,2*r,length),tint,q,tube(length,r,finish))

    def wire(self,a,b,r,finish,tint=None):
        d=sub(b,a)
        e=norm(d)
        q=norm((*cross((0,0,1),e),1+e[2])) if e[2]>-.99999 else turn_y(pi)
        return self.pin(mix(a,b,.5),r,round(hypot(*d),6),finish,tint,q)
