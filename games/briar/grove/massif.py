"""The Ilex basin. A broken limestone shelf above a glacial trough.

Ridge stations are (metres along the range, elevation, setback). The near
crests are deliberately low east of the bridge and directly behind the stair.
"""

from bisect import bisect_right
from functools import lru_cache
from math import ceil, cos, floor, hypot, sin, tau
from pathlib import Path
from random import Random
import subprocess

from authoring.architecture.space import X, Y, Z, add, cross, dot, length, mul, sub, unit

from .carve import Surface, Yard, lerp


BARE = Surface('scree', 6.1)
FROST = Surface('rime', 6.1)
SNOW = Surface('drift', 6.1)


class Geology(Yard):
    start = 47_000
    limit = 48_000

    def begin(self, at):
        self.finish()
        self.place(at, (0, 0, 0), 0, 1)


def mix(a, b, t):
    return a + t*(b-a)


@lru_cache(maxsize=16384)
def sample(x, z, seed):
    # A stable signed lattice. Shares no state with the local boulder scatter.
    a = (x*799091 + z*1618033 + seed*83492791) & 0xFFFFFFFF
    a = ((a ^ (a >> 16))*0x7feb352d) & 0xFFFFFFFF
    a = ((a ^ (a >> 15))*0x846ca68b) & 0xFFFFFFFF
    return (a ^ (a >> 16)) * (2/4294967296) - 1


def noise(x, z, seed):
    i, j = floor(x), floor(z)
    u, v = x-i, z-j
    return mix(mix(sample(i,j,seed), sample(i+1,j,seed), u),
               mix(sample(i,j+1,seed), sample(i+1,j+1,seed), u), v)


BEDDING = unit((.148,1,-.28))
STRIKE = unit(cross(BEDDING,(.24,0,1)))
DIP = cross(STRIKE,BEDDING)


def bedding(points, n, span):
    a,b,c = dot(n,STRIKE), dot(n,BEDDING), dot(n,DIP)
    if abs(b) > max(abs(a),abs(c)):
        u,v = STRIKE, DIP if b>=0 else mul(DIP,-1)
    elif abs(a)>abs(c):
        u,v = DIP if a<0 else mul(DIP,-1), mul(BEDDING,-1)
    else:
        u,v = STRIKE if c>=0 else mul(STRIKE,-1), mul(BEDDING,-1)
    return tuple((dot(p,u)/span, dot(p,v)/span) for p in points)


def stone(yard, rows, name, *, wrap=False, winter=False, begin=0, end=None):
    """Keep glacial hollows smooth but split normals at large dihedral angles.

    Snow gathers by altitude, on upturned strata and in the lee of each rib.
    Its mask uses the neighbourhood, so a change of slope within a triangle
    does not expose a regular sawtooth along the snow line.
    """
    count, width = len(rows), len(rows[0])
    stop = end if end is not None else width-(not wrap)
    shading, faces = [], []
    for i, row in enumerate(rows):
        before, after = rows[max(i-1, 0)], rows[min(count-1, i+1)]
        shade, weights = [], []
        for j in range(begin, stop+1):
            k = j % width
            a = row[k-1 if k or wrap else 0]
            b = row[(k+1)%width if wrap else min(k+1, width-1)]
            n = unit(cross(sub(b,a), sub(after[k],before[k])))
            shade.append(n)
            x, y, z = row[k]
            if winter:
                lee = noise((x+z*.693)/8, (y-z*.338)/6, 735)
                weight = (.24 + min(.34,(y-6)*.026) + .89*n[1]
                          + .21*lee + .09*noise(x+z*.52, y*.7, 147))
            else:
                weight = .22*n[1] + .36*noise((x-z*.51)/2.4, (y+.21*z)/3.2, 343)
            weights.append(weight)
        shading.append(shade)
        faces.append(weights)
    for i in range(count-1):
        for j in range(begin, stop):
            u, k, v = j-begin, (j+1)%width, j%width
            p = (rows[i][v], rows[i][k], rows[i+1][k], rows[i+1][v])
            n = (shading[i][u], shading[i][u+1], shading[i+1][u+1], shading[i+1][u])
            s = (faces[i][u], faces[i][u+1], faces[i+1][u+1], faces[i+1][u])
            # Use the short diagonal. A fixed bias would stripe long ice faces.
            ac, bd = sub(p[0],p[2]), sub(p[1],p[3])
            tris = ((0,1,2), (0,2,3)) if dot(ac,ac) < dot(bd,bd) else ((0,1,3), (3,1,2))
            local = [sub(q,yard.origin) for q in p]
            for a,b,c in tris:
                normal = unit(cross(sub(p[b],p[a]), sub(p[c],p[a])))
                snow = (s[a] + s[b] + s[c])/3 + (.2 if winter else .11)*normal[1]
                mat = SNOW if snow>.935 else FROST if snow>.51 else BARE
                cosine = .76 if winter else .885
                shades = tuple(n[t] if dot(n[t],normal)>cosine else normal for t in (a,b,c))
                uv = bedding((p[a], p[b], p[c]), normal, 9.2 if winter else mat.span)
                yard.face(mat, (local[a], local[b], local[c]), shades, uv, name)


