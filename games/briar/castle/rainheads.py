"""On the outside of the Press. Flashing, slip slates, gutters and the north rose."""

from math import atan2, cos, degrees, hypot, radians, sin
from random import Random

from . import carving, crown, objects, precinct, winter
from .mason import along, block, bond, cap, group, line, piece, turn

WIDTH = winter.WIDTH
LENGTH = winter.S-winter.N
H = winter.HIGH
SPAN = WIDTH/2+.752
SLOPE = degrees(atan2(4.109,SPAN))


def tile(rng):
    # Half bond on every other row, cut on the two verges. The broken
    # run has the same outline as the missing planks on the inside.
    result = []
    m, n = 24, 31
    length = LENGTH+1.174
    run = hypot(SPAN,4.109)/m
    step = length/n
    for i in range(m):
        v = (i+.5)/m
        for j in range(n+i%2):
            lo = max(0,(j-.5*(i%2))/n)
            hi = min(1,(j+1-.5*(i%2))/n)
            z = ((hi+lo)/2-.5)*length
            if (10<=i<=15 and .395<lo<.602 or 12<=i<=13 and .192<lo<.39
                    or i==11 and j==11 or i==16 and j==17):
                continue
            h = rng.uniform(.097,.109)
            a = SPAN*v+h*sin(radians(SLOPE))
            b = H+4.107*(1-v)+h*cos(radians(SLOPE))
            angle = -SLOPE+rng.uniform(.022,1.396)
            w = (hi-lo)*length
            result.append(block("slate",(a,b,z),(run+.034,.052,w-.007),
                          .009,rotate=(0,rng.uniform(-.292,.292),angle)))
            # The north verge keeps patches of frost beyond noon.
            if z<-4.311 and rng.random()<.58 or i==23 and rng.random()<.2:
                result.append(block("frost",(a+.081,b-.006,z),(rng.uniform(.091,.204),
                              .018,w*rng.uniform(.63,.94)),.006,
                              rotate=(0,rng.uniform(-3,4),angle+rng.uniform(-2,3))))
    return result


def rainhead():
    # A scalloped mouth takes runoff from the gutter. Wire joints are
    # cinched just above the flange. Droplets form at the split beak.
    items = [
        turn("copper",(0,0,.58),[(.112,-4.897),(.121,-.609),(.161,-.434),
             (.289,-.398),(.273,-.193),(.325,-.148),(.322,-.057),(.226,-.016)],10),
        block("plinth",(0,-.496,.104),(.53,.989,.475),.047),
        carving.relief("gilt",(0,-.465,.868),.382),
        line("copper",(0,0,0),[(0,-4.791,.58),(0,-5.012,.573),
             (0,-5.243,.886),(0,-5.319,1.192)],.121,9,cubic=9,end_radius=.149),
        turn("iron",(0,-5.317,1.192),[(.171,-.044),(.166,.071),(.118,.096)],
             10,rotate=(73,0,0)),
        turn("shade",(0,-5.34,1.239),[(.112,0),(.137,.042)],9,rotate=(73,0,0)),
    ]
    for y in (-.676,-2.613,-4.579):
        items.extend([
            turn("iron",(0,y,.58),[(.143,-.052),(.146,.052)],10),
            block("iron",(0,y,.261),(.169,.071,.541),.012),
            turn("gilt",(0,y,.703),[(.037,-.004),(.033,.039),(.014,.059)],8,rotate=(90,0,0))])
    return items


def vent():
    # The upper row was shuttered after the last harvest.
    a = [block("basalt",(0,.442,-.631),(1.479,1.777,1.604),.028),
         piece("panel","oak",(0,1.284,-.659),points=[(-.745,0),(.745,0),(0,1.058)],depth=1.664),
         block("shade",(0,.764,.205),(1.236,1.036,.136),.036),
         block("ember",(0,.77,.264),(.921,.847,.041)),
         block("oak",(0,.364,.307),(1.08,.085,.219),.011,
               rotate=(21,0,0),repeat=along(7,y=.143)),
         block("copper",(0,.198,.256),(1.567,.123,.356),.016),
         carving.relief("gilt",(0,1.427,.197),.473,False)]
    a += cap("slate",(0,1.116,-.882),1.978,1.325,2.639,.121)
    a += cap("copper",(0,1.104,.412),1.974,1.311,.116,.169)
    for s in (-1,1):
        a += [block("plinth",(s*.628,.829,.277),(.193,1.369,.226),.021),
              line("copper",(0,.121,.277),[(0,1.272,0),(s*.263,1.242,0),(s*.598,.964,0)],
                   .038,6)]
    return a


