"""A glacial bowl, hanging forest and upper cableway for the station yard.

All three editions share a survey. The amount of carving, branches and
pigment varies, but the centres and fixed boxes stay at the same marks.
"""
import json
from math import cos, hypot, radians, sin, tau
from pathlib import Path
from random import Random
import struct
import zlib

SEED = 51028
STYLES = ("stylised", "semi-realistic", "realistic")
LAKE = -16


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def unit(v):
    length = hypot(*v)
    return tuple(x/length for x in v)


def normal(a, b, c):
    x, y, z = sub(b, a)
    i, j, k = sub(c, a)
    return unit((y*k-z*j, z*i-x*k, x*j-y*i))


def vec(v):
    return " ".join(f"{n:.9g}" for n in v)


def png(path, size, rows):
    def chunk(tag, data):
        return struct.pack(">I", len(data))+tag+data+struct.pack(">I", zlib.crc32(tag+data))
    scan = b"".join(b"\0"+row for row in rows)
    assert len(scan) == (3*size+1)*size
    header = struct.pack(">2I5B", size, size, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR", header)
                     +chunk(b"IDAT", zlib.compress(scan))+chunk(b"IEND", b""))


# Read across a row for the three editions, darkest to lightest within an ink.
INKS = {
    "snow": ("62a3c4 94ceda fff0cd fffce3", "7a94b4 b3c9cf f3dfbb fff6dc", "7691b4 afc6d6 e3e7e5 fff9ed"),
    "rock": ("254674 395c80 5587ad 88b8c5", "344460 525970 8597a8 bba78b", "303240 535360 706d6d b1a89b"),
    "ice":  ("6da6c3 94ceda ebf5e1", "798ca5 9fb8c4 dbcdb7", "74869e a3b8c4 d8dcda"),
    "wood": ("16394a 185365 317888 46a1aa", "21363a 2d474b 3f6466 6f8584", "222e2b 324440 46594c 677454"),
    "fir":  ("0c283f 153748 155268 227479", "162431 25363b 2c4844 437459", "162322 263735 3a503e 55664c"),
    "gold": ("153748 195665 206074 328783", "8a4523 b36529 e8ad58 ffd879", "4b3924 76603a a78346 d4a960"),
    "bank": ("1e3c56 2c5371 417698 5aa0ac", "372c32 534441 7b6250 988767", "282527 403d3a 656058 8d856f"),
    "lake": ("288592 36a5af 69c5c6 caedda", "356c7d 4a9095 7aa7a2 f3e8c8", "23515c 356f79 528a96 b5c6bc"),
    "car":  ("0d2332 184962 76bcca f02f21 ffb537 fff1cf", "19272e 305162 9badad c63b22 e8ad58 f2e4bf",
             "1e2426 22525a 89a2ad bf2819 c89148 e6d5af"),
}