def ridge(yard, toward, start, stations, seed, *, far=False):
    """Long vertical ribs cut down through angled layers of rock.

    The stations specify the silhouette. Glacial gouges pull away the trough
    below, leaving sharp buttresses within the much longer folds.
    """
    across = cross(Y, toward)
    s0, s1 = stations[0][0], stations[-1][0]
    pieces = ceil((s1-s0)/95)
    pitch = (1.08 if far else .54)*(1.7 if yard.draft else 1)
    per = ceil((s1-s0)/(pieces*pitch))
    m, n = ((11,19) if far else (21,37))[not yard.draft], pieces*per
    rows = [[] for _ in range(m+1)]
    for j in range(n+1):
        s = mix(s0,s1,j/n)
        k = min(len(stations)-2,bisect_right(stations,(s,100,100))-1)
        a,b = stations[k:k+2]
        t = (s-a[0])/(b[0]-a[0])
        layer = noise(s/12,0,seed)
        peak = (mix(a[1],b[1],t) + 2.5*noise(s/5,0,seed+1)
                + 1.55*noise(s/2,0,seed+2) + .8*noise(s/.84,0,seed+3))
        depth = mix(a[2],b[2],t) + 3.2*layer
        for i in range(m+1):
            drop = (1-i/m)**1.39
            h = peak - drop*(peak+41)
            # Bands shear sideways under the weight of the cirque.
            run = s + .238*(peak-h) + 1.21*noise(s/13,h/19,seed+4)
            flank = noise(run/7.8,h/12,seed+5)
            blade = abs(noise((run+flank)/3.82,h/13.7,seed+6))
            shelf = noise(run/6.3,(h+.46*s)/1.93,seed+7)
            flake = noise(run*1.14,(h+.46*s)*.76,seed+8)
            rubble = (6.2*flank + 5.3*(blade-.34) - 1.74*shelf + .79*flake
                      + 1.42*noise(run/1.53,h/4.7,seed+9))
            weathering = min(1, .41 + 5.2*drop)
            distance = start + max(1.2, depth*(1-.76*drop) + rubble*(1-.42*drop)*weathering)
            y = h + .66*drop*(shelf+flake)
            p = add(add(mul(across,s),mul(toward,-distance)),(0,y,0))
            rows[i].append(p)
    for k in range(pieces):
        origin = add(mul(across,round(mix(s0,s1,(k+.5)/pieces))), mul(toward,-start))
        yard.begin(origin)
        stone(yard, rows, 'ridge', winter=True, begin=k*per, end=(k+1)*per)


