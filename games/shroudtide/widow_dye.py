"""One set of colour, tangent normal and finish maps for the Widow in the Hull.

The portrait takes a quarter of the sheet. Use metric coordinates on the
mask so its glaze splits, shadows, tear stains and lips follow the sculpture.
On the other panels U runs around the object and V follows its grain.
"""
from math import hypot as widHypot, sin as widSin, cos as widCos, exp as widExp
from random import Random as widRandom
from relief import png as widPng

widMaps = ("wid_tarnish", "wid_relief", "wid_wear")
widSize = 320
widTiles = {
    "mask": 0, "shell": 2, "bone": 3, "oak": 6, "bronze": 7,
    "sail": 8, "lace": 9, "hide": 10, "gill": 11,
    "salt": 12, "iron": 13, "jet": 14, "glass": 15,
}


def widUV(kind, u, v):
    index = widTiles[kind]
    side = 2 if not index else 1
    # Leave a gutter so the smaller mip levels still sample the same material.
    return ((index % 4 + .026 + u*(side-.052))*.25,
            (index // 4 + .026 + v*(side-.052))*.25)


def widFaceUV(p):
    return (p[0]+.31)/.62, (.39-p[1])/.76


def widNoise(size, xreps, yreps, rng):
    """Cubic interpolation between a seeded lattice of weather marks."""
    row = xreps+1
    lattice = [rng.uniform(-1, 1) for _ in range((yreps+1)*row)]
    data = []
    remap = lambda t: t*t*(3-2*t)
    xx = [(j*xreps//size, remap((j*xreps % size)/size)) for j in range(size)]
    for j in range(size):
        offset = (j*yreps//size)*row
        a = remap((j*yreps % size)/size)
        scan = [lattice[k]*(1-a)+lattice[k+row]*a for k in range(offset,offset+row)]
        data.extend(scan[x]+f*(scan[x+1]-scan[x]) for x,f in xx)
    return data


def widCrackle(size, rng, portrait):
    """Fractures branch from the broken eye and wick brine into the clay."""
    depth = [0.]*(size*size)
    def split(x, y, theta, reach, width):
        drift = 0.
        for j in range(round(reach)):
            if j % 9 == 0:
                drift = .58*drift+rng.uniform(-.63,.63)
            a = theta+drift+rng.uniform(-.32,.32)
            x, y = x+widCos(a), y+widSin(a)
            if not (3 <= x < size-3 and 3 <= y < size-3):
                break
            if j % 37 == 23 and reach > 46:
                split(x, y, a+rng.choice((-1,1))*rng.uniform(.5,1.3),
                      reach*rng.uniform(.14,.41), width*.59)
            for yi in range(round(y)-2,round(y)+3):
                for xi in range(round(x)-2,round(x)+3):
                    dry = .95-.6*j/reach
                    d = widHypot(x-xi, y-yi)
                    line = max(.22*(1-d*.4), 1.24-d/width)
                    i = yi*size+xi
                    depth[i] = max(depth[i], min(1.,line*dry))
    if portrait:
        for i in range(11):
            a = i*.58+rng.uniform(-.25,.25)
            split(.67*size,.516*size,a,rng.uniform(83,292),rng.uniform(.64,1.52))
        split(.505*size,.75*size,-1.7,121,.87)
        split(.27*size,.30*size,2.1,185,1.)
        split(.28*size,.327*size,-1.1,192,.86)
    for _ in range(43 if portrait else 21):
        split(rng.random()*size,rng.random()*size,rng.random()*6.28,
              rng.uniform(27,128),rng.uniform(.36,.8))
    return depth


def widByte(value):
    return 0 if value<0 else 255 if value>255 else int(value+.5)


def widTile(kind, cell, sheets):
    """Return no external image dependencies. Every chip also changes the finish."""
    rng = widRandom(27197+cell*191)
    n = widSize*(2 if not cell else 1)
    under = widNoise(n,5,4,rng)
    stain = widNoise(n,19,17,rng)
    flake = widNoise(n,66,79,rng)
    fibre = widNoise(n,145,9,rng)
    chalk = widNoise(n,128,131,rng)
    cracks = widCrackle(n,rng,kind=="mask") if kind in ("mask","bone","shell","glass","salt") else None
    depth = []
    pigments, normals, finishes = sheets
    width = widSize*4
    first = (cell//4*width+cell%4)*widSize
    for y in range(n):
        v = (y/n-.026)/.948
        for x in range(n):
            u = (x/n-.026)/.948
            i = y*n+x
            a, b, c, d, e = under[i], stain[i], flake[i], fibre[i], chalk[i]
            dust = rng.random()-.5
            old = .50*a+.31*b+.135*c+.055*e
            grain = .63*d+.16*c+.10*e+.11*dust
            mist = max(0.,old+.29*e+.22*dust-.41)
            crack = cracks[i] if cracks else 0.
            fleck = 5*c+4*e+8*dust
            gash = 0.
            pearl, metal = 0., 0.
            if kind == "mask":
                # Reverse the portrait UV transform, in metres relative to the eyes.
                px = ((x/n-.013)/.974)*.62-.31
                py = .39-((y/n-.013)/.974)*.76
                ex = abs(px)-.106
                eye = widExp(-((ex/.086)**2+((py+.008+ex*.14)/.064)**2))
                cheek = widExp(-((ex/.092)**2+((py+.099)/.068)**2))
                nose = widExp(-((abs(px)-.04)**2/.00049+(py+.106)**2/.00058))
                lip = widExp(-((px/.104)**4+((py+.191)/.027)**2))
                edge = max(0.,abs(px)-.165)*370
                tears = 0.
                if -.265<py<0.:
                    for side, extent, spread in ((.09,.202,.003),(.118,.266,.007),(.157,.176,.004)):
                        teardrop = abs(abs(px)-side+py*py*1.1+.002*a+.001*b)
                        tears += max(0.,1.+py/extent)*widExp(-((teardrop/spread)**2))
                spot = max(0.,.11-(px-.128)**2*4.4-py*py*3.2)*154
                gash = 138*crack+38*tears
                tone = 213+14*old+fleck*.55-87*eye-61*nose-47*lip-edge-gash-spot
                red,green,blue = tone+7-18*eye-18*tears, tone-18*cheek-10*lip, tone-15-9*cheek+7*eye
                rough = 76+30*old+1.5*fleck+82*crack
                h = .016*e+.014*dust-.67*crack-.023*tears
            elif kind in ("sail","lace","jet"):
                # Drowned woven cloth. The ceremonial selvedge has a repeating
                # fan of scallops, drawn directly in the same fibres as the sail.
                warp = widSin(x*2.35+.32*b)
                weft = widCos(y*2.14+.23*c)
                stitch = warp*weft
                fan = (v*7+.18*widCos(u*15.708)) % 1.
                arc = abs(fan-.23-.18*widCos(u*31.416))
                seam = min(abs(u-.078),abs(u-.922))
                knot = min(abs(fan-.62+widSin(u*31.416)*.25),arc)
                embroidery = 0.
                if kind=="lace":
                    embroidery = (43 if knot<.037 else 0)+(56 if seam<.012 else 0)
                    embroidery += 27 if abs(widSin(u*31.416))<.17 and .27<fan<.67 else 0.
                tone = (13 if kind=="jet" else 33)+17*old+7*grain+fleck*.65+4*stitch+mist*26
                red,green,blue = tone*.77+embroidery, tone+.92*embroidery, tone*1.13+.73*embroidery
                rough = 159+46*old+21*stitch-embroidery*.39
                h = .09*stitch+.087*grain+.052*dust+.003*embroidery
            elif kind=="oak":
                knot = widExp(-((u-.41)**2/.014+(v-.536)**2/.038))
                wave = 248*u+4*a+1.6*b+.41*c+11*knot
                seam = abs(widSin(wave*.34))
                groove = max(0.,.18-seam+.085*d-.12*a)*3.3
                scrub = max(0.,old-.12)*58+mist*81
                tone = 91+24*a+14*b+32*grain+11*widSin(wave)+fleck-57*groove+scrub
                red,green,blue = tone+7,tone*.785+scrub*.25,tone*.625+scrub*.36
                rough = 147+42*old+41*groove+fleck
                h = .122*grain+.028*widSin(wave)-.53*groove+.05*dust
            elif kind in ("iron","bronze"):
                pit = max(0.,-.25-old-.16*c-.19*e-.2*dust)*2.
                pit = min(1.,pit)
                etch = max(0.,abs(widSin(8*u-4*v+.26*a+.04*b))-.995)*130
                tone = 138+39*grain+22*old+fleck*1.3+mist*115-79*pit+40*etch
                if kind=="bronze":
                    red,green,blue = tone+10-35*pit,tone*.84+35*pit,tone*.55+48*pit
                else:
                    red,green,blue = tone*.85+38*pit,tone*.94+6*pit,tone+3-24*pit
                metal = 206-153*pit
                rough = 83+68*pit+16*a+fleck
                h = -.23*pit+.062*grain+.031*dust-.078*etch
            elif kind in ("glass","bone","salt"):
                step = 1.-abs(widCos(u*24.8+3*b+a+v*15.2))
                bleach = max(0.,a+.33*c+e*.48-.42)
                tone = 186+38*old+14*grain+fleck*1.1+23*bleach-97*crack-16*step
                if kind=="glass":
                    tone = 196+68*old+35*b-103*crack+fleck
                    red,green,blue = .49*tone,tone,tone*1.24
                    rough,pearl = 49+18*old, 201+94*old+79*crack
                elif kind=="bone":
                    red,green,blue = tone+10,tone-4,tone-28+13*bleach
                    rough = 116+21*old+fleck
                else:
                    red,green,blue = tone+4,tone+9,tone+3
                    rough = 151+22*e+fleck
                h = .045*dust+.1*e+.10*grain-.41*crack+.073*step
            else:
                stria = widSin(38*v+widCos(27*u)*.92+2*a+.42*b)
                rib = max(0.,stria-.65)
                mottle = max(0.,.37*a+.25*b+.27*c+.13*e-.27)
                if kind=="shell":
                    tone = 55+26*old+12*grain+fleck-39*crack+mist*49+16*stria+83*mottle
                    red,green,blue = tone*.75+21*mottle, tone*1.12, tone*1.15
                    metal = 23
                else:
                    tone = 53+29*old+19*grain+fleck+12*stria+41*mottle
                    if kind=="gill":
                        red,green,blue = tone*1.53+16, tone*.88,tone*.91+6
                    else:
                        red,green,blue = tone*.95+5, tone*.93,tone+5
                rough = 81+22*old+19*c+15*grain
                h = .14*grain+.092*e+.027*dust-.52*crack+.18*stria+.06*rib
            depth.append(h)
            p = 3*(first+y*width+x)
            pigments[p], pigments[p+1], pigments[p+2] = widByte(red),widByte(green),widByte(blue)
            finishes[p], finishes[p+1], finishes[p+2] = widByte(pearl),widByte(rough),widByte(metal)
    for y in range(n):
        for x in range(n):
            i = y*n+x
            dx = depth[i-(x>0)]-depth[i+(x+1<n)]
            dy = depth[i-(y>0)*n]-depth[i+(y+1<n)*n]
            s = 127.5/widHypot(dx,dy,1.)
            p = 3*(first+y*width+x)
            normals[p], normals[p+1], normals[p+2] = widByte(127.5+dx*s),widByte(127.5+dy*s),widByte(127.5+s)


def widPatina(models):
    side = widSize*4
    stride = 3*side
    sheets = [bytearray(stride*side) for _ in widMaps]
    for name, cell in widTiles.items():
        widTile(name,cell,sheets)
    for dest, rgb in zip(widMaps,sheets):
        widPng(models,dest,side,side,(rgb[i:i+stride] for i in range(0,len(rgb),stride)))
