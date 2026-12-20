"""The Lower Root. A crypt built to catch the sap of the three memorials."""

from math import cos, sin, tau

from . import court, figures, method, objects, oratory, procession, runnel, service, sluice, stockroom
from .mason import block, group, line, piece, turn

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
    runnel.flags(t,W,E,N,S)
    runnel.bank(t,"westpool",N,S,W,H,axis="z",columns=1.285,course=.717,
                core="basalt",seed=311,worn=True,details=stockroom.stays(west=True),
                runs=[(-6.224,3.54,.431),(-2.732,2.822,.239),(-.405,2.161,.314),
                      (2.116,3.577,.273),(4.417,2.845,.481)])
    runnel.bank(t,"southpool",W,E,S,H,side=-1,columns=1.7,course=.78,
                core="plinth",seed=128,worn=True,details=stockroom.stays(),
                runs=[(-7.835,3.71,.431),(-3.515,2.94,.239),(-.372,3.706,.651),
                      (5.354,3.757,.285),(8.417,2.205,.34)])
    for s in (-1,1):
        a,b = sorted((X+s*U/2,X+s*U*1.5))
        runnel.bank(t,"resting"+str(s+1),a,b,N,H,core="plinth",columns=1.23,
                    course=.723,seed=249+s,runs=[(-2.112,3.573,.585),(.76,2.086,.274)])
    method.portal(t,"stairbottom",(X,0,N),procession.SPAN,U,H,
                  spring=2.74,rise=2.332,stone="basalt",both=False)
    passage = 6.449
    edge = procession.Z-passage/2
    runnel.bank(t,"eastpool",N,edge,E,H,axis="z",side=-1,core="plinth",columns=1.28,
                course=.781,seed=464,details=stockroom.hurdle(),
                runs=[(-2.112,2.974,.481),(.78,2.236,.356)])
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
        for y in (.849,2.66):
            parts.append(turn("iron",(u,y,v),[(.487,-.075),(.507,-.067),
                         (.507,-.039),(.494,-.023),(.494,.047),(.51,.058),(.504,.072)],
                         8,smooth=False,rotate=(0,22.5,0)))
            parts.append(turn("copper",(u,y,v),[(.501,-.018),(.501,.032)],
                         8,smooth=False,rotate=(0,22.5,0)))
        for s in (-1,1):
            # The root on the west pier leads runners close to its
            # north corner. Set the bracket on the far edge of the face.
            hook = u-.157 if i<0 and s<0 else u
            parts.append(group((hook,1.746,v+s*.588),procession.sconce(),180 if s<0 else 0))
            t.light((X+u,2.025,Z+v+s*.995),procession.FIRE,9534,4.356)
    parts += runnel.drain(E-W)
    for i,(x,z,yaw,n) in enumerate([
            (-U/2+.752,-V-.57,90,25),(-U/2+.731,-V+1.,90,18),
            (-U/2-.951,V/2-.435,19,17),(.754,V*1.5-.865,180,22),
            (-4.906,V*1.5-.839,180,25),(-1.5*U+.814,2.529,90,21),
            (-1.5*U+.813,1.211,90,15),(1.5*U-.771,-2.871,-90,26),
            (U/2+1.53,-V*1.5+.707,0,18),(.783,-V*1.5+.492,23,11)]):
        parts.append(group((x,0,z),stockroom.sweep(1048+i,n),yaw))
    t.geometry("rainvault",parts,at=(X,0,Z))


def apse(t):
    runnel.bank(t,"aside",N,BAR,CUP+U/2,H,axis="z",side=1,core="basalt",columns=1.34,
                course=.73,seed=692,worn=True,stop=.785,
                details=stockroom.rack()+stockroom.back(),
                runs=[(-1.834,2.942,.268),(-1.428,2.093,.361),(.231,3.538,.453),
                      (.973,4.291,.482),(2.108,2.869,.327)])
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
