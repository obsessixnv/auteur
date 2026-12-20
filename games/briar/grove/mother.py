"""One ancient fruit tree. The trunk rolls around an open graft wound."""

from math import cos, exp, sin, tau
from random import Random

from authoring.architecture.space import X, Z, add, cross, mul, seed_for, sub, unit
from .boughs import ARMS, HEART, OFFERINGS
from .canopy import SPRAYS, scion, sprays
from .carve import RIND, SHOOT, WOOD, orthogonal, radial, stem
from .elder import ARM, BOLE, channel, flaws, hollow, overgrowth, ridges, sapwood
from .lancet import lancet
from .offerings import cinch, votive
from .scars import scars, shoulder
from .spurs import sprig
from .shell import graft, scales, splinter, strips, wax
from .whorl import articulate, whorls


def furrow(p, ring, theta, t):
    h = ring.p[1]
    # The outer lips of the hollow swollen round a dead scion. Recess
    # their centre. The thorny split curls into the grain at the root.
    a = theta + ring.run * .095 + 1.47 + .18 * sin(.58*h)
    g = exp(-((h-5.31)/1.44)**2)
    d = exp(14 * (cos(a)-1))
    flank = exp(7 * (cos(a)-1)) - d
    lower = exp(-((h-.72)/1.7)**2)
    extension = (-1.02*g*d + 1.08*g*flank + .143*lower*cos(theta*7 + .25*h)
                 + .025*sin(theta*25 + 2.6*t) + .019*sin(theta*37 + h))
    # A few broad folds run up the trunk between the shoulders. The grain
    # is pushed aside as each surviving strand turns across the old wound.
    if 11.15 < h < 20.106:
        bend = theta+.36*sin(.645*h)+.163*cos(2*theta+.873*h)
        arc = bend+.241*h+.173*sin(2.812*h+theta)
        breadth = .177*cos(3*bend-.823*h)+.114*sin(5*bend+.372*h)
        lip = .141*sin(2*arc)+.066*cos(9*theta+.683*h)
        seam = .216*max(0.,cos(4*theta+.419*h+.412*sin(1.921*h)))**5
        fresh = add(ring.p,mul(ring.spoke(theta),ring.radius*(1+breadth+lip-seam)))
        strength = min(1., (h-11.15)*.59,(20.106-h)*.908)
        p = add(p,mul(sub(fresh,p),.712*strength**2*(3-2*strength)))
    # Where the graft was lost there is a second, deeper cavity.
    swelling = 0.
    if 9.17 < h < 15.26:
        depth, swelling = channel(ring, theta)
        extension -= depth
    x, y, z = add(p, mul(ring.spoke(theta), extension*min(1,ring.radius*2)))
    x -= .681*swelling
    z += .37*swelling
    # The return wall of the mill flattens the south face of the bole.
    # At the paving the exposed ridges still need room for their scales.
    shoulder = 1.26 + .18*max(0., y-1.42)**2
    if z > shoulder:
        z = shoulder + .653*(1-exp((shoulder-z)/.653))
    # The west flank presses against the back of the lancet. Allow
    # space for the lifted strips, easing out again above the cornice.
    if x < -1.27 and 1.94 < y < 7.78:
        recoil = min(1., (y-1.94)*.871, (7.78-y)*.77)
        x -= .367*(x+1.27)*recoil**2*(3-2*recoil)
    return x, y, z


