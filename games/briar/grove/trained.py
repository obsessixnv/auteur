"""Orchard trees pruned against parapets and thorn roots following stone arches."""

from math import sin, tau
from random import Random

from authoring.architecture.space import Z, add, cross, mul, seed_for, sub, unit
from .carve import RAW, RIND, Surface, lerp, orthogonal, radial, stem
from .canopy import SCARLET
from . import archroot, paling, spurwood
from .fallen import DUFF, FROST, HOAR, scatter, soil
from .spurs import BRASS, CARMINE, CLARET, leaves
from .winter import DARK, RUSSET, burr, cluster, cork

VINE = Surface('bark', .87, (.598, .496, .424))
TRAINED = Surface('elder', .467, (.641,.514,.424), relief=.0013, detail=(.81,329))
RED = (CLARET, DUFF, CARMINE, CARMINE, SCARLET, CLARET, SCARLET, SCARLET)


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
    stem(yard, pts, 5, DARK, 'pruned spur', phase=rng.random(), cap=True)
    if terminal or rng.random() < .421:
        cluster(yard,rng,pts[2:],.712,palette=RED)
    # The second bud sits low on the previous year's living spur.
    p = pts[2][:3]
    vector = unit((rng.uniform(-.18,.18), rng.uniform(.26,.9), rng.choice((-1,1))))
    a = lerp(p, pts[3], .19)
    b = add(a, mul(vector, .21*extent))
    c = add(b, mul(add(vector, (0,.26,0)), .38*extent))
    stem(yard, [(*p,radius*.57), (*b,radius*.31), (*c,.0016)], 4, DARK,
         'pruned spur', phase=rng.random())
    if rng.random() < (.411 if terminal else .167):
        cluster(yard,rng,(p,b,c),.621,palette=RED)


def escape(yard, seed, leader):
    """Untrained wood bends away from the grille and out over the gorge."""
    rng = Random(seed_for(seed,'untied'))
    arms = [
        [(*leader[11][:3],.023), (-.101,1.676,-.235,.036),(.037,1.754,-.027,.031),
         (.138,1.782,.15,.025),(.183,1.89,.234,.021),(.109,1.957,.39,.021),
         (.214,2.001,.516,.018),(.137,2.032,.624,.012),(.053,2.201,.624,.005)],
        [(*leader[7][:3],.024),(-.023,1.071,-.418,.021),(-.037,1.161,-.366,.018),
         (-.142,1.201,-.205,.013),(-.198,1.327,-.167,.009),(-.276,1.472,-.062,.004)],
        [(*leader[14][:3],.018),(-.151,1.914,-.349,.021),(-.224,2.029,-.26,.017),
         (-.236,2.137,-.127,.012),(-.171,2.259,-.088,.009),(-.144,2.443,-.131,.004)],
    ]
    for i,arm in enumerate(arms):
        limb = stem(yard,arm,7,TRAINED,'escaped arm',step=.064,flutes=1.12,
                    phase=rng.random(),twist=.83,cap=True)
        cork(yard,limb,rng,5)
        for j in range(2,len(arm)):
            p = arm[j]
            apex = j == len(arm)-1
            sign = 1 if not i else -1
            axis = (rng.uniform(.12,.67)*sign,rng.uniform(-.72,.91),rng.uniform(.25,.87))
            shoot(yard,rng,p[:3],rng.uniform(.15,.295),axis,min(.009,p[3]*.71),terminal=apex)
        cluster(yard,rng,arm[-3:],.687,palette=RED)


def mulch(yard,seed):
    """A shelf of broken mortar, ice and leaf mould around the heel."""
    rng = Random(seed_for(seed,'frosted feet'))
    for i in range(13):
        x,z = rng.uniform(-.127,.089),rng.uniform(-.872,-.211)
        soil(yard,rng,x,z,rng.uniform(.061,.144),rng.uniform(.117,.246),
             rng.uniform(.015,.048),HOAR if i%3==1 else FROST,level=.023)
        scatter(yard,rng,(x,.034,z),rng.uniform(.074,.131),rng.random()<.25)
    for x,z,_,_ in paling.POSTS:
        soil(yard,rng,x,z,.066,.136,.024,HOAR,level=.029)