class Survey:
    def __init__(self, path, style):
        self.dir = path
        self.mode = STYLES.index(style)
        self.faces = []
        self.lines = []
        self.body = 5000
        self.inks = {}
        self.paint()

    def paint(self):
        # Horizontal strokes break up the gouache. In the closer study, cut
        # fine oblique seams in the stone. No strokes cross a swatch edge.
        rng = Random(SEED)
        side = (24, 32, 40)[self.mode]
        size = side*8
        paint = [bytearray(3*size) for _ in range(size)]
        relief = [bytearray((128, 128, 255)*size) for _ in range(size)]
        finish = [bytearray((0, 232, 0)*size) for _ in range(size)]
        for kind, choices in INKS.items():
            for tone, colour in enumerate(choices[self.mode].split()):
                slot = len(self.inks)
                self.inks[kind, tone] = (slot%8, slot//8)
                x, y = (slot%8)*side, (slot//8)*side
                ink = bytes.fromhex(colour)
                gloss = (90 if tone in (1, 2) else 141) if kind == "car" else 230
                for j in range(y, y+side):
                    paint[j][x*3:(x+side)*3] = ink*side
                    finish[j][x*3:(x+side)*3] = bytes((0, gloss, 0))*side
                if kind == "car" and tone == 1:
                    # Pale sky glints across the upper half of the glass.
                    for j in range(side):
                        for k in range(side):
                            if .04 < (k+.31*j)/side % 1 < .17:
                                a = 3*(x+k)
                                paint[y+j][a:a+3] = bytes.fromhex("60929e")
                if self.mode == 0 or kind == "car":
                    continue
                granite = kind in ("rock", "bank")
                for _ in range(110 if self.mode == 1 else 300):
                    u, v = rng.randrange(side), rng.randrange(side)
                    light = rng.gauss(0, 17 if granite else 8)
                    mark = bytes(min(255, max(0, round(c+light))) for c in ink)
                    length = rng.randrange(3, 19) if self.mode == 1 else rng.randrange(1, 11)
                    width = rng.randrange(1, 4) if self.mode == 1 else 1
                    pitch = rng.uniform(-.45, -.18) if granite else rng.uniform(-.1, .1)
                    cut = rng.randint(-42, 42) if granite and self.mode == 2 else 0
                    for k in range(min(side-u, length)):
                        for t in range(width):
                            row = (v+round(pitch*k)+t) % side
                            a = 3*(x+u+k)
                            paint[y+row][a:a+3] = mark
                            if cut:
                                relief[y+row][a:a+3] = bytes((128+cut//3, 128+cut, 246))
        png(self.dir/"pigments.png", size, paint)
        png(self.dir/"relief.png", size, relief)
        png(self.dir/"finish.png", size, finish)

    def face(self, points, kind, tone, n=None):
        x, y = self.inks[kind, tone]
        uv = [((x+u)/8, (y+v)/8) for u, v in ((.09, .09), (.09, .91), (.91, .91), (.91, .09))]
        for i in range(2, len(points)):
            order = (0, i-1, i)
            norm = n or normal(*(points[j] for j in order))
            for j in order:
                self.faces.append((points[j], norm, uv[j]))

    def save(self, name, centre, box, description):
        # Use fixed small survey boxes beyond the playing surface. An automatic
        # bounding box around a curved range would span the valley itself.
        count = len(self.faces)
        assert 0 < count <= 60000, (name, count)
        assert any(abs(c)-s/2 > limit for c, s, limit in zip(centre, box, (10, 5, 8)))
        buf = b"".join(struct.pack("<8f", *sub(p, centre), *n, *uv) for p, n, uv in self.faces)
        bounds = list(zip(*(sub(p, centre) for p, _, _ in self.faces)))
        assert all(max(v)-min(v) <= 100 for v in bounds), name
        attrs = [dict(bufferView=0, byteOffset=offset, componentType=5126, count=count, type=kind)
                 for offset, kind in ((0, "VEC3"), (12, "VEC3"), (24, "VEC2"))]
        attrs[0].update(min=list(map(min, bounds)), max=list(map(max, bounds)))
        mesh = dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), material=0)
        gltf = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)],
                    buffers=[dict(uri=name+".bin", byteLength=len(buf))],
                    bufferViews=[dict(buffer=0, byteLength=len(buf), byteStride=32)], accessors=attrs,
                    meshes=[dict(primitives=[mesh])], textures=[dict(source=i, sampler=0) for i in range(3)],
                    samplers=[dict(minFilter=9729)], images=[dict(uri=t+".png") for t in ("pigments", "relief", "finish")],
                    materials=[dict(normalTexture=dict(index=1), pbrMetallicRoughness=dict(
                        baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2)))])
        (self.dir/(name+".bin")).write_bytes(buf)
        (self.dir/(name+".gltf")).write_text(json.dumps(gltf, indent=2)+"\n")
        (self.dir/(name+".recipe")).write_text(
            f"provider fixture\nprompt {STYLES[self.mode]} {description}\nseed {SEED}\n"
            f"scale 1\ntriangles {count//3}\ncost 0\n")
        i = self.body
        self.lines.extend(["", f"{i}.body static", f"{i}.position {vec(centre)}",
                           f"{i}.shape box {vec(box)}", f"{i}.model alps/{name}.gltf"])
        self.body += 1
        self.faces.clear()


