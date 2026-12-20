"""The wounded bole and the long weathered ridges on its oldest arms."""

from math import atan2, cos, exp, hypot, pi, sin, tau
from random import Random

from authoring.architecture.space import add, cross, length, mul, seed_for, sub, unit
from .carve import LAC, PIT, RAW, RIND, WOOD, Surface, lerp, stem
from .shell import face_angle


BOLE = Surface('elder', 3.46, relief=.011, detail=(.703, 442))
ARM = Surface('elder', 2.67, relief=.009, detail=(.77, 346))
BLEACHED = Surface('elder', 1.53, (1, .982, .95), relief=.006)
SERE = Surface('elder', 1.76, (.444, .375, .314), relief=.0046)
NAVEL = Surface('bark', .79, (.28, .222, .19))

HEIGHT = 12.318
HALF = 1.074
WIDTH = .166
FACE = -.053


def warp(a):
    """Distorted outline of a broken, overgrown branch collar."""
    return (1 + .071*sin(2*a) + .043*cos(3*a) + .079*sin(5*a-.56)
            + .024*cos(11*a+.7) + .019*sin(19*a-.41))


def channel(station, theta):
    # Work in the cross-section, so the aperture follows the leaning trunk.
    # The darkest part of the hollow is nearly a metre below the rim.
    v = (station.p[1]-HEIGHT)/HALF
    u = ((theta/tau - face_angle(station)-FACE+.5) % 1 - .5) / WIDTH
    y = (v-.418*u) / 1.0418
    x = u + .10*y
    d = hypot(x, y) / warp(atan2(y, x))
    f = min(1., max(0., (1.01-d)*1.57))
    return .851*f*f*(3-2*f) + .197*exp(-d*d*6)


