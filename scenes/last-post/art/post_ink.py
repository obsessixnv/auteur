"""One atlas per stamping. The two end caps share the panel on the right."""
from math import hypot
from random import Random

from forms import RGB
from printing import Press
import paint

RED, INK, MILK, GOLD, SEA, AQUA = map(RGB,
    ("E83A27", "143350", "FFF2C9", "FFC046", "068B90", "7EDBD7"))
GREEN = RGB("00806E")
# Width and height of a long face followed by the side of the end patch.
LAYOUT = {
    "express": (1120,128,128),
    "rack": (96,384,96),
    "beacon": (96,384,96),
    "dock": (192,32,192),
    "foot": (192,32,192)
}


def envelope(p, x, y, scale, ink, flap):
    a,b = 34*scale,21*scale
    p.stroke((x-a,y), (x+a,y), 2*b, ink)
    p.path([(x-a-b*.55,y-b*.74), (x,y+b*.22), (x+a+b*.55,y-b*.74)],5*scale,flap)
    for s in (-1,1):
        p.stroke((x+s*a,y+b*.80), (x+s*a*.43,y-b*.11), 3*scale,flap)


def wings(p, x, y):
    for side in (-1,1):
        for i in range(3):
            p.stroke((x+side*35,y-14+i*10), (x+side*(59-7*i),y-14+i*10),
                     6,GOLD)
    envelope(p,x,y,.65,MILK,RED)


def parcel(p, kilograms):
    for y in [12,116]:
        p.stroke((0,y),(1120,y), 5, GOLD)
    p.text("EXPRESS",560,64,59,MILK,12,space=9.6)
    wings(p,286,64)
    # Punched destination seal bearing the same two peaks as the station.
    p.circle(831,64,40,5,MILK)
    p.path([(794,78), (812,56), (829,69), (843,42), (864,74)],6,MILK)
    p.path([(808,89), (850,89)], 4, GOLD)
    for x in (93,1027):
        p.stroke((x,33),(x,95),65,MILK)
        p.text(kilograms,x,52,24,INK,5)
        p.text("KG",x,79,14,INK,3)
    # The centre of each strap has a brass buckle.
    for x in (156,964):
        p.stroke((x,45),(x,83),30,GOLD)
        p.stroke((x,52),(x,76),17,INK)
        p.stroke((x,56),(x,72),11,SEA)
        p.stroke((x-9,64),(x+9,64),6,GOLD)
    for s in (-1,1):
        x=560+539*s
        for y in (28,100):
            p.circle(x,y,5,7,INK)
            p.stroke((x,y),(x,y),10,GOLD)
    p.circle(1184,64,47,5,GOLD)
    envelope(p,1184,64,.78,MILK,INK)

    # The lid is seen from both ends of the route. Two wing stamps flank
    # a stitched leather grip with brass screws at either end.
    for x in (94, 1026):
        for i in range(-1, 2):
            c=x+24*i
            p.stroke((c-3,144), (c+3,240), 11,MILK)
    for x in (297,823):
        wings(p,x,192)
    for x in (156,964):
        p.stroke((x,160), (x,224), 15,GOLD)
        p.stroke((x,160), (x,224), 5,INK)
    p.stroke((400,192),(720,192),61,INK)
    p.stroke((420,192),(700,192),46,GOLD)
    p.stroke((449,192),(671,192),56,INK)
    p.stroke((449,192),(671,192),46,RGB("AC4931"))
    for x in [407,713]:
        p.stroke((x,192),(x,192),26,INK)
        p.stroke((x,192),(x,192),16,GOLD)
        p.stroke((x-3,189),(x+3,195),4,INK)
    for y in (178,206):
        for x in range(444,685,18):
            p.stroke((x,y),(x+7,y),3,MILK)


def support(p, rack):
    fill=MILK if rack else GOLD
    for y in [129,190,251]:
        p.path([(13,y+20),(48,y-15),(83,y+20)],16,fill)
    # The receiving stands use the same letter as the load.
    if not rack:
        envelope(p,48,302,.54,MILK,SEA)
    for y in [15,369]:
        for x in [18,78]:
            p.stroke((x,y),(x,y),10,INK)
            p.stroke((x,y),(x,y),5,GOLD)


def plinth(p, top):
    if top:
        p.circle(288,96,72,8,GOLD)
        p.circle(288,96,62,4,MILK)
        envelope(p,288,96,1.05,MILK,GREEN)
    for x in range(6,192,24):
        p.stroke((x-6,23),(x+6,10),11,MILK if top else GOLD)


def coating(name,x,y):
    # Return pigment, roughness, metallic and relative relief. The normal
    # and roughness maps preserve the stamp under grazing illumination.
    if name == "express":
        if x>=1120:
            return INK,119,50,0
        edge=min(x,1120-x)
        if edge<40:
            if edge<7 or edge>=34:
                return INK,129,130,.20
            return GOLD,88,162,.34
        if abs(edge-156)<27:
            d=abs(edge-156)
            if d>19:
                return INK,129,110,-.1
            if 12<d<16:
                return AQUA,128,0,.1
            return SEA,164,0,.04
        return RED,108,0,0
    if name in ("rack","beacon"):
        if x>=96 or 31<y<52 or 347<y<360:
            return GOLD,85,154,.25
        if y<66 or y>335:
            return INK,129,76,0
        return RED if name=="rack" else GREEN,117,0,.1
    if x>=192 and name=="dock":
        if max(abs(x-288),abs(y-96))>83:
            return GOLD,92,139,.1
        return GREEN,120,0,0
    if name=="foot":
        return INK,122,105,.03
    return GREEN,102,0,.02


class Atlas:
    def __init__(self,name,seed,kilograms):
        self.name=name
        self.seed=seed
        self.w,self.h,self.cap=LAYOUT[name]
        self.panel=Press(self.w+self.cap,256 if name=="express" else max(self.h,self.cap))
        if name=="express":
            parcel(self.panel,kilograms)
        elif name in ("beacon","rack"):
            support(self.panel,name=="rack")
        else:
            plinth(self.panel,name=="dock")

    def side(self,x,y,lid=False):
        return ((self.w*.5+x*(self.w*.5-2))/self.panel.w,
                (self.h*(.5+lid)-y*(self.h*.5-2))/self.panel.h)

    def end(self,x,y):
        u,v=self.cap*.5+x*(self.cap*.5-2),self.cap*.5-y*(self.cap*.5-2)
        return ((self.w+u)/self.panel.w, v/self.panel.h)

    def write(self):
        p=self.panel
        colour, height, surface=[],[],[]
        rng=Random(self.seed)
        for y in range(p.h):
            rgb, z, finish=[],[],[]
            for x in range(p.w):
                base,r,m,h=coating(self.name,x,y)
                grain=rng.uniform(-1,1)
                c=p.colour(x,y,base)
                rgb.append(tuple(k+grain*3 for k in c))
                z.append(h+.012*grain+.21*(c!=base))
                finish.append((255,r+grain*5,m))
            colour.append(rgb)
            surface.append(finish)
            height.append(z)

        def tangent(x,y):
            dx=height[y][x-1]-height[y][(x+1)%p.w]
            dy=height[(y+1)%p.h][x]-height[y-1][x]
            factor=126/hypot(dx,dy,1)
            return 128+factor*dx,128+factor*dy,128+factor

        paint.picture(self.name,p.w,p.h,colour)
        paint.picture(self.name+"-finish",p.w,p.h,surface)
        paint.picture(self.name+"-relief",p.w,p.h,
                      ([tangent(x,y) for x in range(p.w)] for y in range(p.h)))
