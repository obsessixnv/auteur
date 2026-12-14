"""The high pass and lake behind the regatta. All dimensions in metres."""
import json
from math import cos, sin, tau, hypot, sqrt, exp
from pathlib import Path
from random import Random
import struct
import zlib

SEED = 51403
LAKE = -21


def mix(a, b, t):
    t = min(1., max(t, 0.))
    return tuple(round(x+(y-x)*t) for x, y in zip(rgb(a), rgb(b)))


def rgb(c):
    return bytes.fromhex(c) if isinstance(c, str) else c


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def normal(a, b, c):
    x, y, z = sub(b, a)
    i, j, k = sub(c, a)
    n = (y*k-z*j, z*i-x*k, x*j-y*i)
    d = hypot(*n)
    return tuple(v/d for v in n)


def paint(path, width, height, rows):
    def chunk(tag, data):
        return struct.pack('>I', len(data))+tag+data+struct.pack('>I', zlib.crc32(tag+data))
    raw = b''.join(b'\0'+bytes(row) for row in rows)
    assert len(raw) == height*(1+3*width)
    data = b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', struct.pack('>2I5B', width, height, 8, 2, 0, 0, 0))
    path.write_bytes(data+chunk(b'IDAT', zlib.compress(raw, 6))+chunk(b'IEND', b''))


def vector(a):
    return ' '.join(f'{v:.9g}' for v in a)


class Landscape:
    """One indexed palette, one static body for each connected surface."""

    def __init__(self, models):
        self.models = models
        self.inks = {}
        self.lines = []
        self.faces = []
        self.count = 0
        self.triangles = 0

    def face(self, points, ink=None, uv=None, n=None):
        if uv is None:
            slot = self.inks.setdefault(bytes(rgb(ink)), len(self.inks))
            assert slot < 4096
            uv = [((slot%64+u)/64, (slot//64+v)/64)
                  for u, v in ((.35, .35), (.65, .35), (.65, .65), (.35, .65))]
        n = n or normal(*points[:3])
        for i in range(2, len(points)):
            for j in (0, i-1, i):
                self.faces.append((points[j], n, uv[j]))

    def save(self, name, description, texture='pigments'):
        name = 'alps-'+name
        axes = list(zip(*(p for p, _, _ in self.faces)))
        lo, hi = tuple(map(min, axes)), tuple(map(max, axes))
        origin = tuple((x+y)/2 for x, y in zip(lo, hi))
        span = tuple(max(.02, d) for d in sub(hi, lo))
        assert max(span) < 100 and len(self.faces) <= 60000, (name, span, len(self.faces))
        assert hi[2] <= -94 or hi[1] < -15, (name, hi)
        buf = b''.join(struct.pack('<8f', *sub(p, origin), *n, *uv) for p, n, uv in self.faces)
        accessors = [dict(bufferView=0, byteOffset=k, componentType=5126,
                          count=len(self.faces), type=t)
                     for k, t in ((0, 'VEC3'), (12, 'VEC3'), (24, 'VEC2'))]
        accessors[0].update(min=sub(lo, origin), max=sub(hi, origin))
        gltf = dict(asset=dict(version='2.0'), scene=0, nodes=[dict(mesh=0)], scenes=[dict(nodes=[0])],
                    buffers=[dict(uri=name+'.bin', byteLength=len(buf))],
                    bufferViews=[dict(buffer=0, byteLength=len(buf), byteStride=32)], accessors=accessors,
                    meshes=[dict(primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), material=0)])],
                    samplers=[dict(minFilter=9729)], textures=[dict(source=i, sampler=0) for i in range(3)],
                    images=[dict(uri='alps-'+t+'.png') for t in (texture, 'normal', 'matte')],
                    materials=[dict(normalTexture=dict(index=1), pbrMetallicRoughness=dict(
                        baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2)))])
        (self.models/(name+'.bin')).write_bytes(buf)
        (self.models/(name+'.gltf')).write_text(json.dumps(gltf, indent=2)+'\n')
        triangles = len(self.faces)//3
        (self.models/(name+'.recipe')).write_text(
            f'provider fixture\nprompt Regatta, {description}\nseed {SEED}\nscale 1\ntriangles {triangles}\ncost 0\n')
        self.count += 1
        self.triangles += triangles
        self.faces.clear()
        i = 10000+self.count
        self.lines.extend(['', f'{i}.body static', f'{i}.position {vector(origin)}',
                           f'{i}.shape box {vector(span)}', f'{i}.model models/{name}.gltf'])

    def finish(self):
        slots = list(self.inks) + [bytes(3)]*(4096-len(self.inks))
        paint(self.models/'alps-pigments.png', 256, 256,
              (b''.join(c*4 for c in slots[j:j+64]) for j in range(0, 4096, 64) for _ in range(4)))
        for key, c in [('normal', (128, 128, 255)), ('matte', (0, 234, 0))]:
            paint(self.models/f'alps-{key}.png', 2, 2, [bytes(c)*2]*2)
        assert self.triangles <= 100000 and self.count < 400
        return self.lines


