"""Printed snow, airmail trim and alpine silhouettes. Uses the First Lift mesh writer."""
from math import cos, sin, tau
from pathlib import Path
from random import Random
import sys

from course import RADIUS, WIDTH

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from look.stylised import build as art

SEED = 51418
NAVY = "11354a"
WHITE = "fff4d9"
GOLD = "ffb42c"
SCARLET = "ee3024"
SKINS = ("snow", "stamp", "finish", "launch", "lane", "bell")
PANEL = 256
DEPTH = .55


def top(skin, x, z):
    """x and z run from -1 to 1. Travel is towards -z."""
    u, v = abs(x), abs(z)
    if skin in ("lane", "bell"):
        if v > .94:
            return "71a0b6"
        if skin == "lane":
            return "deede6"
        if u > .89:
            return GOLD
        # A scalloped golden cup with its clapper and bail.
        if (u < .32 + .16*z and -.44 < z < .25) or (u < .5 and .19 < z < .32):
            return GOLD
        if x*x+(z-.38)**2 < .017 or x*x+(z+.45)**2 < .027:
            return "ffec9e"
        return "673d27"
    if u > .975:
        return NAVY
    if u > .91:
        return SCARLET if int((1+z)*3) % 2 else WHITE
    if u > .89:
        return "30758c"
    if v > .97:
        return "87bac5"
    if skin == "stamp":
        if u < .38 and v < .6:
            return WHITE if abs(z+.51-1.6*u) > .07 else "1455b4"
        return "0964d6" if u < .81 else "20a1da"
    if skin == "finish":
        if u < .36:
            return WHITE if -.18 < z+u*3 < .25 or -.54 < z+u*3 < -.39 else "098656"
        return "179268" if int(7*u-.4) % 2 == int((z+1)*2) % 2 else WHITE
    if skin == "launch":
        return "d52c11" if -.23 < ((z-1.1*u+.5) % .87) - .42 < .06 else "ffc429"
    if u < .19 and -.42 < z-2*u < -.17:
        return "60afc0"
    if .68 < u < .72 or .79 < u < .8:
        return "b1d5de"
    return "dceeea" if u < .8 else "99c9d8"


def deck():
    # Keep a four-texel safety margin at either end of each printed sheet.
    def rows():
        for skin in SKINS:
            for j in range(128):
                z = (j-63.5)/60
                yield b"".join(bytes.fromhex(top(skin, (i-127.5)/124, z)) for i in range(PANEL))
    art.png("deck", PANEL, 128*len(SKINS), rows())
    for k, skin in enumerate(SKINS):
        mesh = art.Mesh("deck")
        w = WIDTH/6 if skin in ("lane", "bell") else WIDTH/2
        y = DEPTH/2
        upper = [(-w, y, 1), (w, y, 1), (w, y, -1), (-w, y, -1)]
        uv = [(.5+x/w*124/PANEL, (k+.5+z*60/128)/len(SKINS)) for x, _, z in upper]
        mesh.face(upper, uv=uv)
        # Reuse the printed red stripe on the narrow rim and navy underneath.
        for h, shade in ((y-.09, .038), (-y+.07, .006), (-y, .045)):
            lower = [(x, h, z) for x, _, z in upper]
            paint = [(shade+u*.002, .013+v*.003) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]
            for i in range(4):
                mesh.face([upper[i-1], lower[i-1], lower[i], upper[i]], uv=paint)
            upper = lower
        mesh.face(upper[::-1], uv=paint)
        mesh.export(skin, "Snow bridge, "+skin+" tile with airmail trim")


def lathe(name, profile, sides, ink, title):
    """Turn a set of (height, radius) rings with baked face colours."""
    mesh = art.Mesh()
    prev = None
    for j, (h, r) in enumerate(profile):
        rim = [(r*sin(i*tau/sides), h, r*cos(i*tau/sides)) for i in range(sides)]
        if prev:
            for i in range(sides):
                face = [prev[i-1], prev[i], rim[i], rim[i-1]]
                if not r:
                    face.pop()
                if not profile[j-1][1]:
                    face.pop(0)
                mesh.face(face, ink(j-1, i))
        prev = rim
    mesh.export(name, title)


