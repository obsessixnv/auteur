"""Cable landing and the narrow cart that collected the winter names."""

from math import cos, radians, sin, tau
from random import Random

from . import carving, figures, joinery, objects, precinct, site
from .mason import along, block, bond, cap, group, line, opening, piece, turn

Z = site.SOUTH
WIDTH = site.RIGHT-site.LEFT
CENTRE = (site.LEFT+site.RIGHT)/2


def wheel(r):
    # The iron tyre sits just proud of the felloe. Spokes pass through a
    # pair of oak flanges. The wheel is in the YZ plane.
    rim = objects.torc
    parts = [
        rim("oak",(0,0,0),r-.045,.044,count=28,sides=8,rotate=(0,0,-90)),
        rim("iron",(0,0,0),r-.011,.016,count=28,sides=8,rotate=(0,0,-90)),
        rim("copper",(.043,0,0),r-.039,.008,count=28,rotate=(0,0,-90)),
        turn("oak",(0,0,0),[(.073,-.118),(.126,-.076),(.122,.065),(.103,.118),
             (.06,.148)],14,rotate=(0,0,-90)),
        turn("iron",(.092,0,0),[(.118,-.032),(.119,.001),(.069,.048),(.049,.123)],
             14,rotate=(0,0,-90)),
        block("gilt",(.187,0,0),(.025,.027,.206),.006,rotate=(-13,0,0))]
    for j in range(12):
        a = tau*j/12
        z = sin(a)
        y = cos(a)
        parts += [
            turn("oak",(.003,0,0),[(.027,.1),(.029,.143),(.021,.181),(.017,r-.059),
                 (.029,r-.047),(.028,r-.018)],7,rotate=(j*30,0,0)),
            turn("iron",(.048,(r-.049)*y,(r-.049)*z),[(.018,-.016),(.011,.013)],6,
                 rotate=(0,0,-90))]
    return parts


def bier():
    """A narrow oak bed for a sealed coffin."""
    t = []
    for z, r in ((-.79,.562),(.847,.456)):
        t.append(turn("iron",(0,r,z),[(.062,-.968),(.061,.968)],10,rotate=(0,0,90)))
        for s in (-1,1):
            t += [group((s*.773,r,z),wheel(r),90-90*s),
                  block("iron",(s*.433,(r+.73)/2,z),(.124,.949-r,.193),.026),
                  block("gilt",(s*.433,r+.104,z),(.128,.037,.199),.008)]
            for j in range(3):
                t.append(line("iron",(s*.433,r+.052*j,z),
                     [(0,.157,-.321),(0,-.013,-.179),(0,-.013,.177),(0,.157,.343)],
                     .023,6,cubic=9))
    for s in (-1,1):
        t += [block("oak",(s*.438,.748,.17),(.134,.189,3.349),.024),
              block("iron",(s*.438,.748,-1.47),(.163,.221,.115),.012),
              block("copper",(s*.624,.972,0),(.056,.067,2.911),.009),
              block("oak",(s*.61,.952,0),(.089,.12,2.814),.019)]
        for z in (-1.32,-.384,.647,1.319):
            t += [turn("iron",(s*.597,.697,z),[(.035,0),(.049,.061),(.035,.076),
                   (.035,.489),(.066,.521),(.041,.594),(.009,.623)],8),
                  turn("gilt",(s*.597,1.158,z),[(.048,0),(.058,.034),(.047,.064)])]
        # Drawbar, leather trace and front eye.
        t += [
            line("oak",(s*.497,.712,1.219),[(0,.023,0),(.079*s,.037,.405),(.014*s,-.468,.745),
                  (-.019*s,-.557,1.926)],.056,8,cubic=11,end_radius=.043),
            objects.torc("iron",(s*.482,.129,3.183),.089,.024,count=14,rotate=(0,0,90)),
            line("shade",(s*.476,.728,1.254),[(0,0,0),(s*.307,-.294,.211),
                 (-s*.108,-.683,1.241),(s*.054,-.591,1.841)],.021,5,cubic=13)]
    t += [block("oak",(0,.856,-1.299),(1.232,.105,.237),.008,repeat=along(11,0,0,.249)),
          block("shade",(0,.94,0),(1.119,.061,2.486),.016)]
    pts = [(-.262,-.987),(.262,-.987),(.417,-.513),(.289,.986),(-.289,.986),(-.417,-.513)]
    for m,h,d,f in (("iron",1.022,.114,1.062),("oak",1.248,.396,1),
                    ("copper",1.445,.029,1.019),("oak",1.491,.095,1.073)):
        t.append(piece("panel",m,(0,h,.024),points=[(a*f,b*f) for a,b in pts],depth=d,
                       bevel=min(.023,d*.21),rotate=(-90,0,0)))
    # Nails, two bent straps and a broken badge.
    for s in (-1,1):
        x = s*.379
        for z in (-.533,.412):
            t += [objects.torc("copper",(x,1.233,z),.086,.012,count=12,rotate=(0,0,-90)),
                  block("iron",(x,1.322,z),(.091,.057,.089),.008)]
        t.append(block("gilt",(s*.421,1.307,-.45),(.037,.262,.074),.005))
    for j in range(6):
        a,b = pts[j-1],pts[j]
        for k in range(5):
            f = k/5
            t.append(turn("iron",(.942*(a[0]*(1-f)+b[0]*f),1.539,.942*(a[1]*(1-f)+b[1]*f)+.024),
                            [(.012,-.008),(.014,.007),(.006,.011)],6))
    sprig = carving.relief("gilt",(0,1.54,.136),.51)
    sprig["rotate"] = (-90,18,0)
    t += [sprig,group((0,1.539,.611),figures.vigil(117,4),7)]
    return t


