"""Loose leaf and swept gold. The petiole of each turns with its own bough
until it breaks away. Shape and rest pose share the same attachment point.
"""

from dataclasses import dataclass
from math import cos, radians, sin
from random import Random

from authoring.architecture.space import X, Z, add
from grove.carve import Surface, numbers, stem
from grove.spurs import CARMINE, CLARET
from grove.winter import folded

from .crown import DIGITS, PORT, STARBOARD
from .shared import WEST, garden


FOIL = Surface('gilt',.263,(1,.938,.759),emission=(.936,.631,.268))

# Bough, shoot, station, attitude, cut release, crown release, arrival,
# and the stone the wind carries it to. Only loose foil moves on crown.
SPRAY = [
    (-1,0,-1,-149,114,  0,195,-4.62,-2.36),
    (-1,0,-3,-132,121,118,200,-4.91,-2.87),
    (-1,1,-1,-163,115,  0,201,-3.85,-1.96),
    (-1,1,-3, 139,118,  0,200,-2.97,-2.13),
    (-1,1,-4,-137,124,  0,203,-2.34,-1.88),
    (-1,2,-1, -64,127,  0,196,-1.13,-2.01),
    (-1,2,-3, -29,119,  0,191,  .46,-2.24),
    (-1,3,-1, -38,119,114,202,-2.18,-2.41),
    (-1,4,-3, -41,121,  0,201,  .14,-1.86),
    ( 1,0,-1,  43,121,119,202, 5.04,-2.86),
    ( 1,0,-3, -46,128,  0,201, 4.77,-2.11),
    ( 1,1,-1, -34,122,  0,204, 4.29,-2.47),
    ( 1,1,-3,  26,125,  0,203, 3.74,-2.21),
    ( 1,2,-1,-106,127,  0,198, 2.93,-1.98),
    ( 1,2,-3, -63,133,  0,201, 2.72,-2.45),
    ( 1,4,-3, -17,121,  0,203, 3.31,-2.39),
]


@dataclass(frozen=True)
class Pin:
    body: int
    axis: tuple
    size: float
    angle: float
    roll: float
    foil: bool


def leaf(index):
    side,shoot,station,angle,_,bloom,*_=SPRAY[index]
    limb=(PORT if side<0 else STARBOARD) if shoot==4 else DIGITS[side][shoot]
    x,y,z,r=limb[station]
    tip=garden((x,y,z+.59*r))
    rng=Random(23571+index)
    size=rng.uniform(.19,.254) if not bloom else rng.uniform(.161,.221)
    angle=radians(angle)
    centre=add(tip,(.678*size*cos(angle),.678*size*sin(angle),0))
    return Pin(34010+index,centre,size,angle,rng.uniform(.562,1.832),bool(bloom))


def install(t,at,branch):
    leaves=[]
    for i,(side,_,_,_,cut,crown,land,x,z) in enumerate(SPRAY):
        if (branch==WEST)!=(side<0):
            continue
        p=leaf(i)
        position=add(at,p.axis)
        c,s=cos(p.angle/2),sin(p.angle/2)
        u,v=cos(p.roll/2),sin(p.roll/2)
        q=(c*v,s*v,s*u,c*u)
        t.rows.append(f'{p.body}.body static\n{p.body}.position {numbers(position)}\n'
                      f'{p.body}.rotation {numbers(q)}\n{p.body}.shape ball .01\n'
                      f'{p.body}.collision off\n{p.body}.opacity unseen\n')
        leaves.append(dict(body=p.body,at=position,angle=p.angle,roll=p.roll,
                           cut=cut,crown=crown,land=land,end=add(at,(x,.004,z))))
    return leaves


def paper(yard,p):
    rng=Random(71371+p.body)
    mat=FOIL if p.foil else (CARMINE if p.body%3 else CLARET)
    size=p.size
    start=add(p.axis,(-.454*size,0,0))
    folded(yard,start,X,Z,size,.217 if p.foil else .349,rng.uniform(.04,.152),
           mat,rng.uniform(-.292,.337))
    stem(yard,[(*add(p.axis,(a*size,b*size,0)),r*size) for a,b,r in
               [(-.678,0,.012),(-.492,-.004,.019),(-.408,.043,.014),
                (-.276,.116,.009)]],5,mat,'petiole',cap=True)


def bake(yard):
    for i in range(len(SPRAY)):
        p=leaf(i)
        yard.draw(p,paper,p,metric=True)
