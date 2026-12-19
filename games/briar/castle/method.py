"""Stone passages measured from their inner faces and walking surfaces."""

from math import ceil, hypot
from random import Random

from . import carving, objects, court
from .mason import along, block, bond, cap, group, line, opening, piece, turn


def floor(t,name,w,e,n,s,y,*,material="walk",pitch=(1.03,.754),below=-.93,wear=.758):
    t.floor(w,e,n,s,y)
    mid = ((w+e)/2,y,(n+s)/2)
    t.geometry(name,[
        bond(material,(0,-.116,0),(e-w,s-n,.228),max(1,round((s-n)/pitch[1])),
             max(1,round((e-w)/pitch[0])),.011,rotate=(-90,0,0),flush=True,
             joint=.009,wear=wear,variation=.432,recess=.003),
        block("basalt",(0,(-.233+below)/2,0),(e-w-.013,-.238-below,s-n-.013)),
    ],at=mid,receives=True)


def trim(wall,m="nosing",top=1.008):
    return [block("basalt",(0,top*.468,.016),(wall+.006,top*.947,.972),.039),
            block(m,(0,top-.074,.084),(wall+.019,.157,1.027),.025),
            block("copper",(0,top+.036,.123),(wall-.006,.058,1.046),.014)]


def stone(t,name,a,b,c,y,h,*,side=1,axis="x",thick=.774,details=None,core="courses",
          columns=.941,course=.491,skirt=True,cut=False):
    """Run along X or Z. Side is the direction the dressed face looks (+Z or +X)."""
    if b<=a or h<=0 or h<.48 and skirt:
        raise ValueError(f"{name} has no face")
    mid, span = (a+b)/2,b-a
    if axis=="x":
        centre = (mid,y,c)
        angle = 0 if side>0 else 180
        t.wall(a,b,c-thick/2,c+thick/2,y-.46,y+h)
    else:
        centre = (c,y,mid)
        angle = 90*side
        t.wall(c-thick/2,c+thick/2,a,b,y-.46,y+h)
    body = ([bond(core,(0,h/2,0),(span,h,thick),max(1,round(h/course)),
                  max(1,round(span/columns)),.019)] if not cut else
            [block(core,(0,h/2,0),(span,h,thick),.014)])
    if skirt and span>.4:
        body += trim(span,top=min(1.073,h*.48))
    t.geometry(name,[group(centre,body+(details or []),angle)])


def steps(t,name,x,z,y,to,count,width,*,axis="z",sign=1,run=.418,
          rail=True,sides=(-1,1),base=.72,pattern="nosing"):
    """Bottom edge is at x,z. Positive height difference. Returns the last step edge."""
    rise = (to-y)/count
    if not (.099<rise<.225 and run>.244 and width>1.3):
        raise ValueError(f"Bad flight for {name} with rise {rise}")
    a, trim = [], []
    def point(u,v):
        return (x+u,z+v*sign) if axis=="z" else (x+v*sign,z+u)
    def extents(u,v):
        return (u,v) if axis=="z" else (v,u)
    for i in range(count):
        level = y+rise*(i+1)
        cx,cz = point(0,run*(i+.5))
        w,d = extents(width,run)
        t.floor(cx-w/2,cx+w/2,cz-d/2,cz+d/2,level)
        a += [bond(pattern,(cx,level-rise/2,cz),(width,rise,run+.009),1,
                   round(width/.935),.014,joint=.007,wear=.886,recess=.006,
                   rotate=(0,0 if axis=="z" else 90,0)),
              block("basalt",(cx,(level+y-base)/2-rise/2,cz),(w,base+i*rise,d))]
        if not rail:
            continue
        for s in sides:
            u = s*(width/2+.189)
            px,pz = point(u,run*(i+.5))
            w,d = extents(.433,run)
            t.box((px,level+.193,pz),(w,1.432,d))
            trim += [block("plinth",(px,(level+y-base+.704)/2,pz),(w,base+level-y+.704,d),.021),
                     block("calcite",(px,level+.751,pz),(w+.073,.175,d+.073),.033)]
            if i%4==0 or i+1==count:
                trim += [turn("basalt",(px,level+.778,pz),[(.211,0),(.201,.149),(.123,.233),
                             (.105,.476),(.168,.551),(.115,.609)],8,smooth=False),
                         carving.pear((px,level+1.336,pz),"copper",.243,sides=8)]
    t.geometry(name,a,receives=True)
    t.geometry(name+"sides",trim)
    return point(0,count*run)


def grate(t,name,at,width,height,*,yaw=0,travel=None,style="iron"):
    """A moving portcullis, with the collider at centre and the cogs on the wall."""
    h, k = height/2, int(width/.208)
    x,y,z = at
    centre = (x,y+h,z)
    size = ((width,height,.198) if not yaw else (.198,height,width))
    core = t.box(centre,size,"metal")
    t.mark(name,centre,body=core,travel=travel or height+.494)
    bar = [turn(style,(-width/2+width/(2*k),-h,0),[(.012,.013),(.07,.184),(.063,.213),
                (.027,.249),(.027,height-.19),(.063,height-.134),(.031,height+.262)],
                6,repeat=along(k,width/k))]
    for a in (-h+.451,.084,h-.327):
        bar += [block("iron",(0,a,0),(width,.119,.168),.024),
                block("copper",(0,a,0),(width+.023,.037,.19),.009),
                turn("gilt",(-width/2+width/(2*k),a,-.101),[(.029,0),(.025,.205)],
                     6,rotate=(90,0,0),repeat=along(k,width/k))]
    for s in (-1,1):
        for j in range(3):
            bar.append(line("iron",(.034*s,0,0),[(0,0,0),(.482*s,.047,0),
                (.686*s,.451,0),(.31*s,.746,0),(.091*s,.989,0),(.263*s,1.167,0),
                (.367*s,1.047,0)],.023,6,cubic=9,end_radius=.014,rotate=(0,0,j*26*s)))
    t.geometry(name+"teeth",[group((0,0,0),bar,yaw)],at=centre,parent=core)
    return core


def stem(at,height=.778):
    return [group(at,[
        line("copper",(0,0,0),[(0,0,0),(.047,.212,0),(-.012,.421,0),(-.05,height*.682,0)],
             .031,7,end_radius=.024,cubic=7),
        line("gilt",(0,0,0),[(.012,height*.802,0),(.197,height*.869,0),(.229,height,0)],
             .034,7,end_radius=.018),
        carving.leaf("gilt",(.015,height*.165,0),height*.512,-44,.081),
        carving.leaf("gilt",(.006,height*.287,0),height*.405,47,.125),
    ])]