# Offsets in hundredths of the distance to the pass. Each face below the crest
# has a different depth. Fluting runs from tip to foot of each buttress.
def sample(profile, x):
    for (a, y), (b, h) in zip(profile, profile[1:]):
        if x <= b:
            return y+(h-y)*(x-a)/(b-a)
    return profile[-1][1]


def ridge(w, kind, profile, distance, relief, sections, cols, rows, hues):
    rng = Random(SEED+distance)
    snow, light, shade, mist = hues
    points = []
    for i in range(cols*sections+1):
        u = 150*i/(cols*sections)-75
        crest = sample(profile, u)+.31*sin(u*2.7)+.12*sin(4.5*u)+rng.uniform(-.24, .24)
        column = []
        for j in range(rows+1):
            t = j/rows
            v = u+4.85*t*sin(.13*u+1.6)+.96*t*sin(.34*u+1)+.12*sin(1.7*u+6*t)
            h = crest*(1-t)-29*t+rng.uniform(-.35, .35)*t
            rib = 2.7*sin(u*.34+.58*t)+1.2*sin(u*.76-1.6*t)+.54*sin(1.26*u+1.6*t)
            d = distance-relief*(t+.115*rib+.09*sin(14*t+.4*u)+.035*rng.uniform(-1, 1))
            p = (v*.01*d, 15+h*.01*d, -d)
            column.append((p, h, rib))
        points.append(column)
    for k in range(sections):
        for i in range(k*cols, (k+1)*cols):
            for j in range(rows):
                a, b = points[i][j:j+2]
                d, c = points[i+1][j:j+2]
                for tri in ((a, b, d), (d, b, c)):
                    pts = [x[0] for x in tri]
                    x, _, z = pts[0]
                    height = sum(x[1] for x in tri)/3
                    nx, ny, nz = normal(*pts)
                    sun = .64*nx+.61*ny+.19*nz
                    line = -1+1.35*sin(x*.28)+.9*cos(z*.41)+.65*sin(.45*x)
                    ice = height+2.6*ny+.71*tri[0][2]
                    if snow and ice > line:
                        color = mix('aacbda', snow, round(5*(sun+.25))/5)
                    else:
                        color = mix(shade, light, round(5*(sun+.32))/5)
                    haze = (-height-(2 if snow else 7))/(10 if snow else 16)
                    color = mix(color, mist, round(10*haze)*.095)
                    # Painted reflected light softens the turns at the base.
                    blend = max(.72 if kind == "divide" else .28, min(.97, .35+haze*.78))
                    n = (nx*(1-blend), ny*(1-blend)+.32*blend, nz*(1-blend)+blend)
                    if sum(x*y for x,y in zip(n, (nx, ny, nz))) < .04:
                        n = nx, ny, nz
                    w.face(pts, color, n=tuple(v/hypot(*n) for v in n))
        w.save(f'{kind}-{k}', kind+' of the glacial valley')


