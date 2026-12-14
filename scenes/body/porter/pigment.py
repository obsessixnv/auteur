"""Panel paintings. All distances on the figure are measured in metres."""
from math import cos, hypot, sin, tau
import struct
import zlib

INK = (29, 42, 59)
BINDING = (45, 70, 81)
TEAL = (24, 126, 128)
ICE = (126, 210, 192)
CHESTNUT = (100, 54, 46)
CORAL = (221, 78, 42)
TOMATO = (174, 52, 33)
CLOUD = (255, 237, 191)
HONEY = (244, 171, 52)
MALT = (200, 118, 45)
PEACH = (251, 172, 115)
LENS = (170, 223, 211)


def mix(a, b, t):
    return tuple(x+t*(y-x) for x,y in zip(a,b))


def clamp(x):
    return max(0., min(x, 1.))


def rounded(x, y, w, h, radius):
    return hypot(max(0,abs(x)-w+radius),max(0,abs(y)-h+radius)) <= radius


def cloth(rgb, height=.0, roughness=197, tint=0):
    return rgb, height, roughness, tint


def badge(x, y):
    """Sunrise crest repeated on the knitted cuff and canvas pack."""
    radius = hypot(x,y)
    if radius > .96:
        return cloth(INK,.19)
    if radius > .884:
        return cloth(CLOUD,.31)
    if radius > .836:
        return cloth(INK,.33)
    if y < .22-abs(x+.40)*.78 or y < .52-abs(x-.19)*1.32:
        peak = y > .08+.23*abs(x-.25)
        if peak or (x<-.29 and y>.04):
            return cloth(CLOUD,.42)
        if (x>.19 or x<-.35) and y>-.40:
            return cloth(ICE,.35)
        if abs(.27*x+.47+y) < .065:
            return cloth(CLOUD,.38)
        return cloth(TEAL,.32)
    if hypot(x+.33, y-.34)<.26:
        return cloth(HONEY,.43)
    return cloth(INK,.33)


def face(u,y):
    # Dark fleece and wind-reddened ears outside the visor.
    x = abs(u)
    if y < 1.548:
        return cloth(CHESTNUT,.14)
    if x > .185 + max(0.,y-1.6)*.28:
        if 1.631<y<1.676:
            if x>.455:
                return cloth(CLOUD if y<1.639 or y>1.668 else INK,.16)
            return cloth(CORAL if abs(y-1.653)<.003 else INK,.24)
        if hypot((x-.249)/.025,(y-1.606)/.032)<1:
            return cloth((206,102,72),.2)
        return cloth(mix((61,38,38),CHESTNUT,.48+.26*cos(190*u+25*y)),.06)
    # A single curved lens, with a notch over the nose.
    high = 1.694-.008*max(0.,(x-.07)*9)
    low = 1.605+.014*clamp(1-x/.052)+.015*clamp((x-.110)/.055)
    d = min((.199-x)*.98, high-y, y-low)
    if d>-.004:
        if d<.002 or x>.183:
            return cloth(INK,.29,132)
        if d<.008 or x>.166:
            return cloth(CLOUD,.53,87)
        if d<.012 or x>.156:
            return cloth(BINDING,.35,102)
        # Through the green glass the eyes still need to read at 30 pixels.
        eye = abs(u+.006)-.068
        if hypot(eye/.016,(y-1.645)/.022)<1:
            if hypot((eye-.005)/.005,(y-1.655)/.005)<1:
                return cloth((255,251,235),.13,61)
            return cloth((29,27,42),.07,67)
        if abs(y-1.670+.20*eye)<.003 and abs(eye)<.020:
            return cloth(CHESTNUT,.2,107)
        if abs(u-.129-1.11*(y-1.651))<.007 or abs(u+.123-1.11*(y-1.651))<.004:
            return cloth((248,250,227),.05,56)
        if y>1.666+min(.01,abs(u+.01)*.24):
            return cloth(ICE,.11,54)
        return cloth(mix((247,188,128),LENS,clamp(.24+x*4)),.1,62)
    smile = 1.566+3.98*(u-.004)**2+.035*u
    if y<1.59 and abs(u-.004)<.045 and abs(y-smile)<.0033:
        return cloth((106,46,46),-.22)
    if y < 1.601:
        blush = clamp(1-hypot((x-.093)/.073,(y-1.587)/.021))
        if min(hypot(x-a,y-b) for a,b in ((.079,1.591),(.094,1.584),(.103,1.592)))<.003:
            return cloth(CHESTNUT)
        return cloth(mix(PEACH,(232,101,77),blush))
    if x < .026 and y<1.613:
        return cloth((231,119,70),.08)
    return cloth(PEACH)


