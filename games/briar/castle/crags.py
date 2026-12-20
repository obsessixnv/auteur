"""Broken limestone on the parapet. Measured from the lip of each cap."""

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