def mountains(w):
    ridge(w, 'divide', [(-75, 4), (-61, 8), (-54, 3), (-50, 5), (-46, 3), (-38, 6),
                         (-31, 1), (-22, 6), (-16, 5), (-10, 9), (-4, 4), (0, 5), (7, 2),
                         (14, 8), (17, 7), (22, 12), (31, 3), (36, 5), (45, -1), (58, 8), (75, 1)],
          222, 11, 4, 44, 9, ('ffefde', 'b5d3dc', '9db8d3', 'c5e1e2'))
    ridge(w, 'glacier', [(-75, 8), (-63, -1), (-54, 6), (-51, 5), (-48, 9), (-43, 9.5),
                          (-39, 15), (-37, 14), (-34, 8), (-30, 7), (-25, 0), (-22, 2),
                          (-18, 1), (-12, -6), (-6, -5), (4, 3), (7, 2), (13, -2),
                          (19, -4), (26, 2), (29, 1), (35, 7), (37, 6), (41, 11),
                          (43, 10.5), (48, 2), (50, 4), (56, -2), (65, 3), (75, 6)],
          197, 14, 4, 49, 13, ('fff0ce', '83b5c5', '5075a2', 'cce4de'))
    ridge(w, 'pass', [(-75, 2), (-65, -3), (-60, 1), (-54, -3), (-51, -2), (-42, -8),
                       (-36, -7), (-32, -10), (-26, -8), (-21, -9), (-18, -7), (-7, -13),
                       (2, -15), (10, -12), (15, -13), (28, -6), (37, -8), (46, -13),
                       (58, -4), (64, -6), (68, -2), (75, 2)],
          169, 10, 4, 43, 9, (None, '64a5ad', '35648a', '84bfc7'))


