"""The west chapter house. Three images kept in wax by their own families."""

import effigies
from . import carving, court, crown, figures, method, mourning, objects
from .mason import block, group, line, piece, radial, turn

Y, Z = court.Y, court.PORT
EAST = -16.08
BAY = 6.84
X, NORTH, SOUTH = EAST-1.5*BAY, Z-1.5*BAY, Z+1.5*BAY
WEST = X-1.5*BAY
STAIR = X-BAY
SPRING, RISE = 6.03, 4.31
HEIGHT = SPRING+RISE+.41
BLUE = (.54, .838, 1)
HONEY = (1, .637, .292)
PLACEMENTS = [dict(at=(X+s*BAY,Y,NORTH+1.814),yaw=0,live=s==0) for s in (0,1,-1)]


def crossing(t):
    start = -court.EAST-.397
    half = 2.273
    length = start-EAST
    centre = ((start+EAST)/2,Y,Z)
    method.floor(t,"procession",EAST,start,Z-half,Z+half,Y,pitch=(.856,.53))
    for s in (-1,1):
        method.stone(t,"recess"+str(s+2),EAST,start,Z+s*(half+.397),Y,6.06,side=-s,
                     core="plinth",details=[
                         block("basalt",(0,1.882,.367),(length-.016,1.599,.277),.048),
                         *court.frieze(length,2.553,.489,8),
                         block("nosing",(0,2.894,.399),(length,.216,.682),.048)])
    coffer = [piece("vault","basalt",(0,3.015,0),span=half*2,depth=length,
                    rise=2.76,shell=.37,segments=12,ribs=dict(material="basalt",radius=.135)),
              group((0,3.896,0),carving.droplight()),
              turn("iron",(0,4.14,0),[(.023,0),(.023,1.946)],7)]
    t.geometry("waxmouth",[group((0,0,0),coffer,90)],at=centre)
    t.light((centre[0],Y+3.838,Z),court.BRASS,38852,7.61)


def pane(side,bay):
    scale = (1.66 if side==0 else 1.230) if bay==0 else (1.29 if side==0 else .975)
    return scale,side*(2.117 if not bay else 1.835)


def triptych(bay):
    parts = []
    for side in (-1,0,1):
        scale, dx = pane(side,bay)
        parts.append(crown.lancet((dx,1.537,.421),side+1,scale,plain=True,material="lament"))
    for s in (-1,1):
        parts += [turn("plinth",(s*(BAY/2-.304),0,.495),
                       [(.34,0),(.36,.294),(.298,.461),(.229,.583),(.206,5.63),
                        (.279,5.79),(.34,5.83),(.342,6.034)],9,smooth=False)]
    return parts


def lantern(x,z):
    return group((x,3.717,z),[
        turn("iron",(0,.535,0),[(.019,0),(.019,HEIGHT-4.137)],6),
        objects.torc("copper",(0,.434,0),.499,.031,count=25),
        objects.torc("gilt",(0,.507,0),.471,.012,count=23),
        group((0,0,0),[line("iron",(0,0,0),[(0,.923,0),(.257,.751,0),(.454,.557,0),
                            (.489,.402,0),(.47,.37,0),(.419,.355,0),(.399,.367,0)],.017,6,cubic=10),
              turn("gilt",(.514,.376,0),[(.029,0),(.08,.013),(.069,.052),(.016,.073)],
                   8)],repeat=radial(6)),
        group((0,-.071,0),carving.droplight()),
        group((0,0,0),[turn("wax",(.514,.433,0),[(.024,0),(.026,.148)],8),
                         turn("flame",(.514,.578,0),[(.013,0),(.018,.034),(.001,.087)],6)],
              repeat=radial(6))])


def canopy(t):
    shell, shafts = [], []
    for i in (-1,0,1):
        for j in (-1,0,1):
            ux,vz = i*BAY,j*BAY
            shell += [piece("vault","basalt",(ux,SPRING,vz),span=BAY,depth=BAY,
                            rise=RISE,shell=.294,segments=14,
                            ribs=dict(radius=.138,material="nosing",sides=9)),
                      turn("copper",(ux,SPRING+RISE-.116,vz),[(.088,-.297),(.191,-.24),
                           (.158,-.188),(.311,-.094),(.315,.097)],10,smooth=False)]
            # Keep the middle view clear of iron and candles.
            if i and not j:
                shell += [lantern(ux,vz)]
                t.light((X+ux,Y+3.804,Z+vz),HONEY,48322,7.681)
    shell += [block("shade",(0,HEIGHT+.141,0),(3*BAY+.734,.298,3*BAY+.734))]
    for i in (-1,1):
        for j in (-1,1):
            x,z = i*BAY/2,j*BAY/2
            t.box((X+x,Y+SPRING/2,Z+z),(1.267,SPRING,1.267))
            shafts += [court.pier(x,z,SPRING,small=True)]
            # Late additions on the inward face of each older column.
            for k in range(4):
                shafts.append(group((x,0,z),[
                    turn("plinth",(0,0,.457),[(.227,0),(.231,.295),(.215,.442),(.123,.514),
                        (.097,SPRING-.592),(.174,SPRING-.429),(.189,SPRING-.223)],10),
                    group((0,SPRING-.201,.465),carving.capital(.427,carved=False)),
                    block("copper",(0,.752,.521),(.309,.077,.249),.023)],k*90))
            a = 0 if j>0 else 180
            shafts.append(group((x,0,z),[carving.relief("calcite",(0,1.906,.686),.65)],a))
    t.geometry("canopy",shell,at=(X,Y,Z))
    t.geometry("corners",shafts,at=(X,Y,Z))