def roots(yard, seed):
    for i in range(10):
        rng = Random(seed_for(seed, f'root{i}'))
        theta = (i + rng.uniform(-.22, .2)) * tau/10
        bearing, side = radial(X, Z, theta), radial(Z, X, -theta)
        radius = rng.uniform(.68, .99)
        reach = rng.uniform(5.41, 6.05)
        height = rng.uniform(2.84, 4.93)
        turn = rng.uniform(-.91, .91)
        def node(t, y, d, r):
            point = add(mul(bearing, t*reach), mul(side, d))
            # The root dives under the elevated floor on the mill side.
            # Keep its tips under the paving all the way to the doorway.
            drop = min(3.21, max(0., point[2]-.502)*2.34)
            shoulder = min(1., max(0., 1.91-point[2]))
            return (point[0], y-drop, point[2]*(1-.274*shoulder), radius*r)
        path = [
            (-.29, height, .03, radius*.28),
            node(.156, height*.71, -.175, .76),
            node(.265, 1.44, .09, 1),
            node(.4, .72, .29, .79),
            node(.54, .344, .13, .57),
            node(.67, rng.uniform(.17,.37), -.15, .41),
            node(.81, rng.uniform(.04,.23), turn*.45, .29),
            node(.92, -.031, turn * .76, .19),
            node(1, -.241, turn, .073),
        ]
        root = stem(yard, path, 13 if yard.draft else 19, WOOD, 'buttress',
                    step=.42 if yard.draft else .271, twist=.22, flutes=1.09, phase=rng.random())
        if not yard.draft:
            accents = Random(seed_for(seed, f'bark{i}'))
            strips(yard, root, accents, 4, .08, .9)
            scales(yard, root, accents, 7, .18, .67)
        for j in range(3):
            start = path[3+j]
            t = (1 if j % 2 == 0 else -1) * rng.uniform(.42, 1.11)
            offset = .115*j
            slip = [
                start[:3] + (radius*(.29-.042*j),),
                node(.52+offset, .34-.071*j, t*.42, .24-.036*j),
                node(.58+offset, .121, t*.73, .186-.03*j),
                node(.674+offset, .063, t, .111-.013*j),
                node(.725+offset, .026, 1.42*t, .074-.015*j),
                node(.79+offset, -.18, t*1.61, .032),
            ]
            stem(yard, slip, 7, RIND, 'rootlet', step=.317,
                 flutes=.94, phase=rng.random())


def buds(yard, name, path, seed):
    if name in SPRAYS:
        sprays(yard,seed,name,path)
        return
    rng = Random(seed_for(seed, name + '-sprouts'))
    angle = rng.uniform(0, tau)
    for i in range(2, len(path)):
        p = path[i]
        last = i == len(path)-1
        if not last and (p[3] > .53 or rng.random() < .32):
            continue
        vector = unit(sub(p, path[i-1]))
        axis = orthogonal(vector)
        side = radial(axis, cross(vector, axis), angle)
        angle += rng.uniform(1.7, 3.28)
        extent = rng.uniform(1.13, 1.978)
        thick = min(.098, p[3] * .64)
        if last:
            direction = vector
            extent *= .73
            forks = 2
        else:
            direction = add(add(mul(vector, .56), side), (0,.29,0))
            forks = rng.choice((0, 1, 1, 1, 2, 2))
            if forks < 2:
                extent *= .68
            if forks == 0:
                extent *= .64
        if p[1] > 21.3:
            extent *= .42
        if name == 'apse-fork' and i == 3:
            # This spur was cut to clear the long chain below the fork.
            extent *= .67
        sprig(yard, rng, p[:3], direction, extent, thick, forks, red=.66, size=1.42,
              lean=.072, canopy=True)

    # Uppermost twigs exposed to the light bear the reddest clusters.
    # These branchlets leave an open pocket under the long arm for the lamps.
    extra = {'lower': (4,7), 'crown': (5,8), 'cradle': (5,), 'heart': (16,18,20),
             'palm': (7,), 'grasp': (5,7,9), 'balcony': (9,12), 'apse': (8,),
             'reach': (4,6), 'choir': (6,8), 'consecration': (4,6)}
    for i in extra.get(name, ()):
        p = path[i]
        vector = unit(sub(p, path[i-1]))
        up = (rng.uniform(-.67,.67), rng.uniform(.5,1.31), rng.uniform(-1,1))
        direction = unit(add(mul(vector,.56),up))
        sprig(yard, rng, p[:3], direction, rng.uniform(.9,1.57), min(.113,.41*p[3]),
              rng.choice((1,2)), red=.78, size=1.43, lean=.038, canopy=True)


