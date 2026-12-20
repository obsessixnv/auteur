"""Orchard trees pruned against parapets and thorn roots following stone arches."""

from math import tau
from random import Random

from authoring.architecture.space import Z, add, cross, mul, seed_for, sub, unit
from .carve import RAW, RIND, Surface, lerp, radial, stem
from .bearing import annual, fruit, head, release, shoot, spray
from . import archroot, paling, spurwood
from .fallen import FROST, HOAR, scatter, soil
from .spurs import leaves
from .winter import RUSSET, burr, cork

VINE = Surface('bark', .87, (.598, .496, .424))
TRAINED = Surface('elder', .467, (.641,.514,.424), relief=.0013, detail=(.843,329))


def escape(yard, seed, leader):
    """Untrained wood bends away from the grille and out over the gorge."""
    rng = Random(seed_for(seed,'untied'))
    arms = [
        [(*leader[11][:3],.023), (-.101,1.676,-.235,.036),(.037,1.754,-.027,.031),
         (.002,1.782,.15,.025),(-.084,1.89,.234,.021),(-.062,1.957,.39,.021),
         (-.124,2.001,.516,.018),(-.116,2.032,.624,.012),(-.043,2.201,.624,.005)],
        [(*leader[7][:3],.024),(-.023,1.071,-.418,.021),(-.037,1.161,-.366,.018),
         (-.124,1.201,-.205,.013),(-.181,1.327,-.167,.009),(-.276,1.472,-.062,.004)],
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
        if i==0:
            spray(yard,rng,arm[-3:],.112,2)


def mulch(yard,seed):
    """A shelf of broken mortar, ice and leaf mould around the heel."""
    rng = Random(seed_for(seed,'frosted feet'))
    for i in range(13):
        x,z = rng.uniform(-.127,.089),rng.uniform(-.872,-.211)
        w,d = rng.uniform(.061,.144),rng.uniform(.117,.246)
        # The coping runs at twelve degrees to the root. Keep the wide
        # corners of the frozen clods behind the edge of the stone.
        x = max(x,-.247-.213*z+1.14*(w+.213*d))
        soil(yard,rng,x,z,w,d,rng.uniform(.015,.048),
             HOAR if i%3==1 else FROST,level=.023)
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
    arm = [(*rack[-4][:3],.019),(.241,1.103,-2.34,.016),(.249,1.278,-2.505,.015),
           (.224,1.422,-2.817,.014),(.285,1.486,-2.946,.013),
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
    spray(yard,rng,bow[9:],.091,3)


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
    bole = stem(yard,annual(leader,seed,0),14 if yard.draft else 19,TRAINED,'trained leader',
                step=.071 if yard.draft else .047,phase=rng.random(),twist=.42,flutes=1.36,cap=True)
    spurwood.hinge(yard,seed,leader)
    cork(yard,bole,buds,20 if yard.draft else 46)
    for t in (.091,.214,.33,.417,.533,.604,.712,.787,.81):
        burr(yard,bole,buds,t)
    for k in range(3):
        spread = (-.071, .13, .184)[k]
        run = (-.319,.41,-.23)[k]
        base = [(*leader[2][:3], .046), (spread*.4,.057,run*.28-.568,.033),
                (spread*.68,.03,run*.62-.568,.018), (spread,-.038,run-.568,.008)]
        stem(yard,base,7,TRAINED,'trained root',step=.062,phase=rng.random())
    for i, shoots in paling.TIERS.items():
        rng = Random(seed_for(seed, f'trained tier {i}'))
        d = 1 if shoots[-1][2]>0 else -1
        foot = leader[i]
        rack = [(*foot[:3],foot[3]*.63),*shoots]
        arm = stem(yard,annual(rack,seed,i),9 if yard.draft else 13,TRAINED,'trained arm',
                   step=.078 if yard.draft else .053,flutes=1.26,
                   phase=rng.random(),twist=rng.uniform(-.6,.6),cap=True)
        spurwood.spurs(yard,seed,i,rack)
        ties = paling.bind(yard,i,arm)
        fruit(yard,i,rack)
        if i==6:
            runner(yard,seed,rack)
        cork(yard,ties,buds,7 if yard.draft else 16)
        for u in (.091,.299,.371,.483,.577,.722):
            if ties.clear(u*(len(arm.skin)-1))>.087:
                burr(yard,arm,buds,u)
        for j in range(1,len(rack)):
            if (rng.random()<.28 and j<10) or (j<11 and any(
                    abs(rack[j][2]-post[1]) < .082 for post in paling.POSTS)):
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
        release(yard,seed,i,rack)
    for j in (5,10,13,15):
        size = rng.uniform(.176,.341)
        spread = rng.uniform(-.34,.34)
        if j==5:
            spread += .073
        shoot(yard,rng,leader[j][:3],size,(spread,.72,rng.uniform(-.91,.54)),
              min(.014,leader[j][3]*.4),terminal=j==15)
    head(yard,seed,leader)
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
