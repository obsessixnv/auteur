"""Saddle boots, layered arm pieces, articulated dark gloves and a light vessel."""
from math import cos, exp, pi, sin, tau

from pilgrim_mesh import Piece, X, Y, Z, add, arc, lerp, mul, oval, sample, unit, cross


def folds(p,t,j):
    x,y,z=p
    d=(1.9*sin(7*t+.83*j)+1.2*sin(13*t-.35*j)+1.1*cos(5*t+j))
    return (x+d*sin(t),y+3*cos(t*2+j*.42)+2.4*sin(3*t-.5*j),z-d*cos(t))


def ring(g,y,w,d,h,mat,z=0,edge="brass",n=20):
    g.oval_band((0,y,z),w,d,h,mat,n)
    for k in (-1,1):
        g.line([oval((0,y+h*k*.5,z),w,d,tau*i/n)for i in range(n)],1.5,edge,5,True)


def breeches():
    g=Piece()
    g.loft([(-467,42,45),(-456,56,58),(-438,64,70),(-419,62,69),
            (-405,61,65),(-390,69,76),(-377,65,68),(-360,69,77),(-337,67,72),
            (-314,72,83),(-282,78,87),(-243,83,91),(-204,85,97),(-180,88,102),
            (-159,90,104),(-121,95,110),(-90,94,115),(-56,98,109),
            (-34,97,103),(-14,91,92),(8,86,80),(32,76,58),(51,53,37)],
           "pants",24,warp=folds)
    for s in (-1,1):
        g.line([(s*w,y,z)for w,y,z in [(88,-38,0),(95,-77,0),(96,-119,2),(89,-162,4),
            (85,-210,8),(79,-256,11),(75,-304,9),(68,-337,8),(67,-391,4)]],2.2,"wrap",6)
    ring(g,-298,82,91,31,"stitch",edge="welt")
    g.box((0,-298,-92),(34,22,6),"bronze",radius=5,bevel=2)
    g.gem((0,-298,-96),9,7,2,"brass",-1)
    g.save("breeches","Gathered black breeches with a saddle strap")


def greave():
    g=Piece()
    cuts=[(-462,48,57),(-443,48,51),(-423,47,51),(-411,52,59),(-403,54,60),
          (-394,48,53),(-386,55,65),(-378,55,62),(-365,48,58),(-352,54,63),
          (-335,49,56),(-312,51,58),(-275,56,63),(-240,59,68,0,3),
          (-194,64,76,0,6),(-165,68,79,0,7),(-138,69,80,0,6),
          (-113,68,77,0,4),(-88,67,74,0,3),(-58,61,67),(-25,58,67),
          (-4,60,65),(19,53,58),(42,41,43)]
    g.loft(cuts,"shoe",24,warp=folds)
    # Hammered kneecap and turned-down cuff.
    ring(g,-83,74,83,37,"stitch",3,edge="welt")
    ring(g,-138,72,87,20,"hide",5,edge="bronze")
    ring(g,-319,58,65,23,"leather",edge="welt")
    ring(g,-402,57,65,21,"stitch",edge="bronze")
    g.bead((0,-35,-58),(59,72,32),"iron",16,9)
    g.gem((0,-31,-80),42,58,16,"pewter",-1,10)
    g.gem((0,-29,-96),13,38,5,"bronze",-1,6)
    g.gem((0,-28,-100),6,20,3,"gold",-1,6)
    for s in (-1,1):
        g.line([(s*x,y,z) for x,y,z in [(47,-143,-58),(42,-198,-52),(36,-262,-49),
                 (30,-312,-48),(24,-365,-50),(24,-401,-52)]],2.5,"welt",5)
        for y in (-83,-141,-319):
            g.gem((s*24,y,-73 if y> -180 else -63),6,5,3,"brass",-1,6)
        g.line([(s*7,y,z)for y,z in [(-158,90),(-238,74),(-324,57),(-382,66),(-428,51)]],
               2.2,"welt",5)
    for j in range(5):
        y=-166-31*j
        p=(0,y,-73+j*2)
        g.line([add(p,(-23,-9,4)),add(p,(0,0,-1)),add(p,(23,9,4))],1.6,"welt",5)
        g.line([add(p,(23,-9,4)),add(p,(0,0,-2)),add(p,(-23,9,4))],1.5,"hide",5)
    g.save("greave","Turned and saddle-stitched high boot with a chased metal knee")


