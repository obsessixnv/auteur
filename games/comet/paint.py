"""Draw the rooftop, chef and ingredients from primitives. Python standard library."""
from math import cos, sin, tau, sqrt
from random import Random
from struct import pack
import base64
import json
import zlib


def rgb(code):
    return bytes.fromhex(code)


def blend(a, b, t):
    return bytes(round(x+(y-x)*t) for x, y in zip(rgb(a), rgb(b))).hex()


class Sheet:
    def __init__(self, width, height):
        self.w, self.h = width, height
        self.pix = [[None]*width for _ in range(height)]

    def rect(self, x, y, w, h, c):
        for j in range(max(y, 0), min(y+h, self.h)):
            for i in range(max(x, 0), min(x+w, self.w)):
                self.pix[j][i] = c

    def oval(self, x, y, w, h, c):
        for dy in range(-h, h+1):
            r = round(w*sqrt(1-(dy/h)**2))
            self.rect(x-r, y+dy, 2*r+1, 1, c)

    def line(self, x, y, X, Y, c, r=0):
        n = max(abs(X-x), abs(Y-y), 1)
        for i in range(n+1):
            self.rect(round(x+(X-x)*i/n)-r, round(y+(Y-y)*i/n)-r, 1+2*r, 1+2*r, c)

    def poly(self, c, *p):
        for y in range(min(q[1] for q in p), max(q[1] for q in p)):
            hits = []
            for (x1, y1), (x2, y2) in zip(p, p[1:]+p[:1]):
                if min(y1, y2) <= y < max(y1, y2):
                    hits.append(round(x1+(x2-x1)*(y-y1)/(y2-y1)))
            hits.sort()
            for l, r in zip(hits[::2], hits[1::2]):
                self.rect(l, y, r-l+1, 1, c)

    def glow(self, x, y, r, color, intensity):
        for j in range(max(y-r, 0), min(y+r, self.h)):
            for i in range(max(x-r, 0), min(x+r, self.w)):
                d = ((i-x)**2+(j-y)**2)/r**2
                if d < 1:
                    self.pix[j][i] = blend(self.pix[j][i], color, (1-sqrt(d))**2*intensity)

    def write(self, folder, name, size, pivot, solid=False):
        # Front-facing sheets. Opaque meshes follow the silhouette of the drawings.
        points = {}
        idx = []

        def vertex(x, y):
            return points.setdefault((x, y), len(points))

        def cell(x, y, w, h):
            a, b, c, d = vertex(x, y), vertex(x, y+h), vertex(x+w, y+h), vertex(x+w, y)
            idx.extend([a, b, c, a, c, d])

        if solid:
            cell(0, 0, self.w, self.h)
        else:
            for y, row in enumerate(self.pix):
                for x, c in enumerate(row):
                    if c is not None:
                        cell(x, y, 1, 1)
        attrs = [((x-pivot[0])*size, (pivot[1]-y)*size, 0) for x, y in points]
        uv = [(x/self.w, y/self.h) for x, y in points]
        blob = bytearray()
        access = []
        views = []

        def block(data, unit, kind, count):
            views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(data)))
            blob.extend(data)
            access.append(dict(bufferView=len(views)-1, componentType=unit, count=count, type=kind))
        block(b"".join(pack("<3f", *p) for p in attrs), 5126, "VEC3", len(points))
        access[0].update(min=list(map(min, zip(*attrs))), max=list(map(max, zip(*attrs))))
        block(pack("<3f", 0, 0, 1)*len(points), 5126, "VEC3", len(points))
        block(b"".join(pack("<2f", *p) for p in uv), 5126, "VEC2", len(points))
        block(b"".join(pack("<H", i) for i in idx), 5123, "SCALAR", len(idx))
        data = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)],
             meshes=[dict(primitives=[dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), indices=3, material=0)])],
             buffers=[dict(uri="data:application/octet-stream;base64,"+base64.b64encode(blob).decode(), byteLength=len(blob))],
             accessors=access, bufferViews=views,
             images=[dict(uri=n+".png") for n in (name, "normal", "matte")],
             textures=[dict(source=i, sampler=0) for i in range(3)], samplers=[dict(minFilter=9729, magFilter=9729)],
             materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicRoughnessTexture=dict(index=2)), normalTexture=dict(index=1))])
        (folder/(name+".gltf")).write_text(json.dumps(data, separators=(',', ':'))+"\n")
        (folder/(name+".recipe")).write_text(f"provider fixture\nprompt Comet Cafe {name}\nseed 0\nscale 1\ntriangles {len(idx)//3}\n")
        png(folder, name, self.pix)


