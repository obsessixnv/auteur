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
from .treeline import chapel, fir


BARE = Surface('scree', 6.1)
FROST = Surface('rime', 6.1)
SCARP = Surface('scarp', 8.73)
GLACIER = Surface('glacier', 8.73)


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


def exposure(points, normal, uv, *, limit, ratio):
    """Keep rock grain visible on vertical faces. Work in a local tangent
    plane, raising the smaller principal stretch without shifting the mean
    snow cover of the face.
    """
    x,y = sub(points[1],points[0]), sub(points[2],points[0])
    e,span = unit(x), length(x)
    u,v = dot(e,y), dot(cross(normal,e),y)
    a = (uv[1][0]-uv[0][0])/span
    c = (uv[1][1]-uv[0][1])/span
    b = (uv[2][0]-uv[0][0]-u*a)/v
    d = (uv[2][1]-uv[0][1]-u*c)/v
    # Temporarily undo mirroring. The real-linear map z -> R*z + S*conj(z)
    # reaches its widest and narrowest scale when the two terms align.
    sign = -1 if a*d < b*c else 1
    a,b = sign*a, sign*b
    rot = complex(a+d,c-b)*.5
    shear = complex(a-d,c+b)*.5
    high, low = abs(rot)+abs(shear), abs(rot)-abs(shear)
    longest = max(span,hypot(u,v),hypot(span-u,v))
    least = min(limit,.129/longest)
    if low >= least and high <= ratio*low:
        return uv
    high = max(least,.059,min(.184,high))
    low = min(high,max(least,low,high/ratio))
    rot = (rot/abs(rot) if rot else 1)*(.5*(high+low))
    shear = (shear/abs(shear) if shear else 1)*(.5*(high-low))
    dx,dy = rot+shear,(rot-shear)*1j
    left = sign*sum(p[0] for p in uv)/3
    top = sum(p[1] for p in uv)/3
    q,r = span*dx, u*dx+v*dy
    base = complex(left,top)-(q+r)/3
    return tuple((sign*z.real,z.imag) for z in (base,base+q,base+r))


def diagonals(p):
    """Keep the short diagonal. A fixed bias would stripe long ice faces."""
    ac, bd = sub(p[0],p[2]), sub(p[1],p[3])
    return ((0,1,2), (0,2,3)) if dot(ac,ac) < dot(bd,bd) else ((0,1,3), (3,1,2))


def chart(rows, weights, begin, end, across):
    """Share the grain of the rock over the faces meeting at each vertex."""
    m, n = len(rows)-1,end-begin
    touches = []
    for i, row in enumerate(rows):
        tile = []
        for j in range(begin,end+1):
            p = row[j%len(row)]
            x,y,z = p
            along = dot(p,across) if across else x-.817*z
            uv = ((along-.137*y+.035*z)/SCARP.span,weights[i][j-begin])
            tile.append((p,uv,[]))
        touches.append(tile)
    for i in range(m):
        for j in range(n):
            q = touches[i][j],touches[i][j+1],touches[i+1][j+1],touches[i+1][j]
            for tri in diagonals([corner[0] for corner in q]):
                points, coords, incident = zip(*(q[k] for k in tri))
                normal = unit(cross(sub(points[1],points[0]),sub(points[2],points[0])))
                stretch = exposure(points,normal,coords,limit=.072,ratio=3.48)
                for group, uv in zip(incident,stretch):
                    group.append(uv)
    result = []
    for row in touches:
        line = []
        for j,(_,uv,group) in enumerate(row):
            # Pin the boundaries where separate mounts meet.
            if j in (0,n):
                line.append(uv)
            else:
                line.append(tuple(sum(axis)/len(axis) for axis in zip(*group)))
        result.append(line)
    return result


