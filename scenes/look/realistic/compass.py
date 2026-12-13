"""Turned brass pocket compass, ivory dial and lacquered two-facet needle."""
from math import hypot, sin, cos, exp, atan2, tau, pi
import random
from craft import Mesh, noise, sat, surface, tint, blend, body
from printing import Press
from stage import COMPASS, RING, rotate, THICKNESS

RED = (177,30,17)
BLACK = (23,35,36)
BONE = (237,218,170)
GOLD = (188,142,69)
ANGLE = -.34
BEARING = .7
SIZE = 464
X,Z = COMPASS
ORIGIN = X, THICKNESS, Z


def dial():
    p = Press(SIZE,SIZE)
    c = (SIZE-1)*.5
    def mark(r,a):
        return c+r*sin(a+ANGLE), c-r*cos(a+ANGLE)
    for i in range(180):
        a = i*tau/180
        k = 20 if i%15==0 else 15 if i%5==0 else 7
        p.stroke(mark(215-k,a),mark(215,a),3 if i%5==0 else 1.5,BONE)
        if i%15==0:
            deg = i*2
            p.text(str(deg),*mark(178,a),15,BONE,2.2,angle=a+ANGLE)
    for i,s in enumerate("NESW"):
        p.text(s,*mark(129,pi*i/2),33,RED if i==0 else BLACK,5.6,angle=ANGLE)
    for i,s in enumerate(("NE","SE","SW","NW")):
        p.text(s,*mark(128,pi*i/2+pi/4),13,BLACK,2.2,angle=ANGLE)
    for i in range(32):
        p.stroke(mark(145,i*pi/16),mark(152,i*pi/16),2.3,BLACK)
    for i in range(8):
        a = pi*i/4
        p.stroke(mark(38,a+.37),mark(70,a+.37),1.2,BLACK)
    for r,width,ink in [(220,2,GOLD),(161,3,GOLD),(154,2,BLACK),(108,2,BLACK),
                        (102,1,GOLD),(71,1.5,GOLD),(36,2,BLACK),(30,2,BLACK)]:
        p.circle(c,c,r,width,ink)
    def sample(i,j,u,v):
        x,y = i-c,j-c
        r = hypot(x,y)
        a = atan2(x,-y)
        h = noise(x*.031,y*.031)
        n = noise(x*.78,y*.78)
        ink = BLACK if r>162 else BONE
        if r < 108:
            a0 = a-ANGLE
            for sector, length, width in ((pi/8,60,8),(pi/4,81,12),(pi/2,104,17)):
                d = (a0+sector/2)%sector-sector/2
                t = abs(sin(d)*r)
                edge = width*(1-r*cos(d)/length)
                if edge >= t:
                    ink = BLACK if d>0 or t>edge-2.7 else GOLD
        ink = p.colour(i,j,ink)
        gain = (1+.045*h+.041*n-.34*sat((r-197)/29))
        dx,dz = rotate(x,y,-BEARING)
        gain *= 1-.34*exp(-abs(dx+1)/7)*sat((167-abs(dz))/39)
        return tint(ink,gain),156+13*h,10,2*n,2*h
    surface("dial",SIZE,SIZE,sample)


def brass():
    w,h = 736,128
    p = Press(w,h)
    rng = random.Random(217)
    for i in range(160):
        x,y = rng.randrange(w),rng.randrange(h)
        p.stroke((x,y),(x+rng.uniform(-20,25),y+rng.uniform(-6,6)),.85,
                 rng.choice(((255,222,128),(65,42,21))),rng.uniform(.24,.56))
    def sample(i,j,u,v):
        n = noise(i*.62,j*.61)
        patina = noise(i*.039,j*.06)*.57+noise(i*.19,j*.22)*.33+n*.31
        k = sat((patina-.35)*3)
        colour = blend((218,156,76),(74,75,47),k)
        # Fine turned tool marks with a band of knurling around the lower bezel.
        band = .192 < v < .38
        ripple = sin(tau*130*u)
        groove = min(abs(v-i) for i in (.055,.168,.417,.533,.697,.838))
        shade = 1-.62*exp(-groove/.012)
        shade *= .84+.16*sat((v-.09)*8)
        shade *= .9+.18*sin(5*tau*u)+.07*n+.044*sin(tau*v*18)
        if band:
            shade *= .81+.21*ripple
        return (tint(p.colour(i,j,colour),shade),84+50*k+17*n,158-59*k,
                7*n+(34*cos(tau*130*u) if band else 0),8*patina+3*sin(j*1.35))
    surface("brass",w,h,sample)


