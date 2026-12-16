"""Rain-streaked metalwork and the raised lettering on the station buildings."""
from math import cos, dist, sin, tau
from random import Random

from basalt import byte
from workshop import Part, Z, art, shift


# Separate the two brightest lenses on the atlas to limit light bleed.
# Channels are tint, roughness, metal and light.
PAINT = {
    "oxide": ("ac3824", 119, 41, 0), "tin": ("8b3626", 139, 43, 0),
    "stripe": ("e7dcc1", 117, 18, 0), "navy": ("153545", 104, 51, 0),
    "yellow": ("dfa630", 93, 21, 0), "shutter": ("47707b", 89, 96, 0),
    "tire": ("16191a", 165, 4, 0), "frame": ("27333b", 105, 137, 0),
    "zinc": ("788887", 115, 142, 0), "alum": ("bec3bc", 67, 195, 0),
    "concrete": ("807d73", 162, 5, 0), "road": ("514f4b", 112, 7, 0),
    "timber": ("604333", 163, 2, 0), "mesh": ("353e40", 143, 129, 0),
    "glass": ("203c4b", 35, 122, 0), "light": ("fbb768", 53, 12, 39),
    "edge": ("e0dec7", 86, 23, 0), "lamp": ("ffcf84", 54, 6, 255),
    "rope": ("bc8546", 138, 12, 0), "torch": ("ff3610", 67, 31, 198),
    "orange": ("fa5417", 86, 13, 0), "dark": ("0e1316", 192, 19, 0),
    "kit": ("505d49", 165, 5, 0), "brass": ("c78d43", 79, 136, 0),
    "rust": ("713822", 171, 130, 0),
}


def coatings():
    rng = Random(4448)
    tile = 96
    maps = [], [], []
    for row in range(5):
        for j in range(tile):
            colour, bump, finish = bytearray(), bytearray(), bytearray()
            for mat in list(PAINT)[row*5:row*5+5]:
                paint, rough, metal, glow = PAINT[mat]
                pigment = bytes.fromhex(paint)
                for i in range(tile):
                    grit = rng.uniform(-1, 1)
                    rim = min(i, j, tile-i, tile-j)
                    rain = sin(i*.51+.22*cos(j*.16))+.54*cos(i*1.52+j*.019)
                    rust = max(0, rain-.64)*(.63+sin(.071*j))
                    dirt = sin(.17*i+.72*cos(j*.12)) + .61*sin(.33*i+.16*j)
                    wear = max(0., 1-rim*.068+grit*.22)
                    tint = pigment
                    value = 11*grit + 6*dirt - 19*rust - 26*wear
                    dx, dy = 6*grit+3*rain, 4*dirt
                    if mat in ("tin", "shutter"):
                        phase = tau*(i if mat == "tin" else j)/10.53
                        value += 15*sin(phase)-.73*max(0, j-63)
                        if mat == "tin":
                            dx += 50*cos(phase)
                        else:
                            dy += 53*cos(phase)
                    elif mat in ("glass", "light"):
                        value = 30-.64*j+4*rain+2*grit-27*wear
                        dx, dy = 2*grit, 2*rain
                    elif mat in ("concrete", "road"):
                        value += 16*grit**3-11*rust
                        dx, dy = 17*grit, 9*dirt
                    elif mat == "mesh":
                        value += 14 if (i+j) % 8 <= 1 or (i-j) % 8 <= 1 else -29
                    elif mat in ("lamp", "torch"):
                        value = -9 if min(i % 6, j % 8) else 5
                    elif mat in ("rope", "timber"):
                        value += 15*cos(1.7*i+.21*j+.3*rain)
                    elif mat in ("tire", "dark"):
                        value *= .43
                    elif wear+.47*rust > .85 and mat != "edge":
                        tint = (153, 93, 60)
                        dx += 17*rain
                    colour.extend(byte(c+value) for c in tint)
                    bump.extend((byte(128+dx), byte(128+dy), 249))
                    finish.extend((glow, byte(rough+12*grit+17*wear), metal))
            for layer, scan in zip(maps, (colour, bump, finish)):
                layer.append(scan)
    for name, pixels in zip(("cladding", "scale", "mottle"), maps):
        art.png(name, tile*5, tile*5, pixels)


