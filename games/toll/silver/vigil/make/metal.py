"""The carillon, knotted bars and ribbons."""
from atelier import *
from actors import star
from gothic import rose

def gates():
    m=Mesh()
    for i in range(3):
        m.hoop((0,0,.1),.341+i*.12,[.037,.018,.009][i],['bronze','fire','gold'][i],32,6,rot=rx(pi/2))
    star(m,(0,0,.08),.458,.102,.069,'gold')
    m.oval((0,0,.144),.137,'fire',16,8)
    for i in range(12):
        with m.at(r=rz(ring(i,12))):m.rod((0,.416,.128),(0,.68-(i%2)*.12,.128),.024,'gold',5,.003)
    m.write('seal')
    m=Mesh()
    for i in range(-9,10):
        y=abs(i)*.041
        m.rod((i*.551,-.44,-.027),(i*.551,2.24+y,-.027),.052,'iron',8)
        m.rod((i*.551,2.12+y,-.027),(i*.551,2.24+y,-.027),.076,'bronze',8)
        m.rod((i*.551,2.24+y,-.027),(i*.551,2.86+y,-.027),.112,'iron',6,.007)
        for h in (.24,2.016):
            m.rod((i*.551,h-.15,-.027),(i*.551,h+.15,-.027),.084,'bronze',7)
            m.rod((i*.551,h,.063),(i*.551,h,.163),.066,'gold',6,.034)
    for i in range(2):
        m.rod((-5.38,.22+1.79*i,.036),(5.38,.22+1.79*i,.036),.091,'iron',8)
    for d in [-1,1]:
        m.rod((-5.38,1+d*1.1,.104),(5.38,1-d*1.1,.104),.012,'scarlet',7)
        m.rod((-5.38,1+d*1.1,.09),(5.38,1-d*1.1,.09),.018,'red',6)
        for j in range(13):
            m.hoop((d*(.184+j*.395),1.958,.031),.151,.022,'bronze',10,4,rx(PI*.5))
    m.write('bar')

def carillon():
    m=Mesh()
    # Follow the outside of the skirt upwards, across the shoulder,
    # then all the way down the dark inside of the casting.
    profile=[(-4.75,2.25),(-4.67,2.316),(-4.52,2.32),(-4.45,2.27),(-4.22,2.04),(-3.77,1.72),(-3.21,1.54),
             (-2.01,1.44),(-1.945,1.48),(-1.77,1.45),(-1.62,1.338),(-1.47,1.43),(-1.36,1.407),(-1.18,1.207),
             (-.91,.54),(-.83,.41),(-.988,.238),(-1.154,.431),(-1.4,1.075),(-1.89,1.252),(-3.34,1.37),(-3.89,1.487),
             (-4.429,1.735),(-4.621,1.96),(-4.723,2.02)]
    cols=['gold','bronze','gold','bronze','bronze','bronze','bronze','gold','verdigris','bronze','bronze','gold',
          'bronze','bronze','gold','iron','pitch','pitch','pitch','pitch','pitch','pitch','iron','bronze','gold']
    m.lathe((0,0,0),profile,cols,48,True,loop=True)
    for y,r,t,c in [(-1.89,1.472,.029,'fire'),(-2.01,1.452,.026,'gold'),(-2.24,1.468,.031,'gold'),
                    (-3.29,1.58,.025,'gold'),(-3.37,1.605,.023,'fire'),(-3.71,1.71,.031,'gold'),
                    (-4.262,2.119,.043,'gold'),(-4.44,2.275,.033,'fire')]:
        m.hoop((0,y,0),r,t,c,40,5)
    for i in range(16):
        with m.at(r=ry(ring(i,16))):
            m.rod((0,-3.246,1.548),(0,-2.163,1.467),.025,'gold',6)
            m.rod((0,-3.246,1.547),(0,-2.802,1.542),.069,'bronze',6,.006)
            m.rod((0,-2.774,1.505),(.263,-2.272,1.465),.022,'gold',6)
            m.rod((0,-2.774,1.505),(-.263,-2.272,1.465),.022,'gold',6)
            m.rod((0,-3.69,1.702),(0,-4.27,2.11),.042,'gold',6,.018)
            m.oval((0,-3.518,1.667),(.063,.079,.062),'fire',6,3)
            m.oval((0,-4.582,2.312),.051,'gold',6,3)
            with m.at(r=ry(pi/16)):
                m.hoop((0,-2.938,1.521),.169,.019,'gold',12,4,rx(pi*.5))
                star(m,(0,-2.938,1.529),.236,.042,.049,'gold')
                m.oval((0,-2.952,1.592),.046,'fire',6,3)
                for k in (-1,1):
                    m.rod((0,-3.521,1.667),(.095*k,-3.636,1.691),.018,'gold',5)
                    m.rod((0,-3.521,1.667),(.095*k,-3.431,1.631),.018,'gold',5)
    m.lathe((0,0,0),[(-1.064,.475),(-.82,.496),(-.76,.398),(-.19,.309),(-.027,.307)],
            ['bronze','gold','bronze','gold'],16)
    for i in range(6):
        with m.at(r=ry(ring(i,6))):
            m.hoop((0,-.87,.431),.296,.087,'gold',12,5,ry(PI*.5))
    m.write('bell')
    m=Mesh()
    m.lathe((0,0,0),[(-3.893,.08),(-3.64,.226),(-3.51,.319),(-3.313,.417),(-3.181,.415),(-2.94,.274),
                      (-2.871,.173),(-2.616,.121),(-.241,.116),(-.061,.188)],['gold','bronze','gold','bronze','gold','bronze','gold','iron','gold'],18,True)
    m.hoop((0,-3.331,0),.419,.026,'fire',18,5)
    m.write('tongue')
    m=Mesh()
    m.lathe((0,0,0),[(-.848,.111),(-.781,.101),(-.701,.093),(-.391,.051),(-.329,.087),(-.252,.085),(-.177,.033)],
           ['gold','velvet','red','bronze','gold','red'],12,True)
    m.hoop((0,0,0),.219,.034,'gold',28,6,rx(pi/2))
    m.hoop((0,0,0),.217,.017,'fire',28,5,rx(pi/2))
    m.rod((0,.18,0),(0,.311,0),.052,'bronze',7)
    m.rod((0,.201,0),(0,.252,0),.064,'gold',8)
    m.write('grip')
    # A filament is exported at one metre along local -Z for the two-anchor span.
    m=Mesh()
    for j in range(3):
        profile=[]
        for i in range(65):
            a=ring(i,4)+ring(j,3)
            profile.append((i/64,.014,.014,.021*sin(a),.021*cos(a)))
        m.lathe((0,0,0),profile,['velvet','gold','red'][j],5,rot=rx(-PI*.5))
    m.write('cord')