def pine(w, rng, root, h, distant=False):
    """Anchor a trunk in a vertex of the slope. Each near bough has a fold."""
    x, y, z = root
    lean = rng.uniform(-.041, .041)
    shade = rng.choice((0, 1, 1, 2))
    ink = "gold" if rng.random() < (.05, .32, .14)[w.mode] else ("wood" if distant else "fir")
    phase = rng.random()*tau
    if distant or w.mode == 0:
        levels = 3 if distant else 5
        sides = 3 if distant else 7
        r = rng.uniform(.14, .2)*h
        prev = None
        # A visible trunk and a flared skirt between each pair of tiers.
        bands = [(.15, .16)]
        for i in range(levels):
            height, width = .13+.77*i/levels, 1-.85*i/levels
            bands.append((height, width))
            if i < levels-1:
                bands.append((height+.91/levels, .39*width))
        for k, (lift, scale) in enumerate(bands):
            dy = h*lift
            ring = [(x+lean*dy+scale*r*cos(phase+i*tau/sides), y+dy+rng.uniform(-.08, .08)*scale*r,
                     z+scale*r*sin(phase+i*tau/sides)) for i in range(sides)]
            for i in range(sides):
                if prev:
                    w.face((prev[i-1], ring[i-1], ring[i], prev[i]), ink, shade+int(k%2 == 0))
                else:
                    w.face((root, ring[i-1], ring[i]), "bank", 0)
            prev = ring
        for i in range(sides):
            w.face((ring[i-1], (x+h*lean, y+h, z), ring[i]), ink, shade+1)
        return

    levels = 14 if w.mode == 1 else 17
    sides = 7
    prev = None
    for level in range(levels+1):
        u = level/levels
        dy = h*(.12+.85*u)
        width = h*(.012-.01*u)
        stem = [(x+dy*lean+width*cos(tau*i/sides), y+dy, z+width*sin(tau*i/sides)) for i in range(sides)]
        for i in range(sides):
            if prev:
                w.face((prev[i-1], stem[i-1], stem[i], prev[i]), "bank", 0)
            else:
                w.face((root, stem[i-1], stem[i]), "bank", 0)
            if rng.random() < .13:
                continue
            phi = phase+tau*i/sides+1.89*level+rng.uniform(-.24, .24)
            r = h*(.21*(1-u)**.81+.017)*rng.uniform(.7, 1.18)

            def blade(d, offset, rise):
                return (x+dy*lean+r*(d*cos(phi)-offset*sin(phi)), y+dy+r*rise,
                        z+r*(d*sin(phi)+offset*cos(phi)))

            drop = rng.uniform(.14, .57)-.28*u
            half = blade(.58, 0, -.54*drop+.06)
            tip = blade(1, 0, -drop+.05)
            tone = min(3, shade+int(u > .55)+rng.choice((0, 0, 1)))
            for sign in (-1, 1):
                edge = blade(.7, sign*.35, -drop-.2)
                sprays = [(stem[i], half, edge), (half, tip, edge)]
                if w.mode == 2:
                    for at in (.45, .73, .98):
                        sprays.append((half, blade(at, .32*sign, -drop-.04),
                                       blade(at+.18, sign*(1.15-at)*.72, -drop-rng.uniform(.25, .48))))
                for tri in sprays:
                    face = tri if sign < 0 else tri[::-1]
                    w.face(face, ink, tone)
                    w.face(face[::-1], ink, max(0, tone-1))
        prev = stem