class Works(Part):
    def __init__(self):
        self.mesh = art.Mesh("cladding")
        self.lit = False

    def face(self, points, mat, flip=False, normals=None, uvs=None):
        row, col = divmod(list(PAINT).index(mat), 5)
        self.lit |= bool(PAINT[mat][3])
        # Preserve a roughly constant texel density on thin metal components.
        a = min(1., dist(points[0], points[1])*.63)
        b = min(1., dist(points[1], points[2])*.63)
        uv = uvs or [(0, 1), (1, 1), (1, 0), (0, 0)]
        self.mesh.face(points, normals=normals,
                       uv=[((col+.5+.89*a*(u-.5))/5, (row+.5+.89*b*(v-.5))/5)
                           for u, v in uv])

    def export(self, name, desc):
        self.mesh.export(name, desc, normal_map="scale", finish_map="mottle", assembly=True)


def floodlight():
    m = Works()
    m.box((0, .097, 0), (.76, .13, .32), "zinc")
    m.box((0, .027, 0), (.688, .13, .28), "frame")
    m.box((0, -.044, .014), (.595, .124, .229), "lamp")
    for j in range(5):
        m.box((.126*(j-2), -.049, .013), (.017, .14, .244), "frame")
    return m


# Cut stencil patterns. Leave a bridge through every enclosed counter.
LETTERS = {
    "0": (((2.45, 0), (1.3, 0), (0, 1.3), (0, 8.7), (1.3, 10), (2.45, 10)),
          ((3.55, 10), (4.7, 10), (6, 8.7), (6, 1.3), (4.7, 0), (3.55, 0))),
    "1": (((.4, 7.3), (3.2, 10), (3.2, .8)), ((.4, 0), (6, 0))),
    "2": (((0, 7.3), (0, 8.7), (1.3, 10), (4.7, 10), (6, 8.7), (6, 6.35),
           (0, 1.6), (0, 0), (6.8, 0)),),
    "A": (((-.3, 0), (2.1, 10), (3.9, 10), (6.3, 0)), ((1.85, 3.2), (4.15, 3.2))),
    "C": (((6, 7.3), (6, 8.7), (4.7, 10), (1.3, 10), (0, 8.7),
           (0, 1.3), (1.3, 0), (4.7, 0), (6, 1.3), (6, 2.7)),),
    "E": (((6.5, 10), (0, 10), (0, 0), (6.5, 0)), ((.84, 5), (5, 5))),
    "F": (((6.5, 10), (0, 10), (0, -.77)), ((.84, 5), (5.1, 5))),
    "H": (((0, -.7), (0, 10.7)), ((6, -.7), (6, 10.7)), ((.84, 5), (5.16, 5))),
    "L": (((0, 10.7), (0, 0), (6.5, 0)),),
    "N": (((0, -.7), (0, 10), (1.65, 10), (4.35, 0), (6, 0), (6, 10.7)),),
    "P": (((0, -.7), (0, 10), (4.8, 10), (6, 8.8), (6, 6.4), (4.8, 5.2), (1.65, 5.2)),),
    "S": (((6.4, 10), (1.2, 10), (0, 8.8), (0, 6.62), (1.1, 5.52), (4.9, 4.48),
           (6, 3.38), (6, 1.2), (4.8, 0), (-.4, 0)),),
    "T": (((-.8, 10), (6.8, 10)), ((3, 9.16), (3, -.7))),
    "U": (((0, 10.7), (0, 1.3), (1.3, 0), (4.7, 0), (6, 1.3), (6, 10.7)),),
    " ": (),
}
LETTERS["O"] = LETTERS["0"]
LETTERS["R"] = LETTERS["P"]+(((3.27, 4.36), (6.26, -.34)),)


def stencil(m, text, pos, height, paint="edge"):
    """Build the mitred web of each raised letter, including the cut edges."""
    scale = height/11.6
    x, y, z = pos
    for i, char in enumerate(text):
        left = x+((i-(len(text)-1)/2)*10.25-3)*scale
        for path in LETTERS[char]:
            normals = [art.unit((v-b, a-u, 0)) for (a, b), (u, v) in zip(path, path[1:])]
            sections = []
            for (a, b), prev, nxt in zip(path, normals[:1]+normals, normals+normals[-1:]):
                normal = art.add(prev, nxt)
                half = .82*scale/(1+prev[0]*nxt[0]+prev[1]*nxt[1])
                p = (left+a*scale, y+(b-5)*scale, z)
                outer, inner = (shift(p, (normal, d*half)) for d in (1, -1))
                sections.append((outer, inner, shift(inner, (Z, -.59*scale)),
                                 shift(outer, (Z, -.59*scale))))
            m.face(sections[0], paint)
            m.face(sections[-1][::-1], paint)
            for u, v in zip(sections, sections[1:]):
                for k in range(4):
                    m.face([u[k-1], v[k-1], v[k], u[k]], paint)
