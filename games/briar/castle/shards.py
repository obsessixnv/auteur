"""A three-light window for the House of Wax. Drawing units are centimetres."""

from authoring.architecture import Cartoon
from .crown import LEAD, OUTLINE, circle, enclosed, radial

STRAND = "e49a51"
HEART = "f9e3b1"
SEA = "307177"
LAPIS = "203752"
PITCH = "182030"


def tear(c, x, y, colour, scale=1):
    enclosed(c, [(x+u*scale,y+v*scale) for u,v in
                 ((0,-21),(7,-6),(11,4),(9,12),(4,16),(-4,16),(-9,12),(-11,4),(-7,-6))],
             colour, max(1.5, 2.2*scale))
    c.stroke(HEART, 1.6*scale, [(x-6*scale,y),(x-7*scale,y+6*scale),(x-4*scale,y+10*scale)])


def mandorla(c, x, y, height, colour):
    enclosed(c, [(x+u*height,y+v*height) for u,v in
        ((0,-1),(.38,-.4),(.443,.01),(.32,.517),(0,1),(-.32,.517),(-.443,.01),(-.38,-.4))],
             colour,2.1)


def eye(c):
    circle(c,64,100,37,SEA,3.8,24)
    for k in range(12):
        enclosed(c,[radial(64,100,k+u,12,r) for u,r in
                ((0,33),(-.39,43),(0,48),(.39,43))],
                 (STRAND,HEART,"db742e")[k%3],1.7)
    enclosed(c, [(29,98),(47,85),(65,80),(84,85),(99,99),(79,115),(65,119),(49,115)],
             "c9e8cf",3.4)
    circle(c,65,99,17,LAPIS)
    circle(c,65,99,10,PITCH)
    circle(c,60,93,3,HEART,1.3,8)
    tear(c,64,143,STRAND,.84)


def pair(c, index):
    # One half of the shears on each side of the central eye.
    def cut(points):
        return [(x if index==0 else 128-x, y) for x,y in points]
    enclosed(c,cut([(23,123),(29,125),(43,175),(69,229),(100,265),(90,281),
                    (78,261),(59,235),(39,183),(25,142)]), "bcdacb", 3)
    c.stroke(STRAND,3.1,cut([(27,133),(40,177),(61,230),(93,271)]))
    x = 95 if index==0 else 33
    circle(c,x,283,20,STRAND)
    circle(c,x,283,12,LAPIS)
    circle(c,64,230,9,STRAND)
    circle(c,64,230,4,HEART,1.6,7)
    x = 75 if index==0 else 53
    mandorla(c,x,99,39,SEA)
    tear(c,x,103,HEART,.769)


def panel(index):
    c = Cartoon((128,390),(.015+.33*index,.017,.3072,.936),OUTLINE,PITCH)
    enclosed(c,[(64,9),(89,31),(108,59),(119,95),(119,378),(9,378),
                (9,95),(20,59),(39,31)],"315462",3)
    for j in range(7):
        y = 81+j*44
        enclosed(c,[(64,y-36),(113,y),(64,y+39),(15,y)],
                 [LAPIS,"28465a","1d2b45"][(index+j)%3],2.7)
        for side in (-1,1):
            x = 64+side*47
            enclosed(c,[(x,y-24),(x+6,y),(x,y+21),(x-6,y)],
                     [STRAND,"6f5247",SEA,"8c4637"][(index+j)%4],2)
    for side in (-1,1):
        for d in (42,49):
            x = 64+side*d
            c.stroke(STRAND,1.7,[(x,103),(x,366)])
        c.stroke(LEAD,4,[(64,349),(64+side*32,266),(64-side*14,183),(64+side*31,111)],
                 raised=True)
    tear(c,64,37,HEART,.797)
    if index==1:
        eye(c)
        for j in range(3):
            y = 192+j*49
            tear(c,64,y,("88e8e4","7fc7c6",HEART)[j],.935+.16*j)
    else:
        pair(c,index)
    circle(c,64,348,24,SEA)
    circle(c,64,348,19,STRAND)
    if index==1:
        tear(c,64,348,"9d4929",.791)
    else:
        circle(c,64,348,10,LAPIS)
        circle(c,64,348,5,HEART)
    for y in [62,121,174,225,279,326,371]:
        c.score((-2,y),(130,y),2.1)
    return c.data


def stock():
    return dict(slot=25,kind="stained",panes={f"vine{i}":panel(i) for i in range(3)},
                resolution=2048,span=4.1666667,roughness=.352,depth=.005,
                emission=[1.863,2.648,3.011])