def shell(t):
    method.floor(t,"cella",WEST,EAST,NORTH,SOUTH,Y,material="basalt",pitch=(1.295,.764),
                 wear=.914)
    for i in (-1,0,1):
        x,z = X+i*BAY,Z+i*BAY
        lo,hi = x-BAY/2,x+BAY/2
        a,b = z-BAY/2,z+BAY/2
        name = str(i+1)
        method.stone(t,"lament"+name,a,b,WEST,Y,HEIGHT,axis="z",core="basalt",
                     details=triptych(i))
        if i==0:
            method.portal(t,"chapel",(EAST,Y,z),3.927,BAY,HEIGHT,axis="z",side=-1,
                          rise=2.849,both=False,stone="plinth")
        else:
            method.stone(t,"choir"+name,a,b,EAST,Y,HEIGHT,axis="z",side=-1,core="basalt",
                         details=[crown.lancet((0,1.452,.401),i+1,1.246,material="gallery")])
        method.stone(t,"memory"+name,lo,hi,NORTH,Y,HEIGHT,core="basalt",
                     details=[crown.lancet((0,4.106,.41),i+1,1.027,material="lament")])
        if i==-1:
            method.portal(t,"receive",(x,Y,SOUTH),3.534,BAY,HEIGHT,side=-1,carved=True)
            method.grate(t,"bier_gate",(x,Y,SOUTH-.185),3.61,3.716,style="copper")
        else:
            method.stone(t,"cant"+name,lo,hi,SOUTH,Y,HEIGHT,side=-1,core="plinth",
                         details=triptych(i+1))
    canopy(t)


def sculpture(t,place,index):
    x,y,z = place["at"]
    # A deep canopy, a hanging leaf and a stepped shelf behind it. Each
    # pair of columns wears a band where a family once tied back curtains.
    altar = [block("shade",(0,1.716,-1.267),(3.387,3.467,.524),.071),
             block("oak",(0,.235,-.698),(3.584,.476,.866),.041),
             block("calcite",(0,.492,-.628),(3.727,.148,1.116),.029)]
    for s in (-1,1):
        altar.extend([
            turn("basalt",(s*1.573,0,-.237),[(.234,0),(.269,.145),(.259,.316),(.171,.401),
                 (.158,2.193),(.197,2.351),(.276,2.457)],10),
            turn("gilt",(s*1.573,1.376,-.237),[(.173,0),(.16,.191),(.173,.218)],10),
            group((s*1.573,2.485,-.237),carving.capital(.47,carved=False)),
            group((s*1.047,.564,-.451),figures.vigil(17+index+s,[2,1,4][index]))])
    altar += [piece("arch","plinth",(0,2.477,-.236),span=2.803,rise=1.472,
                    stones=10,thickness=.328,depth=.436,key=.048,bevel=.014),
              group((0,2.477,.024),carving.archivolt(2.799,1.467,10,False)),
              carving.relief("gilt",(0,2.591,-.941),.46),
              line("gilt",(0,2.558,-.882),[(0,.38,0),(0,.662,0)],.009,5)]
    altar += [group((0,.565,-.591),figures.vigil(19+index,1))]
    t.geometry("mother"+str(index),altar,at=(x,y,z))
    for s in (-1,1):
        t.box((x+s*1.532,y+1.229,z-.274),(.51,2.525,.538))
    t.box((x,y+.274,z-.683),(3.521,.548,1.034))
    t.mark("face"+str(index),(x,y,z),eyes=effigies.MEMORIALS[index].eyes)
    t.light((x-1.062,y+.791,z-.371),HONEY,1291,2.326)
    t.light((x+.97,y+.86,z-.419),HONEY,874,2.188)


def build(t):
    crossing(t)
    shell(t)
    mourning.orders(t,X,Y,Z,BAY)
    mourning.stone_eye(t,X,Y,Z)
    effigies.install(t,PLACEMENTS)
    for index,place in enumerate(PLACEMENTS):
        sculpture(t,place,index)
