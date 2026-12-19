"""Orchard trees pruned against parapets and thorn roots following stone arches."""

from math import cos, sin, tau
from random import Random

from authoring.architecture.space import X, Y, Z, add, cross, mul, seed_for, sub, unit
from .carve import RAW, RIND, Surface, lerp, orthogonal, radial, stem
from . import paling
from .fallen import FROST, HOAR, scatter, soil
from .spurs import BRASS, leaves
from .winter import DARK, RUSSET, burr, cluster, cork

VINE = Surface('bark', .87, (.598, .496, .424))
TRAINED = Surface('elder', .463, RUSSET.tint, relief=.0011, detail=(.81,329))


def twist_tie(yard, p, tangent, r, angle):
    """Two overlapping turns of chain wire hold an old arm to the rail."""
    v = unit(tangent)
    a = orthogonal(v)
    path = []
    for i in range(25):
        t = i/24
        normal = radial(a, cross(v,a), angle + tau*2.28*t)
        centre = add(p, mul(v, .029*(t-.5)))
        path.append((*add(centre, mul(normal, r*(1+.11*t))), .0057))
    stem(yard, path, 4, BRASS, 'binding wire')


def shoot(yard, rng, p, extent, direction, radius, *, terminal=False):
    """Short fruiting spurs on old wood, gathering the leaves at the ends."""
    axis = unit(direction)
    pts = [(*p,radius)]
    for j in range(4):
        delta = (rng.uniform(-.17,.17), rng.uniform(-.38,.38), rng.uniform(-.52,.52))
        q = add(pts[-1], mul(add(axis,delta), extent*.25))
        r = radius * (.86, .61, .325, .095)[j]
        pts.append((*q, max(.0016,r)))
    stem(yard, pts, 5, DARK, 'pruned spur', phase=rng.random())
    if terminal or rng.random() < .61:
        cluster(yard,rng,pts[2:],.772)
    # The second bud sits low on the previous year's living spur.
    p = pts[2][:3]
    vector = unit((rng.uniform(-.18,.18), rng.uniform(.26,.9), rng.choice((-1,1))))
    a = lerp(p, pts[3], .19)
    b = add(a, mul(vector, .21*extent))
    c = add(b, mul(add(vector, (0,.26,0)), .38*extent))
    stem(yard, [(*p,radius*.57), (*b,radius*.31), (*c,.0016)], 4, DARK,
         'pruned spur', phase=rng.random())
    if rng.random() < (.74 if terminal else .31):
        cluster(yard,rng,(a,b,c),.61)


def escape(yard, seed, leader):
    """Untrained wood bends away from the grille and out over the gorge."""
    rng = Random(seed_for(seed,'untied'))
    arms = [
        [(*leader[11][:3],.023), (.101,1.71,.258,.034),(.237,1.804,.427,.031),
         (.334,1.782,.65,.025),(.446,1.946,.834,.03),(.539,2.073,.979,.028),
         (.711,2.103,1.316,.023),(.789,2.032,1.624,.018),(.965,2.088,1.823,.014),
         (1.094,2.003,2.004,.012),(1.182,1.99,2.193,.007)],
        [(*leader[7][:3],.024),(-.118,1.097,.03,.021),(-.214,1.152,.049,.018),
         (-.283,1.289,.145,.013),(-.346,1.321,.219,.009),(-.422,1.475,.201,.004)],
        [(*leader[13][:3],.018),(-.126,1.814,.219,.021),(-.241,1.993,.258,.017),
         (-.261,2.039,.327,.012),(-.397,2.071,.462,.009),(-.473,2.147,.604,.004)],
    ]
    for i,arm in enumerate(arms):
        limb = stem(yard,arm,7,TRAINED,'escaped arm',step=.064,flutes=1.12,
                    phase=rng.random(),twist=.83)
        cork(yard,limb,rng,5)
        for j in range(2,len(arm)):
            p = arm[j]
            apex = j == len(arm)-1
            sign = 1 if not i else -1
            axis = (rng.uniform(.12,.67)*sign,rng.uniform(-.72,.91),rng.uniform(.25,.87))
            shoot(yard,rng,p[:3],rng.uniform(.15,.295),axis,min(.009,p[3]*.71),terminal=apex)
        cluster(yard,rng,arm[-3:],.67)


def mulch(yard,seed):
    """A shelf of broken mortar, ice and leaf mould around the heel."""
    rng = Random(seed_for(seed,'frosted feet'))
    for i in range(13):
        x,z = rng.uniform(-.127,.114),rng.uniform(-.351,.294)
        soil(yard,rng,x,z,rng.uniform(.061,.144),rng.uniform(.117,.246),
             rng.uniform(.015,.048),HOAR if i%3==1 else FROST,level=.023)
        scatter(yard,rng,(x,.034,z),rng.uniform(.074,.131),rng.random()<.25)
    for x,z,_,_ in paling.POSTS:
        soil(yard,rng,x,z,.066,.136,.024,HOAR,level=.029)