def ranges(yard):
    # Southwest. A first fold low enough to break up the second, snowy comb.
    south = mul(Z,-1)
    ridge(yard, south, 46, [
        (-128,7,23),(-94,20,27),(-72,7,19),(-59,20,28),(-52,15,28),
        (-39,5,21),(-29,12,16),(-20,25,24),(-17,18,23),(-9,6,19),
        (-5,3,14),(1,8,17),(5,7,13),(17,26,20),(20,21,24),(25,23,31),
        (39,3,13),(49,12,16),(55,10,19),(61,15,20),(104,2,17)], 6401)
    ridge(yard, south, 82, [
        (-136,23,24),(-95,32,28),(-72,16,19),(-52,26,21),(-39,38,33),
        (-28,26,21),(-7,12,17),(-2,16,21),(11,32,28),(13,28,32),
        (23,39,33),(28,34,31),(49,17,27),(61,30,25),(108,26,18)], 1207, far=True)

    # East. The saddle between two hanging valleys falls behind the high bridge.
    east = mul(X,-1)
    ridge(yard, east, 61, [
        (-161,17,19),(-134,6,16),(-106,8,22),(-92,17,24),(-80,6,15),
        (-70,3,18),(-66,9,24),(-57,4,19),(-42,10,23),(-35,3,12),
        (-26,8,22),(-20,15,26),(-14,12,25),(-3,19,21),(3,12,19),
        (14,6,14),(24,17,27),(27,13,22),(35,25,24),(44,13,18),
        (59,6,15),(72,16,30),(81,11,30),(116,18,25)], 1233)
    ridge(yard, east, 98, [
        (-177,31,24),(-147,21,17),(-135,24,17),(-115,10,18),(-102,15,21),
        (-96,12,23),(-81,23,27),(-61,15,16),(-41,24,21),(-22,20,28),
        (-3,35,27),(12,26,31),(19,33,26),(33,29,25),(66,38,29),(87,26,19),
        (120,19,17)], 7444, far=True)

    # North faces and the curving headwall above the orchard.
    ridge(yard, Z, 101, [
        (-115,17,17),(-79,25,17),(-68,16,18),(-57,26,25),(-39,12,24),
        (-19,33,29),(-13,24,32),(-6,27,29),(8,12,24),(19,24,22),
        (29,14,14),(38,19,18),(63,4,16),(79,12,21),(81,8,20),(102,17,26),
        (130,8,16)], 9242)
    ridge(yard, Z, 137, [
        (-153,25,18),(-70,31,21),(-51,40,29),(-38,32,22),(-28,36,22),
        (-20,30,22),(-8,24,17),(3,34,25),(7,32,22),(13,42,30),
        (29,26,24),(42,28,26),(49,21,22),(56,25,17),(78,11,17),
        (108,25,22),(157,18,23)], 6853, far=True)
    ridge(yard, X, 43, [
        (-125,15,17),(-90,19,23),(-58,6,14),(-35,20,24),(-32,14,26),
        (-21,24,30),(-17,17,25),(-5,12,23),(3,4,14),(16,17,21),
        (25,9,24),(34,21,19),(39,18,22),(54,33,27),(58,29,22),
        (63,31,28),(74,15,20),(93,11,16),(116,21,20),(159,11,18)], 4665)
    ridge(yard, X, 82, [
        (-119,18,18),(-83,33,23),(-59,28,22),(-44,35,28),(-31,26,24),
        (-16,33,27),(1,18,19),(18,27,23),(26,21,20),(42,33,28),
        (62,21,17),(88,39,26),(92,32,22),(99,35,29),(111,18,17),
        (145,26,22),(173,21,22)], 6428, far=True)


def outline(points, pitch):
    """Subdivide the edge of a shelf, keeping its authored changes of strike."""
    result = []
    for a,b in zip(points,points[1:]+points[:1]):
        steps = ceil(hypot(a[0]-b[0], a[2]-b[2])/pitch)
        result.extend(lerp(a,b,j/steps) for j in range(steps))
    return result


