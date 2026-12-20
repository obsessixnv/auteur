"""Folded leaves and weathered bark for plants within reach of the player."""

from math import cos, pi, sin, tau

from authoring.architecture.space import Y, add, cross, mul, sub, unit
from .carve import LAC, Surface, lerp, orthogonal, radial, stem
from .spurs import CARMINE, CLARET


RUSSET = Surface('elder', .427, (.587,.444,.345), relief=.0011)
DARK = Surface('bark', .686, (.398,.298,.257), relief=.00077)
LIGHT = Surface('bark', .493, (.784,.629,.49), relief=.0012)
PITH = Surface('bark', .177, (.832,.609,.425))


def folded(yard, p, axis, broad, size, plump, curl, mat, twist):
    """A glancing bit of light catches one wing, the far one curls away."""
    side = orthogonal(axis,broad)
    normal = cross(side,axis)
    rows, coords = [], []
    outline = ((0,.036),(.173,.71),(.431,1),(.792,.626),(1,.018)) if yard.draft else (
        (0,.023),(.086,.478),(.249,.907),(.431,1),(.636,.907),(.773,.655),
        (.924,.237),(1,.014))
    for t,w in outline:
        bend = curl*t*t + .098*sin(t*pi)
        c = add(p, mul(axis,size*t))
        c = add(c, mul(normal,size*bend))
        roll = twist*t + .16*sin(t*7.7)
        tangent = radial(side,normal,roll)
        up = radial(normal,side,-roll)
        wing = mul(tangent,w*size*plump)
        left = add(sub(c,wing),mul(up,size*w*.072*sin(t*12)))
        right = add(add(c,wing),mul(up,size*w*.049*cos(t*16)))
        mid = add(c,mul(up,w*size*.113))
        rows.append((left,mid,right))
        coords.append(((.5-w*.49,t),(.5,t),(.5+w*.49,t)))
    yard.patch(mat,rows,coords,'curled leaf',both=True)


def cluster(yard,rng,points,scale,*,palette=(CLARET,CLARET,CARMINE,CARMINE)):
    """Short fruiting spurs carry two to six levered, twisting leaves."""
    count = rng.randint(2,6)
    start = rng.uniform(.26,.64)
    angle = rng.random()*tau
    for j in range(count):
        u = (start+(1-start)*(j+.5)/count)*(len(points)-1)
        i = int(u)
        a,b = points[i:i+2]
        p,tangent = lerp(a,b,u-i), unit(sub(b,a))
        x = orthogonal(tangent)
        angle += rng.uniform(2.07,3.12)
        side = radial(x,cross(tangent,x),angle)
        axis = add(add(side,mul(tangent,rng.uniform(.2,1.1))), mul(Y,rng.uniform(-.74,.21)))
        axis = unit(axis)
        broad = radial(x,cross(tangent,x),angle+rng.uniform(.75,2.45))
        size = scale*rng.uniform(.123,.212)
        plump = rng.uniform(.236,.361)
        curl = rng.uniform(-.44,.35)
        mat = rng.choice(palette)
        seat = add(p,mul(axis,size*.184))
        stem(yard,[(*p,size*.018), (*add(seat,mul(axis,size*.017)),size*.009)],
             4,DARK,'petiole')
        folded(yard, seat, axis, broad, size, plump, curl, mat, .61*sin(angle))


def cork(yard, limb, rng, count):
    """A narrow seam of honey-coloured wood and a folded lip above it."""
    sides = len(limb.skin)-1
    for j in range(count):
        start = rng.uniform(.041,.734)*sides
        end = min(start+rng.uniform(3.2,9.3), .96*sides)
        centre = rng.uniform(0,1)
        width = rng.uniform(.026,.058)
        mat = rng.choice((RUSSET,DARK,LIGHT))
        pitch = rng.uniform(-.041,.051)
        rows, tex = [], []
        for i in range(7):
            t = i/6
            s = start+t*(end-start)
            node = limb.stations[int(s)]
            a = centre + pitch*t + .021*sin(7*t)
            growth = sin(t*pi)**.54
            strip, uv = [], []
            for dx,dy in ((-1,-.054),(-.28,.181),(.25,.136),(1,-.051)):
                turn = a+width*dx*(.18+growth)
                rise = node.radius*(dy*growth-.11*(1-growth))
                strip.append(limb.offset(s,turn,rise))
                uv.append((centre+.086*dx,t*.61))
            rows.append(strip)
            tex.append(uv)
        yard.patch(mat,rows,tex,'lifted cork')


def burr(yard, limb, rng, fraction):
    """A crooked spur, one side torn back into a pair of dry points."""
    n = fraction*(len(limb.skin)-1)
    a = rng.random()
    ring = limb.stations[int(n)]
    radius = ring.radius
    p = limb.offset(n,a,-radius*.22)
    axis = ring.spoke(tau*a)
    tangent = ring.tangent
    q = add(p,mul(axis,radius*.48))
    r = add(q,mul(add(axis,mul(tangent,.42)),radius*.51))
    stem(yard,[(*p,radius*.53),(*q,radius*.44),(*r,radius*.27)],
         7,RUSSET,'burr',flutes=1.09,phase=rng.random())
    stem(yard,[(*lerp(q,r,.84),radius*.24),
               (*add(r,mul(axis,radius*.076)),radius*.22)],7,PITH,'cut pin',cap=True)
    for sign in (-1,1):
        tip = add(r,mul(add(axis,mul(tangent,.74*sign)),radius*rng.uniform(.24,.84)))
        stem(yard,[(*q,radius*.218), (*add(r,mul(tangent,radius*.172*sign)),radius*.125),
                   (*tip,.0011)],4,DARK,'broken bud')
    if fraction>.5:
        q = add(r,mul(tangent,radius*.19))
        stem(yard,[(*r,radius*.1),(*q,radius*.11),
                   (*add(q,mul(axis,radius*.29)),.0013)],6,LAC,'winter bud',cap=True)
