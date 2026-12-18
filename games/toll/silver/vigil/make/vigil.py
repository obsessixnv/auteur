"""Light sources, incense and floor debris."""
from atelier import *
from actors import star

def tapers():
    m=Mesh()
    rnd=random.Random(137)
    for i in range(8):
        x,z=[rnd.uniform(-.292,.292) for _ in range(2)]
        h=rnd.uniform(.127,.442)
        r=rnd.uniform(.032,.073)
        m.lathe((x,0,z),[(-.052,r),(.028,r*1.14),(.049,r),(.96*h,r*.978),(h,r*.75)],
                ['bronze','gold','ivory','ivory'],7,True)
        m.rod((x,h-.016,z),(x,h+.044,z),.006,'pitch',5)
        m.lathe((x,h+.044,z),[(-.02,r*.23),(.017,r*.41),(.041,r*.28),(.06+.01*(i%3),r*.04,r*.04,.019,0)],'pearl',6,True)
        if i%2==0:
            m.rod((x+.08,h-.039,z),(x+.063,h-.183,z),.012,'ivory',5,.005)
    m.write('taper')
    m=Mesh()
    m.lathe((0,0,0),[(-.533,.016),(-.356,.127),(-.287,.188),(-.252,.184),(-.234,.132),(-.212,.159),
                      (.131,.172),(.179,.211),(.21,.194),(.25,.135),(.4,.046)],
            ['gold','bronze','gold','bronze','gold','fire','gold','bronze','gold','iron'],10)
    m.hoop((0,.415,0),.079,.016,'gold',12,4,rx(PI*.5))
    for j in range(8):
        with m.at(r=ry(ring(j,8))):
            m.rod((0,-.262,.18),(0,.187,.192),.016,'bronze',5)
            if j%2==0:star(m,(0,-.018,.178),.098,.023,.022,'gold')
    for j in range(15):
        m.hoop((0,.53+.11*j,0),.073,.012,'iron',8,4,mm(ry(j*PI*.5),rx(PI*.5)))
    m.write('lamp')

def pebbles():
    m=Mesh('marble',1.8)
    rnd=random.Random(14)
    for i in range(53):
        r=rnd.uniform(.05,.46)**1.62
        a=rnd.uniform(-.27,.27)*PI
        x=rnd.uniform(-.83,.83)
        z=rnd.uniform(-.32,.36)-r*.44
        with m.at((x,r*.137,z),mm(ry(a),rx(.171+rnd.random()*.254))):
            m.lathe((0,0,0),[(-r*.61,r,r*.767),(r*.457,r*.82,r*.709),(r*.53,r*.721,r*.627)],n=5)
    for i in range(4):
        m.box((.3*sin(i*2),.138,-.098*cos(i)),(.539,.172,.31),rot=mm(ry(.86*i),rz(.701*i)))
    m.write('rubble')
    m=Mesh('marble',1.8)
    rnd=random.Random(123)
    for i in range(34):
        a=rnd.random()*TAU
        d=rnd.uniform(.76,1.79)
        r=rnd.uniform(.032,.342)**1.53
        x,z=sin(a)*d,cos(a)*d
        with m.at((x,.01,z),mm(ry(a),rx(.124+rnd.random()*.326))):
            m.lathe((0,0,0),[(-r*.49,r*1.1,r*.71),(r*.54,r*.91,r*.663)],n=5)
    m.write('chips')

def make():
    tapers()
    pebbles()

def place(s):
    # A bronze-and-wax reliquary gives each surviving shaft a pool of warm light.
    for i in (-1,1):
        for j,z in enumerate([45,39,33,27,22,16,10]):
            x=3.65*i
            if (j+(1 if i<0 else 0))%3!=2:
                s.prop((x-i*.54,.003,z+.82),'taper',emission='8 4 2 mask',light='1 .444 .105 5530 3.2')
            if j%2==0:s.prop((x,.005,z),'chips',yaw=i*j+2)
            s.prop((5.27*i,.013,z+(-.9 if i==1 else 1.24)),'rubble',yaw=-i*1.57,col=(.76,.78,.821))
            if j in [1,4,6]:
                s.prop((i*3.13,3.073,z+.127),'lamp',emission='5 3 2 mask',light='1 .47 .094 9270 4.7')
        for z in [3.8,-3.8]:
            s.prop((4.6*i,.01,z),'chips',yaw=i*z)
            s.prop((4.6*i-i*.73,.003,z+.729),'taper',emission='8 4 2 mask',light='1 .444 .105 5470 3.2')
        for j,z in enumerate([6.45,.19,-7.41]):
            s.prop((i*9.382,.004,z),'rubble',yaw=-i*1.682,col=(.848,.822,.791))
            if j!=1:s.prop((i*9.26,.012,z+1.23),'taper',emission='7 4 2 mask',light='1 .405 .16 7080 3.52')
        s.prop((i*3.492,4.52,-6.84),'lamp',emission='5 3 2 mask',light='1 .459 .14 12940 5.217')
    # Fill and rim are independent of direct sun. The smaller lights track the weapons.
    for id,light in [(370,'1 .474 .212 16450 4.82'),(371,'.814 .864 1 30520 4.72'),
                     (372,'1 .507 .162 19700 5.43'),(373,'.531 .736 1 26420 5.87'),
                     (374,'.22 .771 1 921 2.45'),(375,'1 .26 .034 4257 3.52'),
                     (376,'1 .621 .25 26400 6.94')]:
        s.body(id,(0,-50,0),shape='ball .004',light=light)