def knoll(yard, centre, points, seed, *, pitch=.55, rise=22, shoulder=1, fan=1,
          lean=(-2,1.3), base=-43, blade=False):
    """A closed, eroded rock face. The rim floats below the centre and changes
    direction at each joint. Synchronise the fractures in neighbouring ribs by
    carrying the strike and dip of their common bed through the whole cliff.
    """
    cx, top, cz = centre
    if yard.draft:
        rise = ceil(rise*.64)
        pitch *= 1.65
    rim = outline(points,pitch)
    rows = []
    for j in range(rise+1):
        row = []
        depth = (1-j/rise)**1.63
        for x,y,z in rim:
            h = mix(y, base, depth)
            stratum = dot((x,h,z),BEDDING)
            rib = noise((x-.84*z+.23*h)/2.98, (x*.57+z)/4.3,seed)
            split = noise((x-.47*z)/4, stratum/1.53,1681)
            chip = noise((x+z*.65)/.59,stratum/.616,seed+1)
            web = noise((z-x*.64)/1.2, (x+z-.58*h)/1.6,seed+2)
            step = 1.12*rib + .78*split + .48*web + .22*chip
            widen = fan*(depth**(.73 if blade else 1.36) + .037*step + .073*depth*rib)
            f = shoulder * (.44 + .91*depth**.66)
            dx, dz = x-cx, z-cz
            reach = hypot(dx,dz)
            extra = (step + .35*abs(web))*f
            q = x + dx*widen + extra*dx/reach + lean[0]*depth
            r = z + dz*widen + extra*dz/reach + lean[1]*depth
            height = h + shoulder*(.31*rib + .154*web + .074*chip)
            row.append((q, min(-3.13,height), r))
        rows.append(row)
    for fraction in (.89,.68,.39,.18):
        row = []
        for x,h,z in rows[rise]:
            dx,dz = (x-cx)*fraction, (z-cz)*fraction
            x,z = cx+dx,cz+dz
            rough = .31*noise(x/.86,z/.86,seed+3) + .43*noise(x/2,z/2,seed+4)
            y = mix(top,h, fraction**(.84 if blade else 1.83)) + rough*shoulder*fraction
            row.append((x,min(-3.12,y),z))
        rows.append(row)
    stone(yard, rows, 'headland', wrap=True)
    for j,p in enumerate(rows[-1]):
        q = rows[-1][(j+1)%len(rim)]
        normal = unit(cross(sub(q,p), sub(centre,p)))
        face = (p,q,centre)
        yard.face(BARE, [sub(t,yard.origin) for t in face], (normal,)*3,
                  bedding(face,normal,BARE.span),'headland')
    return rows


def socket(yard):
    """Hide the foundation joint inside the footprint of the raised parterre."""
    points = [(-13.27,-1.34,-13.345),(21.48,-1.34,-13.345),
              (21.48,-1.34,-34.797),(-13.27,-1.34,-34.797)]
    row = outline(points,.6 if not yard.draft else 1.1)
    rows = []
    for i, y in enumerate((-8.22,-5.24,-3.04,-2.62,-1.98,-1.34)):
        ring = []
        for x,_,z in row:
            a = noise(x/.91,z+.86*y,244)
            b = noise(x+.23*y,z*1.41,245)
            f = (.21,.096,.065,.045,.028,.007)[i]
            ring.append((x+f*a,y,z+f*b))
        rows.append(ring)
    stone(yard, rows, 'garden rock', wrap=True)


def basin(yard):
    for x0 in (-90,0):
        for z0 in (-135,-55,25):
            yard.begin((x0+45,-40,z0+40))
            rows = []
            for i in range(21):
                z = z0+80 - 4*i
                row = []
                for j in range(19):
                    x = x0+5*j
                    h = -36.1 + 3.26*noise(x/11,z/17,327) + 1.16*noise(x/3,z/8,337)
                    row.append((x,h,z))
                rows.append(row)
            stone(yard,rows,'trough')