def balance_beam():
    """A cage was once winched up at the end of the bridge."""
    t = []
    for s in (-1,1):
        t += [
            block("oak",(s*2.345,2.131,0),(.37,4.528,.422),.037),
            block("iron",(s*2.345,.387,-.012),(.483,.731,.497),.032),
            block("copper",(s*2.345,.706,0),(.51,.084,.524),.019),
            block("iron",(s*2.345,3.939,.012),(.445,.658,.577),.024),
            block("oak",(s*1.826,3.363,0),(.236,1.659,.282),.014,
                  rotate=(0,0,s*41)),
            group((s*2.343,2.472,-.421),carving.droplight()),
            block("iron",(s*2.343,2.482,-.292),(.122,.081,.529),.011)]
        for i in range(4):
            t.append(turn("gilt",(s*2.345,3.701+i*.147,-.273),
                           [(.043,-.063),(.032,.024),(.014,.029)],6,rotate=(-90,0,0)))
        t.append(objects.torc("iron",(s*1.373,4.814,.009),.373,.056,count=24,
                              rotate=(0,0,-90)))
        t.append(turn("oak",(s*1.373,4.814,0),[(.321,-.084),(.361,-.011),(.331,.084)],
                      16,rotate=(0,0,-90)))
        t.append(line("iron",(s*1.373,0,0),[(0,.079,-.4),(0,4.848,-.401),
                       (0,5.201,-.232),(0,5.245,.124),(0,5.122,.351),
                       (0,4.843,.41),(0,-11,.41)],.027))
    t += [block("oak",(0,4.094,0),(5.281,.44,.522),.036),
          turn("iron",(0,4.812,.016),[(.091,-1.891),(.091,1.891)],12,rotate=(0,0,-90)),
          block("plinth",(0,.289,.039),(4.769,.622,.428),.051),
          block("iron",(0,.663,.027),(4.68,.112,.467),.018),
          block("oak",(0,.994,.027),(4.773,.154,.177),.021),
          block("iron",(-1.831,.831,.027),(.046,.41,.068),.012,repeat=along(9,.458))]
    for s in (-1,1):
        t += [block("iron",(s*1.111,4.579,.015),(.164,1.073,.22),.02),
              turn("copper",(s*1.116,4.804,.019),[(.176,-.163),(.201,.013),
                   (.167,.154)],12,rotate=(0,0,-90))]
        chain = []
        for j in range(24):
            f = j/23
            chain.append(objects.link((s*(.035+1.348*f),.809+f**1.95*.581,-.372),
                                      j%2==0,.057))
        for link in chain:
            link["rotate"] = (0,link["rotate"][1],90)
        t.extend(chain)
    return t