def stone(yard, rows, name, *, wrap=False, winter=False, lip=False, begin=0, end=None,
          across=None, far=False):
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
            elif lip:
                # The ledge is below the snow line. Frost stays where the
                # wind has blown it against a bank, leaving the scarps dark.
                lee = noise((x-.51*z)/5.7, (z+.87*y)/3.3, 938)
                weight = (.177 + min(.17,(y+1)*.02) + .421*n[1]
                          + .35*lee + .149*noise(x-.5*z, y+1.2*z, 736))
            else:
                weight = .22*n[1] + .36*noise((x-z*.51)/2.4, (y+.21*z)/3.2, 343)
            if winter or lip:
                # Depth in the tile runs from sun-exposed limestone to loose
                # snow. Swathes of exposed stone cross every triangle.
                wind = noise((x-.71*z-.36*y)/5.41,(y+.35*x)/6.7,452)
                height = weight-.611+.314*wind + (.19 if winter else .097)*n[1]
                weight = (.482+.299*height/(.58+height*height)**.5
                          + .022*noise(x-z*.817,y*.81,732))
            weights.append(weight)
        shading.append(shade)
        faces.append(weights)
    if winter or lip:
        faces = chart(rows,faces,begin,stop,across)
    for i in range(count-1):
        for j in range(begin, stop):
            u, k, v = j-begin, (j+1)%width, j%width
            p = (rows[i][v], rows[i][k], rows[i+1][k], rows[i+1][v])
            n = (shading[i][u], shading[i][u+1], shading[i+1][u+1], shading[i+1][u])
            s = (faces[i][u], faces[i][u+1], faces[i+1][u+1], faces[i+1][u])
            local = [sub(q,yard.origin) for q in p]
            for a,b,c in diagonals(p):
                normal = unit(cross(sub(p[b],p[a]), sub(p[c],p[a])))
                if winter or lip:
                    mat = GLACIER if far else SCARP
                    shades = []
                    for t in (a,b,c):
                        cosine = dot(n[t],normal)
                        shades.append(n[t] if cosine>.579 else
                                      unit(lerp(n[t],normal,.43-.36*cosine)))
                    # The rare edges folding back on themselves need their
                    # own seam so a single column of texels cannot smear.
                    uv = exposure((p[a],p[b],p[c]),normal,(s[a],s[b],s[c]),
                                  limit=.022,ratio=10.423)
                else:
                    mat = FROST if (s[a] + s[b] + s[c])/3 + .11*normal[1]>.51 else BARE
                    shades = tuple(n[t] if dot(n[t],normal)>.885 else normal for t in (a,b,c))
                    uv = bedding((p[a], p[b], p[c]), normal, mat.span)
                yard.face(mat, (local[a], local[b], local[c]), shades, uv, name)


