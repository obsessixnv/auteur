"""Saddle boots, layered arm pieces, articulated dark gloves and a light vessel."""
from math import cos, exp, pi, sin, tau

from pilgrim_mesh import Garment, X, Y, Z, add, arc, lerp, mul, oval, sample, unit, cross
import pilgrim_reed


def folds(p,t,j):
    x,y,z=p
    d=(1.9*sin(7*t+.83*j)+1.2*sin(13*t-.35*j)+1.1*cos(5*t+j))
    return (x+d*sin(t),y+3*cos(t*2+j*.42)+2.4*sin(3*t-.5*j),z-d*cos(t))


def ring(g,y,w,d,h,mat,z=0,edge="brass",n=20):
    g.oval_band((0,y,z),w,d,h,mat,n)
    for k in (-1,1):
        g.line([oval((0,y+h*k*.5,z),w,d,tau*i/n)for i in range(n)],1.5,edge,5,True)


def breeches():
    g=Garment()
    def trouser(p,a,j):
        x,y,z=folds(p,a,j)
        f=.306+.91*exp(-((y+315)/134)**2)
        d=f*(3.52*cos(5*a-.7*j)+3.61*sin(3*a+1.17*j))
        return x+d*sin(a),y+9*f*sin(2*a+.41*j+.1),z-d*cos(a)
    g.loft([(-467,42,45),(-456,56,58),(-438,64,70),(-419,62,69),
            (-405,61,65),(-390,69,76),(-377,65,68),(-365,72,81),(-352,68,72),(-338,75,80),(-326,72,74),
            (-314,72,83),(-282,78,87),(-269,79,85),(-259,85,94),(-243,83,91),(-220,89,99),(-204,85,97),(-180,88,102),
            (-159,90,104),(-121,95,110),(-90,94,115),(-56,98,109),
            (-34,97,103),(-14,91,92),(8,86,80),(32,76,58),(51,53,37)],
           "pants",32,warp=trouser,repeat=(2,1))
    for s in (-1,1):
        g.line([(s*w,y,z)for w,y,z in [(88,-38,0),(95,-77,0),(96,-119,2),(89,-162,4),
            (85,-210,8),(79,-256,11),(75,-304,9),(68,-337,8),(67,-391,4)]],2.2,"wrap",6)
    ring(g,-298,82,91,31,"stitch",edge="welt")
    g.box((0,-298,-92),(34,22,6),"bronze",radius=5,bevel=2)
    g.gem((0,-298,-96),9,7,2,"brass",-1)
    g.save("breeches","Gathered black breeches with a saddle strap")


def greave():
    g=Garment()
    cuts=[(-462,48,57),(-443,48,51),(-423,47,51),(-411,52,59),(-403,54,60),
          (-394,48,53),(-386,55,65),(-378,55,62),(-365,48,58),(-352,54,63),
          (-335,49,56),(-312,51,58),(-275,56,63),(-240,59,68,0,3),
          (-194,64,76,0,6),(-165,68,79,0,7),(-138,69,80,0,6),
          (-113,68,77,0,4),(-88,67,74,0,3),(-58,61,67),(-25,58,67),
          (-4,60,65),(19,53,58),(42,41,43)]
    g.loft(cuts,"shoe",24,warp=folds,repeat=(2,1))
    # Hammered kneecap and turned-down cuff.
    ring(g,-83,74,83,37,"stitch",3,edge="welt")
    ring(g,-138,72,87,20,"hide",5,edge="bronze")
    ring(g,-319,58,65,23,"leather",edge="welt")
    ring(g,-402,57,65,21,"stitch",edge="bronze")
    # The kneecap is a single chased leaf. The point rides above the
    # turned boot cuff and the rolled upper lip sweeps to the outside.
    def leaf(u,t,h=0):
        a=2*u-1
        w=45+24*sin(pi*t)-19*t*t
        y=-116+139*t+18*a*a*cos(pi*t)
        r=72+18*sin(pi*t)+8*t+3.4*cos(16*u)
        return w*a,y,-r*(1-.466*a*a)-h
    g.grid([[leaf(i/22,j/14)for i in range(23)]for j in range(15)],"lead",flip=True,back="hide")
    for k in (0,1):
        g.line(sample(22,lambda t:leaf(t,k,1)),2.41,"bronze",6)
        g.line(sample(14,lambda t:leaf(k,t,1)),2.1,"hide",5)
        g.line(sample(14,lambda t:leaf(abs(k-.08),t,1.4)),1.31,"brass",5)
        for j in range(4):g.bead(leaf(abs(k-.108),.13+.243*j,2),3.6,"bronze",6,4)
        g.line(sample(12,lambda t:leaf(.5+(k-.5)*.49*sin(pi*t),.161+.72*t,1.7)),1.55,"bronze",6)
    g.line(sample(14,lambda t:leaf(.5,t,2.4)),
           [1.71+3.12*sin(pi*j/14)for j in range(15)],"iron",6)
    g.bead(leaf(.5,.71,6),(5,9,3),"brass",8,5)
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
    g=Garment()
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
    # The vamp rolls over the instep. A line of waxed thread just above
    # the welt catches the floor light, even with the shoe in profile.
    for s in (-1,1):
        side_line=[last(oval((0,-57,-65),64,144,s*(.42+.066*i),.71),0,0)
                   for i in range(35)]
        g.line(side_line,1.38,"leather",5)
        for i in range(1,len(side_line)-1,2):
            a=side_line[i]
            b=lerp(a,side_line[i+1],.806)
            g.line([add(a,(s*.64,.42,0)),add(b,(s*.64,.42,0))],.97,"welt",5)
        g.line([last((s*x,y,z),0,0)for x,y,z in [(29,-24,-174),(48,-27,-145),
                  (59,-38,-98),(61,-42,-51),(54,-25,-7),(49,-4,18),(43,27,36)]],
               1.86,"welt",6)
    for k in range(4):
        pts=arc((-53-side*5,-39+k*7,-116+13*k),(-8,8+14*k,-112+10*k),
                (54-side*5,-34+k*7,-113+12*k),11)
        g.line(pts,[1.26+2.41*sin(j*pi/11)for j in range(12)],"hide",6)
    g.save("boot_"+("l" if side<0 else "r"),"Broad leather boot with stitched toe and lugged sole")


