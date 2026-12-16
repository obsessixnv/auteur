"""Shared survey for the road slabs, edge markers and slipway."""
from math import atan2, cos, hypot, sin

SLIP = 213
DECK = 2.6
GRADE = .206


def blend(x, a, b):
    t = min(1., max(0., (x-a)/(b-a)))
    return t*t*(3-2*t)


def centre(s):
    return 8*blend(s, 15, 72)-15*blend(s, 89, 150)+7*blend(s, 150, 195)


def height(s):
    if s >= SLIP:
        return DECK-GRADE*(s-SLIP)
    if s >= 88:
        return 5.3-2.7*blend(s, 96, 155)
    return 3+3.2*blend(s, 30, 73)


def station(s):
    return centre(s), height(s), -s


def surveys():
    """Each local -Z axis points down the road. The break has no hidden floor."""
    for chain in ([-22,0,*range(6,79,6),84], [88,*range(94,191,6),195,205,SLIP,220,229,240]):
        for a,b in zip(chain, chain[1:]):
            x,y,z = station(a)
            X,Y,Z = station(b)
            h = hypot(X-x,b-a)
            yaw, pitch = -atan2(X-x,b-a), atan2(Y-y,h)
            cy,sy,cp,sp = cos(.5*yaw),sin(.5*yaw),cos(.5*pitch),sin(.5*pitch)
            q = cy*sp,sy*cp,-sy*sp,cy*cp
            mid = (x+X)/2, (y+Y)/2, (z+Z)/2
            cross = (cos(yaw),0,-sin(yaw))
            normal = (sin(yaw)*sin(pitch), cos(pitch), cos(yaw)*sin(pitch))
            width = 11 + 5*blend((a+b)/2,164,196)
            overlap = 0 if a>=195 or b==84 or a==88 else .56
            yield a,b,mid,cross,normal,q,width,hypot(h,Y-y)+overlap


def offset(p, axis, distance):
    return tuple(x+distance*u for x,u in zip(p,axis))


def road(body):
    for index,(a,b,mid,cross,normal,q,width,length) in enumerate(surveys()):
        body(100+index, (width,.54,length), offset(mid,normal,-.27), q)
        if a < 195:
            for side in (-1,1):
                if 72 <= a < 100 and side>0:
                    continue
                edge = offset(mid,cross,side*(width/2-.16))
                body(200+index*2+(side==1),(.34,1.05,length),offset(edge,normal,.475),q)
    body(295,(16.,1.4,.6),(0,height(240)+.7,-240))
    body(296,(11.,1,.6),(0,3.5,22))