def pointer():
    def paint(i,j,u,v):
        tint0 = (217,37,21) if v<.5 else (32,49,56)
        k = .74 if u>.5 else 1.03
        if abs(.5-v)>.462:
            tint0 = (245,223,174)
        return tint(tint0,k),68,62,0,0
    surface("needle",12,64,paint)


def instrument():
    m = Mesh()
    profile = [(36,0,.01),(39,.2,.04),(41,.7,.055),(43,1.5,.087),(43.3,2.4,.11),
               (43,3.2,.132),(42,3.7,.15),(41.8,4,.167),(42.5,4.35,.181),
               (42.7,4.65,.192),(42.7,9.3,.38),(42.5,9.55,.395),(41.8,9.8,.417),
               (42.5,10,.43),(43,10.4,.444),(43.3,11.1,.46),(43.3,12.2,.48),
               (43,12.8,.496),(42.5,13.2,.51),(42.5,13.55,.533),(43,14.05,.548),
               (43.8,14.5,.568),(44.1,15.2,.588),(44,16.3,.61),(43.5,17,.64),
               (42.7,17.4,.665),(41.9,17.45,.68),(41.5,17.1,.697),(41.1,17.5,.71),
               (40.4,17.8,.73),(39.7,17.8,.75),(39.1,17.5,.768),(38.7,16.9,.79),
               (38.7,16.15,.82),(38,15.9,.838),(37.9,15.5,.859),(36.6,14.9,.898),
               (36.4,14.4,.91),(36.4,10.2,.988)]
    m.lathe(profile,144)
    m.save(10,"bezel",ORIGIN,"brass","Brass compass with rolled rim and a knurled grip")
    m = Mesh()
    m.lathe([(37,11,0),(.08,11,1)],128)
    m.uv = [(.5+x/74,.5+z/74) for x,y,z in m.p]
    m.save(11,"face",ORIGIN,"dial","Printed rose and radial bearing scale")
    m = Mesh()
    def blade(i,j,u,v):
        x,z = rotate((2*u-1)*(.15+4.9*(1-abs(2*v-1))),26.5*(2*v-1),BEARING)
        return (x,12.35+(1-abs(2*u-1))*(1-abs(2*v-1)),z),(.07+.86*u,.015+.97*v)
    m.grid(2,8,blade)
    m.save(12,"pointer",ORIGIN,"needle","Vermilion enamel and blued steel needle")
    m = Mesh()
    m.lathe([(5.2,11.2,.06),(5.4,12.6,.15),(5.1,13.6,.35),(4.5,13.95,.49),
             (3.3,14,.62),(3,14.6,.7),(2.3,15,.8),(.2,15.1,.95)],56)
    m.save(13,"pivot",ORIGIN,"brass","Brass bearing cup")
    body(14,(X,15.7,Z),"ball 0.00176",colour=(55,36,22),rough=.28)
    body(15,(X,16.4,Z),"ball 0.00124",colour=(238,200,130),rough=.23)
    # Suspension bow and turned neck.
    m = Mesh()
    section = [(10.5+2.35*cos(i*pi/10),2.35*sin(i*pi/10),.01+.98*i/20) for i in range(21)]
    m.lathe(section,72)
    m.save(16,"bow",(RING[0],8,RING[1]),"brass","Suspension bow")
    yaw = atan2(RING[0]-X,Z-RING[1])
    def neck(x,y,z):
        a,b = rotate(x,-y,yaw)
        return a,z+7,b
    m = Mesh()
    m.lathe([(5,40,.02),(5,43,.12),(6,43.3,.15),(6,44.5,.23),(5.6,45,.29),
             (4,45.5,.42),(3.8,47,.52),(5,47.5,.62),(5.2,48,.67),(5,49,.75),
             (4.4,50,.81),(2,51,.88),(.1,51,.96)],48,neck)
    m.save(17,"stem",ORIGIN,"brass","Turned crown for the compass bow")