def foundation(yard):
    basin(yard)
    yard.begin((14,-15,-9))
    # Processional road and the long, steep buttress on the eastern face.
    knoll(yard, (-.6,-3.41,10), [
        (2.99,-4.41,28.22),(5.5,-4.17,26.83),(5.74,-4.87,23.18),
        (5.16,-5.68,20.07),(5.71,-4.52,18.22),(5.91,-4.3,14.01),
        (5.02,-4.84,10.44),(5.38,-5.13,9.23),(5.22,-4.24,5.46),
        (6.57,-4.61,.62),(6.03,-4.66,-4.59),(2.77,-4.51,-13),
        (-4.65,-4.69,-13),(-5.71,-4.8,-1.37),(-4.84,-5.19,7.77),
        (-6.22,-4.75,11.76),(-6.34,-4.47,23.12),(-7.12,-4.82,24.13),
        (-6.01,-4.48,27.56),(-2.58,-4.97,29.24)],
        131, pitch=.32, rise=28, shoulder=.96, fan=.62,lean=(2.6,.57))
    # Chapter house and main island under the orchard.
    yard.begin((0,-15,-20))
    knoll(yard, (1.1,-3.2,-19), [
        (-20.77,-5.9,-1.2),(-13.4,-5.4,-1.36),(-4.78,-4.12,-1.94),
        (4.72,-4.63,.18),(12.47,-5.92,-7.2),(15.11,-5.38,-8.51),
        (20.1,-7.71,-12.1),(22.91,-6.49,-11.97),(26.42,-6.11,-13.68),
        (26.12,-5.98,-17.98),(24.53,-6.44,-24.12),(25.91,-4.54,-28.27),
        (25.38,-5.46,-32.95),(27.1,-5.53,-37.4),(16.21,-6.7,-40.87),
        (10.13,-6.71,-39.52),(5.19,-5.86,-38.06),(-9.85,-5.22,-38.73),
        (-15.02,-6.39,-36.67),(-17.88,-8.28,-31.12),(-18.04,-7.59,-21.6),
        (-21.12,-8.71,-16.3),(-20.32,-7.21,-13.44),(-22.73,-5.91,-8.1),
        (-22.24,-6.44,-2.41)], 641, pitch=.57, rise=26, fan=.34, lean=(-1.5,2.1))
    socket(yard)
    # The outer ward. A ridge beneath the six-arch bridge connects it to Ilex.
    yard.begin((41,-15,-27))
    knoll(yard, (48.2,-9.36,-26.44), [
        (43.22,-6.14,-11.21),(48.41,-5.61,-10.89),(54.88,-6.41,-13.62),
        (56.13,-7.82,-22.46),(54.78,-5.66,-29.47),(57.89,-4.41,-36.84),
        (52.22,-6.52,-41.46),(45.31,-8.12,-39.41),(42.06,-8.26,-33.16),
        (43.41,-11.49,-27.14),(43.71,-13.21,-23.8),(42.28,-10.84,-18.95),
        (42.54,-8.66,-17.11)], 652, pitch=.67,
        rise=22, fan=.74,lean=(1.34,-2.66))
    knoll(yard, (34.13,-8.84,-35.61), [
        (18.31,-12.3,-32.6),(26.88,-11.5,-31.1),(31.32,-13.8,-32.1),
        (41.98,-11.3,-30.6),(47.61,-12.7,-32.6),(51.43,-11.6,-39.8),
        (33.41,-10.8,-42.7),(27.12,-13.2,-40.8),(19.91,-12.8,-41.2)],
        621, pitch=.91,rise=15,fan=.53)
    stacks(yard)