def espalier(yard, seed):
    rng = Random(seed_for(seed, 'palisade'))
    buds = Random(seed_for(seed, 'cork'))
    paling.frame(yard)
    mulch(yard,seed)
    # The first fork springs from a wide heel under the coping. Coordinates
    # run along Z. The lower branches stay trained. The top has run wild.
    leader = [
        (.024,-.24,-.075,.118), (.011,-.029,-.067,.105), (.01,.138,-.036,.077),
        (.024,.306,.022,.076), (-.027,.426,.019,.061), (-.064,.639,-.057,.057),
        (-.044,.819,-.092,.056), (.029,.937,-.067,.061), (.044,1.08,-.027,.051),
        (.043,1.268,.038,.045), (.018,1.396,.101,.038), (-.026,1.527,.053,.043),
        (-.051,1.644,.087,.033), (-.038,1.75,.127,.027), (-.06,1.874,.179,.023),
        (-.035,2.053,.218,.019), (-.092,2.127,.258,.011), (-.118,2.238,.207,.004),
    ]
    bole = stem(yard,leader,14 if yard.draft else 19,TRAINED,'trained leader',
                step=.071 if yard.draft else .047,phase=rng.random(),twist=.42,flutes=1.36)
    cork(yard,bole,buds,20 if yard.draft else 46)
    for t in (.091,.214,.33,.417,.533,.604,.712,.787,.81):
        burr(yard,bole,buds,t)
    for k in range(3):
        spread = (-.11, .13, .184)[k]
        run = (-.38,.41,-.23)[k]
        base = [(*leader[2][:3], .046), (spread*.4,.057,run*.28,.033),
                (spread*.68,.03,run*.62,.018), (spread,-.038,run,.008)]
        stem(yard,base,7,TRAINED,'trained root',step=.062,phase=rng.random())
    # Tier number, reach, and the course of the laterals above their
    # junction. Shape the two sides independently around the ironwork.
    tiers = [
        (3,-2.16,(.05,.14,.12,.19,.16,.17,.13,.17,.16,.24,.31)),
        (4, 1.94,(.061,.12,.12,.06,.09,.16,.155,.14,.19,.21,.174)),
        (6,-2.23,(.15,.22,.21,.22,.16,.17,.21,.28,.27,.25,.29)),
        (7, 2.05,(.03,.099,.098,.193,.205,.28,.278,.234,.31,.36,.48)),
        (11,-2.18,(.09,.11,.08,.15,.16,.27,.27,.24,.19,.27,.35)),
        (12,1.78,(.11,.16,.16,.13,.17,.15,.21,.24,.31,.39,.39)),
    ]
    for i, reach, rise in tiers:
        foot = leader[i]
        bend = rng.uniform(-.063,.073)
        d = 1 if reach > 0 else -1
        rack = [(*foot[:3],foot[3]*.63)]
        for j,h in enumerate(rise,1):
            t = j/len(rise)
            x = foot[0]*(1-t) + bend*sin(t*5) + rng.uniform(-.044,.044) + d*t*.143
            if d<0:
                x += t*.053
            y = foot[1] + h + rng.uniform(-.032,.032)
            z = foot[2]*(1-t) + reach*t + rng.uniform(-.041,.035)
            r = .003 + (.046 if i<9 else .033)*(1-t)**.81
            rack.append((x,y,z,r*rng.uniform(.91,1.14)))
        arm = stem(yard,rack,9 if yard.draft else 13,TRAINED,'trained arm',
                   step=.078 if yard.draft else .053,flutes=1.26,
                   phase=rng.random(),twist=rng.uniform(-.6,.6))
        paling.bind(yard,rack)
        cork(yard,arm,buds,7 if yard.draft else 16)
        for u in (.091,.299,.371,.483,.577,.722):
            burr(yard,arm,buds,u)
        j = rng.choice((3,4,6,8))
        twist_tie(yard,rack[j][:3],sub(rack[j+1],rack[j-1]),rack[j][3]*1.05,rng.random()*tau)
        for j in range(1,len(rack)):
            if rng.random() < .32 and j < 10:
                continue
            p = rack[j]
            tip = j == len(rack)-1
            if tip:
                aim = (.012,.41,.81*d)
                extent = rng.uniform(.096,.201)
            else:
                up = 1 if rng.random()>.29 else -.64
                aim = (rng.uniform(-.31,.31),up,rng.uniform(-.56,.86)*d)
                extent = rng.uniform(.103,.329)
            shoot(yard,rng,p[:3],extent,aim,min(.014,p[3]*.76),terminal=tip)
        # One unpruned lateral makes the otherwise horizontal arms breathe.
        j = rng.choice((4,5,6,7))
        p = rack[j]
        free = [(*p[:3], .018)]
        for k,r in enumerate((.015,.012,.008,.003)):
            delta = (rng.uniform(-.047,.063),rng.uniform(.016,.11),d*rng.uniform(.069,.193))
            free.append((*add(free[-1],delta),r))
        stem(yard,free,6,RUSSET,'unpruned arm',step=.119,phase=rng.random())
        shoot(yard,rng,free[2][:3],.213,(.09,1,-.38*d),.006)
        cluster(yard,rng,free[2:],.697)
    for j in (5,10,13,14,16):
        shoot(yard,rng,leader[j][:3],rng.uniform(.176,.341),
              (rng.uniform(-.34,.34), .72, rng.uniform(-.91,.54)),leader[j][3]*.4,terminal=j==16)
    shoot(yard,rng,leader[-1][:3],.219,(.04,1,-.28),.004,terminal=True)
    twist_tie(yard,leader[2][:3],sub(leader[3],leader[1]),leader[2][3]*1.11,0)
    escape(yard,seed,leader)


