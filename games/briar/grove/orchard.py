"""Smaller orchard pears. A pruned vase, a windswept form or a tall spire."""

from math import cos, sin, tau
from random import Random

from authoring.architecture.space import X, Y, Z, add, cross, mul, seed_for, sub, unit
from .carve import RIND, SHOOT, radial, stem
from .shell import splinter, strips
from .spurs import pear as reliquary, sprig


def pear(yard, seed):
    rng = Random(seed_for(seed, 'orchard'))
    habit = seed % 3
    # The second tree leans as if the prevailing wind came from the west.
    phase = rng.uniform(-2.61,2.61)
    bend = (.23,.43,.12)[habit] * rng.choice((-1,1))
    arch = (.62,1.08,.3)[habit] * (1 if bend > 0 else -1)
    rise = (.96,.94,1.055)[habit]
    heart = [(0,-.22,0,.499),(0,.08,0,.48)]
    for i, width in enumerate((.39,.337,.349,.294,.265,.255,.223,.171,.12,.099,.063,.029)):
        t = i/11
        x = bend*sin(phase*.33 + tau*1.14*t) + arch*t*t
        z = .241*sin(phase*.33 + 2.2*tau*t)
        p = (x + rng.uniform(-.105,.105), rise*(.56+.542*i), z + rng.uniform(-.126,.126))
        heart.append((*p,width))
    trunk = stem(yard,heart,15 if yard.draft else 23,RIND,'orchard tree',
                 step=.34 if yard.draft else .224, flutes=1.16, twist=.211, phase=rng.random())
    accents = Random(seed_for(seed,'orchard grain'))
    if not yard.draft:
        strips(yard,trunk,accents,5,.05,.79,large=True)
    for i in range(6):
        a = i*tau/6 + rng.uniform(-.26,.26)
        ray = radial(X,Z,a)
        sweep = cross(ray,Y)
        base = [(*heart[3][:3], .122)]
        for t, height, radius in ((.196,.59,.22),(.375,.261,.181),(.546,.127,.106),
                                  (.81,.037,.086),(1,-.101,.043)):
            shift = rng.uniform(-.14,.14)
            q = add(add(mul(ray,t*1.37), mul(sweep,shift)),(0,height,0))
            base.append((*q,radius))
        stem(yard,base,9,RIND,'base',step=.211,phase=rng.random(),flutes=.93)
    angle = phase
    branches = []
    for j in range(8):
        rung = j+4
        foot = heart[rung]
        angle += 2.398 + rng.uniform(-.32,.32)
        ray = radial(X,Z,angle)
        across = cross(Y,ray)
        length = rng.uniform(2.94,3.55) * (1,.99,.87)[habit] * (1-.39*(j/7)**1.85)
        loft = rng.uniform(.98,1.71) * (1.3,1,1.46)[habit]
        d = rng.uniform(-.5,.5)
        radius = foot[3] * rng.uniform(.5,.71)
        path = [(*foot[:3],radius*.57)]
        for k, (t,w) in enumerate(((.128,1),(.26,.86),(.41,.72),(.53,.67),(.68,.53),(.83,.37),(1,.19))):
            loc = add(foot,mul(ray,length*t))
            loc = add(loc,mul(across,d*sin(t*4.11)+rng.uniform(-.16,.16)))
            h = loft*(.55*t + .31*sin(3.2*t) + .47*t**3) + rng.uniform(-.14,.14)
            path.append((*add(loc,(arch*t*.29,h,0)),radius*w))
        branches.append(path)
        limb = stem(yard,path,8 if yard.draft else 11,RIND,'orchard limb',
                    step=.337 if yard.draft else .225,flutes=1.04,twist=.37,phase=rng.random(),cap=True)
        if j%2 == 0:
            splinter(yard,limb,accents,.43,accents.uniform(0,tau),.19)
        for k in (3,4,5,6,7):
            if k != 7 and rng.random() < .18:
                continue
            p = path[k]
            aim = unit(sub(p,path[k-1]))
            side = rng.choice((-1,1))*rng.uniform(.51,1.32)
            direction = add(add(aim,mul(across,side)),(0,rng.uniform(-.3,1.42),0))
            if k == 7:
                direction = add(aim,(0,.32,0))
            extent = rng.uniform(.441,.822)
            forks = 1 if k==7 or rng.random() < .74 else 0
            sprig(yard,rng,p[:3],direction,extent,min(.056,p[3]*.71),
                  forks,red=.48,size=.68,lean=.082)
        # A long subsidiary fork starts further down the parent than the
        # short fruiting spurs. Leave a few ends gaunt and stripped.
        echo = Random(seed_for(seed,f'fork{j}'))
        if j != 6:
            p = path[echo.choice((2,3,4))]
            angle_side = echo.choice((-1,1))
            aim = add(add(mul(ray,.57),mul(across,.68*angle_side)),(0,echo.uniform(.27,1.1),0))
            sprig(yard,echo,p[:3],aim,echo.uniform(.833,1.236),.067,2,red=.57,size=.72,lean=.06)
    for i in (10,11,12,13):
        vector = add(unit(sub(heart[i],heart[i-1])),radial(X,Z,angle+i*2.39))
        sprig(yard,rng,heart[i][:3],vector,.79,.026,1,red=.58,size=.71,lean=.063)
    if seed%4 in (0,1):
        limb = branches[seed%3+2]
        reliquary(yard,limb[5][:3],.684,.46,phase)
