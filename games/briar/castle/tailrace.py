"""South bank of the Long Walk, beyond the two galleries."""

from math import atan2, degrees, hypot

from .mason import block, group, line, piece, turn


def lower_gate():
    """Three blind windows on the valley side of the lower stair tower."""
    from . import ascent, winter

    w = ascent.SPAN
    head = ascent.DEEP+.84
    panels = [
        block("courses",(0,1.312,.349),(w,.327,.479),.028),
        block("nosing",(0,1.453,.488),(w+.076,.151,.426),.021),
        block("plinth",(0,head-.672,.375),(w,.419,.348),.027),
        block("nosing",(0,head-.918,.478),(w,.119,.384),.018),
    ]
    for i in (-1,0,1):
        x = i*2.084
        h = 3.753-abs(i)*.56
        jamb = [(.641,0),(.641,h),(.53,h+.512),(.324,h+.871),(0,h+1.204)]
        points = jamb + [(-u,v) for u,v in jamb[-2::-1]]
        panels += [
            piece("panel","shade",(x,1.419,.405),points=points,depth=.073),
            line("nosing",(x,1.419,.495),[(u,v,0) for u,v in points],.087,6),
            line("nosing",(x,1.444,.475),[(0,0,0),(0,h-.362,0)],.069,6),
            block("copper",(x,1.493+h*.43,.445),(1.267,.092,.146)),
        ]
        for side in (-1,1):
            panels.append(line("courses",(x,1.411,.466),
                               [(0,h-.421,0),(.153*side,h+.174,0),(.467*side,h+.489,0)],
                               .081,6))
    for side in (-1,1):
        panels += [
            turn("nosing",(side*1.042,0,.472),
                 [(.216,1.186),(.188,1.703),(.107,1.945),(.107,6.621),(.218,7.263)],7),
            turn("courses",(side*(w*.5-.392),0,.505),
                 [(.966,-20.),(.93,-7.),(.748,-.717),(.863,-.476),(.768,-.297),
                  (.631,.017),(.473,1.029),(.428,6.73),(.647,7.163),(.698,7.622)],8,
                 smooth=False),
            turn("nosing",(side*(w*.5-.392),0,.877),
                 [(.383,-5.78),(.279,1.313),(.217,1.541),(.128,1.813),(.118,6.921),
                  (.225,7.133),(.224,7.414)],7,smooth=False),
            line("plinth",(side*1.667,0,.073),
                 [(0,-17.24,.767),(0,-7.296,.503),(0,-1.321,.419),(0,-.469,0)],
                 .39,7,end_radius=.266),
        ]
    return group((ascent.X,ascent.LOW,ascent.SOUTH-winter.BRIDGE),panels)


def cordons():
    """A pair of drip moulds following the rise of the outer parapet."""
    from . import winter

    lines = []
    for a,b,rise in ((24.113,35.417,1.482),(35.417,46.591,-1.482)):
        tilt = degrees(atan2(rise,b-a))
        length = hypot(b-a,rise)
        west,east = (.17,.17+rise) if rise>0 else (.17-rise,.17)
        lines += [
            piece("panel","courses",(a,4.307,.201),depth=.401,
                  points=[(0,0),(b-a,0),(b-a,east),(0,west)]),
            block("nosing",((a+b)/2,5.179,.306),(length,.204,.419),.021,rotate=(0,0,tilt)),
            block("frost",((a+b)/2,5.297,.448),(length,.062,.197),.009,rotate=(0,0,tilt)),
        ]
        if rise>0:
            lines.append(block("calcite",((a+b)/2,6.802,.126),(length,.107,.194),.011,
                               rotate=(0,0,tilt)))
        pitch = (b-a)/14
        for i in range(14):
            high = west+rise*(i+.5)/14
            if high<.621:
                continue
            arch = [(-.189,0),(.189,0),(.171,high-.61),(0,high-.412),(-.171,high-.61)]
            x = a+(i+.5)*pitch
            lines += [
                piece("panel","shade",(x,4.433,.403),points=arch,depth=.038),
                line("nosing",(x,4.433,.448),[(u,v,0) for u,v in arch[1:]+arch[:1]],.047,5),
            ]
    return group((0,0,-12.964-winter.BRIDGE),lines)
