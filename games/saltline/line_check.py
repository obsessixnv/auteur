"""Check the towline against the two vehicle poses and the road in a native trace."""
import json
import math

from . import sea
from .route import DECK, GRADE, SLIP
from .towline import HITCH, LINE, SECTIONS


def cable(row):
    """Use the native poses of each visible section to reconstruct both ends."""
    lengths={int(k):float(v) for k,v in (s.split("=") for s in row["stretch"].split())}
    poses=row["mounts"].split()
    for i in range(0,len(poses),8):
        ident=int(poses[i])
        if ident not in SECTIONS:
            continue
        x,y,z,qx,qy,qz,qw=map(float,poses[i+1:i+8])
        length=lengths[ident]
        dx=-2*(qx*qz+qw*qy)*length
        dy=2*(qw*qx-qy*qz)*length
        dz=-(1-2*(qx*qx+qy*qy))*length
        yield ident,(x,y,z),(x+dx,y+dy,z+dz)


def clearance(a,b):
    # The only change of grade on this part of the road is at station 213.
    for t in (0,1,(-SLIP-a[2])/(b[2]-a[2]) if b[2]!=a[2] else -1):
        if 0<=t<=1:
            y=a[1]+(b[1]-a[1])*t
            z=a[2]+(b[2]-a[2])*t
            yield y-.035-(DECK-GRADE*max(0,-z-SLIP))


def noses(folder):
    """Distance from each vehicle origin to the front of the actual mesh."""
    result={}
    for ident,asset in ((2,"rescue"),(3,"ambulance")):
        model=json.loads((folder/f"models/{asset}.gltf").read_text())
        positions=(part["attributes"]["POSITION"] for mesh in model["meshes"]
                   for part in mesh["primitives"])
        result[ident]=max(-model["accessors"][p]["min"][2] for p in positions)
    return result


def socket(body,ident):
    x,y,z,i,j,k,w=body
    forward=(-2*(i*k+w*j),2*(w*i-j*k),2*(i*i+j*j)-1)
    up=(2*(i*j-w*k),1-2*(i*i+k*k),2*(j*k+w*i))
    _,height,depth=HITCH[ident]
    point=tuple(p+height*v-depth*u for p,u,v in zip((x,y,z),forward,up))
    return point,forward


def water(x,z):
    # Interpolate the sea mesh triangles, including the diagonal of each quad.
    step=96/sea.GRID
    u,v=x/step,(z-160)/step
    i,j=math.floor(u),math.floor(v)
    u,v=u-i,v-j
    def vertex(a,b):
        return sea.swell_height(step*a,160+step*b)
    if u+v<=1:
        h=(1-u-v)*vertex(i,j)+u*vertex(i+1,j)+v*vertex(i,j+1)
    else:
        h=(u+v-1)*vertex(i+1,j+1)+(1-u)*vertex(i,j+1)+(1-v)*vertex(i+1,j)
    return sea.LEVEL+h


def measure(row,spans,fronts):
    """Compare visible spans to post-step sockets, independently of the rules."""
    poses=row["bodies"].split()
    bodies={int(poses[i]):list(map(float,poses[i+1:i+8])) for i in range(0,len(poses),8)}
    a,truck=socket(bodies[2],2)
    b,van=socket(bodies[3],3)
    drawn=sum(math.dist(p,q) for _,p,q in spans)
    joins=0
    turn=math.inf
    for (_,p,q),(_,r,s) in zip(spans,spans[1:]):
        joins=max(joins,math.dist(q,r))
        # A positive dot product keeps every turn below a right angle.
        turn=min(turn,sum((y-x)*(w-z) for x,y,z,w in zip(p,q,r,s)))
    ends=max(math.dist(a,spans[0][1]),math.dist(b,spans[-1][2]))
    deck=min(min(clearance(p,q)) for _,p,q in spans)
    metal=roller=math.inf
    unsupported=width=0
    # The terminal sections start in the hardware. All interior guides and
    # the braid between them should clear both fronts, including the shackle.
    for i,(_,point,_) in enumerate(spans[1:],1):
        radius=LINE["radius"] if i%2==0 else .035
        for ident,axis in ((2,truck),(3,van)):
            distance=sum((x-y)*d for x,y,d in zip(point,bodies[ident],axis))
            metal=min(metal,distance-fronts[ident]-radius)
        x,y,z=point
        grade=GRADE if z < -SLIP else 0
        gap=(y-DECK+grade*max(0,-z-SLIP))/math.hypot(1,grade)-radius
        roller=min(roller,gap)
        offset=abs(x-(a[0]+(b[0]-a[0])*i/len(spans)))
        width=max(width,offset)
        if i%2==0 and offset>.05:
            # Either the roller touches water, or its run rests on the
            # ramp. At the change of grade contact may be at the lip.
            for neighbour in (spans[i-1][1],spans[i][2]):
                if (neighbour[2]+SLIP)*(z+SLIP)<0:
                    t=(-SLIP-z)/(neighbour[2]-z)
                    gap=min(gap,y+t*(neighbour[1]-y)-DECK-radius)
            unsupported=max(unsupported,min(gap,abs(y-water(x,z))-radius))
    return dict(drawn=drawn,chord=math.dist(a,b),joins=joins,ends=ends,deck=deck,turn=turn,
                metal=metal,roller=roller,unsupported=unsupported,width=width)
