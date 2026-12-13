"""Chipped rolled enamel on both sides of the cup. A dark pour catches the window."""
from math import hypot, sin, cos, exp, pi, tau
import random
from craft import Mesh, noise, sat, surface, tint, blend
from printing import Press
from stage import CUP

ORIGIN = CUP[0],0,CUP[1]


def enamel():
    w,h = 580,212
    p = Press(w,h)
    cream = (236,213,167)
    x,y = 301,69
    p.circle(x,y,36,2,cream)
    p.circle(x,y,31,1,cream)
    p.path([(x+i,y-j) for i,j in [(-23,-2),(-14,4),(-10,1),(3,21),(11,4),(14,9),(22,-2)]],3,cream)
    p.path([(x+i,y-j) for i,j in [(-7,6),(-1,4),(3,8),(6,3),(10,6)]],2,cream)
    p.text("ALPINA",x,y+11,7,cream,1.3,space=8)
    p.stroke((x-8,y+19),(x+8,y+19),1,cream)
    p.stroke((x-15,y+19),(x-12,y+19),2,cream)
    p.stroke((x+15,y+19),(x+12,y+19),2,cream)
    def sample(i,j,u,v):
        n = noise(112*u,44*v)
        chip = n+.5*noise(i*.5,j*.56)
        k = sat((chip-.84)*5)
        c = (32,88,96)
        if v>.628:
            c = (29,37,42)
        if v>.747:
            c = (210,197,167)
        c = p.colour(2*x-i,2*y-j,c)
        if .57 < v < .6 or .066<v<.079:
            c = cream
        rate = 1 if (.624<v<.78 or v<.06) else .18
        c = blend(c, (68,45,33), k*rate)
        shine = .17*exp(-((u-.419)/.014)**2)+.18*exp(-((u-.391)/.007)**2)
        gain = 1+.038*n+.018*noise(i*.7,j*.5)+shine
        gain *= .6+.4*sat(v*6)
        if v>.75:
            gain *= 1-.7*sat((v-.75)*6)
        return tint(c,gain),64+38*k,18+rate*k*129,2*chip,1.5*n
    surface("enamel",w,h,sample)


def coffee():
    w = 224
    p = Press(w,w)
    rng = random.Random(1971)
    for i in range(260):
        a = rng.uniform(-.6,2.4) if i<130 else rng.random()*tau
        r = 106-11*rng.random()**3
        size = .4+2.6*rng.random()**4
        p.circle(w/2+r*sin(a), w/2-r*cos(a), size, .87, (213,163,99),.65)
    def sample(i,j,u,v):
        n = noise(18*u,17*v)
        r = hypot(i-w/2,j-w/2)
        c = blend((33,17,11),(131,74,38),sat((r+n*5-93)/14))
        if v<.33+.003*n and u<.53 and abs(u-.34)>.018 and abs(v-.22)>.016:
            c = blend(c,(158,156,135),.34)
        c = p.colour(i,j,c)
        return c,38,25,n*2,n*2
    surface("coffee",w,w,sample)


def mug():
    m = Mesh()
    m.lathe([(34,0,.01),(36,0,.02),(38,.8,.034),(39.5,2,.05),(40,4,.065),
             (40,6,.08),(40.5,12,.13),(41.1,50,.51),(41.3,61,.606),(41.4,63,.622),
             (42.7,63.5,.638),(43.3,64.7,.65),(43.4,65.6,.666),(42.7,66.8,.69),
             (41.3,67.1,.705),(40.1,66.9,.724),(39.5,66.1,.739),(39.1,65,.755),
             (39,63,.782),(38.9,54,.9),(38,45,.987)],112)
    m.save(20,"cup",ORIGIN,"enamel","Enamel trail mug with a rolled steel lip and chipped crest")
    m = Mesh()
    m.lathe([(39.3,55,0),(38,54.1,.5),(37.4,54,.77),(.03,54,1)],96)
    m.uv = [(.5+x/80,.5+z/80) for x,y,z in m.p]
    m.save(21,"pour",ORIGIN,"coffee","Strong coffee and bubbles along the meniscus")
    m = Mesh()
    def handle(i,j,u,v):
        a,b = (u-.5)*pi*1.12,v*tau
        radius = 43+24*cos(a)
        r = radius+3.1*cos(a)*sin(b)
        y = 33+21*sin(a)+3.1*sin(a)*sin(b)
        w = 6.5*cos(b)
        theta = 4.32
        return (r*sin(theta)+w*cos(theta),y,-r*cos(theta)+w*sin(theta)),(.74+.22*u,.16+.34*v)
    m.grid(56,24,handle)
    m.save(22,"handle",ORIGIN,"enamel","Bent enamel strap handle")
