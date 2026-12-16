"""Clock works above the flooded streets. All lengths are in metres."""
from math import atan2, cos, pi, sin, tau
from random import Random

from keep_mesh import Mason, fleche, lancet
from road import bake, surround, weeds, rubble, rags, epitaph


def flight(width,run,rise,count,depth):
    """Weathered individual treads centred on the same ramp as the walker.

    Model space is the pitched slab's frame. Placing stones in the inverse
    frame keeps the treads horizontal, with half a riser above/below grade.
    """
    name=f"flight_{round(width*100)}_{round(run*100)}_{count}"
    m=Mason()
    t=atan2(rise,run)
    c,h=cos(t),sin(t)
    axes=((1,0,0),(0,c,-h),(0,h,c))
    rng=Random(count*3109)
    dy,dz=rise/count,run/count

    def lay(x,y,z,w,d,b,mat):
        m.box((x,y*c+z*h+depth*.5,z*c-y*h),(w,d,b),mat,axes)

    for i in range(count):
        z=dz*(i+.5)-run*.5
        y=rise*.5-dy*(i+.5)
        # Alternate long and short headers. A fine dull brass edge marks
        # every seventh course. Dark stone runs under the mortar gaps.
        n=8+i%2
        q=width/n
        lay(0,y-dy*.54-.371,z,width-.027,.686,dz+.007,'black')
        for k in range(n):
            x=q*(k+.5)-width*.5
            top=y+rng.uniform(-.011,.005)
            mat=rng.choice(('stone','shadow','lead','shadow','moss'))
            lay(x,top-.208,z,q-rng.uniform(.012,.036),.416,dz-.008,mat)
            lay(x,top-.033,z+dz*.5,q-.017,.051,.056,'gold' if i%7==6 else 'stone')
    m.export(name,"Steps of the condemned, dressed stone and worn metal nosing")
    return "keep_"+name


def polar(m,t,r,y,z,width,height,depth,mat):
    c,s=cos(t),sin(t)
    m.box((r*c-y*s,r*s+y*c,z),(width,height,depth),mat,((c,s,0),(-s,c,0),(0,0,1)))


def train(teeth):
    """A hollow, load-bearing wheel. One tooth every pi/6 m along the pitch circle."""
    m=Mason()
    r=teeth/12
    n=48 if r>5 else 32
    # Profiles loop around the whole rim so the reverse reads in silhouette.
    m.ring(0,0,[(r-.61,-.3,'iron'),(r-.61,.288,'iron'),(r-.568,.335,'gold'),
                (r-.484,.335,'gold'),(r-.436,.254,'lead'),(r-.284,.254,'iron'),
                (r-.25,.358,'gold'),(r-.125,.358,'lead'),(r-.079,.277,'gold'),
                (r-.079,-.251,'iron'),(r-.18,-.34,'gold'),(r-.604,-.3,'lead'),
                (r-.61,-.3,'iron')],n*2)
    for k in range(teeth):
        t=tau*k/teeth
        polar(m,t,r-.01,0,.011,.296,.206,.484,'lead' if k%4 else 'gold')
        if k%2==0:
            polar(m,t,r-.355,0,.274,.087,.089,.056,'gold' if k%6 else 'ember')
    m.pipe((0,0,-.96),(0,0,.907),.651,'iron',24)
    m.ring(0,0,[(.51,.902,'gold'),(.596,1,'lead'),(.762,1,'gold'),
                 (.936,.441,'iron'),(1.047,.344,'gold'),(1.047,-.389,'lead'),
                 (.91,-.479,'gold'),(.59,-.517,'iron')],n)
    m.disk(0,0,1.04,.581,'rose',n)
    m.ring(0,0,[(.451,1.047,'ember'),(.495,1.116,'gold'),(.593,1.089,'lead'),
                 (.609,.942,'gold')],n)
    spokes=12 if teeth>60 else 8
    for k in range(spokes):
        t=tau*k/spokes
        polar(m,t,(r+.19)*.5,0,.01,r-1.19,.343,.509,'iron')
        polar(m,t,(r+.22)*.5,0,.282,r-1.427,.118,.123,'gold')
        polar(m,t,r-.756,0,.002,.435,.514,.616,'lead')
        for side in (-1,1):
            a=t+side*pi/spokes
            m.span((r*.531*cos(t),r*.531*sin(t),0),
                   ((r-.48)*cos(a),(r-.48)*sin(a),0),.179,.227,'lead')
            x,y=r*.735*cos(a),r*.735*sin(a)
            radius=r*.088
            if side==1:
                m.ring(x,y,[(radius,-.119,'gold'),(radius,.134,'iron'),(radius+.058,.143,'gold'),
                            (radius+.058,-.112,'lead')],12)
    return m