def boot(side):
    g=Piece()
    def last(p,t,j):
        x,y,z=p
        heel=max(0,min(1,(z+76)/149))
        return x*(1-.23*heel)-side*6*(1-heel),y,z
    g.loft([(-89,58,139,0,-65),(-85,63,143,0,-65),(-76,64,145,0,-65),
            (-70,65,146,0,-65),(-65,64,145,0,-65)],"sole",28,power=.67,warp=last)
    g.loft([(-69,64,145,0,-65),(-65,65,146,0,-65),(-60,64,145,0,-65),(-58,63,144,0,-65)],
           "welt",28,power=.67,warp=last)
    g.loft([(-61,63,143,0,-65),(-55,64,144,0,-65),(-42,63,141,0,-65),(-31,62,137,0,-65),
            (-23,60,130,0,-61),(-18,55,113,0,-49),(-10,54,93,0,-31),
            (3,55,77,0,-18),(16,51,69,0,-13),(32,50,62,0,-4),(47,50,59),
            (55,48,57),(69,47,55)],"shoe",28,power=.74,warp=last)
    g.line(arc((-56-side*5,-43,-150),(-8,-8,-137),(52-side*5,-43,-150)),2,"welt",6)
    g.line(arc((-48,-51,-25),(-12,39,-92),(49,-51,-47)),8,"leather",8)
    g.gem((6,-4,-86),22,12,5,"bronze",-1,8)
    for i in range(7):
        z=-173+36*i
        w=90 if i<4 else 75
        g.box((-side*3,-89,z),(w,5,17),"sole",radius=2)
    g.save("boot_"+("l" if side<0 else "r"),"Broad leather boot with stitched toe and lugged sole")


def sleeve():
    g=Piece()
    g.loft([(-364,28,30),(-349,46,48),(-332,55,55),(-315,59,60),
            (-299,53,56),(-282,57,59),(-269,56,59),(-254,64,67),(-237,59,61),
            (-224,66,69),(-211,63,68),(-194,65,69),(-173,68,74),(-140,73,78),
            (-101,78,82),(-74,85,86),(-41,83,85),(-23,78,80),(5,74,75),
            (26,64,65),(42,46,48),(54,28,29)],"wine",24,warp=folds)
    for y,r,h,m in [(-184,74,24,"band"),(-265,63,18,"leather")]:
        ring(g,y,r,r+5,h,m)
    for j in range(3):
        g.gem((0,-82-26*j,-85+j*2),9,11,4,"brass",-1)
    g.save("sleeve","Slashed wine-red sleeve with embroidered bands")


def pauldron(side):
    g=Piece()
    # Scaled shoulder relief. The casting arm wears a shorter, darker plate.
    for layer in range(3):
        base=-159+layer*37+(15 if side>0 else 0)
        def panel(a,t,h=0):
            r=90+5*layer+7*sin(pi*t*.55)+h
            x=side*r*cos(a)
            y=base+76*t-16*cos(a)+3*cos(4*a)
            return x,y,r*sin(a)
        mat=("lead","iron","pewter")[layer] if side<0 else ("leather","hide","iron")[layer]
        g.grid([[panel((i/20-.5)*pi,t/6)for i in range(21)]for t in range(7)],mat,
               flip=side>0,back="flock")
        g.line(sample(20,lambda u:panel((u-.5)*pi,.025,1)),2.8,"brass",6)
        g.line(sample(20,lambda u:panel((u-.5)*pi,.165,2)),1.3,"bronze",5)
        for a in (-1.42,-.8,0,.8,1.42):
            g.bead(panel(a,.28,2),3.7,"gold",6,4)
    # A dished shoulder cap closes the last lame and turns back into
    # the mantle. A small ridge runs out along each hammered flute.
    def dome(a,t,relief=0):
        x,y,z=panel(a,1)
        b=t*1.52
        lift=sin(b)
        crown=73+side*3+5*cos(3*a)*sin(pi*t)
        r=(cos(b)+.01*sin(pi*t)*cos(8*a))*(1+relief/109)
        return x*r-side*24*lift,y+(crown-y)*lift+relief*lift,z*r
    g.grid([[dome((i/24-.5)*pi,t/9)for i in range(25)]for t in range(10)],
           mat,flip=side>0,back="hide")
    g.line(sample(24,lambda u:dome((u-.5)*pi,.1,1.8)),2.4,"bronze",6)
    for k in range(-4,5):
        a=k*pi/8
        g.line(sample(8,lambda u:dome(a,.1+.71*u,1.35)),1.6,
               "bronze" if k%2 else "brass",5)
        if k%2==0:
            g.bead(dome(a,.21,2.1),4.3,"gold",7,4)
    for s in (-1,1):
        g.line(sample(8,lambda u:panel(s*pi/2,u)),2.2,"bronze",6)
    if side<0:
        g.gem((-19,-66,-93),27,32,8,"silver",-1)
        g.gem((-19,-66,-102),11,20,5,"bronze",-1)
    g.save("scale_"+("l" if side<0 else "r"),"Overlapping shoulder lames with returned brass rims")