def ridge(yard, toward, start, stations, seed, *, far=False, headwall=False):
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
    # More columns on the arêtes seen through the broken bays. Preserve
    # the spacing and the old profiles on the neighbouring faces.
    stops, marks = [], []
    for j in range(n):
        if not j%per:
            stops.append(len(marks))
        along = mix(s0,s1,j/n)
        exposed = headwall and 48<along<105
        divisions = (4 if far else 2) if exposed else 1
        if yard.draft and exposed:
            divisions += 1
        marks.extend(mix(s0,s1,(j+k/divisions)/n) for k in range(divisions))
    stops.append(len(marks))
    marks.append(s1)
    for s in marks:
        k = min(len(stations)-2,bisect_right(stations,(s,100,100))-1)
        a,b = stations[k:k+2]
        t = (s-a[0])/(b[0]-a[0])
        layer = noise(s/12,0,seed)
        peak = (mix(a[1],b[1],t) + 2.5*noise(s/5,0,seed+1)
                + 1.55*noise(s/2,0,seed+2) + .8*noise(s/.84,0,seed+3))
        west = max(0,min(1,(s-48)/9,(105-s)/11)) if headwall else 0
        if west:
            peak += west*(.69*noise(s/.486,0,seed+13)+.39*noise(s/.294,0,seed+14)
                         -.534*abs(noise(s/1.717,0,seed+15)))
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
            if west:
                # Seams in the west headwall trace the deep fold under a
                # cap of snow. Water has cut a smaller runnel in each.
                joint = s - .326*(peak-h) + 1.16*flank + .392*flake
                flute = abs(noise(joint*.631,h*.089,seed+16))-.36
                rubble += west*(2.61*flute-.747*abs(noise(joint*2.35,h*.28,seed+17)))
                weathering += .243*west*(1-drop)
            distance = start + max(1.2, depth*(1-.76*drop) + rubble*(1-.42*drop)*weathering)
            if west:
                # Sunlit eastern folds under the saddle. The snowfield tips
                # north, split by narrow stream channels and broken ledges.
                u = s-(81 if far else 66.25)
                v = h-(31 if far else 21)
                width = max(0,min(1,(10.12-abs(u-.62))/4.12,(v+15)/9))
                if not far:
                    width *= max(0,min(1,(10.41-v)/3.3,(u+8.32)/2.34))
                sweep = u-.19*v+.61*flank
                shoulder = (12.71 if far else 10.36) + .447*u+.167*v
                breccia = 3.08*noise(sweep/3.08,v/7.52,seed+21) + .561*rubble
                distance = mix(distance,start+max(2.4,shoulder+breccia),width)
                if not far:
                    # The hanging wood occupies the old stream bed at the
                    # foot of the wall. Keep its narrow bench in the open.
                    bank = max(0,min(1,(s-58)/6,(83-s)/5,(h+12)/11))
                    rim = 72.14-.541*max(0,h-9.2)+.914*flank+.418*flake
                    distance = mix(distance,max(rim,distance),bank)
            y = h + .66*drop*(shelf+flake)
            p = add(add(mul(across,s),mul(toward,-distance)),(0,y,0))
            rows[i].append(p)
    for k in range(pieces):
        origin = add(mul(across,round(mix(s0,s1,(k+.5)/pieces))), mul(toward,-start))
        yard.begin(origin)
        stone(yard, rows, 'ridge', winter=True, begin=stops[k], end=stops[k+1],
              across=across, far=far)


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
    ridge(yard, X, 59, [
        (-125,15,17),(-90,19,23),(-58,6,14),(-35,20,24),(-32,14,26),
        (-21,24,30),(-17,17,25),(-5,12,23),(3,4,14),(16,17,21),
        (25,9,24),(34,23,19),(39,19,22),(54,36,27),(58,32,22),
        (60.38,25,25),(61.7,21,19),(62.3,22.7,17),(63,20.8,14),
        (63.8,21.7,11),(64.2,25.94,15),(64.7,25.3,15),(65.2,27.8,16),
        (65.81,26.1,14),(66.4,24.8,13),(67,21,15),
        (67.8,22.3,16),(68,19,14),(69,20,12),
        (70.8,22,10),(71.4,24,12),(72.5,24.8,11),(73.2,24.1,12),
        (74.1,19.9,17),(75,21.3,15),(76.2,18.3,18),(81,16,21),
        (82,18,19),(88,13,16),(93,11,16),(116,21,20),(159,11,18)], 4665, headwall=True)
    ridge(yard, X, 89, [
        (-119,18,18),(-83,33,23),(-59,28,22),(-44,35,28),(-31,26,24),
        (-16,33,27),(1,18,19),(18,27,23),(26,21,20),(42,33,28),
        (62,21,17),(68,27,22),(72,24,19),(74,27,16),(76,28,12),
        (77.2,27.1,13),(79,32.1,13),(80,32.7,13),(81.3,35.5,11),
        (82.55,38.4,12),(83.38,36.7,14),(84.3,33.5,12),(85,31.8,13),(87.8,29.7,12),
        (89,28,13),(91.25,32.1,14),(92.7,30.9,16),(96.4,33.9,22),
        (101,28.5,24),(104,31,23),(107,22,19),(111,18,17),
        (145,26,22),(173,21,22)], 6428, far=True, headwall=True)