# Bearing clockwise from -Z and metres of rise per hundred metres of range.
# The great tooth has a narrow, sloping summit above a much broader shoulder.
CREST = [
    (-180, 20), (-172, 31), (-166, 29), (-163, 33), (-154, 19), (-148, 18),
    (-142, 25), (-136, 17), (-121, 30), (-118, 28), (-110, 39), (-105, 34),
    (-91, 24), (-87, 30), (-81, 26), (-74, 35), (-64, 18), (-60, 25),
    (-57, 22), (-52, 33), (-50, 32), (-44, 21), (-39, 25), (-36, 31),
    (-34, 30), (-32, 35), (-29, 46), (-27, 45), (-24, 35), (-22, 33),
    (-21, 34), (-17, 26), (-14, 29), (-12, 35), (-9, 29), (-7, 30),
    (-4, 23), (2, 17), (8, 24), (11, 29), (14, 27), (19, 38), (23, 31),
    (26, 34), (32, 22), (40, 26), (43, 21), (48, 34), (52, 31), (59, 39),
    (62, 37), (66, 43), (70, 38), (73, 40), (78, 23), (89, 15), (99, 22),
    (104, 20), (113, 31),
    (121, 25), (128, 27), (136, 22), (140, 27), (146, 37), (149, 36),
    (154, 30), (159, 32), (168, 15), (172, 17), (180, 20)
]


def skyline(angle):
    for (a, y), (b, h) in zip(CREST, CREST[1:]):
        if angle <= b:
            return y+(angle-a)*(h-y)/(b-a)
    return CREST[-1][1]


def polar(a, r, h):
    return r*sin(a), h, -r*cos(a)


def ridge(w, layer, radius, depth, sections, samples, rows):
    """Cut winding gullies from the ridge to the lake, sharing sector edges."""
    columns = []
    width = sections*samples
    rng = Random(SEED+width)
    for i in range(width):
        a = radians(i*360/width-180)
        if layer == "summit":
            height = skyline(i*360/width-180)
        elif layer == "divide":
            height = 22+5*sin(7*a)+3.5*sin(16*a)+2*sin(31*a)
        else:
            height = .7+5*cos(6*a)+5*sin(9*a)+2.5*sin(21*a)
        height += (.2, .75, 1.)[w.mode]*(1.1*sin(103*a)+.46*cos(291*a))
        col = []
        for j in range(rows+1):
            t = j/rows
            # Sweep the spurs off to one side of their summits. Erosion
            # splits the lower half of each one into diverging channels.
            drift = t*(.135*sin(4*a+.2)+.032*sin(9*a))-.26*t*(1-t)
            v = a+drift*(1 if layer == "summit" else .15)
            gully = a+.23*t*(1-.48*t)+.055*t*sin(11*a+4*t)
            spine = sin(17*gully)+.6*sin(37*gully+2*t)+.29*cos(95*gully-5*t)
            rough = (.07, .27, .37)[w.mode]
            fissure = rough*(sin(163*gully-7*t)+.53*cos(239*gully+13*t)+rng.uniform(-.64, .64))
            r = radius-depth*t-(spine+fissure+.27*cos(19*t-29*a))*depth*.14
            weather = rough*(sin(41*a+17*t)+rng.uniform(-1.6, 1.6))
            y = (1.35+.01*r*height)*(1-t)+(LAKE-2)*t+weather
            col.append((polar(v, r, y), spine, height))
        columns.append(col)
    columns.append(columns[0])

    for section in range(sections):
        rng = Random(SEED+radius+section)
        for i in range(section*samples, (section+1)*samples):
            for j in range(rows):
                a, b = columns[i][j:j+2]
                d, c = columns[i+1][j:j+2]
                for tri in ((a, b, d), (d, b, c)):
                    pts = [v[0] for v in tri]
                    x, y, z = pts[0]
                    nx, ny, nz = n = normal(*pts)
                    sun = .67*nx+.61*ny+.35*nz
                    tone = min(3, max(0, int(1.0+2.25*sun)))
                    if layer == "divide":
                        ink = "ice"
                        tone = min(2, tone)
                    elif layer == "summit":
                        # Leeward couloirs keep ice well below the snow line.
                        limit = 19.8+1.8*sin(x*.59)+1.7*sin(z*.83)+3.6*tri[0][1]
                        cap = y+8.9*ny > limit or (j == 0 and a[2] > 28)
                        ink = "snow" if cap else "rock"
                    else:
                        ink = "wood" if j < rows*.58 else "bank"
                    # Sky fill on the two far ranges. Keep the crease of the
                    # actual surface and a sharp change of ink on the arêtes.
                    fill = .88 if layer == "divide" else (.79, .46, .22)[w.mode]
                    soft = unit(((1-fill)*nx-fill*x/radius, (1-fill)*ny+.67*fill,
                                 (1-fill)*nz-fill*z/radius))
                    if sum(k*l for k, l in zip(n, soft)) > .32:
                        n = soft
                    w.face(pts, ink, tone, n)
                if layer == "forest" and j < 3 and rng.random() < (.93, .71, .35)[j]:
                    pine(w, rng, a[0], rng.uniform(.84, 2.3), distant=True)
        origin = polar(radians((section+.5)*360/sections-180), radius, 0)
        w.save(f"{layer}-{section}", origin, (1, 1, 1), f"{layer} of the glacial cirque")