def stacks(yard):
    """Erosion leaves narrow, detached beds proud of the mist. The lean of
    each limestone blade continues that of the larger one up-valley."""
    shelves = [
        # Centre, half-length, half-width, angle in the horizontal plane,
        # fracture depth and lean of the base relative to the crest.
        ((7.57,-6.84,21.43), 3.32,1.43,-1.13,4.54,(1.89,2.77)),
        ((8.21,-4.53,15.26), 4.12,1.85,-1.03,5.52,(2.49,.18)),
        ((8.92,-8.33,10.48), 2.75,1.18,-.81,4.36,(1.54,1.41)),
        ((6.54,-4.82,5.51), 2.83,1.14,-1.05,4.11,(2.63,-.43)),
        ((10.17,-7.74,2.34), 3.91,2.32,-.86,5.61,(2.61,-1.39)),
        ((12.88,-6.28,-4.36),4.35,2.31,-.74,4.31,(2.46,1.09)),
        ((19.37,-7.69,-8.14),4.93,2.44,-.58,6.84,(2.97,1.72)),
        ((25.08,-3.38,-12.17),3.37,2.34,-.81,6.83,(1.84,.85)),
        ((27.46,-5.24,-14.62),2.21,1.02,-.64,5.76,(1.97,.18)),
        ((25.56,-9.46,-7.71),3.16,1.85,-.71,6.52,(2.58,1.33)),
        # The crossing and the remains of the tongue of rock to its south.
        ((40.77,-5.32,-14.14),4.78,1.31,-.68,6.81,(-1.22,2.59)),
        ((42.39,-4.66,-10.65),4.83,2.28,-.41,5.29,(-2.51,.91)),
        ((48.84,-6.49,-8.18),3.11,1.51,-.67,4.81,(-2.22,1.12)),
        ((38.64,-11.71,-4.99),3.47,1.84,-.86,7,(-1.61,1.27)),
        ((41.28,-9.11,-.99),3.53,2.27,-.82,6.14,(-2.05,.95)),
        ((34.46,-5.81,-28.53),4.91,1.96,-.73,7.71,(-1.11,2.18)),
        ((31.64,-9.17,-25.23),3.37,1.52,-.72,7.97,(-1.47,2.22)),
        # Isolated chips seen over the coping, with channels between.
        ((23.77,-9.74,2.63),4.82,2.1,-.66,8.21,(3.12,2.34)),
        ((21.31,-11.52,6.14),3.97,1.19,-.76,6.31,(1.82,.81)),
        ((20.74,-13.91,10.41),2.86,1.37,-.57,7.91,(1.68,1.34)),
        ((16.49,-6.14,22.69),4.93,2.94,-.92,7.82,(1.24,2.03)),
        ((13.57,-9.73,26.86),3.47,1.9,-.85,5.36,(1.39,1.03)),
        ((18.93,-9.66,19.74),3.05,1.2,-.91,5.11,(1.96,.89)),
        ((29.41,-7.84,24.42),3.92,1.31,-.56,8.93,(-1.94,.56)),
        ((32.71,-4.78,22.68),4.61,2.33,-.77,9.4,(-1.74,.64)),
        ((37.92,-9.21,17.33),4.32,2.23,-.81,5.61,(-1.26,.78)),
        ((44.33,-6.42,16.57),4.34,2.06,-.73,6.7,(-1.35,2.41)),
        ((49.22,-3.98,13.18),3.28,1.74,-.99,4.37,(-1.66,2.57)),
        ((-4.11,-3.69,29.52),4.44,2.83,-.76,5.23,(.82,1.39)),
        ((5.42,-4.75,29.57),3.61,2.11,-.78,4.94,(1.12,1.47)),
        ((-8.91,-4.61,18.64),4.18,2.04,-.35,6.6,(-1.72,-.61)),
        ((-13.31,-5.26,9.52),4.15,1.74,-.74,6.3,(-2.11,1.38)),
        ((-22.66,-4.88,-5.51),5.24,2.26,-.97,4.91,(-1.52,2.23)),
        ((-19.32,-5.68,-17.35),5.66,2.79,-.56,5.21,(-.38,1.86)),
        ((43.37,-10.64,-21.54),4.61,1.76,-.85,5.34,(1.59,2.39)),
        ((46.73,-5.57,-26.38),4.87,1.94,-.73,6.42,(1.03,-.21)),
        ((53.38,-4.78,-31.79),5.99,2.31,-.81,5.93,(1.22,1.04)),
        ((23.78,-6.11,21.21),4.11,1.63,-.83,6.89,(-1.27,1.11)),
        ((25.74,-8.49,18.42),5.53,2.61,-.94,6.58,(-.78,1.67)),
        ((34.52,-10.48,15.92),3.29,1.39,-.48,4.61,(1.37,.64)),
        ((15.63,-7.73,30.23),4.42,2.15,-.41,7.44,(-1.56,1.67)),
        ((18.33,-5.36,32.13),5.92,2.98,-.73,7.71,(-1.14,1.3)),
        ((22.67,-4.73,35.81),4.11,2.13,-.54,8.91,(-2.01,-.14)),
        ((16.94,-9.82,38.42),5.92,2.42,-.75,7.54,(-1.76,.11)),
    ]
    for j,(centre,u,v,angle,h,drift) in enumerate(shelves):
        if j in (0,17,28,34,37):
            yard.begin((14,-15,0))
        seed = 907+j
        rng = Random(seed)
        points = []
        # The stock escarpment is fractured along its diagonal joints.
        x,y,z = centre
        for a,b,k in [(-.75,.56,.67),(.31,.98,.48),(.76,.7,.13),(1,.05,.3),
                      (.81,-.76,.36),(.04,-1,.54),(-.74,-.69,.75),(-1,.11,.98)]:
            dx = u*(a+rng.uniform(-.13,.13))
            dz = v*(b+rng.uniform(-.17,.17))
            points.append((x+cos(angle)*dx-sin(angle)*dz, y-h*k*rng.uniform(.64,1.13),
                           z+sin(angle)*dx+cos(angle)*dz))
        close = x<15 and z>0
        rock = knoll(yard, centre, points, seed, pitch=.39 if close else .72,
                     rise=18 if close else 13, shoulder=.94 if close else 1.18,
                     fan=2.18, lean=(drift[0]*2.1,drift[1]*2.1), blade=True)
        debris(yard,rock,rng,38 if close else 16)