# The sun and the lens-shaped clouds are painted in the same angular grid as
# the pass. Lay down the graduated ground first, then the horizontal strokes.
def sky(w):
    width, height = 2048, 512
    def ix(a):
        return round((a+80)*width/160)

    def iy(b):
        return round((32-b)*height/40)

    def bar(left, right, y, colour):
        if 0 <= y < height:
            lo, hi = max(0, left)*3, min(right, width)*3
            if lo < hi:
                field[y][lo:hi] = bytes(rgb(colour))*((hi-lo)//3)

    field = [bytearray(bytes(mix('3382b3', 'afe3de', (j/height)**.8))*width) for j in range(height)]
    for radius, colour in [(5.9, 'a6dcd7'), (5.36, 'd4ebd0'), (5.12, 'ffdb8d'), (4.72, 'fff3c9')]:
        for j in range(iy(17+radius), iy(17-radius)):
            half = sqrt(max(0, radius**2-(32-40*j/height-17)**2))
            bar(ix(33-half), ix(33+half), j, colour)

    for x, y, size in [(-66, 14.2, 1.15), (-22, 8.4, .59), (4, 5, 1.1),
                       (52, 14.3, .71), (68, 11.5, 1.28)]:
        for xc, r, h in [(-13, 6, 1.2), (-7, 4.8, 2.4), (-2, 5.4, 4.3),
                         (3, 5.7, 2.9), (8, 6, 1.4), (13, 8, .47)]:
            for j in range(iy(y+h*size), iy(y)):
                half = r*sqrt(max(0, 1-((32-40*j/height-y)/(size*h))**2))
                bar(ix(x+(xc-half)*size), ix(x+(xc+half)*size), j, 'fff3d4')
        for dx, dy, length, weight in [(-8, -.51, 23, .3), (16, -.9, 8, .18), (-14, 2.63, 10, .19)]:
            j = iy(y+size*dy)
            for k in range(j, j+max(2, round(weight*size*height/40))):
                bar(ix(x+(dx-length/2)*size), ix(x+(dx+length/2)*size), k, 'ffe9c3')
    paint(w.models/'alps-dawn.png', width, height, field)
    for k in range(5):
        x1 = -75+30*k
        pos = [(x1, -6), (x1+30, -6), (x1+30, 30), (x1, 30)]
        w.face([(x*2.52, 15+y*2.52, -252) for x, y in pos],
               uv=[((x+80)/160, (32-y)/40) for x, y in pos], n=(0, .6, .8))
        w.save(f'sky-{k}', 'daybreak over the pass', 'dawn')


# Centre, distance, radii and height above the waterline.
ISLES = [
    (-67, 117, 34, 15, 11),
    (70, 111, 32, 13, 9.5),
    (17, 127, 10, 4, 2.4),
    (-25, 137, 12, 4, 2),
    (34, 107, 5, 2, 1.1),
]


def water(w):
    # Work in azimuth and inverse distance, so one stroke of sunlight
    # covers roughly the same number of texels near and far.
    rng = Random(SEED)
    width, height = 1536, 512
    def uv(x, d):
        return (.5+x/d/1.6, (1/d-1/185)*90)

    def ix(x, d):
        return round(width*uv(x, d)[0])

    def iy(d):
        return round(height*uv(0, d)[1])

    field = []
    def stroke(y, x, r, color):
        a, b = max(0, x-r), min(width, x+r)
        if b > a:
            field[y][a*3:b*3] = bytes(color)*(b-a)

    for y in range(height):
        t = y/height
        base = mix('84cccb', '1e81a3', t**.86)
        field.append(bytearray(bytes(base)*width))
        for _ in range(24):
            r = rng.randrange(5, 108)
            center = rng.randrange(width)
            ink = mix(base, rng.choice(['ddf4ea', '216279']), rng.random()*.13)
            stroke(y, center, r, ink)
        # Long washes of the sky on the water between the islands.
        for center, amplitude in [(-.12, .8), (.31, 1.3), (.53, .42)]:
            x = round(width*(.5+center/1.6))+rng.randrange(-45, 46)
            r = rng.randrange(26, 127)
            glow = mix(base, 'c3f5e1', rng.uniform(.035, .18)*amplitude)
            stroke(y, x, r, glow)
        for cx, d, rx, rz, h in ISLES:
            # From the crest's mirrored tip to the sunlit shoreline.
            along = (y-iy(d))/(iy(d*36/(36+h+6))-iy(d))
            if -.5 < along < 1:
                reach = (1-max(0, along)**1.5)**.5
                x = ix(cx, d)+rng.randint(-16, 16)
                r = round((ix(rx, d)-width/2)*reach*rng.uniform(.85, 1.07))
                shade = mix('175c78', base, .35+.65*abs(along))
                stroke(y, x, r, shade)
    for _ in range(2400):
        y = rng.randrange(height)
        center = rng.randrange(width)
        r = rng.randrange(2, 30)
        current = field[y][3*center:3*center+3]
        stroke(y, center, r, mix(current, '9fefde', rng.random()*.5))
    for _ in range(470):
        y = rng.randrange(height)
        delta = rng.gauss(0, 76)
        center = round(width*(.5+.33/1.6)+delta)
        r = rng.randrange(2, 32)
        if not (0 <= center < width):
            continue
        current = field[y][3*center:3*center+3]
        glint = mix(current, 'fff3b7', min(1., rng.uniform(.25, 1.6)*exp(-(delta/135)**2)))
        for j in range(y, min(height, y+rng.choice([1, 1, 2, 3]))):
            stroke(j, center, r, glint)
    paint(w.models/'alps-water.png', width, height, field)
    for k in range(4):
        for j in range(42):
            for i in range(10):
                coords = [((k*10+i+a-20)*.037, 68+2.35*(j+b))
                          for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
                w.face([(s*d, LAKE, -d) for s, d in coords],
                       uv=[uv(s*d, d) for s, d in coords])
        w.save(f'lake-{k}', 'lake with morning light on the ripples', 'water')


def pine(w, rng, root, h, distant=False):
    x, y, z = root
    phi = rng.uniform(0, tau)
    color = rng.choice(['3c7885', '306788', '4c8993'] if distant else
                       ['143c53', '205863', '1e4a5e', '34696c', '2b6571'])
    width = rng.uniform(.16, .26)*h
    prev = None
    profiles = [(0.16, 1)] if distant else [(.13, 1), (.43, .47), (.39, .71)]
    for level, scale in profiles:
        ring = [(x+width*scale*cos(phi+i*tau/4), y+h*level, z+width*scale*sin(phi+i*tau/4))
                for i in range(4)]
        for i in range(4):
            if prev:
                w.face([prev[i-1], ring[i-1], ring[i], prev[i]], color)
            else:
                w.face([root, ring[i-1], ring[i]], color)
        prev = ring
    for i in range(4):
        w.face([prev[i-1], (x, y+h, z), prev[i]], color)


def shore(w):
    rng = Random(SEED+2)
    profile = [(-75, -7), (-59, -10), (-50, -9), (-42, -13), (-31, -14), (-24, -18),
               (-10, -16), (4, -20.6), (19, -18), (32, -14), (48, -12), (57, -8), (75, -7)]
    cols = []
    for i in range(217):
        u = 150*i/216-75
        crest = sample(profile, u)+.57*sin(u*.42)+rng.uniform(-.27, .27)
        d = 142+4*cos(u*.16)+2*sin(u*.35)
        row = []
        for j in range(5):
            f = j if j in (0, 4) else j+.47*sin(u*.57+j)+rng.uniform(-.31, .31)
            row.append((u*d*.01, crest-(crest-LAKE+1)*f/4, -d+f*1.6))
        cols.append(row)
    for k in range(3):
        for i in range(k*72, (k+1)*72):
            for j in range(4):
                a, b = cols[i][j:j+2]
                d, c = cols[i+1][j:j+2]
                color = mix('356d80', '68a798', .23*j+.14*sin(i*.238))
                w.face([a, b, d], color)
                w.face([d, b, c], color)
                if j < 3 and a[1] > LAKE+.1 and rng.random() < .76+.21*cos(i*.73+j*1.7):
                    pine(w, rng, a, rng.uniform(.8, 3.65), True)
        w.save(f'woods-{k}', 'distant stand of spruce along the shore')


def island(w, k, island):
    cx, d, rx, rz, height = island
    rng = Random(SEED+10+k)
    rings = []
    count = 64 if k < 2 else 32
    origin = (cx, LAKE+height, -d)
    for r in (.19, .32, .47, .59, .7, .82, .91, .99, 1.1):
        ring = []
        for i in range(count):
            angle = (i+.35*sin(30*r+i*.23))*tau/count
            size = r*(1+.045*cos(6*angle)+.014*sin(9*angle)+rng.uniform(-.018, .018))
            x, z = cx+size*rx*cos(angle), -d+size*rz*sin(angle)
            y = LAKE+height*(1-r*r)+r*rng.uniform(-.24, .24)
            ring.append((x, y, z))
        for i, p in enumerate(ring):
            color = rng.choice(['639c75', '80a66e', '689674', '518b70'])
            if r > .9:
                color = rng.choice(['446874', '648489', '355f70', '698284'])
            if r > 1:
                color = rng.choice(['c3b48f', '96b9a2', '8ca8a3'])
            if rings:
                a, b = rings[-1][i], rings[-1][i-1]
                w.face([a, p, ring[i-1]], color)
                w.face([a, ring[i-1], b], color)
            else:
                w.face([origin, p, ring[i-1]], color)
            x, y, z = p
            if r < .98 and rng.random() < (.61 if k < 2 else .21):
                if (k == 0 and -64 < x < -41 and z > -120) or (k == 1 and 44 < x < 60 and z > -113):
                    if rng.random() < .17:
                        pine(w, rng, p, rng.uniform(.87, 2.45))
                    continue
                pine(w, rng, p, rng.uniform(1.7, 5.3) if k < 2 else rng.uniform(.95, 3.2))
        rings.append(ring)
    w.save(f'island-{k}', 'rocky pine-covered island')


def village(w, k, row):
    # The foundations extend down into the curved hillside. Put the belfry
    # right beside the chapel so their eaves overlap.
    cx, d, rx, rz, height = ISLES[k]
    wall = ['ffedbc', 'f7dca3', 'e4a775', 'eaead7', 'ffc776']
    roofs = ['ca522e', '723951', 'b44937', '32546a', 'd87138']
    for number, (x, z, size, angle, style) in enumerate(row):
        tower = style == -1
        radius = ((x-cx)/rx)**2+((z+d)/rz)**2
        y = LAKE+height*(1-radius)
        def local(a, b, c):
            return (x+size*(a*cos(angle)+c*sin(angle)), y+size*b,
                    z+size*(c*cos(angle)-a*sin(angle)))

        def rim(r, h):
            return [local(a*r, h, c*r) for a, c in ((-1, 1), (1, 1), (1, -1), (-1, -1))]

        top = 2.85 if tower else .73
        for side in range(4):
            def corner(u, v):
                a, b = [(-.5, .5), (.5, .5), (.5, -.5), (-.5, -.5), (-.5, .5)][side:side+2]
                return local(a[0]+u*(b[0]-a[0]), v, a[1]+u*(b[1]-a[1]))

            us = (0, .20, .39, .61, .8, 1) if tower else (0, .14, .29, .43, .58, .71, .86, 1)
            vs = (-1.25, 0, 1.99, 2.20, 2.67, top) if tower else (-1.25, 0, .28, .52, top)
            for i, (a, b) in enumerate(zip(us, us[1:])):
                for j, (low, high) in enumerate(zip(vs, vs[1:])):
                    pigment = 'ffefc2' if tower else wall[style]
                    if not j:
                        pigment = '9c8675' if not tower else 'bea282'
                    elif j == len(vs)-3 and i%2:
                        pigment = '283a4a'
                    elif side == 0 and i == 3 and j == 1:
                        pigment = '5e3a32'
                    elif tower and j == 2:
                        pigment = 'd5754a'
                    w.face([corner(a, low), corner(b, low), corner(b, high), corner(a, high)], pigment)

        eaves = rim(.5, top)
        outside = rim(.59, top-.05)
        for i in range(4):
            w.face([eaves[i-1], outside[i-1], outside[i], eaves[i]], '633f42')
        if tower:
            base = outside
            for r, dh, color in [(.42, .20, '1f4856'), (.29, .41, '337584'),
                                 (.23, .95, '25525c'), (.042, 1.62, '315b67')]:
                line = rim(r, top+dh)
                for i in range(4):
                    w.face([base[i-1], base[i], line[i], line[i-1]], color)
                base = line
            for i in range(4):
                w.face([base[i-1], base[i], local(0, top+1.93, 0)], 'ffc658')
        else:
            apex = [local(0, top+.39, side*.59) for side in (1, -1)]
            for i in (0, 2):
                peak = apex[i//2]
                base = [tuple(a+.2*(b-a) for a, b in zip(q, peak)) for q in outside[i:i+2]]
                w.face([outside[i], outside[i+1], base[1], base[0]], '945237')
                w.face([base[0], base[1], peak], wall[style])
            w.face([outside[1], outside[2], apex[1], apex[0]], roofs[style])
            w.face([outside[3], outside[0], apex[0], apex[1]], roofs[style])
        w.save(f'village-{k}-{number}', 'chapel spire' if tower else 'painted chalet')


def sailboat(w, index, x, d, scale):
    def at(a, b, c=0):
        return (x+a*scale, LAKE+scale*b, -d+scale*c)
    # A bent mainsail, a smaller jib and two long white lines of foam.
    stern, bow, mast = at(-.66, .22), at(.65, .22), at(-.04, .22)
    tip, clew, belly = at(-.04, 1.74), at(-.67, .39), at(-.38, .68, .15)
    w.face([stern, at(-.49, -.04), at(.31, -.04), mast], '8b3933')
    w.face([mast, at(.31, -.04), bow], '8b3933')
    w.face([mast, tip, belly], 'fff1cd')
    w.face([belly, tip, clew], 'fff8df')
    w.face([mast, belly, clew], 'ffc857')
    w.face([mast, at(.58, .34), at(.11, 1.35)], 'fff4d6')
    for s in (-1, 1):
        a = at(.31, -.04)
        b = at(-2, .03, .37*s)
        c = at(-3.4, .03, .84*s)
        w.face([a, b, c] if s > 0 else [a, c, b], 'b6f5eb')
    w.save(f'sail-{index}', 'sloop in the early breeze')


def build(models: Path):
    models.mkdir(exist_ok=True, parents=True)
    w = Landscape(models)
    sky(w)
    mountains(w)
    water(w)
    shore(w)
    for i, isle in enumerate(ISLES):
        island(w, i, isle)
    village(w, 0, [
        (-53.6, -116, 2.34, .24, -1), (-57, -116.3, 4.1, .24, 0),
        (-61.6, -116, 2.6, .54, 2), (-49, -116.8, 3, -.35, 1),
        (-45, -116, 2.4, .21, 4), (-58.5, -112, 3.2, -.24, 4),
        (-54.5, -111.6, 2.8, .03, 1), (-50.8, -111.5, 2.45, .34, 3),
        (-47.6, -111.4, 2.5, .22, 0), (-44, -111, 2.2, -.35, 2),
        (-61.7, -108.6, 3, -.21, 2), (-55.3, -107.6, 2.5, .67, 3),
        (-51.9, -107.6, 2.65, -.36, 0), (-47.6, -107, 2, .81, 1),
    ])
    village(w, 1, [
        (46, -110, 2, .35, 0), (49, -111.3, 2.55, .4, 2),
        (52.5, -111, 2.5, -.2, 0), (56, -112.1, 2.45, -.4, 1),
        (49, -107.3, 2.55, .85, 3), (53, -107, 2.24, .33, 2),
        (56, -105.8, 2.6, -.3, 0), (58, -102.9, 2.11, -.18, 3),
    ])
    for index, boat in enumerate([(-17, 100, 1.62), (-12, 104, 1.05), (7, 96, 1.2), (25, 104, .87)]):
        sailboat(w, index, *boat)
    return w.finish()