def hat(u,y):
    if y>1.874:
        return cloth(CLOUD if y>1.885 else HONEY,.14,235)
    if y<1.721:
        return cloth(INK)
    if y<1.785:
        # Folded knit cuff with an off-centre stitched patch.
        if rounded(u+.051,y-1.751,.029,.022,.005):
            if abs(y-1.752+abs(u+.051)*.73)<.003:
                return cloth(CLOUD,.38)
            return cloth(INK,.24)
        stitch = sin(161*tau*u)
        if 1.724<y<1.732 or 1.765<y<1.771:
            return cloth(CLOUD, .09*stitch+.08)
        if 1.733<y<1.749 and abs(y-1.741-(abs(u*40%1-.5)-.25)*.022)<.003:
            return cloth(HONEY,.2)
        return cloth(mix((183,44,41),CORAL,.5+.28*stitch), .10*stitch)
    stitch = cos(107*tau*u)
    return cloth(mix(TOMATO,CORAL,.69+.13*stitch+.17*cos(8*tau*u)),.16*cos(8*tau*u)+.05*stitch)


def scarf(u,y):
    stripe = ((y-1.47)+.014*cos(5.5*u))%.037
    if stripe < .007:
        return cloth(CLOUD,.18)
    if stripe < .010:
        return cloth(INK,.06)
    return cloth(mix((26,96,98),TEAL,.5+.26*cos(89*tau*u)),.08*cos(89*tau*u))


def shell(u,y):
    x=abs(u)
    if y < .985:
        return cloth(INK if y > .968 else BINDING,.14)
    if y < 1.04:
        if rounded(u,y-1.011,.036,.023,.009):
            if rounded(u,y-1.011,.027,.014,.006):
                return cloth(INK,.34)
            return cloth(CLOUD,.49,87)
        return cloth(INK if y<.994 or y>1.029 else BINDING,.2)
    if y < 1.06:
        return cloth(MALT,.11,165,255)
    # Webbing from the shoulders into the waist belt. Add a sternum
    # buckle and two painted bar tacks to each strap.
    path=.080+.081*clamp((1.45-y)/.38)**1.37
    if x < path and abs(y-1.294)<.012:
        if abs(u+.034)<.016:
            return cloth(CORAL if abs(u+.034)<.009 else INK,.46)
        return cloth(INK,.37)
    dx=abs(x-path)
    if dx<.024:
        if 1.244<y<1.266:
            return cloth(INK if dx<.015 and 1.25<y<1.261 else CLOUD,.54,87)
        if dx>.020 or abs(y-1.188)<.004 or abs(y-1.341)<.004:
            return cloth(INK,.09)
        if dx>.016 and (y*100)%1<.57:
            return cloth((131,165,150),.31)
        if 1.345<y<1.375 and dx<.013:
            return cloth(CLOUD,.35)
        return cloth(BINDING,.26)
    if abs(u)<.009:
        if y>1.388 and y<1.432:
            return cloth(CORAL,.26,119)
        if x<.004:
            return cloth(CLOUD if (y*120)%1<.51 else INK, -.09)
        return cloth(CHESTNUT,.07)
    if .012<x<.112 and abs(y-1.116-.52*x)<.014:
        if abs(y-1.116-.52*x)<.004:
            return cloth(INK,-.16)
        return cloth(MALT,.09,175,255)
    if u>.028 and u<.062 and 1.328<y<1.352:
        return cloth(TEAL if y<1.345 else CLOUD,.24)
    if x>.34:
        return cloth(BINDING,.05)
    if y>1.389:
        return cloth(CLOUD if y<1.401 else MALT,.10,185,0 if y<1.401 else 255)
    quilt = abs(((y+.014*cos(7*u))*10)%1-.5)
    if quilt < .021:
        return cloth(MALT,-.21,172,255)
    return cloth(mix(HONEY,(255,190,69),min(1.,quilt*2)),.16*quilt,174,255)