def mother(yard, seed):
    trunk = stem(yard, HEART, 54 if yard.draft else 78, BOLE, 'heartwood',
                 step=.35 if yard.draft else .241, twist=.095, flutes=1.21, phase=.052, profile=furrow)
    collar = hollow(yard, trunk, seed)
    graft(yard, trunk, 4.65, .041, .073, .93)
    graft(yard, trunk, 3.28, .36, .054, .82)
    graft(yard, trunk, 7.87, -.38, .083, 1.42)
    scars(yard, trunk, 'heart', seed)
    ridges(yard, trunk, Random(seed_for(seed, 'bole')), 28 if yard.draft else 58, bole=True)
    detail = Random(seed_for(seed, 'markings'))
    wax(yard, trunk, detail, 3.58, .048, 1.36)
    wax(yard, trunk, detail, 2.17, .158)
    wax(yard, trunk, detail, 2.33, -.21)
    if not yard.draft:
        strips(yard, trunk, detail, 20, .04, .85, large=True, narrow=True)
        scales(yard, trunk, detail, 91, .062, .66)
    for t, a in ((.22, .39),(.55, -.64),(.73, 1.05),(.58, -1.32)):
        splinter(yard, trunk, detail, t, a, .79)
    roots(yard, seed)
    lancet(yard, seed)
    shoulder(yard)
    buds(yard, 'heart', HEART, seed)
    limbs = {}
    for name, arm in ARMS.items():
        rng = Random(seed_for(seed, name))
        heavy = max(p[3] for p in arm) > .57
        n = (15 if heavy else 8) if yard.draft else (21 if heavy else 12)
        # A narrow start keeps the hidden end of each arm in the parent.
        grafted = [(*arm[0][:3], .44*arm[0][3]), *arm[1:]]
        grafted = articulate(seed,name,grafted)
        old = name in ('stair', 'crook', 'upper')
        if heavy or name in ('third','finger'):
            skin = ARM
        elif name not in SPRAYS:
            skin = RIND
        else:
            skin = SHOOT
        limb = stem(yard, grafted, n, skin, name,
                    step=.57 if yard.draft else .327, twist=rng.uniform(-.18, .19),
                    flutes=1.71 if old else 1.27,
                    profile=sapwood if name == 'stair' else None, phase=rng.random(), cap=True)
        limbs[name] = limb
        for key, index, drop, size in OFFERINGS:
            if name == key:
                cinch(limb,arm[index][:3],size)
        if name == 'stair':
            seat, normal = graft(yard,limb,6.079,.163,.052,.542,along=True)
            scion(yard,seed,seat,normal)
            graft(yard,limb,11.878,.03,.051,.591,along=True)
        if not yard.draft and heavy:
            strips(yard, limb, rng, 6, .09, .85, large=True, narrow=name in ('reach','stair'))
            scales(yard, limb, rng, 5, .1, .61)
        if heavy:
            ridges(yard, limb, Random(seed_for(seed, 'flutes-'+name)), 9 if yard.draft else 16,
                   rough=name=='stair')
            if old:
                flaws(yard, limb, name)
            scars(yard, limb, name, seed)
            broken = Random(seed_for(seed, name + '-broken'))
            # The break on the west palm stops short of the brass cup.
            span = .314 if name == 'palm' else .9
            for _ in range(2):
                splinter(yard, limb, broken, broken.uniform(.21, .79),
                         broken.uniform(0, tau), broken.uniform(.26, span))
        buds(yard, name, arm, seed)
        limb.wounds.clear()
    whorls(yard,seed)
    overgrowth(yard,collar)
    for i, (name, index, drop, size) in enumerate(OFFERINGS):
        a = ARMS[name][index]
        votive(yard, limbs[name], a[:3], drop, size, phase=i*1.31)
