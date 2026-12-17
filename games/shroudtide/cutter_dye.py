"""Dyework and metal surfaces for the wreck diver, packed into one atlas."""

from math import sin, cos, tau, sqrt
from random import Random

from relief import png

# Each square has enough space outside its usable area for the first
# three mip levels. The face at the end of each strap can sample the
# matching hide without crossing into the next material.
CUT_MAPS = ("cut_dyed", "cut_grain", "cut_wear")
CUT_SIZE = 512
CUT_PIGMENTS = {
    # dye, roughness, metalness, grain
    "madder":   ((181,  20,  28), 164,   0, "wool"),
    "oxblood":  ((115,  13,  24), 182,   0, "wool"),
    "storm":    (( 46,  59,  65), 137,   0, "duck"),
    "seal":     (( 27,  30,  39), 186,   0, "duck"),
    "harness":  (( 84,  48,  33), 126,   0, "hide"),
    "tar":      (( 37,  31,  30), 107,   0, "hide"),
    "oak":      ((126,  75,  42), 147,   0, "hide"),
    "hemp":     ((161, 130,  88), 176,   0, "cord"),
    "iron":     ((137, 150, 155),  98, 211, "iron"),
    "honed":    ((212, 219, 218),  59, 232, "edge"),
    "gun":      (( 70,  77,  80), 106, 192, "iron"),
    "brass":    ((152, 108,  59), 104, 198, "copper"),
    "patina":   (( 54,  79,  74), 131, 118, "copper"),
    "lip":      ((201, 160,  94),  71, 204, "gold"),
    "bone":     ((210, 192, 154), 162,   0, "cord"),
    "depth":    (( 12,  12,  16), 161,  12, "tar"),
}
CUT_PALETTE = {name: ((i % 4) * .25 + .006, (i // 4) * .25 + .006)
               for i, name in enumerate(CUT_PIGMENTS)}


def cut_dapple(random, cells_x, cells_y):
    """A low frequency wash over one square, with softened cell boundaries."""
    def ramp(divisions):
        step = divisions / CUT_SIZE
        for k in range(CUT_SIZE):
            p = k * step
            t = p - int(p)
            yield int(p), t*t*(3-2*t)
    xx = tuple(ramp(cells_x))
    rows = []
    for _ in range(cells_y + 1):
        a = [random.uniform(-1, 1) for _ in range(cells_x + 1)]
        rows.append([a[x] + (a[x+1]-a[x])*t for x, t in xx])
    for y, t in ramp(cells_y):
        yield [a + (b-a)*t for a, b in zip(rows[y], rows[y+1])]


def cut_chip(x):
    return 0 if x <= 0 else 255 if x >= 255 else int(x + .5)


def cut_square(index, name):
    """The tarnish changes colour, microsurface and metalness together."""
    dye, drag, alloy, grain = CUT_PIGMENTS[name]
    n = CUT_SIZE
    rng = Random(80767 + 2131*index)
    noise = rng.random
    metal = alloy > 20
    canvas = grain in ("wool", "duck", "cord")
    fine = grain in ("edge", "gold")
    red = grain == "wool"
    salts = (.21 if metal else .29) if not fine else .071
    if name == "depth":
        salts = 0.
    broad = cut_dapple(rng, 6, 8)
    mid = cut_dapple(rng, 21 if grain != "hide" else 37, 19)
    detail = cut_dapple(rng, 71 if metal else 93, 79)
    # Radial beating on plate, narrow longitudinal scratches on edges.
    streaks = cut_dapple(rng, 131 if metal else 41, 5)
    weave = [sin(i*tau/5.33) for i in range(-n*2, n*3)]
    vertical = [cos(i*tau/4.61) for i in range(n)]
    span = (.092 if fine else .179) if metal else .249
    # Scratches have a fine dark incision beside a lip of bare metal.
    # Group several cuts at the same inclination where a rope has slipped.
    nicks = [[] for _ in range(n)]
    if metal:
        for i in range(19 if fine else 36):
            x0,y0 = rng.uniform(-12,n+12), rng.randrange(n)
            length = rng.randrange(17,104)
            dx = rng.choice((-.57,-.39,.31,.16))+.082*noise()
            strength = .17+.52*noise()
            for j in range(length):
                y = j+y0
                x = int(x0+j*dx+sin(.14*j)*.83)
                if 1 <= x < n-2 and y < n:
                    nicks[y].append((x,strength*sin(j*3.14159/length)))
    def roll(u):
        return min(1.,max(0.,u))
    age = .32 if fine else .94
    height, colour, finish = [], [], []
    for y, rows in enumerate(zip(broad, mid, detail, streaks)):
        albedo = bytearray()
        pbr = bytearray()
        h = []
        v = y/n
        flow = 1 - abs(v*2-1)
        wear = [0.] * n
        for j,k in nicks[y]:
            wear[j-1] = max(k*.58,wear[j-1])
            wear[j] = -k
            wear[j+1] = max(k,wear[j+1])
        for x, (wash, stain, mark, streak) in enumerate(zip(*rows)):
            chip = noise()-.5
            z = wash*.56 + stain*.27 + mark*.17
            crust = min(1., max(0., (z+.21*mark+.33*chip+.16*(1-flow)-.52)*3.9))
            u = x/n
            depth = border = angle = 0.
            if canvas:
                # The broken twill alternates raised warps and travelling wefts.
                k = y*2-x
                rib = weave[k]*.41 + vertical[x]*.19 + weave[x+y]*.24
                if grain == "cord":
                    # The sisal strands carry black salt in their interstices.
                    strand = cos(tau*(u*11+v*1.53)+.61*wash+.39*stain)
                    groove = max(0.,-.19-strand)
                    rib += 1.71*strand+.64*streak
                    depth = .34*groove+.17*(1-cos(tau*(u+.49)))
                else:
                    # Fine chevrons in the weave. They catch raking light on
                    # the stretched part of the collar even after a hard fold.
                    rib += .56*sin(tau*(x/10+y/14)+stain*1.43)
                fuzz = .36*chip + .18*mark
                relief = .47*rib + fuzz + .28*stain
                lift = .86*z + .64*fuzz + .19*rib + .24*streak
                # A line of dried spray stains the lower fold of the sail.
                if red:
                    taint = abs(y/n-.83-.055*wash-.012*stain)
                    crust += max(0, .48-12.5*taint)*(.5+mark*.3)
                    # Broad secondary creases run diagonally into the main
                    # geometric pleats. The short broken waves gather underneath.
                    crease = cos(39*u+3.1*v+.89*wash+.26*stain)
                    pinch = cos(81*u-6.7*v+1.24*wash+.38*stain+.41*mark)
                    wrinkle = cos(31*v-19*u+2.38*wash+.84*stain)
                    fold = min(0.,.39*crease+.74*pinch+.51*wrinkle)
                    depth += .268*abs(fold)
                    relief += 2.19*crease+.88*pinch+.91*wrinkle
                    lift += .23*crease+.12*pinch+.13*wrinkle
                elif grain == "duck":
                    crease = cos(53*u+8.94*v+2.8*wash+.91*stain)
                    wrinkle = cos(95*v-17*u+wash*2.52+.71*stain)
                    relief += 1.26*crease+.84*wrinkle
                    lift += .24*crease+.112*wrinkle
                    depth += .191*max(0,-crease-wrinkle-.75)
            elif metal:
                scar = max(0, abs(streak*.94+mark*.18)-.63)
                pit = max(0, stain*.41+mark*.63+chip-.71)
                grainline = .6*streak+.29*chip+.28*mark
                relief = (mark*.37+stain*.36+streak*.24+chip*.14-scar*.5-pit)*age
                # Hammer flats oxidise, exposed borders burnish from wear.
                edge = min(v,1-v,u,1-u)
                rim = roll((.086-edge)*17.2+.22*wash+.14*stain+.21*mark)
                border = rim*roll(.37+stain+.38*chip+.41*mark)
                angle = wear[x]
                relief += .672*angle-.29*rim-.31*pit
                lift = (z*.92+grainline*.77-scar*.65-pit*2.21)*age+.54*angle
            else:
                crease = max(0, .25-abs(streak+.41*stain))*.87
                relief = .61*mark+.15*streak+.41*chip-crease
                grainline = sin(57*u+9.4*v+3.8*wash+2.7*stain+mark)
                relief += .43*grainline
                lift = 1.04*z+.37*chip+.46*mark+.28*streak-.57*crease+.127*grainline
            salt = crust * salts
            if grain == "copper":
                verdigris = max(0., min(.81, (-z+.28*chip-.31)*1.61))
                colour1 = (44, 114, 100)
            elif grain == "iron":
                verdigris = max(0., min(.74, (-z+.39*chip-.51)*2))
                colour1 = (107, 62, 33)
            else:
                verdigris = 0.
                colour1 = dye
            shine = (1+lift*(.304 if red else .42))*(1-depth)
            light = shine*(1-salt)*(1-verdigris)
            a, b, c = dye
            bright = max(0.,angle)*59+border*(29 if fine else 83)
            albedo.extend((cut_chip(a*light+salt*212+verdigris*colour1[0]+bright),
                           cut_chip(b*light+salt*206+verdigris*colour1[1]+bright*.955),
                           cut_chip(c*light+salt*183+verdigris*colour1[2]+bright*.92)))
            pbr.extend((0, cut_chip(drag+age*(-z*47+mark*29+chip*32)+salt*53+verdigris*68
                                    +depth*74-angle*39-border*47),
                        cut_chip(alloy*(1-salt)*(1-verdigris)-chip*alloy*.077+border*22)))
            h.append(relief*span+salt*.18)
        colour.append(albedo)
        finish.append(pbr)
        height.append(h)
    normal = []
    for y in range(n):
        low, h, high = height[max(0, y-1)], height[y], height[min(n-1, y+1)]
        row = bytearray()
        for x in range(n):
            dx = (h[x-1] - h[(x+1) % n])*1.34
            dy = (low[x] - high[x])*1.34
            t = 127.5/sqrt(dx*dx+dy*dy+1)
            row.extend((int(128+t*dx), int(128+t*dy), int(128+t)))
        normal.append(row)
    return colour, normal, finish


def cut_dye(directory):
    maps = [[], [], []]
    tiles = list(CUT_PIGMENTS)
    for start in range(0, len(tiles), 4):
        row = [cut_square(i, tiles[i]) for i in range(start, start+4)]
        for k in range(3):
            maps[k].extend(b"".join(s[k][y] for s in row) for y in range(CUT_SIZE))
    for name, pixels in zip(CUT_MAPS, maps):
        png(directory, name, 4*CUT_SIZE, 4*CUT_SIZE, pixels)
