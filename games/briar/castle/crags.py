"""Broken limestone on the parapet. Measured from the lip of each cap."""

from math import atan, cos, degrees, sin
from random import Random

from .mason import block, bond, group, piece


def stone(rng, centre, top, length, battered):
    # The unbroken inside lip still stops the blade. Far corners have
    # either split off in the fall or gone back in at the wrong angle.
    a, b = length*.5-.006, .374
    trim = rng.uniform(.033,.108) if battered else rng.uniform(.021,.047)
    depth = rng.uniform(.148,.211)
    nick = min(.43*a,trim)
    cut = rng.uniform(.055,.218) if battered else .032
    p = [(-a+nick,-b+trim),(-a*.31,-b),(a-.72*nick,-b+.026),
         (a,-b+cut),(a,b-nick),(a-nick,b),(-a+nick,b),(-a,b-1.42*nick)]
    # Local +Z faces the street. After laying flat, the lower edge is
    # the exposed lip and the upper edge faces the gorge.
    drop = rng.uniform(.001,.012) if battered else .002
    selected = "plinth" if battered or rng.random()<.54 else "courses"
    slab = piece("panel",selected,(centre,top-depth/2-drop,0),points=p,
                 depth=depth,bevel=.024,wear=.975,rotate=(-90,0,0),clip=False)
    return slab


def breastwork(x, ledges):
    rng = Random(171103)
    parts = []
    for i, (n,s,top) in enumerate(ledges):
        centre = (n+s)/2
        span = s-n
        chipped = 1 < i < 8
        height = top-.145+.169
        blocks = [
            bond("plinth",(0,height*.5-.169,0),(span,height,.599),max(2,round(height/.246)),
                 max(1,round(span/.479)),.026,wear=.933,variation=.372,joint=.014,
                 recess=.013),
            block("basalt",(0,-4.022,0),(span,7.728,.639),.016),
            block("basalt",(0,.037,0),(span,.127,.626),.016)
        ]
        count = max(1, round(span/(.55 if chipped else .87)))
        weights = [rng.uniform(.737,1.203) for _ in range(count)]
        edge = -span/2
        for w in weights:
            length = span*w/sum(weights)
            blocks.append(stone(rng,edge+length*.5,top,length,chipped))
            edge += length
        # A few projecting stones and old bond marks break the run of
        # vertical joints. Keep the low parapet's highest point unchanged.
        if chipped:
            for j in range(max(1,round(span/.274))):
                width = rng.uniform(.097,min(.284,.61*span))
                sunk = rng.uniform(.074,.131)
                blocks.append(block("courses", (rng.uniform(-.31,.31)*span,
                                    top-.135-sunk, .295), (width,sunk,.067), .014, .918,
                                    rotate=(rng.uniform(-9,8),rng.uniform(-6,6),rng.uniform(-7,8))))
        parts.append(group((x,0,centre),blocks,-90,name=f"parapet_{i}"))
    return parts


def stair_rail(x, foot, head, rise, height):
    """Nine sloping capstones held by dovetail cramps above plumb joints."""
    span = foot-head
    pitch = rise/span
    angle = atan(pitch)
    slope = -degrees(angle)
    rng = Random(96624)
    parts = []

    def crown(u):
        return height+(span*.5-u)*pitch

    def facing(stock, a, b, low, high, depth, bevel):
        points = [(a,crown(a)+low),(b,crown(b)+low),
                  (b,crown(b)+high),(a,crown(a)+high)]
        parts.append(piece("panel",stock,(0,0,0),points=points,depth=depth,
                           bevel=bevel,wear=.916))

    # Inner masonry carries the parapet below the stair into the gorge.
    parts.append(piece("panel","basalt",(0,0,0),depth=.536,points=[
        (-span*.5,-7.97),(span*.5,-7.97),(span*.5,height-.113),
        (-span*.5,height+rise-.113)]))
    facing("bed",-span*.5,span*.5,-.172,-.04,.618,.007)
    joints = [-span*.5] + [span*(i/9-.5)+rng.uniform(-.116,.116)
                           for i in range(1,9)] + [span*.5]
    for i, (start, end) in enumerate(zip(joints, joints[1:])):
        a,b = start+.004, end-.004
        mid = (a+b)/2
        # The top follows the rake. Move the bed uphill by half the
        # thickness so that the head and foot meet their level neighbours.
        cap = stone(rng,0,0,(b-a)/cos(angle),i in (2,3,7))
        half = cap["depth"]/2
        at = (mid-half*sin(angle),crown(mid)+cap["at"][1]+half*(1-cos(angle)),0)
        cap.update(at=at,rotate=(-90,0,slope),material="nosing" if i%4!=3 else "courses")
        parts.append(cap)
        facing("courses",a,b,-.254,-.163,.686,.016)
        facing("basalt",a,b,-.267,-.241,.667,.006)
        if i and i not in (2,6):
            # Two iron bows hold the sides of each intact joint. Corrosion
            # has carried some of the packing down the wall.
            for side in (-1,1):
                key = [(-.138,-.039),(-.138,.039),(-.012,.021),(-.012,-.021)]
                for sign in (-1,1):
                    parts.append(piece("panel","iron",(start,crown(start)-.006,side*.18),
                                       points=[(u*sign,v) for u,v in key], depth=.019,
                                       bevel=.003,rotate=(-90,0,slope)))
                parts.append(block("iron",(start,crown(start)-.006,side*.18),
                                   (.061,.024,.044),.003,rotate=(0,0,slope)))
        if i%2==1:
            w = rng.uniform(.086,.119)
            facing("courses",a-w,a+w,-1.167,-.254,.689,.022)
            facing("nosing",a-w-.027,a+w+.027,-.358,-.249,.735,.019)
            facing("plinth",a-w-.011,a+w+.011,-.817,-.736,.721,.012)
    for row in range(6):
        weights = [rng.uniform(.722,1.27) for _ in range((13,14,12)[row%3])]
        start = -span*.5
        for weight in weights:
            end = start+weight*span/sum(weights)
            facing("plinth",start+.006,end-.006,-.257-(row+1)*.243+.006,
                   -.257-row*.243-.005,rng.uniform(.589,.634),.019)
            start = end
    return group((x,0,(head+foot)*.5),parts,-90,name="stair_breast")