def shockwave():
    m=Mesh()
    # Several closed blades of light fold over the prow of a low wave.
    for layer in range(3):
        rows=[]
        for j in range(10):
            a=(j-4.5)/9
            h=.116+layer*.063+.021*sin(a*7+layer*2)
            z=.081-a*a*.397+.142*layer
            x=a*.921
            # +X is path tangent. Cross section is Y, -Z.
            rows.append([(x,-.037,z-.11),(x,-.014,z-.22),(x,h*.61,z-.18),(x,h,z+.01),(x,-.044,z+.008)])
        m.loft(rows,['pearl','fire','scarlet'][layer])
    rnd=random.Random(938)
    for i in range(11):
        x=i*.076-.38
        y=rnd.uniform(.113,.469)
        z=rnd.uniform(.151,.236)
        m.rod((x,.035,-.036),(x+.009,y,z),rnd.uniform(.024,.067),'fire',5,.003)
        m.rod((x+.014,y-.062,z-.042),(x+.028,y+.173,z+.286),.012,'pearl',4,.002)
    m.write('wave')
def instruments():
    gates()
    carillon()
    shockwave()
def mechanisms(s):
    for i in range(9):s.body(300+i,(0,-50,0),'wave',emission='6 4 2 mask',additive='on',light='1 .26 .06 1603 2.8')
    for i in range(2):
        s.body(310+i,(2.45 if i==0 else -2.45,1.25,39 if i==0 else 22),'seal',emission='6 4 1 mask',light='1 .5 .12 4300 3.2')
    for i,z in enumerate([39,22,10]):
        s.body(312+i,(0,-10 if z==10 else 0,z),'bar',emission='3 1 1 mask')
    s.body(315,(0,11,-6.8),'bell',emission='4 4 1 mask')
    s.body(316,(0,1.502,-6.8),'grip',emission='4 4 1 mask',light='1 .452 .126 2510 3.3')
    s.body(317,(0,10.02,-6.8),'tongue',emission='5 4 1 mask')
    s.mount(318,316,'cord',(0,.287,0),span='317 0 -3.787 0',show='connected')
    s.mount(319,317,'cord',(0,-3.786,0),span='320 0 0 0',show='frayed')
    s.body(320,(0,1.791,-6.8),shape='ball .008',col=(.53,.32,.11))
