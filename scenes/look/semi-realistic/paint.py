"""Paint small repeatable colour, normal and surface finish maps entirely offline."""
from math import exp, floor, hypot, pi, sin
from random import Random
import struct
import zlib
from forms import MODELS, SEED, RGB, mix


def clamp(x):
    return min(1, max(0, x))


def pixel(rgb):
    return bytes(min(255, max(0, round(c))) for c in rgb)


def picture(name, w, h, rows):
    def chunk(tag, data):
        return struct.pack(">I", len(data))+tag+data+struct.pack(">I", zlib.crc32(tag+data))
    header = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    data = b"".join(b"\0"+b"".join(map(pixel, row)) for row in rows)
    (MODELS/(name+".png")).write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR", header)
        +chunk(b"IDAT", zlib.compress(data, 9))+chunk(b"IEND", b""))

class Noise:
    def __init__(self, seed):
        gen = Random(SEED+seed)
        self.field = [[gen.uniform(-1, 1) for i in range(256)] for j in range(256)]

    def __call__(self, u, v, a, b):
        x, y = u*a, v*b
        i, j = floor(x), floor(y)
        t, s = x-i, y-j
        cy = self.field[j%b%256]
        ny = self.field[(j+1)%b%256]
        ix, jx = i%a%256, (i+1)%a%256
        return (cy[ix]*(1-t)+cy[jx]*t)*(1-s)+(ny[ix]*(1-t)+ny[jx]*t)*s

N = Noise(1)


def material(name, w, h, paint, relief=1):
    ink, top, map3 = [], [], []
    for y in range(h):
        row = [paint(x/w, y/h) for x in range(w)]
        ink.append([c for c, _, _ in row])
        top.append([a for _, a, _ in row])
        map3.append([(0, r, 0) for _, _, r in row])
    def normal(x, y):
        dx = (top[y][x-1]-top[y][(x+1)%w])*relief
        dy = (top[(y+1)%h][x]-top[y-1][x])*relief
        t = 127/hypot(dx, dy, 1)
        return (128+t*dx, 128+t*dy, 128+t)
    picture(name, w, h, ink)
    picture(name+"-relief", w, h, ([normal(x, y) for x in range(w)] for y in range(h)))
    picture(name+"-finish", w, h, map3)


def wood(u, v):
    # Broaden the grain around pin knots, then cut paint streaks across it.
    warp = N(u, v, 6, 9)
    v += .017*warp+.008*sin(2*pi*(2*u+v))
    dark = 0
    for a, b in ((.28, .6), (.73, .22), (.44, .9)):
        r = hypot((u-a)*1.6, v-b)
        v += (v-b)*.4*exp(-r*r*100)
        dark += .95*clamp(1-r*33)+.27*exp(-r*r*230)*sin(400*r)
    scrape = N(u, v, 15, 68)
    ridge = N(u, v, 9, 47)
    wide = N(u, v, 3, 13)
    stroke = sin((v*23+warp*.2+wide*.35)*2*pi)
    age = .55+.25*wide+.13*ridge+.09*stroke+.15*scrape+.06*N(u, v, 110, 71)-dark
    return mix((76, 39, 34), (224, 157, 92), clamp(age)), .24*scrape+.12*ridge+.08*stroke, 207-26*wide


def worn(u, v):
    # The open landing has weathered to broad, pale bands.
    rgb, h, r = wood(u, v)
    return mix(rgb, (156, 108, 76), .39), h*.24, r


def tile(u, v):
    # Each course of red clay overlaps the next one.
    a, b = u*11, v*7
    a += .5*(floor(b)%2)+N(u, v, 22, 10)*.02
    x, y = a%1, b%1
    tint = N(floor(a)/11, floor(b)/7, 11, 7)
    lip = clamp(min(x*8, (1-x)*18, (y-.025)*6, (1-y)*22))
    brush = N(u, v, 79, 51)
    value = .28+.38*lip+.15*tint+.1*brush+.12*N(u, v, 14, 9)+.09*sin(x*2*pi)
    return mix((80, 30, 27), (235, 100, 46), value), .32*lip+.25*sin(x*2*pi)-.21*y+.08*brush, 201+25*tint


def rock(u, v):
    # Irregular joints in split granite blocks.
    a, b = u*6, v*6
    grain = N(u, v, 41, 33)
    b += N(u, v, 13, 9)*.055+grain*.03
    a += .47*(floor(b)%2)+N(u, v, 9, 8)*.16+grain*.04
    x, y = a%1, b%1
    tint = N(floor(a)/6, floor(b)/6, 6, 6)
    d = min(x, 1-x, y, 1-y, (min(x, 1-x)+min(y, 1-y)-.05)*.64)
    lip = clamp((d-.025)*12)
    l = .09+.48*lip+.22*tint+.1*grain+.1*N(u, v, 100, 80)+.12*N(u, v, 15, 16)
    return mix((54, 48, 52), (192, 176, 145), l), .6*lip+.15*grain+.11*tint, 225+24*tint


def water(u, v):
    # Short gouache dashes break the reflected blue into glints.
    swell = N(u, v, 8, 7)
    v += .017*swell+.009*N(u, v, 18, 21)+.006*sin(50*u)
    gust = N(u, v, 23, 62)
    chop = N(u, v, 26, 128)
    wave = N(u, v, 43, 89)
    eddy = N(u, v, 7, 9)
    h = .5*chop+.26*gust+.18*wave+.15*eddy
    fleck = clamp((h-.46)*4)
    base = mix((21, 66, 79), (85, 169, 160), .58+.21*swell+.23*eddy+.48*h)
    return mix(base, (224, 228, 198), fleck), h, 146-46*h


def glass(u, v):
    brush = N(u, v, 18, 14)
    l = clamp(.24+.54*v+.11*brush+.17*N(u, v, 4, 5)+.07*sin(8*pi*(u+v)))
    return mix((188, 74, 16), (255, 224, 112), l), .035*brush, 67+21*brush


def paint():
    ramps = [
        ("405875", "C1CAD1"), ("93ADBF", "FFECC2"), # slate and snow
        ("34505F", "8CABB1"), ("254347", "608280"), # forest in haze
        ("0A222C", "568269"), ("9B3512", "FFD557"), # pine and larch
        ("271F23", "A37949"), ("514240", "D1BE97"), # bark and stone
        ("153134", "98A048"), ("822D23", "F67436"), # moss and paint
        ("543323", "F1BB7C"), ("2F5260", "B2E4DE"), # larch wood and enamel
        ("4B2926", "E39548"), ("5B2922", "D1A465"),
        ("69543A", "FFF9CE"), ("1C2629", "555558")
    ]
    def granite(u, v):
        # Break up the big mountain facets with dry strokes and veins.
        hue = int(16*u)
        a, b = RGB(ramps[hue][0]), RGB(ramps[hue][1])
        u += .015*N(u, v, 79, 21)
        grain = N(u, v, 247, 56)
        coarse = N(u, v, 102, 18)
        t = clamp(v+.06*grain+.079*coarse+.056*N(u, v, 256, 139))
        return mix(a, b, t), .067*grain+.075*coarse, 225+16*grain
    material("granite", 448, 184, granite)
    material("wash", 128, 96, lambda u, v:(mix(*map(RGB, ramps[int(u*16)]), v), 0, 219))
    material("wood", 256, 96, wood, .5)
    material("worn", 128, 48, worn, .37)
    material("rock", 192, 128, rock, .75)
    material("tile", 192, 144, tile, .65)
    material("glass", 64, 64, glass)
    material("water", 352, 384, water, .31)

if __name__ == "__main__":
    paint()
