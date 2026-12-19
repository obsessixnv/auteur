"""The Lower Root. A crypt built to catch the sap of the three memorials."""

from math import cos, sin, tau

from . import carving, court, figures, method, objects, oratory, procession, service, sluice
from .mason import along, block, bond, group, line, piece, turn

X = procession.X
N = procession.PORCH
E = procession.END
W = X-(E-X)
S = 20.768
Z = (N+S)/2
U,V = (E-W)/3,(S-N)/3
SPRING = 3.891
RISE = 3.769
H = SPRING+RISE+.535
CUP = X-U
BAR = N+V
RITUAL = (CUP+.27,0,N+2.771)
CELL = (RITUAL[0]+objects.GRAFT["at"][0],0,RITUAL[2]+objects.GRAFT["at"][2])
VEIN = (1,.372,.16)
MELT = (.489,.724,.915)


def embankment(t):
    method.floor(t,"cellar",W,E,N,S,0,material="soaked",pitch=(1.61,.987),wear=.879)
    method.stone(t,"westpool",N,S,W,0,H,axis="z",columns=1.285,course=.717,core="basalt")
    method.stone(t,"southpool",W,E,S,0,H,side=-1,columns=1.7,course=.78,core="plinth")
    for s in (-1,1):
        a,b = sorted((X+s*U/2,X+s*U*1.5))
        method.stone(t,"resting"+str(s+1),a,b,N,0,H,core="plinth",columns=1.23,course=.723)
    method.portal(t,"stairbottom",(X,0,N),procession.SPAN,U,H,
                  spring=2.74,rise=2.332,stone="basalt",both=False)
    passage = 6.449
    edge = procession.Z-passage/2
    method.stone(t,"eastpool",N,edge,E,0,H,axis="z",side=-1,core="plinth",columns=1.28,course=.781)
    method.stone(t,"endpool",edge+passage,S,E,0,H,axis="z",side=-1,cut=True,skirt=False)
    method.portal(t,"lastwalk",(E,0,procession.Z),procession.WIDE,passage,H,
                  axis="z",side=-1,spring=2.71,rise=2.124,stone="plinth",both=False)
    for s in (-1,1):
        t.light((E-.764,1.81,procession.Z+s*2.186),procession.FIRE,4847,4.629)
        t.geometry("homeward"+str(s+1),[group((0,0,0),procession.sconce(),-90)],
                   at=(E-.537,1.451,procession.Z+s*2.186))


def vaults(t):
    parts = []
    for i in (-1,0,1):
        for j in (-1,0,1):
            u,v = i*U,j*V
            parts += [piece("vault","basalt",(u,SPRING,v),span=U,depth=V,
                           rise=RISE,shell=.327,segments=11,
                           ribs=dict(material="basalt",radius=.17,sides=8)),
                      turn("plinth",(u,SPRING+RISE-.312,v),[(.141,-.077),(.16,.047),
                            (.321,.187),(.391,.36)],9,smooth=False)]
            # The hinge of each rain chain is mortised into its boss.
            if not i or j!=0:
                continue
            name = "drain"+str(i+1)
            fall = (X+u,SPRING+RISE-.39,Z+v)
            service.linefall(t,name,fall,15)
            sluice.under(t,name,fall,15,874+i)
    parts.append(block("shade",(0,H,0),(E-W,.534,S-N)))
    for i,j in [(-1,1),(1,1),(1,-1)]:
        u,v=i*U/2,j*V/2
        t.box((X+u,SPRING/2,Z+v),(1.282,SPRING,1.282))
        parts += [court.pier(u,v,SPRING,small=True)]
        for s in (-1,1):
            parts.append(group((u,1.746,v+s*.588),procession.sconce(),180 if s<0 else 0))
            t.light((X+u,2.025,Z+v+s*.995),procession.FIRE,9534,4.356)
    t.geometry("rainvault",parts,at=(X,0,Z))


