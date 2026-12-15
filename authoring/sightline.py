"""Find possible obstructions between the recorded camera and a body's center."""
from math import dist, hypot, radians, sqrt, tan

from . import geometry, scene, spatial
from .project import digest, inventory, require


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b,strict=True))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def cross(a,b):
    x,y,z=a
    u,v,w=b
    return (y*w-z*v,z*u-x*w,x*v-y*u)


def unit(a):
    length=hypot(*a)
    require(length>1e-10,"Camera has no usable direction")
    return tuple(t/length for t in a)


def local(v,q):
    # Rotate a displacement by the inverse orientation of a collider.
    axis,w=q[:3],q[3]
    c=cross(axis,v)
    return tuple(x+2*(a-w*b) for x,a,b in zip(v,cross(axis,c),c))


def slab(p,d,sizes):
    lo,hi=0.,1.
    for x,v,length in zip(p,d,sizes,strict=True):
        radius=length/2
        if abs(v)<1e-10:
            if abs(x)>radius:
                return None
            continue
        a,b=(-radius-x)/v,(radius-x)/v
        lo,hi=max(lo,min(a,b)),min(hi,max(a,b))
        if hi<lo:
            return None
    return lo


def round_hit(p,d,radius):
    c=dot(p,p)-radius*radius
    if c<=0:
        return 0.
    a,b=dot(d,d),dot(p,d)
    disc=b*b-a*c
    if b>=0 or disc<0 or a<1e-16:
        return None
    t=(-b-sqrt(disc))/a
    return t if t<=1 else None


def hit(origin,delta,pose,shape,dims):
    p=sub(origin,pose[:3])
    if shape==1:
        return round_hit(p,delta,dims[0])
    p,d=local(p,pose[3:]),local(delta,pose[3:])
    if shape==0:
        return slab(p,d,dims)
    # Capsule along local Y. The end spheres also cover rays entering
    # through a cylinder cap while already inside its projected disk.
    radius,half=dims[0],dims[1]/2
    values=[round_hit((p[0],p[1]-y,p[2]),d,radius) for y in (-half,half)]
    t=round_hit((p[0],p[2]),(d[0],d[2]),radius)
    if t is not None and abs(p[1]+t*d[1])<=half:
        values.append(t)
    return min((v for v in values if v is not None),default=None)


def project(camera,point):
    eye=camera["position"]
    forward=unit(sub(tuple(map(float,camera["target"].split())),eye))
    side=cross(forward,(0,1,0))
    # Bevy 0.20.1 falls back to Y.any_orthonormal_vector() for vertical views.
    right=unit(side) if any(side) else (0,0,-1)
    delta=sub(point,eye)
    depth=dot(delta,forward)
    # The native camera uses the default Bevy 0.20.1 perspective near plane.
    if depth<.1:
        return None
    height=2*depth*tan(radians(camera["fov"])/2)
    return [.5+dot(delta,right)*9/(16*height),.5-dot(delta,cross(right,forward))/height]


def screen_center(camera,point):
    uv=project(camera,point)
    return uv if uv and all(0<=v<1 for v in uv) else None


def sightline(game,case,at,body,radius=0):
    files=inventory(game.root)
    clip=spatial.window(game,case,at,radius,files)
    data=scene.source(game,clip["stage"])
    shapes=geometry.preview(game,data,files,meshes=False)
    objects={obj["id"]:obj for obj in data["objects"]+shapes["implicit"] if "collider" in obj}
    require(str(body) in objects,"Choose an authored body in this stage")
    require(len(objects)*len(clip["frames"])<=500000,"Reduce the radius for this many bodies")
    static={}
    spans=[]
    counts=dict(clear=0,blocked=0,outside=0)
    for row in clip["frames"]:
        poses={}
        for key,*pose in row["updates"]:
            require(key in objects, f"Missing geometry for runtime body {key}")
            if objects[key]["kind"]=="static":
                static[key]=pose
            else:
                poses[key]=pose
        poses.update(static)
        require(str(body) in poses,"Target missing from replay")
        center=poses[str(body)][:3]
        camera=row["camera"]
        uv=project(camera,center)
        eye=camera["position"]
        delta=sub(center,eye)
        status="outside"
        block=None
        if uv and all(0<=v<=1 for v in uv):
            status="clear"
            nearest=1.
            for key,pose in poses.items():
                if key==str(body):
                    continue
                obj=objects[key]
                t=hit(eye,delta,pose,obj["collider"],obj["dims"])
                if t is not None and t<nearest:
                    status,nearest,block="blocked",t,key
        counts[status]+=1
        if not spans or (spans[-1]["status"],spans[-1]["blocker"])!=(status,block):
            spans.append(dict(start=row["picture"],status=status,blocker=block,
                              model=objects[block].get("model") if block else None))
        spans[-1]["end"]=row["picture"]
        if row["picture"]==at:
            focus=dict(picture=at,screen=uv,position=center,range=dist(eye,center),
                       status=status,blocker=block,hash=row["hash"])
    require(inventory(game.root)==files and digest(game.engine)==clip["stamp"]["engine"],
            "Project changed during sightline check")
    return dict(case=case,stage=clip["stage"],body=body,stamp=clip["stamp"],at=focus,
                samples=len(clip["frames"]),counts=counts,spans=spans,
                method="16:9 center ray against authored collision shapes")