def hollow(yard, limb, seed):
    """A shelf of broken bark around exposed, streaked heartwood."""
    rng = Random(seed_for(seed, 'shedding'))
    rings = limb.stations
    def station(h):
        i = next(i for i, ring in enumerate(rings) if ring.p[1] >= h)
        lo = rings[i-1].p[1]
        return (i-1) + (h-lo)/(rings[i].p[1]-lo)
    def shell(a, width, lift):
        x, y = width*warp(a)*cos(a), width*warp(a)*sin(a)
        s = station(HEIGHT + HALF*(y+.418*x))
        i = int(s)
        centre = lerp(rings[i].p, rings[i+1].p, s-i)
        face = face_angle(rings[i])
        delta = (face_angle(rings[i+1])-face+.5) % 1 - .5
        u = face + delta*(s-i) + FACE + WIDTH*(x-.10*y)
        p = limb.rind(s, u)
        motion = (.97 + .59*sin(a-.14) + .23*sin(a*3+1.6) + .12*cos(a*8-.73)
                  + .063*sin(a*17-.37) + .041*cos(a*24+.77))
        return add(p, mul(unit(sub(p, centre)), lift*max(.31, motion)))

    sides = 48 if yard.draft else 78
    def ring(mat, profile):
        rows, coords = [], []
        run = [.116]*sides
        # Measure the curved depth at each spoke. In particular the narrow
        # lip curls nearly back on itself, with grain parallel to the rim.
        pitch = round(6.6/mat.span)
        for u, depth in profile:
            row = [shell(tau*j/sides, u, depth) for j in range(sides)]
            if rows:
                for j, p in enumerate(row):
                    run[j] += length(sub(p,rows[-1][j]))/mat.span
            uv = [(run[j%sides], .76+j*pitch/sides) for j in range(sides+1)]
            rows.append(row)
            coords.append(uv)
        yard.patch(mat, rows, coords, 'branch collar', wrap=True)
    ring(BLEACHED, [(1.224,-.115), (1.14,.015), (1.039,.111), (1.016,.158),
                    (.965,.115), (.931,.215), (.87,.305), (.854,.273), (.811,.399)])
    ring(RIND, [(.811,.399), (.756,.456), (.721,.437), (.667,.363)])
    ring(SERE, [(.667,.363), (.65,.294), (.625,.224), (.579,.161)])
    ring(RAW, [(.579,.161), (.548,.147), (.51,.124), (.476,.11)])
    ring(NAVEL, [(.476,.11), (.439,.114), (.36,.082), (.293,.071)])
    rows, coords = [], []
    for r, depth in ((.293,.071), (.226,.062), (.155,.059), (.074,.055)):
        rows.append([shell(tau*j/sides, r, depth) for j in range(sides)])
        coords.append([(r*cos(tau*j/sides), -r*sin(tau*j/sides)) for j in range(sides+1)])
    yard.patch(PIT, rows, coords, 'hollow', wrap=True)
    p = yard.point(shell(0,0,.054))
    for j in range(sides):
        a, b = [yard.point(rows[-1][k%sides]) for k in (j,j+1)]
        n = unit(cross(sub(a,p),sub(b,p)))
        yard.face(PIT, (p,a,b), (n,)*3, ((0,0), coords[-1][j], coords[-1][j+1]), 'hollow')

    # Long split ridges turn about the eaves. Where a plate falls away the
    # cross-grain remains dark for a generation.
    for j in range(13 if yard.draft else 23):
        a = rng.uniform(-pi*.71,pi*1.41)
        b = a + rng.uniform(.26,1.64)
        r, lift = rng.choice(((.872,.319),(.77,.44),(.971,.12),(.65,.308)))
        width = rng.uniform(.017,.044)
        phase = rng.uniform(0,tau)
        mat = rng.choice((BLEACHED, WOOD, RIND, SERE))
        grid, uv = [], []
        steps = max(6, int((b-a)*sides/tau))
        for k in range(steps+1):
            t = k/steps
            angle = a + (b-a)*t
            grow = sin(t*pi)**.63
            radius = r + .024*sin(t*7.26+phase)
            row, tex = [], []
            for d, h in ((-1,-.121),(-.43,.066),(.32,.081),(1,-.108)):
                rise = lift + h*grow - .17*(1-grow)
                row.append(shell(angle, radius+d*width, rise))
                tex.append((.5+.05*d,phase-t*(b-a)))
            grid.append(row)
            uv.append(tex)
        yard.patch(mat, grid, uv, 'shelf')
    # Splinters cross the opening. The bent one has held the weight of
    # the broken branch until it split along the line of the sap.
    for j, a in enumerate((.33,1.26,1.68,1.82,2.24,2.31,2.56,2.87,3.8,4.29,4.85,5.63)):
        p = shell(a, .626, .124)
        q = shell(a+.041, .593, .232)
        axis = unit((rng.uniform(-.27,.41), -1 if a<pi else 1, rng.uniform(-.76,.04)))
        run = rng.uniform(.16,.51) if j != 2 else .861
        r = rng.uniform(.014,.047) if j != 2 else .096
        tangent = add(axis,(.24,0,.06))
        tip = add(q,mul(axis,run))
        path = [(*p,r*.63),(*q,r), (*add(q,mul(tangent,run*.38)),r*.72),
                (*add(q,mul(axis,run*.79)),r*.37),(*tip,r*.043)]
        stem(yard,path,6,RAW if j%3 else SERE,'splinters',flutes=1.37,phase=rng.random())
        if j in (2,4,5):
            p = path[2][:3]
            q = add(p,(-.031,-.084,.018))
            r = add(q,(.012,-rng.uniform(.14,.37),.012))
            stem(yard,[(*p,.017),(*q,.016),(*r,.006),
                       (*add(r,(0,-.021,0)),.016), (*add(r,(.001,-.053,0)),.003)],
                 6,LAC,'clotted sap')
    middle = station(HEIGHT)
    limb.wounds.append((middle, face_angle(rings[int(middle)])+FACE,
                        station(HEIGHT+HALF)-middle, WIDTH))


