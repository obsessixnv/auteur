"""Runoff from the rain chains, caught in the hollow petals of a pear flower."""

from math import cos, sin, sqrt, tau
from random import Random

from . import objects
from .mason import block, group, line, piece, turn


def rosette():
    grate = [
        turn("shade",(0,0,0),[(.562,-.013),(.558,.002)],40),
        objects.torc("iron",(0,.001,0),.528,.015,count=34),
        objects.torc("copper",(0,.002,0),.56,.013,count=40),
        objects.torc("gilt",(0,.006,0),.432,.006,count=32),
        turn("iron",(0,.002,0),[(.127,.005),(.113,.018),(.09,.022)],18),
        objects.torc("gilt",(0,.022,0),.079,.007,count=14),
    ]
    for j in range(-5,6):
        x=j*.086
        span=sqrt(.519**2-x*x)
        grate.append(block("iron",(x,.006,0),(.026,.015,2*span),.005))
    for j in range(5):
        petal = [line("copper",(0,.015,0),[
            (-.051,.002,.088),(-.166,0,.213),(-.164,0,.414),
            (0,.001,.414),(.164,0,.414),(.166,0,.213),(.051,.002,.088)
        ],.009,6,cubic=12),
        turn("gilt",(0,.009,.489),[(.024,-.004),(.024,.006),(.017,.011)],8),
        line("iron",(0,.015,.443),[(0,0,0),(.034,0,.026),(.034,0,.062),
                                    (0,0,.084),(-.034,0,.062),(-.034,0,.026)],.007,5,closed=True)]
        grate.append(group((0,0,0),petal,72*j))
    return grate


def under(t,name,fall,count,seed):
    x,y,z = fall
    rng = Random(seed)
    parts = rosette()
    # Rain washes sap clear of the middle of the drain. The heaviest
    # beads sit on the sheltered side of the nearest iron bar.
    for i in range(33):
        a = rng.uniform(-.45,3.717)
        d = .531+rng.random()**2*.645
        r = rng.uniform(.033,.137) if i<9 else rng.uniform(.009,.051)
        parts.append(piece("orb","sap",(sin(a)*d,.0005,cos(a)*d),radius=r,
                           height=.009+.061*r,segments=8,latitudes=4))
    for j in range(11):
        a=(j/11+rng.uniform(-.02,.022))*tau
        d=rng.uniform(.52,.566)
        r=rng.uniform(.033,.114)
        parts += [
            piece("orb","wax",(sin(a)*d,.003,cos(a)*d),radius=r,
                  height=rng.uniform(.009,.021),segments=10,latitudes=4),
            piece("orb","russet",(sin(a)*d,.008,cos(a)*d),radius=r*.464,
                  height=rng.uniform(.005,.014),segments=9,latitudes=4)]
    t.geometry(name+"eye",parts,at=(x,0,z))
    # A drop starts beneath the hook. Its fall and the two broken beads
    # that trail it use the same height as the end of the load chain.
    high = y-(count*.113+.635)
    at = (x-.028,high,z+.024)
    tip = t.hook(at,name+"drop")
    t.geometry(name+"rain",[
        turn("sap",(0,0,0),[(.006,-.047),(.023,-.026),(.018,.012),(.007,.062)],9),
        turn("wax",(.009,-.008,.012),[(.003,-.012),(.006,0),(.003,.019)],6),
        piece("orb","russet",(-.016,.134,.009),radius=.013,height=.041,segments=7,latitudes=4),
        piece("orb","sap",(.011,.231,.004),radius=.008,height=.026,segments=6,latitudes=4)
    ],at=at,parent=tip)