def sleeve():
    g=Garment()
    # Full sleeve pulled into a small armpit gusset and gathered where
    # the gauntlet meets the elbow. Creases wind around the compressed side.
    def gather(p,a,j):
        x,y,z=p
        slack=.24+.84*exp(-((y+248)/97)**2)
        shift=.53*j+.86*sin(a-.12*j)
        d=slack*(3.3*sin(6*a+shift)+2.4*sin(11*a-.39*j)+3.9*cos(2*a+1.6*j))
        return x+d*sin(a),y+slack*(9*sin(2*a+.41*j)+5*cos(3*a-.16*j)),z-d*cos(a)
    g.loft([(-364,28,30),(-349,46,48),(-332,55,55),(-315,59,60),
            (-299,53,56),(-289,59,62),(-280,61,64),(-269,56,59),
            (-254,64,67),(-245,68,71),(-237,59,61),(-224,72,76),(-217,74,79),
            (-211,66,69),(-194,68,70),(-183,71,79),(-172,74,84),(-159,70,78),
            (-148,77,83),(-131,83,84),(-122,81,84),(-107,80,85),(-90,84,86),
            (-72,83,85),(-52,81,82),(-36,79,80),(-15,77,78),(5,71,74),
            (21,61,62),(32,45,46),(38,27,29)],"wine",36,warp=gather,repeat=(2,1))
    def strip(t,a):
        r=76+4*t+4*cos(2*a-.52*t)
        return r*sin(a),-212+28*t+14*sin(a-.22),-(r+4)*cos(a)
    def band(t):
        return [strip(t,tau*i/32)for i in range(32)]
    g.grid([band(t/5)for t in range(6)],"stitch",closed=True,flip=True,st=lambda u,v:(v,u))
    for k in (0,1):g.line(band(k),1.85,"welt",5,True)
    g.line(band(.2),1.1,"bronze",5,True)
    for k in (0,1):
        a=.49+.47*k
        g.line(sample(17,lambda t:((84-8*t)*sin(a+t*.17),-62-122*t,
                                    -(89-9*t)*cos(a+t*.17))),1.9,"leather",5)
    g.save("sleeve","Gathered wine-red sleeve with a diagonal tooled leather band")