def runner(yard, seed, rack):
    """Unbound limb drooping out of the rail and resting on the next step."""
    rng = Random(seed_for(seed,'north whip'))
    path = [(*rack[-5][:3], .024),(.315,.967,-2.163,.031),
            (.341,1.023,-2.332,.027),(.408,1.006,-2.593,.032),
            (.456,.873,-2.839,.025),(.597,.813,-3.044,.023),
            (.641,.674,-3.203,.023),(.692,.538,-3.373,.026),
            (.765,.506,-3.566,.023),(.789,.53,-3.699,.017),
            (.817,.631,-3.834,.015),(.838,.702,-4.019,.011),
            (.922,.925,-4.158,.013),(.91,1.09,-4.32,.006),
            (.942,1.162,-4.573,.003)]
    limb = stem(yard,path,7,TRAINED,'escaped runner',step=.088,
                flutes=1.179,phase=.641,twist=.317,cap=True)
    cork(yard,limb,rng,6)
    for j in (3,5,7,10,11,13,14):
        direction = (rng.uniform(.09,.43),rng.uniform(.11,1.024),-1)
        shoot(yard,rng,path[j][:3],rng.uniform(.179,.373),direction,min(.008,path[j][3]*.71),terminal=j>9)
    # The upper tip bends back over the gorge, outside the camera's rising
    # path as the player comes to the last flight of stairs.
    arm = [(*rack[-4][:3],.019),(.299,1.103,-2.34,.016),(.317,1.278,-2.505,.015),
           (.271,1.422,-2.817,.014),(.285,1.486,-2.946,.013),
           (.262,1.48,-3.242,.011),(.273,1.568,-3.493,.009),
           (.312,1.659,-3.674,.007),(.402,1.761,-3.768,.003)]
    stem(yard,arm,6,RUSSET,'windborne bud',step=.136,flutes=1.15,phase=.141,cap=True)
    for j in (3,4,6,8):
        shoot(yard,rng,arm[j][:3],rng.uniform(.144,.308),
              (rng.uniform(-.52,.26),.65,-.79),min(.007,arm[j][3]*.72),terminal=j==8)