def arm(u,y):
    if y < .872:
        if .09<abs(u)<.15 and y<.848:
            return cloth(INK,-.11)
        return cloth((65,76,79) if abs(u)<.26 and y>.79 else INK,.05,159)
    if y < .916:
        if abs(y-.884)<.006:
            return cloth(ICE,.14)
        return cloth(TEAL,.25)
    if y < .948:
        return cloth(INK,.1)
    if y < .984:
        return cloth(CLOUD,.07,132)
    if y < 1.157 and y > 1.036 and abs(u) > .302:
        return cloth(BINDING,.13)
    # A matched pair of sewn-on mountain badges.
    a,b=(abs(u)-.25)/.116,(y-1.228)/.063
    if a*a+b*b<=1:
        return badge(a,b)
    if y>1.31:
        return cloth(MALT,.04,163,255)
    crease = abs(((y+.009*cos(16*u))*10)%1-.5)
    if crease < .029:
        return cloth(MALT,-.27,173,255)
    return cloth(mix(HONEY,(255,195,74),.7*crease+.10*cos(18*u)),.2*crease,168,255)


def leg(u,y):
    x=abs(u)
    if y<.023:
        return cloth(INK if y<.014 or x*31%1<.32 else BINDING,.35)
    if y<.042:
        return cloth(CLOUD,.1)
    if y<.075 or x>.32 and y<.14:
        return cloth(INK,.02,135)
    if y<.174:
        if x<.124:
            if min(abs((y+sign*u*.25)*31%1-.5) for sign in (-1,1))<.120:
                return cloth(CLOUD,.36)
            return cloth(BINDING,.04)
        if abs(x-.15)<.018 and abs((y*31)%1-.5)<.2:
            return cloth(HONEY,.38,93)
        return cloth((157,83,54),.18)
    if y<.207:
        return cloth((86,52,48),.17)
    if y<.252:
        return cloth(ICE if y<.222 or y>.241 else TEAL,.06)
    if y<.307:
        return cloth(INK if x>.18 else BINDING,.1)
    if rounded(u,y-.496,.128,.09,.04):
        if rounded(u,y-.496,.111,.079,.03):
            if y>.490 and y<.506:
                return cloth(INK,-.09)
            return cloth((45,66,74),.2)
        return cloth(INK,-.12)
    if rounded(x-.24,y-.701,.092,.098,.022):
        if y>.731:
            if y<.756:
                return cloth(MALT,.11)
            return cloth(BINDING,.23)
        return cloth((37,67,81),.17)
    if abs(x-.25)<.009:
        return cloth(INK,-.22)
    if y>.86:
        return cloth(INK,.01)
    return cloth(mix((31,63,82),(35,91,97),.52+.32*cos(u*tau)),.06)


def bag(u,y):
    x=abs(u)
    if y<.136:
        if abs(y-.089)<.011 and u<.26:
            return cloth(CORAL,.24)
        return cloth(INK if y<.069 or y>.11 else BINDING,.21)
    # Piping, chalk-coloured lash tabs and a large woven summit crest.
    if rounded(x-.304,y-.263,.088,.034,.013):
        return cloth(CLOUD if y>.249 else MALT,.29)
    if hypot(x/.244, (y-.467)/.234)<1:
        return badge(u/.244,(y-.467)/.234)
    if .299 < x < .405:
        if rounded(x-.351,y-.661,.052,.054,.013):
            if abs(y-.66)<.025 and abs(x-.353)<.033:
                return cloth(INK,.29)
            return cloth(HONEY,.42,92)
        if x<.311 or x>.394:
            return cloth(BINDING,.08)
        return cloth(INK if abs(y-.51)>.014 else MALT,.23)
    if y>.724:
        if y<.758:
            return cloth(INK,.04)
        if y<.815:
            return cloth(MALT if abs(u)>.228 else HONEY,.14)
        return cloth(TOMATO if y>.929 else CORAL,.28)
    if x>.434:
        return cloth(INK,.07)
    return cloth(TEAL,.08)