def eaves():
    edge = [
        block("plinth",(0,-.298,.062),(LENGTH+.606,.318,.497),.032),
        block("calcite",(0,-.202,.136),(LENGTH+.833,.106,.59),.022),
        block("copper",(0,-.08,.444),(LENGTH+1.221,.079,.208),.016),
        turn("copper",(-LENGTH/2-.543,-.091,.548),[(.103,0),(.103,LENGTH+1.086)],
             8,rotate=(0,0,-90)),
    ]
    for i in range(24):
        u = LENGTH*(i+.5)/24-LENGTH/2
        edge.append(block("plinth",(u,-.489,.186),(.229,.338,.378),.021,rotate=(22,0,0)))
        if i%2:
            edge += [line("iron",(u,0,0),[(0,-.388,0),(0,-.385,.24),
                          (0,-.131,.587),(0,.035,.583)],.036,6)]
    for i in (-1,1):
        edge += [group((i*(LENGTH/2-.217),0,0),rainhead()),
                 group((i*4.211,.573,-.713),vent())]
    return edge


def face():
    head = eaves()
    gap = LENGTH/4
    for i in range(4):
        u=(i-1.5)*gap
        head += [crown.lancet((u,3.732-H,.079),3-i,.999,True,"gallery"),
                 block("plinth",(u,3.502-H,.168),(gap,.243,.597),.026),
                 block("copper",(u,3.592-H,.381),(gap,.118,.24),.025)]
    for i in range(3):
        at = (i-1)*gap
        head += [
            block("plinth",(at,-10.165,.212),(.681,17.716,.869),.059),
            block("basalt",(at,-2.279,.197),(.721,.361,1.137),.034),
            block("nosing",(at,-2.078,.167),(.832,.241,1.155),.046),
            group((at,-2.023,.512),carving.capital(.508,False)),
            turn("plinth",(at,-1.917,.492),[(.26,-.028),(.213,.14),(.179,.309),
                 (.17,1.127),(.268,1.213),(.301,1.343)],8)]
        if i!=1:
            head += [turn("plinth",(at,-5.994,.612),[(.23,0),(.161,.237),(.14,3.241),
                     (.228,3.43),(.232,3.687)],8)]
    return head


def endwall():
    a = [block("plinth",(0,.13,.106),(WIDTH+.826,.49,.39),.035),
         block("calcite",(0,.394,.153),(WIDTH+.497,.141,.491),.025),
         crown.bloom((0,1.827,.342),.923)]
    a += cap("copper",(0,-.031,.574),2*SPAN,4.166,.164,.243)
    for s in (-1,1):
        a += [line("plinth",(0,0,.227),[(.016*s,3.852,0),(7.134*s,.235,0)],.136),
              line("iron",(0,0,.304),[(.016*s,3.687,0),(6.725*s,.281,0)],.042,7),
              turn("calcite",(s*3.956,.354,.212),[(.17,0),(.089,.236),(.086,1.383)],8),
              block("plinth",(s*2.634,1.112,.167),(1.107,1.272,.164),.019),
              crown.bloom((s*2.582,1.162,.296),.417)]
        for i in range(6):
            p = (i+1)*1.074
            a += [turn("iron",(s*p,3.746-.496*p,.594),
                      [(.051,.056),(.073,.257),(.046,.316),(.043,.479)],7),
                  carving.pear((s*p,4.21-.496*p,.594),"copper",.222,sides=7)]
    a += [precinct.taper((0,3.928,.31),1.829,.876,6)]
    return a


def build(t):
    x,y,z = winter.X,winter.Y+H,winter.Z
    t.geometry("flashing",tile(Random(63251)),at=(x,winter.Y,z))
    for sign,side in ((1,"east"),(-1,"west")):
        at=(x+sign*(WIDTH/2+.387),y,z)
        t.geometry("gutter"+side,[group((0,0,0),face(),90*sign)],at=at)
        t.box((at[0]+sign*.19,y-.266,z),(.476,.517,LENGTH+.544),camera_only=True)
    for sign,side in ((1,"sun"),(-1,"frost")):
        at=(x,y,z+sign*(LENGTH/2+.184))
        t.geometry("rose"+side,[group((0,0,0),endwall(),0 if sign>0 else 180)],at=at)