def long_case():
    m=Mason()
    # The escapement swings about its local origin. Two weighted lengths and
    # a fork make the pivot visible even when the bob is below the bridge.
    for sign in (-1,1):
        m.span((sign*.658,-.25,0),(sign*.125,-15.08,.12),.283,.185,'gold')
        m.span((sign*1.93,-13.75,.12),(sign*.413,-10.65,0),.128,.162,'lead')
    for y in (-.553,-1.7,-9.6,-10.15):
        m.box((0,y,.034),(1.54+.088*y,.209,.321),'lead')
    for y,d in ((0,.91),(-15.53,2.77)):
        m.ring(0,y,[(d*.462,-.311,'lead'),(d*.462,.294,'gold'),(d*.528,.455,'iron'),
                    (d*.59,.516,'gold'),(d*.71,.372,'iron'),(d*.9,.4,'gold'),
                    (d,.241,'lead'),(d,-.274,'gold'),(d*.8,-.52,'iron'),
                    (d*.462,-.311,'gold')],48)
        m.disk(0,y,.281,d*.531,'rose')
        for i in range(12):
            dx=d*.804*cos(tau*i/12)
            dy=d*.804*sin(tau*i/12)
            m.pipe((dx,dy+y,.386),(dx,dy+y,.481),d*.046,'ember',6)
    return m


def counterface():
    """The hours stay fixed to the stone housing as the brass wheel turns."""
    m=Mason()
    m.ring(0,0,[(8.42,-.75,'shadow'),(8.42,.51,'lead'),(8.536,.612,'gold'),
                (8.723,.605,'lead'),(8.804,.275,'iron'),(10.02,.277,'black'),
                (10.13,.718,'stone'),(10.24,.759,'gold'),(10.43,.702,'lead'),
                (10.655,.458,'stone'),(10.655,-.757,'shadow'),(8.42,-.75,'iron')],96)
    for j in range(60):
        a=tau*j/60
        if j%5:
            polar(m,a,9.12,0,.321,.45,.08,.157,'lead')
            continue
        x,y=9.413*cos(a),9.413*sin(a)
        m.disk(x,y,.329,.615,'rose',16)
        m.ring(x,y,[(.42,.339,'red'),(.458,.49,'gold'),(.533,.508,'gold'),
                    (.605,.265,'lead')],16)
        for k in (-1,1):
            polar(m,a,9.414,k*.928,.32,1.017,.063,.193,'gold')
            polar(m,a,9.414,k*1.139,.32,.567,.188,.169,'ember')
    return m


def housing():
    m=Mason(True)
    m.arch(0,-38,11.02,6.32,17.92,
           [(0,-4.76,'iron'),(0,.22,'lead'),(.26,.64,'stone'),(.49,.21,'stone'),
            (1.048,.441,'moss'),(1.255,.256,'stone'),(1.51,.197,'stone'),(1.83,-4.6,'shadow')])
    for sign in (-1,1):
        x=sign*12.361
        m.box((x,-16.2,-2.131),(2.16,42.71,4.27),'stone')
        for y in (-4.2,3.8):
            m.box((x,y,-2.18),(2.91,.713,5.299),'lead')
        m.box((x,9.561,-2.204),(2.617,9.82,3.55),'stone')
    return m


def high_finial():
    m=Mason()
    for side in (-1,1):
        x=side*12.318
        fleche(m,x,14.22,-2.24,2.14,9.76)
        lancet(m,x,-.328,7.44,.786,5.81,'red')
    for x,y in ((-6.37,16.217),(6.37,16.217),(0,18.022)):
        fleche(m,x,y,-1.36,1.28,7.62)
    return m


