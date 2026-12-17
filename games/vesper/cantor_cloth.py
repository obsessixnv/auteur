"""Fanned organ shutters and the trailing layers of the Cantor's mantle."""
from math import cos, pi, sin, tau

from cantor_gold import Shrine, path, add, sub, mul, bezier, swing


def _gore():
    m=Shrine()
    def hem(u,v):
        a=(u-.5)*.844
        dx,dz=swing(a)
        fold=.087*sin(17*a+.769*v)+.032*sin(28*a-1.56*v)
        fold+=.017*sin(66*a-3*v)*(.64+.36*sin(7*v+a))
        radius=.567+.637*v**1.39+fold*(.566+.434*v)
        y=-2.482*v+v**5*(.084+.044*sin(7*a)+.026*sin(31*a)+.009*cos(69*a))
        y+=.033*sin(27*a+9*v)*sin(pi*v)**2
        return radius*dx,y,.461+radius*dz
    m.grid(hem,25,15,"train",back=True,reverse=True,uv=lambda u,v:(u,1-v))
    for v,mat,r in [(.961,"brass",.017),(.973,"gold",.006),(.931,"gold",.006)]:
        m.tube(path(25,lambda t:hem(t,v)),r,mat,5)
    m.save("gore","Fluted indigo train with a chased gold hem and dark lancet damask")


def _flap(i,name,cloth,fall,depth):
    m=Shrine()
    def flap(u,v):
        a=u*2-1
        r=.107+(.106+.013*i)*v
        y=-v*fall+v**4*(.115*abs(a)+(.025 if i else .013)*sin(20*u+i))
        y+=v**8*(.019*cos(37*u+i)+.021*sin(14*u+.731*i))
        z=-.094-depth*v**1.57+.047*sin(7*u+v)+.024*cos(13*u+v*1.9)
        z+=.016*sin(23*u-1.44*v)+.013*sin(11*v+u)*sin(v*pi)
        return r*a+.054*sin(v*5+i)*v,y,z
    m.grid(flap,16,15,cloth,back=True,reverse=True,uv=lambda u,v:(u,1-v))
    for u in (0,1):
        m.tube(path(15,lambda t:flap(u,t)),.011 if not i else .007,
               "gold" if i==0 else "brass",5)
    m.tube(path(16,lambda t:flap(t,.954)),.006,"gold" if not i else "brass",5)
    if i==0:
        for j,v in enumerate((.18,.44,.7)):
            x,y,z=flap(.5,v)
            m.setting((x,y,z-.062),.056,.138,"garnet",12,.011)
            m.bead((x,y-.142,z-.071),.016,"edge")
            if j<2:
                m.tube(path(6,lambda t:add(flap(.5,v+.061+t*.148),(0,0,-.071))),.009,"brass",5)
        for k in range(9):
            p=flap(.079+.105*k,1)
            q=add(p,(.016*sin(k),-.047-.017*cos(2.2*k),-.022))
            m.tube([p,q],[.006,.002],"silk" if k%2 else "gold",5)
    m.save(name,"A separate weathered panel of the processional robe")


def _pinion():
    m=Shrine()
    def panel(u,v):
        w=.047+.695*v**.78
        t=.21*abs(2*u-1)+.26*(.5+.5*cos(u*6*pi))+.08*sin(31*u)
        t+=.132*abs(sin(pi*u*7))+.073*sin(83*u)
        x=(u*2-1)*w+.078*sin(v*4)+.011*sin(9*v+2*u)
        y=v*(3.28-v**4*t)+.024*sin(pi*v)*sin(11*u+7*v)
        z=.126*sin(u*6*pi+.7*v)*(.27+.73*v)+.19*v*v
        z+=.026*cos(33*u+3*v)+.019*sin(61*u-2.7*v)*(.26+.74*v)
        return x,y,z
    m.grid(panel,37,17,"brocade",back=True)
    for u in (0,.219,.5,.781,1):
        wire=path(19,lambda v:add(panel(u,v),(0,0,-.024)))
        m.tube(wire,[.011+(.052 if u==.5 else .017)*(1-i/23) for i in range(20)],
               "gold" if u in (0,1) else "brass",6)
    for s in (-1,1):
        # The lower arch rises out of the cast spine. The two upper arches
        # are stitched to the veil and keep its rippled profile.
        for j in range(2):
            h=.416+.761*j
            m.wire((0,h,-.072),(s*.081,h+.816,-.155),
                   (s*.446,h+.32,-.069),(s*(.355+.098*j),h+1.23,.094),.017,"edge",12)
            def arch(t):
                u=.5+s*(.063+.271*(1-t*t))
                v=.242+j*.245+t*.377
                return add(panel(u,v),(0,0,-.039))
            m.tube(path(13,arch),.009,"gold",5)
        for j in range(4):
            q=add(panel(.5+s*.277,.403+.127*j),(0,0,-.031))
            m.bead(q,.026,"brass",6)
            m.bead(add(q,(0,0,-.023)),.012,"edge",5)
    # Rounded ferrules cap the cloth rods. Several crests have snapped.
    for i in range(7):
        a=i/6
        x,y,z=panel(a,1)
        tip=(x,y+.157+.105*(i%2),z-.026)
        m.tube([(x,y-.083,z),(x,y+.035,z+.013),(x,y+.078,z+.012),tip],
               [.024,.052,.044,.013],"brass" if i%2 else "gold",7)
        m.bead(tip,.017 if i%2 else .013,"edge",5)
        if i%2:
            for s in (-1,1):
                m.wire((x,y-.019,z),(x+s*.161,y+.088,z),
                       (x+s*.032,y+.183,z),tip,.01,"gold",7,5)
    m.tube(path(34,lambda u:panel(u,.977)),.011,"brass",5)
    m.setting((0,2.276,-.119),.095,.256,"garnet",13,.019)
    m.rose((0,2.276,-.177),.033,.149,.019,"ember")
    for s in (-1,1):
        m.wire((s*.014,1.882,-.044),(s*.248,2.295,-.143),
               (s*.128,2.474,-.187),(0,2.691,-.026),.019,"gold",12)
    m.save("pinion","Split red organ shutters with bashed gold tracery and brocade")


def _train():
    m=Shrine()
    for j in range(4):
        wire=bezier((.022*(j-2),0,0),(.31*sin(j),-.473,.08),(.24*cos(j),-1.576,.46),
                    (.14*sin(j*3),-2.22-.39*cos(j*1.35),1.031+.24*sin(j*3)),19)
        m.tube(wire,[.006+(.037-.004*j)*(1-i/19) for i in range(20)],
               "lacquer" if j%2==0 else "black",6)
        m.gem(wire[-2],.023,.074,"brass")
        if j==0:
            def banner(u,v):
                a=2*u-1
                x,y,z=wire[round(v*19)]
                ripple=.023*cos(9*u+3*v)+.017*sin(16*u-v)
                return x+a*(.076+.032*v),y+.023*v**4*cos(16*u),z+.069+ripple
            m.grid(banner,8,19,"silk",back=True,reverse=True,uv=lambda u,v:(u,1-v))
            m.tube(path(19,lambda t:banner(.01,t)),.007,"edge",5)
    m.save("tendril","A trailing sheaf of wire, lacquered tendons and watered silk")


def vestments():
    _gore()
    for i,params in enumerate((("stole","orphrey",2.32,.82),
                               ("fold","night",2.41,.7),("vow","silk",2.26,.79))):
        _flap(i,*params)
    _pinion()
    _train()