def fruitwood(yard, seed, leader):
    """A bowed lateral lost its lower tie. The live fork turns back toward
    the light, its shorter spur carrying the last leaves under the hoop."""
    rng = Random(seed_for(seed,'loose wire'))
    bow = [(*leader[9][:3],.019),(.024,1.269,-.371,.027),
           (.013,1.311,-.261,.026),(.066,1.408,-.097,.028),
           (.095,1.449,.04,.021),(.078,1.506,.16,.019),
           (.112,1.545,.24,.018),(.153,1.463,.391,.021),
           (.162,1.479,.527,.018),(.126,1.398,.619,.016),
           (.091,1.385,.744,.011),(.112,1.472,.824,.009),
           (.109,1.55,.93,.003)]
    limb = stem(yard,bow,7,TRAINED,'released tier',step=.083,phase=.738,
                flutes=1.14,twist=.877,cap=True)
    cork(yard,limb,rng,6)
    spur = [(*bow[5][:3],.011),(-.003,1.428,.202,.015),
            (-.042,1.367,.236,.013),(-.086,1.276,.299,.013),
            (-.026,1.174,.351,.012),(.011,1.154,.385,.011),
            (.082,1.062,.422,.009),(.112,.975,.486,.005),(.128,.927,.579,.002)]
    stem(yard,spur,5,RUSSET,'loose spur',step=.069,phase=.345)
    for path,j,axis,length in ((bow,3,(-.317,-.954,.551),.247),
                               (bow,7,(.37,.071,-.92),.197),
                               (bow,12,(-.32,.596,.825),.151),
                               (spur,4,(.18,-.21,.789),.223),
                               (spur,7,(.68,-.46,.091),.141)):
        shoot(yard,rng,path[j][:3],length,axis,min(.008,path[j][3]*.71),
              terminal=path is spur or j==3)
    cluster(yard,rng,bow[9:],.637,palette=RED)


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
    leader = [(x+.007,y,z-.568,r*1.204) for x,y,z,r in leader]
    bole = stem(yard,leader,14 if yard.draft else 19,TRAINED,'trained leader',
                step=.071 if yard.draft else .047,phase=rng.random(),twist=.42,flutes=1.36,cap=True)
    spurwood.hinge(yard,seed,leader)
    cork(yard,bole,buds,20 if yard.draft else 46)
    for t in (.091,.214,.33,.417,.533,.604,.712,.787,.81):
        burr(yard,bole,buds,t)
    for k in range(3):
        spread = (-.11, .13, .184)[k]
        run = (-.38,.41,-.23)[k]
        base = [(*leader[2][:3], .046), (spread*.4,.057,run*.28-.568,.033),
                (spread*.68,.03,run*.62-.568,.018), (spread,-.038,run-.568,.008)]
        stem(yard,base,7,TRAINED,'trained root',step=.062,phase=rng.random())
    # Tier number, reach, and the course of the laterals above their
    # junction. Shape the two sides independently around the ironwork.
    tiers = [
        (3,-2.864,(.05,.106,.12,.012,.044,.024,.021,.063,.071,.106,.181)),
        (4, 2.036,(.049,.085,.136,.083,.045,.152,.175,.137,.157,.234,.178)),
        (6,-2.691,(.15,.22,.21,.22,.114,.101,.142,.133,.123,.093,.162)),
        (7, 2.181,(.04,.074,.138,.239,.201,.226,.261,.115,.08,.169,.227)),
        (11,-2.892,(.09,.11,.08,.15,.16,.191,.167,.112,.081,.017,.024)),
        (12,1.986,(.115,.194,.157,.116,.218,.201,.113,.017,-.263,-.422,-.411)),
    ]
    for i, reach, rise in tiers:
        foot = leader[i]
        bend = rng.uniform(-.063,.073)
        d = 1 if reach > 0 else -1
        # The lower arms lie over the capstone. Above head height the
        # top arm on the north side can escape over the walk.
        sway = .321 if d>0 else (.474 if i<9 else -.043)
        rack = [(*foot[:3],foot[3]*.63)]
        for j,h in enumerate(rise,1):
            t = j/len(rise)
            x = foot[0]*(1-t) + bend*sin(t*5) + rng.uniform(-.046,.044)
            x += t*sway
            y = foot[1] + h + rng.uniform(-.032,.032)
            z = foot[2]*(1-t) + reach*t + rng.uniform(-.041,.035)
            r = .003 + (.05 if i<9 else .038)*(1-t)**.76
            rack.append((x,y,z,r*rng.uniform(.91,1.14)))
        arm = stem(yard,rack,9 if yard.draft else 13,TRAINED,'trained arm',
                   step=.078 if yard.draft else .053,flutes=1.26,
                   phase=rng.random(),twist=rng.uniform(-.6,.6),cap=True)
        spurwood.spurs(yard,seed,i,rack)
        paling.bind(yard,rack)
        if i==6:
            runner(yard,seed,rack)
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
        cluster(yard,rng,free[2:],.671,palette=RED)
    for j in (5,10,13,14,16):
        shoot(yard,rng,leader[j][:3],rng.uniform(.176,.341),
              (rng.uniform(-.34,.34), .72, rng.uniform(-.91,.54)),leader[j][3]*.4,terminal=j==16)
    shoot(yard,rng,leader[-1][:3],.219,(.04,1,-.28),.004,terminal=True)
    twist_tie(yard,leader[2][:3],sub(leader[3],leader[1]),leader[2][3]*1.11,0)
    escape(yard,seed,leader)
    fruitwood(yard,seed,leader)


def barb(yard, p, v, extent, radius, rng):
    """Hooked spine growing out of the side of a climbing root."""
    a = add(p,mul(v,.32*extent))
    b = add(add(p,mul(v,.81*extent)),(0,.098*extent,0))
    c = add(add(p,mul(v,extent)),(0,.52*extent,0))
    stem(yard,[(*p,radius*.88),(*a,radius),(*b,radius*.49),(*c,.003)],
         5, RAW, 'thorn', phase=rng.random())


def thorn(yard, seed):
    if seed == 64:  # The stair planting crosses two stone sills at different heights.
        return archroot.west(yard, seed)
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