def furnish(s):
    """The clock dials flank the bridges. Their works hang over empty air."""
    surround(s,style=1)
    rng=Random(311517)
    s.lines=[("world.fog .325 .26 .263 .0155" if line.startswith("world.fog") else
              "world.sun -.745 .242 -.621 1 .411 .288 7540" if line.startswith("world.sun")
              else line) for line in s.lines]
    machines=0

    def turn(model,position,yaw,rate,zero):
        nonlocal machines
        # The clock is driven by the scene tick. Keep every moving part in
        # the same local frame, including drums on the perpendicular walls.
        k=str(machines)
        s.props["train"+k]=s.emit(model,position,yaw=yaw,glow=(3.57,1.42,.51))
        for name,value in (("yaw",yaw),("spin",rate),("zero",zero)):
            s.props[name+k]=value
        machines+=1

    def clock(x,y,z,yaw,reverse=False):
        def p(u,v,d):
            return x+cos(yaw)*u+sin(yaw)*d,y+v,z+cos(yaw)*d-sin(yaw)*u

        s.emit(bake(s,"clocktower",housing),p(0,0,-.619),yaw=yaw)
        s.emit(bake(s,"clockcrown",high_finial),p(0,0,-.62),yaw=yaw,glow=(3.2,1.29,.57))
        s.emit(bake(s,"dial",counterface),p(0,0,.263),yaw=yaw,glow=(3.14,1.531,.562))
        w=-.123 if reverse else .123
        turn(bake(s,"great_wheel",train,96),p(0,0,0),yaw,w,0)
        turn(bake(s,"escapement",long_case),p(0,.15,1.751),yaw,0,tau*rng.random())
        # Smaller gears turn twice as fast. Stagger one by half a tooth.
        for sign in (-1,1):
            turn(bake(s,"pinion",train,48),p(6*sign,-10.39,0),yaw,-2*w,pi/48)
            s.emit(None,p(6.76*sign,-4.59,2.52),size=(.029,.029,.029),
                   glow=(4,1.24,.27,1),light=(1,.383,.146,88247,12.87))

    clock(-6,1.49,60,0)
    clock(-52,6.99,36,pi/2,True)
    clock(0,10.26,25,0)
    clock(52.6,7.37,36,-pi/2,True)
    clock(1.05,5.64,127,pi,True)
    s.props["trains"]=machines

    # A ribbed undercroft supports each flight. Slabs and rails use the
    # exact grade of the walking surface on both sides of each connection.
    for sign in (-1,1):
        for x,z,y in ((26,108,-20),(29,85,-26),(51,75,-19),(67,59,-14),(48,4,-5)):
            s.keep.tower(sign*x,y,z,floors=rng.randrange(3))
        for i in range(10):
            s.keep.tower(sign*rng.uniform(58,125),rng.uniform(-39,-17),rng.uniform(-35,124),
                         floors=rng.randrange(3))
        for i in range(5):
            s.keep.turret(sign*(27+7*i),rng.uniform(-12,-7),-5)
        for i in range(8):
            s.keep.tower(sign*rng.uniform(8,78),rng.uniform(-22,8),rng.uniform(-49,-21),
                         floors=rng.randrange(3))
        for i in range(3):
            s.keep.turret(sign*rng.uniform(19,52),rng.uniform(-27,-13),rng.uniform(131,144))
        s.keep.tower(-39+sign*7.8,-13.7,65,floors=0)
        s.keep.turret(-39+sign*7.8,-7.21,44)
        s.keep.turret(16+sign*7.8,-4.38,64)
        s.keep.tower(16+sign*7.41,-11.72,78,floors=1 if sign>0 else 0)
    for x,z,y in ((-27,49,-6),(-39,24,-4),(30,24,-4),(28,48,-10),(10,93,-16)):
        s.keep.turret(x,y,z)
    for i,(x,z) in enumerate(((-16,109),(16,102),(-17,88),(-27,83),(-27,56),(27,58),
                              (-41,20),(-20,21),(23,22),(11,83))):
        s.keep.tower(x,-14 if z>27 else -9,z,floors=i%2)

    # At eye level, a few torn standards and silt left in the stair drains.
    for i,(x,z,a) in enumerate(((-11.82,98,pi/2),(-.32,96,pi/2),(-44.7,89,pi/2),(-44.7,78,pi/2),
                               (-33.38,68,-pi/2),(-33.34,44,pi/2),(-24,30.36,pi),(-20,30.36,pi),
                               (10.4,64.2,-pi/2),(21.72,64.2,-pi/2),(35,30.4,pi),(44.67,18,-pi/2),
                               (28,6.23,pi),(24,6.23,pi),(-13.2,17.64,0))):
        s.emit(bake(s,"rag_"+str(i%3),rags,i%3),(x,s.elevation(x,z),z),yaw=a)
    for i in range(4):
        for j,(x,z,a) in enumerate(((-8+2.06*i,117.36,pi),(-41.94+2.06*i,91.46,pi),
                                    (33.95+2.86*i,6.48,0),(-14.246,6.9+i*2.7,pi/2))):
            y=s.elevation(x,z)
            s.emit(bake(s,"ascent_chapel",epitaph),(x,y,z),yaw=a,glow=(4.73,2.35,1))
            s.exclude(x,z,.63 if j==3 else 1.435,1.435 if j==3 else .63,2.33)
    for i,(x,z,turns) in enumerate(((-10,99,0),(-8,116,0),(-14,79,0),(-43,85,1),
                                   (-34.7,90,1),(-44,69,1),(-42,31,0),(-33,40,0),(-16,31,0),
                                   (-8,40,0),(11,63,1),(20,63,1),(18,58,1),(30,41,0),
                                   (34,9,1),(30,7,0),(19,7,0),(-8,16,0),(-13,10,1))):
        for name,fn,delta in (("rubble",rubble,0),("weeds",weeds,.587)):
            s.emit(bake(s,"debris_"+name+str(i%4),fn,i%4),(x,s.elevation(x,z),z+delta),
                   yaw=turns*pi/2+rng.uniform(-.135,.135))
