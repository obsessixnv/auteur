"""A curving gallery around a raised cistern in the drowned cloister."""
from math import sin,cos,pi,tau,sqrt,atan2
from castle.plan import POOL,BAYS
from castle.stonework import O,Y,Z,X,add,sub,mul,offset,unit
from castle.gothic import crown,pier,lancet,chain
from castle.rigging import lantern,line
from castle.glass import rose,project
from castle.ornament import UP
from castle.instruments import CYAN
from castle.weathering import stain


def curve(i,t):
    """Catmull-Rom interpolation through the actual collision columns."""
    pts=[BAYS[j%len(BAYS)] for j in (i-1,i,i+1,i+2)]
    def f(a,b,c,d):
        return b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*b-a-3*c+d)))
    x,z=(f(*row) for row in zip(*pts))
    ray=unit((x-46,0,z+19))
    return (x,0,z),ray


def skin(g,m,a,b,c,d,flip=False):
    # The stonework bends in both directions. Each triangular bed has its own
    # normal and edge, with no artificial twist from a four-corner patch.
    g.tri(m,a,b,c,flip=flip)
    g.tri(m,a,c,d,flip=flip)


def bay(g,i):
    steps=16
    def p(j,dr,h):
        a,b=curve(i,j/steps)
        if b[2]>.5 and dr>3.0 and h>18:
            # Tuck the rear roof into the masonry behind the entrance arch.
            # Nothing projects out above the stair or across its view to sea.
            dr=min(dr,max(.44,(-6.47-a[2])/b[2]))
            if dr<1.6:
                h=max(h,18.79)
        return add(offset(a,b,dr),(0,h,0))
    def y(j):
        t=1-abs(2*j/steps-1)
        return 15.71+sqrt(t*(1.62-.62*t))*(3.34 if i in (0,2,4,6) else 3.42)
    for j in range(steps):
        k=j+1
        a,b=y(j),y(k)
        # Recessed arch face, raised voussoirs, a gilt return and a dark
        # shadow line under the weathered stone cornice.
        for r in (-.396,.397):
            sign=1 if r>0 else -1
            r1=r+.109*sign
            skin(g,"wall",p(j,r,a+.519),p(k,r,b+.519),p(k,r,20.23),p(j,r,20.23),r<0)
            skin(g,"stone",p(j,r1,a),p(k,r1,b),p(k,r1,b+.566),p(j,r1,a+.566),r<0)
            skin(g,"bronze",p(j,r1+sign*.012,a+.077),p(k,r1+sign*.012,b+.077),
                 p(k,r1+sign*.012,b+.141),p(j,r1+sign*.012,a+.141),r<0)
            skin(g,"cold",p(j,r1,a+.566),p(k,r1,b+.566),p(k,r,b+.566),p(j,r,a+.566),r<0)
        skin(g,"stone",p(j,.501,a),p(j,-.511,a),p(k,-.511,b),p(k,.501,b))
        # Roof reaches into the round corner chambers. Only its centre is
        # exposed to the sky. The underside is just above the gallery vault.
        skin(g,"slate",p(j,5.49,19.046),p(k,5.49,19.046),p(k,-.59,20.41),p(j,-.59,20.41))
        skin(g,"cold",p(j,5.47,18.437),p(k,5.47,18.437),p(k,.37,19.676),p(j,.37,19.676),True)
        skin(g,"stone",p(j,5.49,18.441),p(k,5.49,18.441),p(k,5.49,19.05),p(j,5.49,19.05))
        for dr,h0,h1,m in ((-.487,19.827,20.24,"stone"),(-.617,20.207,20.44,"stone"),
                            (-.512,19.929,20.013,"bronze")):
            skin(g,m,p(j,dr,h0),p(k,dr,h0),p(k,dr,h1),p(j,dr,h1),True)
    for j in (0,4,8,12):
        g.beam("stone",p(j,.111,19.537),p(j,5.17,18.443),.271,.241)
    for j in (0,8):
        g.beam("bronze",p(j,-.39,20.49),p(j,5.39,19.161),.108,.109)
    g.beam("stone",p(0,.42,15.46),p(0,4.91,18.44),.39,.37)
    g.beam("bronze",p(0,.21,15.38),p(0,4.91,18.23),.079,.089)
    # Continuous turn of the paving beneath the arches.
    for j in range(steps):
        for dr,w,m,h in ((-1.071,.26,"stone",10.089),(-1.334,.056,"bronze",10.093),
                         (1.041,.081,"iron",10.091),(1.267,.22,"stone",10.087)):
            if i==7 and dr>0:
                continue
            skin(g,m,p(j,dr+w,h),p(j+1,dr+w,h),p(j+1,dr,h),p(j,dr,h))