def debris(yard, rows, rng, count):
    """Embed a spread of detached spalls and larger broken plates at vertices
    of the upper shelf. Every stone intersects the face it rests on."""
    count = count//3 if yard.draft else count
    for i in range(count):
        tall = i % 3 == 0
        at = rng.choice(rng.choice(rows[-10:-4] if tall else rows[-7:-1]))
        size = rng.uniform(.57,1.41) if tall else .09 + .72*rng.random()**2.61
        height = rng.uniform(.93,2.1)*size if tall else rng.uniform(.44,1.12)*size
        angle = rng.uniform(-1.42,-.27)
        dx,dz = size*cos(angle),size*sin(angle)
        aspect = rng.uniform(.38,.72)
        cuts = rng.choice((4,5,6))
        body = []
        for j in range(cuts):
            theta = -.18 - tau*(j + rng.uniform(-.21,.21))/cuts
            u,v = cos(theta)*rng.uniform(.73,1.12),sin(theta)*aspect
            body.append((u*dx-v*dz, (.17*u+rng.uniform(-.19,.22))*height, v*dx+u*dz))
        heel = add(at, (-dx*.31,-1.38*height,-dz*.31))
        top = add(at, (dx*.16, height*.56, dz*.16))
        scale = rng.uniform(.31,.77)
        bottom = [add(heel,mul(p,.64)) for p in body]
        waist = [add(at,p) for p in body]
        bevel = [add(top,mul(p,scale)) for p in body]
        tip = add(top,(.17*dx,.17*height,.17*dz))
        if max(tip[1], *(p[1] for p in bevel)) > -3.08:
            continue
        mat = FROST if rng.random()<.09 else BARE
        for j in range(cuts):
            k = (j+1)%cuts
            for face in [(bottom[j],bottom[k],waist[k],waist[j]),
                         (waist[j],waist[k],bevel[k],bevel[j]),
                         (bevel[j],bevel[k],tip), (bottom[k],bottom[j],heel)]:
                p,q,r = face[:3]
                n = unit(cross(sub(q,p),sub(r,p)))
                yard.face(mat, [sub(t,yard.origin) for t in face],
                          (n,)*len(face),bedding(face,n,mat.span),'scree')


def cliffs(out: Path, draft: bool) -> str:
    where = out / 'cliffs'
    where.mkdir(parents=True, exist_ok=True)
    yard = Geology(where, draft)
    ranges(yard)
    foundation(yard)
    rows = yard.mounts()
    subprocess.run(['node', Path(__file__).with_name('bast.mjs'), where,
                    'draft' if draft else 'full', *sorted(yard.want)], check=True)
    return rows