def barb(yard, p, v, extent, radius, rng):
    """Hooked spine growing out of the side of a climbing root."""
    a = add(p,mul(v,.32*extent))
    b = add(add(p,mul(v,.81*extent)),(0,.098*extent,0))
    c = add(add(p,mul(v,extent)),(0,.52*extent,0))
    stem(yard,[(*p,radius*.88),(*a,radius),(*b,radius*.49),(*c,.003)],
         5, RAW, 'thorn', phase=rng.random())


def thorn(yard, seed):
    # Paired roots define a 2.2 metre opening. The wall is at Z=0, facing +Z.
    for sign in (-1, 1):
        rng = Random(seed_for(seed, f'vault{sign}'))
        arch = [(1.86,-.24,.006,.26), (1.68,.22,.11,.21),
                (1.71,.66,.097,.175), (1.51,1.12,.154,.181),
                (1.46,1.71,.035,.16), (1.59,2.14,.074,.142),
                (1.46,2.52,.092,.139), (1.19,2.85,.126,.118),
                (1.04,3.21,.074,.116), (.69,3.54,.065,.105),
                (.29,3.64,.075,.088), (-.12,3.72,.094,.069),
                (-.42,3.86,.091,.043), (-.8,3.91,.019,.016)]
        path = []
        for j, (x,y,z,r) in enumerate(arch):
            p = (sign*(x+rng.uniform(-.061,.061)), y+rng.uniform(-.056,.056), z+rng.uniform(-.025,.043))
            path.append((*p,r))
        stem(yard, path, 14, VINE, 'vault root', step=.139, flutes=1.08,
             phase=rng.random(), twist=.53)
        for t in (0,.5):
            fork = []
            for j, a in enumerate(path):
                ang = (j*.24+t)*tau
                axis = unit(sub(path[min(len(path)-1,j+1)], path[max(0,j-1)]))
                delta = radial(cross(axis,Z),Z,ang)
                p = add(a,mul(delta,a[3]*1.1))
                fork.append((*p, a[3] * .53))
            stem(yard, fork, 8, VINE if t else RIND, 'entwined root',
                 step=.133, phase=rng.random(), flutes=.93)
        for j in range(1,len(path)-2):
            a = path[j]
            direction = -1 if rng.random() < .44 else 1
            span = rng.uniform(.22, .49)
            side = unit((sign * direction, rng.uniform(.17,.95), rng.uniform(-.08,.41)))
            q = add(a,mul(side,span*.38))
            r = add(q,mul(add(side,(0,.59,0)),span*.53))
            s = add(r,(sign*direction*.061,.12,-.061))
            branch = [(*a[:3],.069),(*q,.039),(*r,.024),(*s,.006)]
            stem(yard, branch, 7, VINE, 'creeping root', step=.08, phase=rng.random(), flutes=.82)
            for k in range(3):
                p = lerp(a, path[j+1], (k+rng.random())/3)
                axis = unit((rng.uniform(-1,1), rng.uniform(-.81,.17), rng.uniform(.39,1)))
                anchor = add(p,mul(axis,a[3]*.56))
                barb(yard,anchor,axis,rng.uniform(.17,.33),rng.uniform(.021,.055),rng)
            if rng.random() < .48:
                leaves(yard,rng,branch,scale=.8,dense=True)