def walk(g,rng):
    with g.section("round_ambulatory"):
        for i,(x,z) in enumerate(BAYS):
            if i!=3:
                bay(g,i)
            else:
                # The ring breaks at the high choir. The apse runs directly
                # onto the columns flanking the bell so the rose remains clear.
                for s in (-1,1):
                    u,v=BAYS[3 if s>0 else 4]
                    a,b=(u,15.73,v),(46+s*5.47,19.746,-31.9)
                    g.beam("stone",a,b,.51,.56)
                    g.beam("bronze",(a[0],a[1]-.17,a[2]),(b[0],b[1]-.47,b[2]),.11)
            yaw=atan2(46-x,-19-z)
            with g.frame((x,10,z),turn=yaw):
                g.pole("stone",(0,5.3,0),(0,10.343,0),.384,sides=8)
                for h,r in ((5.377,.59),(9.728,.521),(10.342,.578)):
                    g.lathe("bronze",(0,h,0),[(0,r),(.12,r)],sides=8)
                g.beam("iron",(0,4.52,.11),(0,4.613,.893),.091)
                chain(g,(0,4.666,.8),(0,3.862,.8),.071)
                lantern(g,(0,3.27,.8),scale=1.09,blue=True,light=11640 if i%2 else 4390,radius=6.01)
            crown(g,(x,20.465,z),.603,2.38)
    with g.section("inset_apsides"):
        for sx in (-1,1):
            for sz in (-1,1):
                x0=46+sx*7.2
                z0=-19+sz*7.2
                def p(i,r,h):
                    a=pi*.5*i/12
                    return (x0+sx*r*cos(a),h,z0+sz*r*sin(a))
                for i in range(12):
                    for r,a,b,m in ((5.8,9.97,19.55,"wall"),(5.68,10.027,10.417,"stone"),
                                    (5.63,10.398,10.537,"bronze"),(5.71,17.42,17.781,"stone")):
                        skin(g,m,p(i,r,a),p(i+1,r,a),p(i+1,r,b),p(i,r,b),sx*sz<0)
                    skin(g,"cold",p(i,6.11,18.626),p(i+1,6.11,18.626),
                         p(i+1,5.46,18.921),p(i,5.46,18.921),sx*sz>0)
                for i in (2,6,10):
                    x,y,z=p(i,5.58,10)
                    with g.frame((x,y,z),turn=atan2(x0-x,z0-z)):
                        lancet(g,(0,.59,0),.969,6.477,frame=.201,depth=.141,order=2)
                        if i==6:
                            rose(g,(0,4.177,.139),.746,"lumen",order=1,spokes=False)
                            lantern(g,(0,2.91,.3),blue=True,scale=1.23,light=11860,radius=6.11,bracket=.59)
                        else:
                            g.box("bronze",(0,1.781,.081),(1.96,.122,.21))
                            for u in (-.54,-.22,.22,.54):
                                g.box("iron",(u,2.93,.107),(.071,4.418,.139))