def outline(points, pitch):
    """Subdivide the edge of a shelf, keeping its authored changes of strike."""
    result = []
    for a,b in zip(points,points[1:]+points[:1]):
        steps = ceil(hypot(a[0]-b[0], a[2]-b[2])/pitch)
        result.extend(lerp(a,b,j/steps) for j in range(steps))
    return result


def knoll(yard, centre, points, seed, *, pitch=.55, rise=22, shoulder=1, fan=1,
          lean=(-2,1.3), base=-43, blade=False, northern=False):
    """A closed, eroded rock face. The rim floats below the centre and changes
    direction at each joint. Synchronise the fractures in neighbouring ribs by
    carrying the strike and dip of their common bed through the whole cliff.
    """
    cx, top, cz = centre

    def edge(x,y,z,ceiling):
        if not northern:
            return x,min(y,ceiling),z
        # The glacier planed off the south ends of the high blades. Round
        # those ends without letting a spur intrude upon the orchard itself.
        limit = -68 + max(0,-6-y)*.73
        if z>limit:
            z = limit + (z-limit)/(1+z-limit)
        return x,y,z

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
            row.append(edge(q,height,r,-3.13))
        rows.append(row)
    jagged = blade and not northern and cx>0 and cz>-28
    lips = (.94,.806,.66,.48,.315,.168) if jagged else (.89,.68,.39,.18)
    for fraction in lips:
        row = []
        for x,h,z in rows[rise]:
            dx,dz = (x-cx)*fraction, (z-cz)*fraction
            x,z = cx+dx,cz+dz
            rough = .31*noise(x/.86,z/.86,seed+3) + .43*noise(x/2,z/2,seed+4)
            y = mix(top,h, fraction**(.84 if blade else 1.83)) + rough*shoulder*fraction
            if jagged:
                # Break the tops into raked slabs. The shoulders nearest
                # the parapets have lost entire courses on the west side.
                joint = x-.783*z+.194*y
                chute = noise(joint/.79,(z+.13*y)/2.56,seed+5)
                seam = abs(noise((joint+.171*chute)/.371,y/.714,seed+6))-.339
                fracture = (chute+.63*seam)*4*fraction*(1-fraction)
                x += .201*fracture
                z -= .165*fracture
                y += .91*fracture + .123*dx + .196*dz
            row.append(edge(x,y,z,-3.12))
        rows.append(row)
    stone(yard,rows,'headland',wrap=True,lip=northern)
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
        # The watercourses beside the Long Walk. Behind the oratory the
        # ground falls away, leaving only projecting teeth in the mist.
        ((36.57,-4.08,-39.81),4.91,1.41,-.73,7.31,(-1.38,1.36)),
        ((39.98,-6.14,-44.12),3.14,1.58,-.87,6.12,(-.84,.93)),
        ((42.09,-3.57,-45.48),5.48,2.32,-.57,7.64,(1.13,-1.62)),
        ((48.89,-4.46,-47.47),3.89,2.06,-.44,6.92,(1.76,-1.31)),
        ((37.13,-8.13,-57.09),5.16,1.84,-.61,8.93,(-1.83,-2.61)),
        ((30.74,-4.22,-52.48),3.28,1.27,-1.12,7.47,(.12,-2.63)),
        ((21.55,-6.48,-55.93),4.78,1.92,-.88,5.87,(1.51,-.93)),
    ]
    north = [
        # Taller, exposed ribs of limestone carry the wall of the graveyard.
        ((16.27,5.69,-83.58),6.89,3.54,-.54,7.51,(1.97,1.81)),
        ((22.62,8.46,-85.36),4.24,2.37,-.81,5.47,(1.62,1.26)),
        ((28.31,6.57,-82.49),6.92,3.32,-.76,8.79,(2.43,1.07)),
        ((26.85,.56,-79.37),4.11,1.38,-.72,7.84,(1.52,1.79)),
        ((33.86,3.96,-69.98),3.15,1.88,-1.01,6.73,(1.66,1.84)),
        ((37.41,4.62,-68.86),4.03,1.93,-.62,6.68,(2.21,1.64)),
        ((40.82,2.73,-68.32),3.66,1.88,-.39,4.83,(-1.73,1.16)),
        ((44.33,.81,-68.91),4.21,1.41,-.52,6.41,(-1.86,1.28)),
        ((48.76,4.13,-68.72),4.87,2.01,-.67,7.17,(-1.73,1.55)),
        ((53.91,2.38,-69.41),4.18,1.71,-.86,5.73,(-1.45,1.16)),
        ((61.62,4.36,-74.26),4.33,2.24,-.56,6.51,(1.83,2.18)),
        ((66.12,6.14,-77.61),3.86,1.74,-.93,5.58,(1.26,1.84)),
    ]
    for j,(centre,u,v,angle,h,drift) in enumerate(shelves+north):
        high = j >= len(shelves)
        if j in (0,17,28,34,37,44,len(shelves)):
            yard.begin((round(centre[0]),-15,round(centre[2])))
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
        crossing = 15<x<51 and -28<z<15
        pitch = .39 if close else .552 if crossing else .72
        rock = knoll(yard, centre, points, seed, pitch=pitch,
                     rise=18 if close else 13, shoulder=.94 if close else 1.18,
                     fan=2.18, lean=(drift[0]*2.1,drift[1]*2.1), blade=True,
                     northern=high)
        if not high:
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