def goods():
    def livery(j, i):
        if j in (0, 11):
            return GOLD
        if j in (1, 10):
            return NAVY
        if 4 <= j <= 7 and (i % 12 in (0, 1) or (5 <= j <= 6 and i % 12 in (2, 11))):
            return WHITE
        if i % 12 in (6, 7):
            return "ffb123"
        return "ed1c21" if j < 8 else "ff3918"
    profile = [(-RADIUS*cos(i*tau/24), RADIUS*sin(i*tau/24) if 0 < i < 12 else 0)
               for i in range(13)]
    lathe("courier", profile, 24, livery, "Scarlet post capsule with brass bands and two white crosses")
    for name, colour in (("pine", "195c5b"), ("ice", "9bdde5"), ("larch", "e18a28")):
        outline = [(0, 0), (.1, .16), (.85, .17)]
        for i in range(4):
            h, r = .76+i, 1.34-.235*i
            outline.extend([(h, r), (h+.42, r*.78), (h+1.53, r*.26)])
        outline.append((5.94, 0))
        def leaves(j, i):
            if j < 2:
                return "513837"
            if j % 3 == 2:
                return "18435c" if name != "ice" else "478eb1"
            return WHITE if name == "ice" and j % 3 == 1 else colour
        lathe(name, outline, 7, leaves, "A six metre alpine "+name+" spire")
    ribs = [(1.2, 0), (1.1, .43), (.8, .83), (.15, 1), (-.54, .77),
            (-1.18, .28), (-1.28, .31), (-1.33, .28), (-1.34, 0)]
    lathe("aerostat", list(reversed(ribs)), 16,
          lambda j, i: NAVY if j < 3 else GOLD if j == 6 else WHITE if i % 4 < 2 else SCARLET,
          "Striped mountain survey balloon")


def landscape():
    rng = Random(SEED)
    for name, snow in (("butte", "a6cfbc"), ("berg", "f7f5de")):
        mesh = art.Mesh()
        prev = None
        radii = [rng.uniform(.8, 1.18) for _ in range(10)]
        for j, (h, size) in enumerate([(-15, 4), (-6, 4.3), (-1, 3.8), (-.38, 3.3), (0, 2.8), (0, 0)]):
            rim = [(size*r*sin(i*tau/10), h, size*r*cos(i*tau/10)) for i, r in enumerate(radii)]
            if prev:
                for i in range(10):
                    tint = ["1f526b", "396c85", "6e9aab", "95caca", "b6ded8"][j-1]
                    color = snow if j >= 4 else art.blend(tint, NAVY, rng.random()*.42)
                    mesh.face([prev[i-1], prev[i], rim[i]] + ([rim[i-1]] if size else []), color)
            prev = rim
        mesh.export(name, "A pillar of folded rock with a snow shelf")
    for k in range(2):
        mesh = art.Mesh()
        prev = None
        for i in range(49):
            x = i*2 - 48
            h = 4+9*abs(sin(.16*x+k*3.8))**3+rng.uniform(-1.3, 1.3)-k*7
            cut = rng.uniform(-5, -.8)
            column = [(x, h, cut), (x+.4, h-2.7, cut+1.35),
                      (x-1, h-5.3+rng.uniform(-2, 2), cut+2.6), (x, -18, 8)]
            if prev:
                for j, (a, b) in enumerate(zip(prev, prev[1:])):
                    c, d = column[j:j+2]
                    inks = (["fff6d8", "daeeeb", "fff7d9"], ["608eae", "90b5c5", "f0f3db"],
                            ["367595", "5488aa", "316282"])[j]
                    mesh.face([a, b, c], rng.choice(inks))
                    mesh.face([c, b, d], rng.choice(inks))
            prev = column
        mesh.export("ridge"+str(k), "Snow cornices and high cols of the pass")


def build(dest):
    art.MODELS = dest/"models"
    art.MODELS.mkdir(exist_ok=True)
    art.SEED = SEED
    art.inks.clear()
    deck()
    goods()
    landscape()
    art.palette()