def png(folder, name, pix):
    def chunk(t, v):
        return pack(">I", len(v))+t+v+pack(">I", zlib.crc32(t+v))
    raster = b"".join(b"\0"+b"".join(rgb(col or INK) for col in row) for row in pix)
    info = pack(">2I5B", len(pix[0]), len(pix), 8, 2, 0, 0, 0)
    (folder/(name+".png")).write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR", info)+chunk(b"IDAT", zlib.compress(raster))+chunk(b"IEND", b""))


INK = "261733"
TEAL = "40ecd1"
GOLD = "ffb637"
CREAM = "fff4b1"


def roof(folder, distance):
    p = Sheet(640, 360)
    rng = Random(139)
    for y in range(360):
        color = blend("16133d", "483672", min(y/170, 1)) if y < 170 else blend("483672", "f18c87", min((y-170)/144, 1))
        p.rect(0, y, 640, 1, color)
    for _ in range(430):
        x, y = rng.randrange(640), rng.randrange(245)
        p.rect(x, y, 1, 1, rng.choice(["9a88bf", "ffc87f", "989fe0", "6c63ab"]))
        if rng.random() < .08:
            p.line(x-1, y, x+1, y, "fff7c0")
            p.line(x, y-2, x, y+2, "fff7c0")
    # A huge ice-cream planet and a ribbon of golden rings behind the counter.
    cx, cy = 497, 104
    p.glow(cx, cy, 147, "ff6e98", .65)
    for j in range(-61, 62):
        r = round(sqrt(61**2-j*j))
        p.rect(cx-r, cy+j, r*2+1, 1, blend("ffb989", "ba456f", (j+61)/122))
        w = round(r*.67)
        p.rect(cx-r, cy+j, w+1, 1, blend("ffcf8b", "ff6274", (j+61)/122))
        if j in range(-25, -20) or j in range(18, 28) or j in range(9, 12):
            p.rect(cx-r, cy+j, 2*r+1, 1, "ee7a85")
    for dx in range(-101, 102):
        h = sqrt(1-(dx/102)**2)
        for f in (-1, 1):
            if f < 0 and abs(dx) < 61:
                continue
            y = cy+round(20*h*f-dx*.29)
            p.rect(cx+dx, y, 1, round(5*h+1), "ffb579")
            p.rect(cx+dx, y, 1, 1, "ffe5aa")
            p.rect(cx+dx, y+round(10*h), 1, 1, "df7b8b")
    for x, y, r in [(119, 102, 19), (221, 161, 9), (361, 70, 6)]:
        p.oval(x, y, r, r, "9166b1")
        p.oval(x-r//4, y-r//5, round(.78*r), round(.78*r), "c787bd")
    # Atmospheric layers of windows, antennae and towers.
    for i, base in enumerate([190, 223, 246]):
        c = ["60417a", "402d65", "241f4b"][i]
        x = -2
        while x < 640:
            w = rng.randrange(12, 46)
            y = base+rng.randrange(-20, 47)
            p.rect(x, y, w, 131, c)
            p.rect(x+3, y-5, w//2, 5, c)
            if rng.random() < .5:
                p.rect(x+6, y-23, 1, 21, c)
                p.rect(x+6, y-23, 1, 2, "ffa099")
            for j in range(y+5, 275, 7):
                for k in range(x+3, x+w-2, 6):
                    if rng.random() < .44:
                        p.rect(k, j, 3, 3, rng.choice(["ffa463", "e77583", "68cdcc", "a893c2"]))
            x += w+2
    # Countertop, tiled floor, five neon place settings.
    p.rect(0, 276, 640, 84, "211836")
    for j in range(14):
        p.rect(0, 276+j*6, 640, 3, blend("7d4058", "3d203e", j/14))
    for x in range(-140, 801, 44):
        p.line(x, 276, x+round((x-320)*.28), 360, "201832", 1)
    p.rect(0, 275, 640, 2, "ffc27e")
    for x in range(124, 518, 98):
        p.oval(x, 305, 42, 8, "1a1739")
        p.oval(x, 305, 40, 6, "ef8164")
        p.oval(x, 305, 37, 5, "2a2146")
        p.rect(x-4, 304, 9, 2, "ffb18e")
        for y in range(53, 266, 16):
            p.rect(x, y, 1, 2, "b07593")
    # Travelling kitchen awning, lanterns and scalloped edge.
    for x in range(0, 640, 32):
        col = ["b62543", "ffb173", "e23c45", "ffe4a8"][(x//32)%4]
        p.oval(x+16, 31, 16, 13, INK)
        p.oval(x+16, 29, 15, 12, col)
        p.rect(x, 0, 32, 31, col)
        p.rect(x+2, 0, 2, 32, blend(col, "ffffff", .3))
    for x in (34, 606):
        p.rect(x-5, 0, 11, 308, INK)
        p.rect(x-2, 0, 4, 308, "8c3d53")
        for y in (82, 157):
            p.glow(x, y, 55, "ff7d32", .83)
            p.rect(x-9, y-27, 19, 55, "2b1639")
            p.oval(x, y, 17, 24, "8e263e")
            p.oval(x, y-1, 15, 22, "ff512e")
            p.oval(x-3, y-2, 9, 19, "ffad3b")
            for dy in (-16, -10, -4, 2, 8, 14):
                p.rect(x-14, y+dy, 29, 1, "c2363a")
            p.rect(x-1, y+27, 3, 9, "ffce57")
        for j in range(4):
            p.oval(x, 305-12*j, 33-j, 7, "170f29")
            p.oval(x, 302-12*j, 30-j, 6, "1eb4a3")
            p.oval(x, 301-12*j, 28-j, 4, "ffe6a5")
    p.write(folder, "rooftop", .025*((distance+2)/distance)*1.012, (320, 180), True)


def chef(folder):
    p = Sheet(94, 83)
    # Teal rocket bowl.
    for y, w, c in [(63, 41, INK), (62, 38, "145467"), (59, 38, TEAL), (56, 36, "eaffd5"), (56, 32, INK)]:
        p.oval(47, y, w, 10, c)
    p.rect(26, 69, 43, 9, INK)
    p.rect(29, 69, 37, 6, "37b8b3")
    p.oval(47, 72, 17, 6, INK)
    p.oval(47, 71, 13, 4, GOLD)
    p.rect(41, 70, 13, 2, CREAM)
    # Calico chef, raised paws and saffron ears.
    for x in (18, 76):
        p.oval(x, 33, 8, 25, INK)
        p.oval(x, 33, 5, 21, "ff9741")
    p.oval(47, 40, 30, 24, INK)
    for x, f in ((21, 1), (73, -1)):
        p.poly(INK, (x-3*f, 38), (x, 11), (x+25*f, 25))
        p.poly("f6973b", (x, 34), (x+2*f, 15), (x+22*f, 27))
        p.poly("ff6c73", (x+4*f, 29), (x+5*f, 19), (x+14*f, 27))
    p.oval(47, 40, 28, 21, "ff993f")
    p.oval(47, 50, 24, 11, "fff0c1")
    p.oval(47, 41, 8, 16, "fff0c1")
    for x in (43, 48, 53):
        p.line(x, 22, x, 26, "d45c3d", 1)
    for x in (34, 60):
        p.oval(x, 39, 4, 5, INK)
        p.rect(x-2, 36, 3, 3, "ffffff")
        p.oval(23 if x == 34 else 71, 46, 5, 2, "ff6e6e")
    p.oval(47, 44, 3, 2, INK)
    p.line(47, 45, 43, 49, INK)
    p.line(47, 45, 51, 49, INK)
    p.oval(47, 51, 3, 2, "fe6a67")
    for x in (17, 77):
        p.oval(x, 10, 7, 8, INK)
        p.oval(x, 10, 5, 6, "ffdf99")
        p.oval(x, 11, 2, 3, "f6a17b")
    p.rect(4, 0, 86, 10, INK)
    p.rect(6, 1, 82, 6, "de6d28")
    p.rect(6, 1, 82, 3, "ffe68a")
    p.rect(11, 2, 20, 1, "fffcd5")
    p.write(folder, "chef", .025, (47, 1))


def star(folder):
    p = Sheet(54, 54)
    for r, y, c in [(26, 27, INK), (23, 27, "ff7936"), (21, 25, "ffce21"), (17, 24, "ffec62")]:
        p.poly(c, *[(27+round((r if i%2 == 0 else .54*r)*sin(i*tau/10)),
                     y-round((r if i%2 == 0 else .54*r)*cos(i*tau/10))) for i in range(10)])
    for x in (21, 33):
        p.oval(x, 26, 2, 3, INK)
    p.line(25, 30, 27, 32, INK)
    p.line(27, 32, 29, 30, INK)
    p.rect(22, 14, 4, 3, "ffffdd")
    p.write(folder, "star", .024, (27, 27))


def pepper(folder):
    p = Sheet(52, 52)
    p.poly(INK, (5, 41), (14, 34), (15, 18), (22, 10), (33, 8), (33, 0), (40, 0), (39, 10),
           (49, 20), (46, 30), (36, 41), (18, 48), (4, 47))
    p.poly("e1203c", (6, 44), (15, 35), (18, 20), (25, 12), (37, 12), (46, 21), (43, 31), (35, 40), (18, 45))
    p.oval(29, 24, 13, 11, "ff4032")
    p.poly("60d758", (19, 17), (25, 11), (33, 11), (35, 2), (38, 2), (36, 12), (45, 19), (36, 16), (32, 19), (29, 15))
    p.line(20, 21, 26, 24, INK, 1)
    p.line(39, 21, 33, 24, INK, 1)
    for x in (25, 34):
        p.oval(x, 26, 2, 2, INK)
    p.line(26, 32, 32, 32, INK, 1)
    p.line(16, 39, 20, 36, "ffbf6a", 1)
    p.write(folder, "pepper", .024, (26, 26))


def lid(folder):
    p = Sheet(94, 26)
    p.rect(40, 0, 14, 12, INK)
    p.rect(42, 2, 10, 6, GOLD)
    p.oval(47, 21, 39, 14, INK)
    p.oval(47, 21, 36, 12, TEAL)
    p.rect(2, 18, 90, 8, INK)
    p.rect(5, 20, 84, 4, "74f7fb")
    p.line(26, 14, 38, 12, "fff4db", 1)
    p.write(folder, "lid", .025, (47, 24))


def marquee(folder):
    # A lit sign is part of the opening world, so picture zero already
    # tells a player how to start before any rule can draw a control.
    p = Sheet(294, 60)
    p.rect(0, 0, 294, 60, INK)
    p.rect(2, 2, 290, 56, "e4535c")
    p.rect(5, 5, 284, 50, "742d55")
    p.rect(7, 7, 280, 46, "321d4c")
    for x in range(10, 289, 12):
        for y in [3, 56]:
            p.oval(x, y, 1, 1, CREAM)
    # Five-bit rows, top to bottom.
    letters = {
        "A": [14, 17, 17, 31, 17, 17, 17], "C": [15, 16, 16, 16, 16, 16, 15],
        "E": [31, 16, 16, 30, 16, 16, 31], "F": [31, 16, 16, 30, 16, 16, 16],
        "M": [17, 27, 21, 21, 17, 17, 17], "N": [17, 25, 25, 21, 19, 19, 17],
        "O": [14, 17, 17, 17, 17, 17, 14], "P": [30, 17, 17, 30, 16, 16, 16],
        "R": [30, 17, 17, 30, 20, 18, 17], "T": [31, 4, 4, 4, 4, 4, 4],
        " ": [0]*7,
    }
    for line, scale, top, color in [("COMET CAFE", 3, 10, CREAM), ("ENTER TO OPEN", 2, 35, TEAL)]:
        x = (p.w-(len(line)*6-1)*scale)//2
        for char in line:
            for j, row in enumerate(letters[char]):
                for i in range(5):
                    if row & (16>>i):
                        p.rect(x+i*scale, top+j*scale, scale, scale, color)
            x += 6*scale
    for x in (31, 263):
        for w, h in ((4, 4), (1, 9), (8, 1)):
            p.oval(x, 29, w, h, GOLD)
        p.rect(x-1, 28, 3, 3, CREAM)
    p.write(folder, "marquee", .025, (147, 30), True)


def build(folder, distance):
    folder.mkdir()
    png(folder, "normal", [["8080ff"]*2]*2)
    png(folder, "matte", [["00ff00"]*2]*2)
    roof(folder, distance)
    for draw in (marquee, chef, star, pepper, lid):
        draw(folder)