def pauldron(side):
    g=Garment()
    # A layered blackened leather epaulette. A single battered leaf of
    # old silver remains over the pilgrim's exposed left upper arm.
    left=side<0
    count=3 if left else 2
    for layer in range(count):
        def panel(a,t,h=0):
            scallop=cos(3*a)+.52*cos(7*a+.23*layer)
            r=90+2.7*layer+3.1*cos(4*a+.24*layer)+1.2*sin(12*a)+h
            drop=8+10*layer+11*cos(a)+6*scallop
            x=side*r*cos(a)
            y=-124-(53 if left else 0)+layer*39+74*t-drop*(1-t)**2
            y+=12*sin(a+.5)+3*cos(6*a)
            return x,y,r*sin(a)
        mat=("hide","iron","lead")[layer] if left else ("hide","emboss")[layer]
        def row(t,h=0):
            return sample(32,lambda u:panel((u-.5)*3.22,t,h))
        g.grid([row(t/7)for t in range(8)],mat,flip=side>0,back="flock")
        g.line(row(.035,1),2.1,"bronze" if left else "welt",6)
        g.line(row(.154,1.1),1.2,"brass" if left else "bronze",5)
        for a in (-1.42,-.8,0,.8,1.42):
            g.bead(panel(a,.28,2),3.7,"brass",6,4)
        if left:
            for j in range(7):
                a=(j-3)*.411
                for s in (-1,1):
                    g.line(sample(5,lambda t:panel(a+s*.142*sin(pi*t),.17+.41*t,2)),
                           1.15,"bronze",5)
    # A soft folded upper facing under the mantle. Sits close to
    # the sleeve, even when the arm reaches across the body.
    def dome(a,t,relief=0):
        x,y,z=panel(a,1)
        b=t*1.52
        lift=sin(b)
        crown=36+side*2+5*cos(3*a)*sin(pi*t)
        r=(cos(b)+.03*sin(pi*t)*cos(8*a))*(1+relief/109)
        return x*r-side*21*lift,y+(crown-y)*lift+relief*lift,z*r
    g.grid([[dome((i/32-.5)*3.22,t/9)for i in range(33)]for t in range(10)],
           "garnet",flip=side>0,back="hide")
    g.line(sample(32,lambda u:dome((u-.5)*3.22,.11,1.9)),2.5,"welt",6)
    for s in (-1,1):
        g.line(sample(8,lambda u:panel(s*1.61,u)),2.2,"bronze",6)
    g.save("scale_"+("l" if side<0 else "r"),"Blackened lames with turned, scalloped rims")

def bracer(side):
    g=Garment()
    g.loft([(-292,33,36),(-268,38,41),(-252,39,41),(-243,42,44),(-233,39,42),
            (-218,44,46),(-192,46,50),(-155,50,54),(-134,53,58),(-112,56,61),
            (-91,59,62),(-75,61,64),(-55,60,61),(-41,53,55),(-23,54,56),
            (-12,50,51),(2,51,53),(20,44,45),(33,29,30)],"glove",28,warp=folds)
    # A tooled single-piece leather guard, softened at the inside of the
    # elbow and laced shut behind. The lamp side alone carries silver work.
    lamp=side>0
    def guard(a,t,pad=0):
        c,s=cos(a),sin(a)
        weave=2.7*sin(6*a-.74*t)+1.4*cos(11*a+.81*t)
        r=44+23*t+1.5*sin(2*t*pi)+weave+pad
        x=side*r*s
        y=-239+189*t+(7+21*t*t)*c+6*t*sin(a)
        z=-(r+4+5*max(0,c)**5)*c
        return x,y,z
    def row(t,pad=0):
        return sample(32,lambda u:guard((u-.5)*5.82,t,pad))
    g.grid([row(j/15) for j in range(16)],"hide" if lamp else "emboss",
           flip=side>0,back="flock")
    for j in (0,-1):
        g.line([row(t/16,1)[j]for t in range(17)],2.3,"welt",6)
    for k in range(7):
        t=.092+.109*k
        for sign in (-1,1):
            p=guard(2.84*sign,t,1.3)
            g.bead(p,3.8,"bronze",7,4)
            end=guard(-2.84*sign,t+.105,1.3)
            g.line(arc(p,guard(pi,t+.052,11),end,5),1.85,"welt",5)
    for t in (0,1):
        g.line(row(t,1.9),3.7,"welt",6)
        g.line(row(abs(t-.037),2.1),1.37,"brass",5)
    for t in (.111,.809):
        def strap(k):
            return sample(32,lambda u:guard((u-.5)*5.82,t+.091*k+.029*sin(6.23*u),3))
        g.grid([strap(i/4)for i in range(5)],"stitch",flip=side>0,st=lambda u,v:(v,u))
        for k in (0,1):g.line(strap(k),1.5,"leather",5)
        for a in (-1.84,-1.23,1.23,1.84):
            g.bead(guard(a,t+.039,4),3.7,"bronze",6,4)
    for k in range(5 if lamp else 3):
        a=(k-(2 if lamp else 1))*.33
        def flute(u,t):
            return guard(a+.142*(2*u-1)*sin(pi*t)**.63,.151+.77*t,4+4.4*sin(pi*u))
        g.grid([[flute(i/4,j/14)for i in range(5)]for j in range(1,14)],
               ("lead" if k%2 else "iron")if lamp else "leather",flip=side>0)
        g.line(sample(14,lambda t:flute(.5,t)),
               [.61+1.17*sin(pi*i/14)for i in range(15)],"brass" if lamp else "bronze",6)
    for s in (-1,1):
        for k in range(3):
            g.line(sample(8,lambda t:guard(s*(.261+.904*t),
                   .282+k*.162+.111*sin(pi*t),6)),1.28,"bronze",5)
    g.gem(guard(0,.543,8),17,32,5,"bronze",-1,10)
    g.gem(guard(0,.543,13),11,23,4,"pewter" if lamp else "enamel",-1,10)
    g.gem(guard(0,.543,17),4,13,2,"brass",-1,6)
    pilgrim_reed.housing(g,side)
    g.save("bracer_"+("r" if lamp else "l"),"Laced leather vambrace with a garnet slide box")