def bracer():
    g=Piece()
    g.loft([(-292,33,36),(-268,38,41),(-252,39,41),(-243,42,44),(-233,39,42),
            (-218,44,46),(-192,46,50),(-155,50,54),(-134,53,58),(-112,56,61),
            (-91,59,62),(-75,61,64),(-55,60,61),(-41,53,55),(-23,54,56),
            (-12,50,51),(2,51,53),(20,44,45),(33,29,30)],"glove",22,warp=folds)
    for j in range(5):
        y=-224+j*32
        r=44+j*4
        g.loft([(y-9,r,r+3),(y+5,r+4,r+6),(y+8,r+4,r+6),
                (y+15,r+2,r+4),(y+28,r+5,r+7)],"iron" if j%2 else "lead",16,power=.72)
        g.oval_band((0,y+7,0),r+4.5,r+6.6,4,"bronze",16,power=.72)
    ring(g,-61,68,71,29,"band")
    ring(g,-241,48,50,25,"stitch")
    for s in (-1,1):
        g.line([(s*(16+j*4),-227+j*34,-(50+j*3)) for j in range(6)],1.8,"brass",5)
    g.gem((0,-147,-64),21,66,7,"bronze",-1,6)
    g.gem((0,-147,-71),12,48,4,"pewter",-1,6)
    g.gem((0,-128,-76),7,17,3,"brass",-1)
    g.save("bracer","Dark layered vambrace with rolled cuff and chased centre rib")


def gauntlet(s):
    g=Piece()
    cuts=[(-100,30,14),(-91,41,20),(-74,46,23),(-52,46,25),(-28,39,26),
          (-8,35,27),(13,36,32),(25,33,31)]
    g.loft(cuts,"glove",18,power=.78)
    g.gem((0,-49,24),38,43,9,"iron",1,10)
    g.gem((0,-49,34),18,27,4,"bronze",1,6)
    for j in range(4):
        x=s*(30-j*20)
        y=-82+(j-1)*1.6
        length=[78,85,80,65][j]
        d=1.0 if s==1 else 1.65
        pts=[(x,y,1),(x*1.08,y-13,-1),(x*1.15,y-.44*length,-6*d),
             (x*1.17,y-.72*length,-17*d),(x*1.14,y-.93*length,-33*d),
             (x*1.12,y-length,-42*d)]
        g.line(pts,[10.7,10.5,9.3,9,8.5,6.2],"glove",9)
        for k in (1,2,3):
            p=pts[k]
            g.bead(add(p,(0,0,6.9)),(9.2,11,6.4),"lead" if k==1 else "iron",8,5)
            if k==1:
                g.bead(add(p,(0,0,13)),2.8,"brass",6,4)
        g.bead(pts[-1],(6.6,7,6.8),"glove",7,4)
        g.line([(x*.67,-22,24),(x*.95,-63,28),(x,-85,18)],2.3,"pewter",5)
    g.line([(s*23,-34,-10),(s*42,-49,-17),(s*52,-69,-38),
            (s*47,-86,-55),(s*43,-94,-62)],[19,16,14,12,7],"glove",10)
    g.bead((s*44,-59,-26),11.5,"iron",8,5)
    if s==1:
        g.ellipse((0,-74,-22),26,28,2.4,"brass",14)
        g.gem((0,-74,-25),17,20,4,"amber",-1)
    g.save("hand_"+("l" if s<0 else "r"),"Five-fingered articulated gauntlet with plated knuckles")


def vessel():
    g=Piece()
    g.bead((0,0,0),(29,34,29),"glint",18,11)
    for k in range(6):
        a=k*tau/6
        def fillet(t):
            r=12+27*sin(t*pi)
            return (r*cos(a+.51*t),81*t-40,r*sin(a+.51*t))
        g.line(sample(12,fillet),2.6,"brass",6)
        g.bead(fillet(.5),4,"opal",7,4)
    for y,r,m in [(-39,14,"bronze"),(-32,24,"gold"),(0,39,"bronze"),(32,23,"brass"),(39,14,"gold")]:
        g.line([oval((0,y,0),r,r,tau*j/18)for j in range(18)],2.4,m,6,True)
    g.bead((0,-42,0),(11,8,11),"amber",10,6)
    g.bead((0,42,0),(11,8,11),"amber",10,6)
    g.save("vessel","A six-ribbed light vessel of brass and incandescent glass")