def apse(t):
    method.stone(t,"aside",N,BAR,CUP+U/2,0,H,axis="z",side=1,
                 core="basalt",columns=1.34,course=.73)
    method.portal(t,"snare",(CUP,0,BAR),4.661,U,H,spring=2.705,rise=2.423,stone="basalt",
                  both=False)
    method.grate(t,"tithe",(CUP,0,BAR+.081),4.735,3.763)
    oratory.altar(t,"west_graft",CELL,RITUAL)
    for s in (-1,1):
        a=CUP+s*2.791
        t.geometry("saint"+str(s+1),[block("plinth",(0,.56,-.174),(.726,1.125,.774),.037),
            block("calcite",(0,1.133,-.139),(.841,.137,.821),.027),
            group((0,1.206,-.166),figures.saint())],
            at=(a,0,N+1.403))
        t.box((a,.864,N+1.321),(.796,1.886,.798))
        t.light((a,1.491,N+1.775),MELT,7704,3.142)


def silk(t,sign):
    """Each waxed thread is one physical target with two ends under tension."""
    x,y,z = CUP+sign*1.496,1.178,BAR+.867
    spot = (x,y,z)
    actor = t.box(spot,(.227,2.349,.221),"wood")
    needle = "weft" if sign<0 else "warp"
    crown = t.hook(spot)
    tip = t.light((x,y,z+.089),VEIN,1871,2.392)
    t.mark(needle,spot,body=actor,crown=crown,tip=tip)
    # Conceal the wound ends in permanent sockets. Once the thread has
    # parted, only the shallow ferrule remains under the player's boot.
    housing = [
        turn("basalt",(0,-y,0),[(.235,-.005),(.237,.009),(.112,.020),(.089,.035)],16),
        objects.torc("copper",(0,-y+.02,0),.122,.013,count=18),
        turn("shade",(0,-y,0),[(.076,.023),(.078,.039)],16),
        turn("iron",(0,1.438,0),[(.076,0),(.114,.047),(.118,.124),(.093,.217),
              (.112,.236),(.091,.361),(.087,1.61),(.164,1.721),(.158,1.785)],12),
        line("iron",(0,0,0),[(0,1.533,.016),(.018*sign,1.553,-.462),
              (.345*sign,1.985,-.521),(.531*sign,2.022,-.626)],.076,8,cubic=9),
        line("copper",(0,0,0),[(0,2.92,-.021),(-.082*sign,2.926,-.369),
              (-.066*sign,2.824,-.561),(-.023*sign,2.631,-.781)],.059,8,cubic=8),
        block("iron",(0,2.624,-.685),(.328,.41,.243),.034)]
    for h in (1.486,1.632,1.865,2.523,2.981,3.126):
        housing.append(objects.torc("gilt",(0,h,0),.107,.018,count=14))
    for j in range(7):
        a=tau*j/7
        housing.append(turn("iron",(.181*sin(a),-y,.181*cos(a)),
                            [(.019,.007),(.019,.018),(.012,.025)],6))
    t.geometry(needle+"guide",housing,at=spot)
    parts = [turn("ember",(0,-.071,0),[(.053,.002),(.065,.024),(.066,.075),(.057,.093)],9)]
    attachment = [turn("gilt",(0,.037,0),[(.056,-.009),(.071,.006),(.066,.046)],10)]
    for side in (-1,1):
        # Four twisted yarns separated by a thin darker groove. The middle
        # ring lies at a comfortable height for both directions of the cut.
        length = y if side<0 else 1.53
        yarn = parts if side<0 else attachment
        for n in range(4):
            path = []
            for j in range(19):
                a=tau*(j*.099+n*.25)
                path.append((.035*sin(a),side*j*length/18,.035*cos(a)))
            yarn.append(line("russet" if n%2 else "sconce",(0,.015,0),path,.022,6))
    t.geometry(needle+"foot",parts,at=spot,parent=actor)
    t.geometry(needle+"head",attachment,at=spot,parent=crown)


def build(t):
    embankment(t)
    vaults(t)
    apse(t)
    silk(t,-1)
    silk(t,1)