def screen():
    """Open doors onto the drop. Each hole in the cable trap exposes the far ridge."""
    t = balance_beam()
    for s in (-1,1):
        t += [bond("courses",(s*3.437,1.602,.119),(1.691,3.257,1.672),7,2,.028),
              block("nosing",(s*3.426,3.278,.113),(1.887,.247,1.828),.041),
              block("plinth",(s*3.439,.42,.074),(1.846,.87,1.816),.046),
              turn("calcite",(s*3.426,3.388,.114),[(.825,0),(.717,.142),(.635,.471),
                   (.663,.611),(.421,.781),(.373,2.284),(.561,2.513),(.587,2.647),
                   (.524,2.724)],8,rotate=(0,22.5,0),smooth=False),
              precinct.taper((s*3.426,6.097,.114),2.182,1.227),
              group((s*3.436,1.425,-.729),
                    [carving.relief("calcite",(0,0,0),1.299)],180)]
    return t


def build(t):
    t.geometry("cable",screen(),at=(CENTRE,0,Z+.347))
    for s in (-1,1):
        t.light((CENTRE+s*2.345,2.758,Z-.384),(1,.739,.367),18827,7.294)
        t.box((CENTRE+s*3.426,1.709,Z+.103),(1.737,3.421,1.41))
        x = CENTRE+s*23.411
        t.geometry("distant"+("weir" if s<0 else "pump"),[
            precinct.lantern(x,Z+32.836,-4.608,6.223+2.56*s,3.69,1),
            precinct.lantern(x*1.243,Z+35.174,-4.608,9.811-6.833*s,2.119,2),
            block("ridge",(x,-16.022,Z+35),(8.123,24,8.48),.17),
        ])
    # The return journey was in a fen boat. One cart was left at the winch.
    bx,bz = -2.296,23.338
    t.geometry("hearse",bier(),at=(bx,0,bz))
    t.box((bx,.818,bz),(1.752,1.582,2.831),"wood")
    t.box((bx,.35,bz+2.184),(1.17,.77,1.822),"wood")
    t.light((bx,1.894,bz+.62),(1,.526,.25),6226,3.62)
    for i, z in enumerate((12.12,20.768,25.092)):
        s = 1 if i==1 else -1
        x = site.LEFT-.418
        t.geometry("votive"+str(i),[group((x,0,z),[
            block("plinth",(0,.48,-.356),(2.329,.976,.594),.057),
            block("nosing",(0,.981,-.344),(2.404,.143,.733),.032),
            turn("iron",(-.682,1.038,-.271),[(.164,0),(.149,.079),(.102,.121),
                 (.093,.231),(.137,.397),(.111,.436)],12),
            group((s*.371,1.063,-.174),figures.vigil(231+i, 7 if i!=1 else 4)),
            line("copper",(.723,1.059,-.211),[(0,0,0),(.16,.263,0),(.013,.32,0),
                 (.033,.511,-.109)],.021,6,cubic=9,end_radius=.009),
            carving.pear((.731,1.051,-.213),"copper",.213,(7,0,-12)),
        ],90)])
        t.box((x-.357,.515,z),(.614,1.022,2.312))
        t.light((x+.023,1.426,z-s*.372),(1,.641,.403),4513,3.578)
    # A thin stone lip stops a camera or a foot testing the gap behind the wheel.
    t.box((site.LEFT-.515,1.591,Z-.531),(1.45,3.363,1.186))