def headland(w, index, x, y, z, width, height):
    """Three spruces on a rock lip that flares out below the platform."""
    rng = Random(SEED+index)
    n = (8, 14, 21)[w.mode]
    rings = []
    crown = x, y, z
    for depth, radius in ((.42, .55), (1.34, .83), (2.9, .93), (6.6, 1.17), (y-LAKE+2, 1.67)):
        ring = []
        for j in range(n):
            angle = tau*j/n
            r = width*radius*(.9+.08*cos(4*angle)+rng.uniform(-.08, .08))
            ring.append((x+r*cos(angle), y-depth+rng.uniform(-.32, .32), z+.81*r*sin(angle)))
        for i in range(n):
            if not rings:
                w.face((crown, ring[i], ring[i-1]), "wood", rng.choice((1, 2, 3)))
            else:
                prev = rings[-1]
                for tri in ((prev[i-1], prev[i], ring[i]), (ring[i], ring[i-1], prev[i-1])):
                    w.face(tri, "bank", rng.choice((0, 1, 1, 2, 3)))
        rings.append(ring)
    pine(w, rng, crown, height)
    pine(w, rng, rings[0][0], height*.62)
    pine(w, rng, rings[0][n//2], height*.75)
    w.save(f"spur-{index}", crown, (1, 2, 1), "spruces above the meltwater")


def lake(w):
    # Narrow horizontal chips of reflection between the wooded spurs.
    rng = Random(SEED)
    for j in range(82):
        row = []
        for i in range(25):
            row.append(((i-12)*4, LAKE+(.014 if i%2 else 0)*sin(2.4*j), j-41))
        if j:
            for i in range(24):
                tone = rng.choice((0, 1, 1, 1, 1, 2))
                w.face((prev[i], row[i], row[i+1], prev[i+1]), "lake", tone)
        prev = row
    w.save("lake", (0, LAKE, 0), (96, .02, 81), "green meltwater far below the yard")


def cable(x):
    return x, 12.35+.099*x+.00077*x*x, -25-.14*x


def wire(w, span, start, end, lift, r):
    prev = None
    for i in range(25):
        x, y, z = cable(start+(end-start)*i/24)
        ring = [(x, y+lift+r*cos(tau*j/6), z+r*sin(tau*j/6)) for j in range(6)]
        if prev:
            for j in range(6):
                w.face((prev[j-1], prev[j], ring[j], ring[j-1]), "car", 0)
        prev = ring
    x, y, z = cable(.5*(start+end))
    w.save(f"line-{span}", (x, y+lift, z), (1, .1, .1), "catenary above the crossing")


def gondola(w):
    """A red eight-seat cabin with ribbon windows and a riveted suspension."""
    for k, (lift, r) in enumerate(((0, .051), (.28, .029))):
        for j, (a, b) in enumerate(((-83, 0), (0, 83))):
            wire(w, 2*k+j, a, b, lift, r)
    x, y, z = hook = cable(6.6)

    def point(dx, h, dz):
        return x+dx+.14*dz, y+h, z+dz-.14*dx

    # Start on the near face. The narrow intervals are brass mullions.
    half = [(a, .96) for a in (1.37, 1.27, .49, .405, -.405, -.49, -1.27, -1.37)]
    half += [(-1.51, .84), (-1.51, .73), (-1.51, .04), (-1.51, -.04),
             (-1.51, -.73), (-1.51, -.84)]
    rim = half+[(-a, -b) for a, b in half]
    rings = []
    for h, scale, tone in [
        (-3.82, .79, 0), (-3.72, .9, 0), (-3.62, .92, 3), (-3.54, .93, 4),
        (-3.09, 1, 3), (-3.0, 1, 5), (-2.91, 1, 3), (-2.83, .98, 0),
        (-2.06, .98, 1), (-1.89, .98, 2), (-1.80, 1, 5),
        (-1.72, 1.04, 0), (-1.59, 1.04, 3), (-1.49, .91, 5)
    ]:
        ring = [point(a*scale, h, b*scale) for a, b in rim]
        for j in range(len(rim)):
            if not rings:
                w.face((point(0, h, 0), ring[j-1], ring[j]), "car", 0)
            else:
                paint = tone
                if tone in (1, 2) and j % len(half) not in (2, 4, 6, 10, 12):
                    paint = 5
                w.face((rings[-1][j-1], ring[j-1], ring[j], rings[-1][j]), "car", paint)
        rings.append(ring)
    hub = point(0, -1.41, 0)
    for j in range(len(rim)):
        w.face((hub, ring[j], ring[j-1]), "car", 0)
    prev = None
    for h, dx, dz, tone in ((-1.46, .74, .3, 0), (-1.27, .71, .3, 0), (-.8, .14, .11, 0),
                            (-.19, .14, .11, 0), (-.15, .81, .14, 0), (.04, .81, .14, 0),
                            (.13, .68, .14, 4)):
        ring = [point(a, h+.11*a, b) for a, b in ((dx, dz), (-dx, dz), (-dx, -dz), (dx, -dz))]
        for i in range(4):
            if not prev:
                w.face((hub, ring[i-1], ring[i]), "car", tone)
            else:
                w.face((prev[i-1], ring[i-1], ring[i], prev[i]), "car", tone)
        prev = ring
    w.face(ring[::-1], "car", 0)
    # Three bronze rollers in the rocker frame. The yoke for each wheel
    # runs to a top corner of the hanger, sharing a vertex with it.
    for offset in (-.48, 0, .48):
        ax = offset
        ay = .12+.11*ax
        hub = point(ax, ay, .175)
        edge = [point(ax+.132*cos(j*tau/12), ay+.132*sin(j*tau/12), .17) for j in range(12)]
        rim = [point(ax+.075*cos(j*tau/12), ay+.075*sin(j*tau/12), .18) for j in range(12)]
        for i in range(12):
            w.face((edge[i-1], edge[i], rim[i], rim[i-1]), "car", 0)
            w.face((hub, rim[i-1], rim[i]), "car", 4)
        w.face((edge[6], ring[1 if ax < 0 else 0], edge[0]), "car", 0)
    w.save("cabin", hook, (.5, .5, .5), "high cable car with panoramic windows")


def landscape(out: Path, style: str) -> list[str]:
    path = out/"alps"
    path.mkdir(parents=True, exist_ok=True)
    w = Survey(path, style)
    ridge(w, "divide", 94, 10, 8, (22, 38, 48)[w.mode], 5)
    ridge(w, "summit", 63, 18, 6, (46, 99, 161)[w.mode], (9, 15, 23)[w.mode])
    ridge(w, "forest", 38, 12, 6, (54, 60, 68)[w.mode], 7)
    lake(w)
    for i, site in enumerate(((-13, -2.6, -13, 4.3, 9.1), (12, -3.2, -13, 4.3, 9.3),
                              (-17, -4.1, 1, 5.7, 7.9), (15, -3.5, 1, 4.8, 6.8),
                              (-13, -2.8, 12, 4.9, 8.2), (11.8, -3.4, 14, 4.7, 10.1))):
        headland(w, i, *site)
    gondola(w)
    return w.lines