def jet(g,r,fall,reach,n=9):
    """A narrow falling stream. Its horizontal speed is constant."""
    for i in range(n):
        def p(j,dx):
            t=j/n
            return (dx*(1-.37*t),-fall*t*t+.117*t,r+t*reach)
        a,b=i*.26,(i+1)*.26
        for sign in (-1,1):
            x0,x1=-.154,.154
            q=[p(i,x0),p(i+1,x0),p(i+1,x1),p(i,x1)]
            if sign<0:
                q=[offset(v,Y,-.023) for v in q]
            g.quad("gate_surge",*q,flip=sign<0,uv=((0,a),(0,b),(.399,b),(.399,a)))


def reflecting_pool(g,rng):
    x,y,z,r=POOL
    with g.section("font_ring"),g.frame((x,y,z)):
        # Fluted limestone lip, lead lining and moving blue water.
        g.lathe("stone",O,[(.017,3.39),(.166,r),(.241,r),(.299,3.216),
                            (.54,3.221),(.621,r),(.712,r),(.718,3.056),(.382,3.041)],
                sides=36,cap=False,smooth=False)
        for h,w in ((.236,3.463),(.565,3.298),(.702,3.486)):
            g.lathe("bronze",(0,h,0),[(0,w),(.056,w)],sides=36,cap=False,smooth=False)
        g.lathe("brine",O,[(.533,3.17),(.61,3.17)],sides=36)
        for i in range(24):
            with g.frame(turn=i*tau/24):
                g.box("stone",(0,.439,3.304),(.159,.406,.22))
                g.pole("bronze",(0,.476,3.34),(0,.476,3.467),.094,sides=7)
                if i%3==0:
                    g.box("cold",(0,.684,3.262),(.46,.19,.484))
                    g.box("bronze",(0,.783,3.259),(.434,.049,.368),omit="b")
        with g.frame((0,.628,0),axes=UP):
            for i,radius in enumerate((2.986,2.922,2.872,2.11,1.764,1.31)):
                g.ring("surf",O,radius,.06 if i%2 else .081,.008,steps=32,flush=True)
        for i in range(36):
            with g.frame(turn=i*tau/36):
                for sign in (-1,1):
                    g.box("stone",(0,.056,3.763+sign*.13),(.501,.102,.181),omit="b")
        # A censer-shaped spill bowl shields the approach to the rear aisle.
        g.lathe("cold",O,[(.612,.994),(.83,.979),(.991,.587),(1.486,.331),
                          (1.696,.417),(1.831,.836),(2.087,1.051),(2.166,1.042)],
                sides=16,cap=False,smooth=False)
        for h,w in ((.914,.941),(1.614,.476),(1.829,.876),(2.143,1.081)):
            g.lathe("bronze",(0,h,0),[(0,w),(.092,w)],sides=16,cap=False)
        g.lathe("brine",O,[(2.101,1.041),(2.198,1.039)],sides=16)
        g.lathe("gate_surge",O,[(2.178,.206),(2.287,.161),(2.411,.057),(2.448,.016)],sides=8)
        g.lamp((0,2.434,0),CYAN,14800,6.24,bulb=.013)
        for i in range(8):
            with g.frame(turn=i*tau/8):
                with g.frame((0,2.244,0)):
                    jet(g,1.011,1.86,1.486)
                with g.frame((0,.649,2.46),axes=UP):
                    g.ring("surf",O,.433,.181,.009,steps=16,flush=True)
                    g.ring("surf",O,.27,.11,.009,steps=12,flush=True)
                for j in range(5):
                    a=rng.uniform(-.23,.22)
                    b=rng.uniform(2.24,2.65)
                    h=rng.uniform(.077,.191)
                    g.pole("surf",(a,.622,b),(a+h*.37,.626+h,b+.02),.032,r2=.007,sides=4)
    project(g,(46,18.7,-16.71),(0,-1,.18),(6.37,6.37),9.33,1.93,.013,"azure")
    for s in (-1,1):
        stain(g,"lime",(x+s*3.41,10.073,z),(2.681,6.24),gain=.24,opacity=.39)