def web(u,y):
    # The first quarter is the lower edge, followed by the two sides
    # either side of the rolled blanket on the lid.
    s=(u+.5)%1
    if y<.27 or s<.25:
        return cloth(INK,.09)
    if abs(y-.58)<.033 or abs(y-.84)<.018:
        return cloth(CLOUD,.22)
    if y>.90:
        return cloth(INK,.1)
    if .50<s<.75:
        if abs(abs(s-.625)-.075)<.012:
            return cloth(INK,.2)
        return cloth(TOMATO if y<.48 else CORAL,.18)
    if (.25<s<.30 or .95<s<1) and y<.69:
        return cloth(MALT,.20)
    if abs(y-.435)<.044:
        return cloth(BINDING,.13)
    return cloth(TEAL if y>.36 else INK,.04)


PANELS = dict(face=face, hat=hat, arm=arm, leg=leg, shell=shell, scarf=scarf,
              web=web, bag=bag, sole=lambda u,y: cloth(INK), mitt=lambda u,y: cloth(INK),
              pom=lambda u,y: cloth(CLOUD))


def shade(key,u,y):
    return PANELS[key](u-.5, y)


def save(path, size, rgb):
    def chunk(name, data):
        return struct.pack(">I",len(data))+name+data+struct.pack(">I", zlib.crc32(name+data))
    header = struct.pack(">IIBBBBB",size,size,8,2,0,0,0)
    stride = 3*size
    rows = b"".join(b"\0"+rgb[i:i+stride] for i in range(0,len(rgb),stride))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR",header)
                     + chunk(b"IDAT",zlib.compress(rows,9)) + chunk(b"IEND",b""))


def paint(out,atlas,size,pad):
    from random import Random
    seed = int(next(line.split()[1] for line in (out/"mara.recipe").read_text().splitlines()
                    if line.startswith("seed ")))
    rng = Random(seed)
    yarn = [[rng.choice((-1,0,1)) for _ in range(12)] for _ in range(12)]
    n = size*size
    texel, finish, bump = bytearray(3*n), bytearray(3*n), [0.]*n
    for kind,(x,y,right,bottom,lo,hi) in atlas.items():
        for j in range(y,bottom):
            height = hi-(hi-lo)*clamp((j-y-pad+.5)/(bottom-y-2*pad))
            for i in range(x,right):
                t = clamp((i-x-pad+.5)/(right-x-2*pad))
                rgb,h,r,mask = shade(kind,t,height)
                k = j*size+i
                # A repeating diagonal twill gives readable cloth highlights.
                weave = ((i//2+j)%3)-1
                noise = yarn[j%12][i%12]
                light = (.014*noise+.018*weave) if r>139 else 0
                texel[3*k:3*k+3] = bytes(min(255,round(c*(1+light))) for c in rgb)
                # The otherwise unused R channel stores the coat tint mask.
                finish[3*k:3*k+3] = bytes((mask,r,0))
                bump[k] = h+light*.97

    normal = bytearray(3*n)
    for k in range(n):
        dx = bump[k-1]-bump[(k+1)%n]
        dy = bump[(k+size)%n]-bump[k-size]
        r = 127/hypot(dx,dy,1)
        normal[3*k:3*k+3] = bytes((128+round(r*dx),128+round(r*dy),128+round(r)))
    for suffix,data in [("",texel),("-relief",normal),("-finish",finish)]:
        save(out/("mara"+suffix+".png"),size,data)