def gauntlet(s):
    g=Garment()
    cuts=[(-100,30,14),(-91,41,20),(-74,46,23),(-52,46,25),(-28,39,26),
          (-8,35,27),(13,36,32),(25,33,31)]
    g.loft(cuts,"glove",18,power=.78)
    g.gem((0,-49,24),38,43,9,"iron",1,10)
    g.gem((0,-49,34),18,27,4,"bronze",1,6)
    for j in range(4):
        x=s*(30-j*20)
        y=-82+(j-1)*1.6
        length=[78,85,80,65][j]
        curl=(.94+.07*j) if s==1 else (1.14+.15*j)
        flex=(.04+.037*j) if s==1 else (.18+.117*j)
        pts=[(x,y,1),(x*1.048,y-12,-1),(x*1.092,y-.417*length,-7*curl),
             (x*1.12,y-(.71-.18*flex)*length,-19*curl),
             (x*1.14,y-(.91-.33*flex)*length,-34*curl),
             (x*1.09,y-(1-.58*flex)*length,-46*curl)]
        g.line(pts,[10.7,10.5,9.3,9,8.5,6.2],"glove",9)
        for k in (1,2,3):
            p=pts[k]
            g.bead(add(p,(0,0,6.9)),(9.2,11,6.4),"lead" if k==1 else "iron",8,5)
            if k==1:
                g.bead(add(p,(0,0,13)),2.8,"brass",6,4)
        g.bead(pts[-1],(6.6,7,6.8),"glove",7,4)
        g.line([(x*.67,-22,24),(x*.95,-63,28),(x,-85,18)],1.9,"iron",5)
        ridge=[add(p,(0,0,r))for p,r in zip(pts,(12,13,12,10,7,5))]
        for sign in (-1,1):
            g.line([add(p,(sign*r,0,-2.66))for p,r in zip(ridge,(7,8,7,6,6,4))],
                   1.1,"welt",5)
        g.line(ridge,[1,1.7,1.34,.9,.7,.5],"bronze",5)
    g.line([(s*23,-34,-10),(s*42,-49,-17),(s*52,-69,-38),
            (s*47,-86,-55),(s*43,-94,-62)],[19,16,14,12,7],"glove",10)
    g.bead((s*44,-59,-26),11.5,"iron",8,5)
    g.line([(s*x,y,z)for x,y,z in [(29,-23,10),(41,-44,0),(55,-66,-14),
            (60,-74,-33),(54,-88,-53),(44,-95,-62)]],1.73,"welt",5)
    for sign in (-1,1):
        g.line(arc((sign*34,-63,29),(sign*7,-68,37),(sign*4,-30,39)),1.74,"bronze",5)
    for j in range(8):
        a=tau*j/8
        g.bead((30*cos(a),-48+31*sin(a),33),(2.81,2.81,1.92),"brass",6,4)
    if s==1:
        g.ellipse((0,-74,-22),26,28,2.4,"brass",14)
        g.gem((0,-74,-25),17,20,4,"amber",-1)
    g.save("hand_"+("l" if s<0 else "r"),"Five-fingered articulated gauntlet with plated knuckles")


def vessel():
    g=Garment()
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