def flaws(yard, limb, name):
    """The oldest timbers have sprung along the grain under their load.

    Below a denuded lip, the dead sapwood has a nearly black cast. The
    grain splits in two at the swollen sections, rejoining under the straps.
    """
    seams = {
        'stair': ((.046,.282,.094,.084,.269),(.14,.43,.021,.076,.323),
                  (.23,.49,-.148,.091,.294),(.33,.69,.198,.064,.273),
                  (.374,.724,.045,.089,.367),(.519,.917,-.19,.079,.297)),
        'crook': ((.07,.62,.129,.072,.237),(.26,.64,-.024,.071,.32),
                  (.31,.79,-.193,.061,.284)),
        'upper': ((.05,.496,-.166,.081,.294),(.13,.684,.081,.059,.258)),
    }
    rings = limb.stations
    span = len(rings)-1
    for k,(lo,hi,turn,width,lift) in enumerate(seams[name]):
        steps = max(8,round((hi-lo)*span*1.15))
        phase = k*1.87 + lo*18
        layers = [
            (SERE, ((-.971,-.06),(-.511,.043),(-.14,.058),(.33,.041),(.78,-.108))),
            (BLEACHED, ((-1.128,-.053),(-.79,.139),(-.491,.14),(-.19,-.041))),
            (BLEACHED if k%2 else WOOD,
             ((-.146,-.081),(.159,.141),(.516,lift),(.71,.203),(1.2,-.091))),
        ]
        for mat,outline in layers:
            rows, coords = [], []
            for i in range(steps+1):
                t = i/steps
                s = (lo+(hi-lo)*t)*span
                j = int(s)
                ring = rings[j]
                run = ring.run + (rings[j+1].run-ring.run)*(s-j)
                a = face_angle(ring)
                b = (face_angle(rings[j+1])-a+.5)%1-.5
                weight = sin(t*pi)**.67
                w = phase+8.134*t
                centre = a + b*(s-j) + turn + .041*sin(w) + .015*sin(2.42*w)
                half = width*(.098+weight*.47)*(.91+.321*sin(1.81*w))
                row, uv = [], []
                for x,y in outline:
                    old = (.861+.236*cos(w*2.479+x))*weight*y - .115*(1-weight)
                    row.append(limb.offset(s,centre+half*x,ring.radius*old))
                    uv.append((phase+.183*x,-run/mat.span))
                rows.append(row)
                coords.append(uv)
            yard.patch(mat,rows,coords,'riven bark')


def ridges(yard, limb, rng, count, *, bole=False):
    """Split, rolled fibres with a bed of weathered wood to one side."""
    m = len(limb.skin)-1
    first = rng.random()
    for k in range(count):
        a = first + (k+rng.uniform(-.41,.4))/count
        start = rng.uniform(.097 if bole else .04, .72)
        end = min(.961, start + rng.uniform(.095,.41 if bole else .53))
        steps = max(6, int(m*(end-start)))
        drift = rng.uniform(-.057,.06)
        phase = rng.random()*tau
        sweep = rng.uniform(.006,.026)
        depth = rng.uniform(.09,.263)
        breadth = rng.uniform(.013,.032)
        bright = rng.choice((RIND, BLEACHED, WOOD))
        rows, coords = [], []
        under, dark = [], []
        for i in range(steps+1):
            t = i/steps
            s = (start+(end-start)*t)*m
            node = limb.stations[int(s)]
            run = node.run + (s-int(s))*(limb.stations[int(s)+1].run-node.run)
            w = phase+8*t
            centre = a + drift*t + sweep*sin(w) + .0031*sin(w*3.1)
            strength = sin(t*pi)**.57
            width = breadth*(.34+strength)*(.83+.19*cos(w*2.7))
            lift = depth * strength*(.91+.26*sin(2.51*w))
            row, uv = [], []
            for x, y in ((-1,-.54),(-.52,.88),(.08,1),(.67,.57),(1,-.41)):
                offset = node.radius * (lift*y - .132*(1-strength))
                row.append(limb.offset(s,centre+width*x,offset))
                uv.append((phase+.12*x, -run/bright.span))
            rows.append(row)
            coords.append(uv)
            row, uv = [], []
            for x, y in ((-1.42,-.061),(-.98,.034),(-.3,.011),(.13,-.056)):
                row.append(limb.offset(s, centre+width*x, node.radius*(y-.084*(1-strength))))
                uv.append((phase+.14*x, -run/SERE.span))
            under.append(row)
            dark.append(uv)
        yard.patch(bright, rows, coords, 'rolled grain')
        yard.patch(SERE, under, dark, 'delamination')