def cornice(yard, toward, limit, stations, copses, seed, *, far=False, garth=False):
    """A second, lower valley hangs over the first. The cliff breaks over
    a narrow lip and recedes in grazing ground, with steps cut by the ice.
    Winding tree lines grow along the broken contour, rooted in its mesh.
    """
    across = cross(Y,toward)
    start, stop = stations[0][0], stations[-1][0]
    pieces = ceil((stop-start)/75)
    pitch = (1.17 if far else .679)*(1.55 if yard.draft else 1)
    per = ceil((stop-start)/(pieces*pitch))
    count = per*pieces
    rise = ((7,11) if far else (9,15))[not yard.draft]
    bank = (.71,1.91,3.61,5.97,8.66,11.87,15.1,18.3,21.1,24)
    rows = [[] for _ in range(rise + 1 + len(bank))]
    for j in range(count+1):
        s = mix(start,stop,j/count)
        k = min(len(stations)-2,bisect_right(stations,(s,100,100))-1)
        a,b = stations[k:k+2]
        t = (s-a[0])/(b[0]-a[0])
        foot = 1.75*noise(s/7.6,0,seed)
        lip = .87*noise(s/2.63,0,seed+1) + .41*noise(s/.91,0,seed+2)
        d0 = mix(a[2],b[2],t) + foot + lip
        h0 = mix(a[1],b[1],t) + .83*foot - .61*lip + .74*noise(s/2.7,0,seed+3)
        retreat = 1 + .21*noise(s/6,0,seed+4)
        for i,row in enumerate(rows):
            if i <= rise:
                fall = (1-i/rise)**1.42
                y = mix(h0,-39,fall)
                # Inverting the dip on the glacial face makes long
                # near-vertical clefts crossed by shallower bedding.
                shear = s + .238*(h0-y) + .81*noise(s/9,y/16,seed+5)
                cut = noise(shear/4.64,y/8.7,seed+6)
                rib = abs(noise((shear+.76*cut)/2.92,y/8.4,seed+7))
                bed = noise((s-.12*y)/4.21,(y+.37*s)/1.44,seed+8)
                spall = noise(shear*1.27,(y+.37*s)/.69,seed+9)
                fault = 2.83*cut + 4.65*(rib-.39) - 2.08*bed + .831*spall
                d = d0 - 10.1*fall**.92 + min(1,.247+5.73*fall)*fault
                y += min(1,.34+3*fall)*(.41*bed+.265*spall)
                nearest = limit + 1.94*abs(cut+.63*bed-.32*spall)
                d = max(d,nearest-max(0,-6-y)*.78)
                edge = d
            else:
                back = bank[i-rise-1]
                d = edge + back*(1 + (retreat-1)*min(1,back/7))
                step = noise((s+back*.67)/4.21,back/4,seed+10)
                y = (h0 + 2.6*step*min(1,back/5) + .58*noise(s*.63,d*.76,seed+11)
                     + min(1.47,.317*back) - max(0,back-9)**1.65*.51)
            if garth and i >= rise:
                # Levelled bedrock carries the burial ground. Preserve a
                # jagged edge of natural stone outside its retaining wall.
                f = min(1,(s-30)/5,(57-s)/4,(d-68.1)/3,(88-d)/4)
                y = mix(y,6.24+.161*noise(s/2.3,d/2.3,seed+12),max(0,f))
            row.append(add(add(mul(across,s),mul(toward,-d)),(0,y,0)))

    trees = []
    for index,(lo,hi,amount,peak) in enumerate(copses):
        rng = Random(seed*73 + index)
        for j in range(amount):
            # A change in forest density ought not move the land beneath it.
            f = (j+rng.uniform(.068,.932))/amount
            u = (mix(lo,hi,f)-start)/(stop-start)*count
            a = floor(u)
            band = min(5,1+floor(1.17+1.51*sin(f*tau+index)+rng.random()*2.94))
            line = rows[rise+band]
            p = lerp(line[a],line[a+1],u-a)
            h = peak * (.75+.25*sin(f*tau*.5))*rng.uniform(.53,1.14)
            trees.append((a//per,p,h,seed*71+index*100+j))

    for i in range(pieces):
        at = mix(start,stop,(i+.5)/pieces)
        yard.begin(add(mul(across,round(at)),mul(toward,-limit)))
        stone(yard,rows,'hanging valley',lip=True,begin=i*per,end=(i+1)*per,
              across=across,far=far)
        for region,p,h,key in trees:
            if region == i:
                fir(yard,p,h,key,far)


def highlands(yard):
    # The north valley is seen through both open arches behind the ritual.
    # Preserve a trough between the dark wood and the pale teeth above it.
    cornice(yard,Z,85,[
        (-91,4,91),(-71,12,97),(-48,16,100),(-41,15,96),(-30,9,93),
        (-22,12,89),(-4,7,93),(12,3,96),(20,9,97),(26,12,95),(32,11,97),
        (40,8,98),(48,4,95),(53,7,94),(65,12,92),(72,9,94),(86,6,97)],
        [(-67,-48,9,8.4),(-42,-33,6,6),(-25,-16,7,8),(-12,-7,4,5),
         (1,11,6,8.7),(16,25,8,5.6),(26,36,8,5.1),(43,50,5,7.3),
         (52,61,9,6.1),(66,73,4,5.3)], 6234,far=True)
    cornice(yard,Z,67.1,[
        (-81,4,79),(-68,9,73),(-52,8,76),(-46,11,78),(-37,7,77),(-22,5,71),
        (-13,9,70),(-9,7,72),(-3,4,75),(9,2,70),(16,-3,75),(22,-7,77),
        (25,-4,77),(33,0,72),(36,5,69),(42,6,69),(47,5,69),(53,4,70),
        (56,1,70),(63,-3,74),(68,0,72),(75,6,75),(85,2,79)],
        [(-61,-52,6,6.8),(-50,-37,8,7.2),(-25,-19,4,8),(-17,-8,8,9.3),
         (-1,10,9,10.6),(11,18,5,7.3),(25,33,7,8.4),(32,36,4,7.6),
         (53,59,5,8.6),(61,66,4,6.1),(70,78,6,8.3)], 5061,garth=True)
    chapel(yard)
    # East. The wind has scoured the nearest ridge level with the road.
    cornice(yard,mul(X,-1),59.1,[
        (-92,4,68),(-79,7,67),(-70,4,65),(-64,-1,65),(-57,1,64),(-51,4,64),
        (-46,0,67),(-37,-6,72),(-30,2,66),(-20,5,63),(-14,4,64),(-8,1,68),
        (-5,1,68),(5,-1,64),(9,0,65),(16,-4,69),(23,-3,71),(39,2,66),(54,0,68)],
        [(-76,-69,5,6.7),(-62,-54,5,8.8),(-53,-45,6,10.6),(-43,-40,3,7.6),
         (-32,-26,5,9),(-21,-14,5,7.4),(-9,-1,6,8.1),(2,9,6,7.3),
         (18,26,6,9.7),(31,39,5,7.1)], 4312)
    # South. Let the moat remain open behind the return stair.
    cornice(yard,mul(Z,-1),31.1,[
        (-86,-5,50),(-68,-1,45),(-61,2,39),(-50,0,40),(-42,-5,42),
        (-37,-2,40),(-30,1,42),(-21,-2,46),(-16,0,47),(-12,-2,46),
        (-8,-5,47),(2,-9,48),(10,-2,45),(14,0,45),(19,-1,44),(23,-4,45),
        (34,3,42),(43,4,43),(48,-2,49),(72,6,46),(83,2,44)],
        [(-71,-60,7,8),(-59,-51,6,7.8),(-49,-43,5,8.1),(-36,-27,8,9.7),
         (-19,-15,4,8.2),(-14,-10,3,6.9),(8,15,4,5.8),(19,23,3,7),
         (28,43,9,7.9),(45,51,4,6.8)], 1773)
    cornice(yard,X,59.1,[
        (-70,2,66),(-42,6,68),(-30,3,65),(-18,1,64),(-6,-3,66),(5,0,65),
        (16,6,69),(21,7,66),(31,5,67),(37,9,65),(41,7,67),(56,12,69),(61,8,64),
        (67,5,62.4),(79,3,63),(88,0,68)],
        [(-41,-29,7,7.5),(-28,-20,4,8),(-11,-1,8,8.3),(7,18,6,8.9),
         (20,27,6,8.8),(32,41,7,9.3),(47,57,6,6.1),(67,77,5,7.4)], 2854)


def haze():
    """Local scattering between the nearer cliffs and the two crossings."""
    from authoring.architecture.project import mist_volumes
    return mist_volumes([
        # Daylight in the gap between the south arcade and the return walk.
        dict(id=8094,at=(30.741,10.783,-14.737),size=(22.914,5.884,2.986),
             colour=(.765,.814,.936),density=.374,radiance=.774),
        dict(id=8095,at=(17.034,6.476,-2.605),size=(13.104,11.8,15.3),
             colour=(.704,.783,.897),density=.055,radiance=.703),
        dict(id=8096,at=(36.81,.427,-24.217),size=(18.4,9.48,21),
             colour=(.684,.757,.922),density=.098,radiance=.45),
        dict(id=8097,at=(19.46,-1.422,-4.862),size=(11.2,4.243,12.9),
             colour=(.718,.787,.913),density=.084,radiance=.526),
    ])


def cliffs(out: Path, draft: bool) -> str:
    from .gorge import abutment

    where = out / 'cliffs'
    where.mkdir(parents=True, exist_ok=True)
    yard = Geology(where, draft)
    ranges(yard)
    foundation(yard)
    highlands(yard)
    abutment(yard)
    rows = yard.mounts()
    subprocess.run(['node', Path(__file__).with_name('bast.mjs'), where,
                    'draft' if draft else 'full', *sorted(yard.want)], check=True)
    return rows
