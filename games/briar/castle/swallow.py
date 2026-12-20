"""The small watch box above the Swallow landing."""

from math import cos, radians, sin

from . import precinct, towerwork
from .mason import block, group, line, radial, turn


def corner(at):
    return group(at,[
        turn("courses",(0,0,0),[(.548,-.127),(.57,.093),(.537,.196),
             (.338,.371),(.323,.71),(.422,.861),(.414,.926)],7,smooth=False),
        turn("calcite",(0,.788,0),[(.417,-.041),(.462,.037),(.43,.066)],7),
        precinct.taper((0,.908,0),3.326,.832,6),
    ])


def sentry(deck, radius):
    """A low lead apron takes water from the eight silvery ribs."""
    shoulder = radius*.247
    c = shoulder*cos(radians(22.5))
    k = shoulder*sin(radians(22.5))
    h = 3.654
    parts = [
        turn("courses",(0,0,0),[(radius*.976,-.115),(radius*.987,.126),
              (radius,.185),(radius,.237)],8,smooth=False,rotate=(0,22.5,0)),
        turn("slate",(0,0,0),[(radius*1.014,.221),(shoulder*1.134,.927)],
             8,smooth=False,rotate=(0,22.5,0)),
        group((0,0,0),[
            line("copper",(0,0,0),[(radius*1.017,.252,0),
                 (shoulder*1.064,.961,0)],.074,6),
            towerwork.pinnacle((radius*.937,.319,0),.508),
        ],22.5,repeat=radial(8)),
        turn("courses",(0,0,0),[(shoulder*1.121,.827),(shoulder*1.126,1.012),
              (shoulder,1.168),(shoulder,1.658),(shoulder*1.118,1.872),
              (shoulder,2.035),(shoulder,h-.145),(shoulder*1.093,h-.118)],
             8,rotate=(0,22.5,0),smooth=False),
        turn("calcite",(0,1.946,0),[(shoulder*1.064,-.127),(shoulder*1.207,-.093),
             (shoulder*1.216,.026),(shoulder,.047)],8,rotate=(0,22.5,0),smooth=False),
        turn("nosing",(0,h,0),[(shoulder,-.196),(shoulder+.138,-.112),
             (shoulder+.116,-.024)],8,rotate=(0,22.5,0),smooth=False),
        towerwork.fleche((0,h+.031,0),shoulder+.194,3.186,14),
    ]
    for j in range(8):
        panes = towerwork.lamp(.359,1.308,c,"sconce" if j in (0,2,4,7) else "shade")
        panes += [
            turn("nosing",(k,0,c),[(.113,-.318),(.118,-.103),(.077,.024),
                 (.068,1.079),(.099,1.186),(.16,1.398)],6,smooth=False),
            block("calcite",(k+.023,1.359,c+.042),(.322,.132,.331),.018),
            towerwork.pinnacle((k+.041,1.391,c+.097),.766 if j%2 else .521),
        ]
        parts.append(group((0,2.161,0),panes,45*j))
    return group((0,deck,0),parts)
