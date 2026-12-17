"""Broken floor inlay, ruined choir furniture and the remains of a procession."""
from math import cos, pi, sin, tau
from random import Random

from inundation_copper import Carver
from inundation_ark import candle
from inundation_flags import awash, drift
from inundation_mosaic import Tessera
from keep_mesh import radial


def disk(m,r,h,y=0):
    """The central seal is one continuous mosaic in a worn brass bezel."""
    count=72
    for i in range(count):
        a,b=i*tau/count,(i+1)*tau/count
        def p(t):
            return (r*sin(t),h+.003*sin(4*t),y+r*cos(t))
        pts=[(0,h,y),p(a),p(b)]
        m.face(pts,0,uvs=[(.5+x/(2*r),.5+(z-y)/(2*r)) for x,j,z in pts])


def medallion(dry=False):
    """The keeper's seal has lost a quadrant below the returning tide."""
    m=Tessera()
    rng=Random(7944)
    h=.064 if dry else .081
    disk(m,1.881,h)
    for i in range(48):
        a,b=tau*(i+.022)/48,tau*(i+.987)/48
        drop=rng.uniform(-.011,.005)+(0 if dry else .019*sin(2*a+.651))
        def p(t,r,dy=0):
            return radial(0,0,h+drop+dy,r,t)
        broken=(not dry and (i in (2,3,7,17,28,29,30,31,34,35) or rng.random()<.108))
        if not broken:
            for u,v,dy,mat in ((1.799,1.913,.007,12),(1.927,1.99,.001,8),
                    (2.017,2.348,0,14 if i%2 else 13),(2.371,2.461,.004,12)):
                m.face([p(a,u,dy),p(a,v,dy),p(b,v,dy),p(b,u,dy)],mat)
            m.face([p(a,2.013,.003),p((a+b)*.5,2.242,.003),p(b,2.013,.003)],12)
            if i%2==0:
                m.face([p(a,2.472),p((a+b)*.5,2.716),p(b,2.472)],12)
        if i%3==0 and not broken:
            mat=10 if i%6==0 else 8
            m.face([p(a-.105,2.761),p(a-.105,3.271),p(a+.105,3.271),p(a+.105,2.761)],mat)
    return m


def step(length,slope):
    """The gilt margins pass through a field of still-visible ledger stones."""
    m=Tessera()
    rng=Random(47191+length)
    dry=bool(slope) or length==30
    for s in (-1,1):
        for i in range(length):
            a=i-length*.5
            z0,z1=a+.007,a+.986
            h=.014 if dry else .079+.012*cos(i*2.569+s)+.007*sin(i*.721)
            def p(x,z,dh=0):
                return (s*x,h+z*slope/length+dh,z)
            def slab(x,u,z,w,mat,dh=0):
                quad=[p(x,z,dh),p(x,w,dh),p(u,w,dh),p(u,z,dh)]
                m.face(quad[::s],mat,uvs=[(0,1),(0,0),(1,0),(1,1)][::s])
            lost=not dry and rng.random()<.273
            if dry:
                # Deep water-courses along the margins of the landing.
                if length==30:
                    if rng.random()<.437:
                        drift(m,rng,rng.uniform(3.137,10.721)*s,.007,a+.5,False)
                    for drain in (5.947,9.979):
                        slab(drain,drain+.166,z0,z1,15,-.005)
                if slope:
                    slab(4.216,4.369,z0,z1,15,-.005)
                    slab(4.389,4.486,z0,z1,8,-.004)
                if length==30 and -6<=a<-2:
                    continue
                for x in (2.021,2.517):
                    slab(x,x+.049,z0,z1,12)
                slab(2.093,2.493,z0,z1,10 if i%4==0 else 11)
                slab(1.916,1.998,z0,z1,14,-.003)
                if i%2==0:
                    m.face([p(1.893,a+.307),p(1.677,a+.5),p(1.893,a+.693)][::s],12)
            else:
                if not lost:
                    slab(2.073,2.359,z0,z1,10 if i%3==0 else 11)
                    slab(2.376,2.443,z0,z1,12)
                    if i%3:
                        slab(1.973,2.05,z0,z1,8)
                # Isolated rows of stones rise from the shallowest part of the tide.
                wave=.5+.5*sin(i*.452+s*1.731)
                if rng.random()<.796:
                    inner=rng.uniform(.854,1.591)
                    w=rng.uniform(.736,.982)
                    y0=h-.007+rng.uniform(-.02,.024)+.017*wave
                    z=a+.014
                    awash(m,rng,inner if s>0 else -1.963,1.963 if s>0 else -inner,z,z+w,y0,
                         rng.choice((2,6,7,13,14)))
                if rng.random()<.543:
                    x=rng.uniform(2.479,2.711)
                    k=rng.randint(1,3)
                    for j in range(k):
                        u=x+rng.uniform(.491,1.291)
                        z0=a+rng.uniform(.027,.536)
                        z1=a+.993
                        y0=.061+.022*wave+rng.uniform(-.008,.013)
                        awash(m,rng,x if s>0 else -u,u if s>0 else -x,z0,z1,y0,rng.choice((2,6,7,13)))
                        x=u+rng.uniform(.014,.417)
                if rng.random()<.231:
                    drift(m,rng,rng.uniform(2.789,4.924)*s,.076,a+.5,True)
                if not lost and i%3==0:
                    m.face([p(2.511,a+.199),p(2.511,a+.789),p(2.819,a+.5)][::s],12)
    return m


def stole(m,x,tone):
    """The silk slips around the lip of the seat, its fringe wet and tangled."""
    # The long tabletop crease relaxes as the weight comes off the boards.
    def fold(i,j):
        u=i/12
        h=sin(i*1.168)+.559*cos(i*2.08)
        y,z=((.516,-.262),(.518,.287),(.521,.439),
             (.497,.47),(.337,.496),(.176+.031*h,.48))[j]
        dx=.031*sin(j*1.083+i*.237)
        px=x+.593*(u-.5)+dx
        if j<3:
            return px,y+.004*h,z
        return px,y+.003*h,z+.023*h
    for i in range(12):
        for j in range(5):
            q=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
            pts=[fold(a,b) for a,b in q]
            m.face(pts,tone,uvs=[(a/12,b/5) for a,b in q])
        a,b,c=fold(i,5)
        m.face([(a,b,c),(a+.027,b-.088-.023*cos(i*1.431),c+.013),fold(i+1,5)],
               'gold' if i%2 else 'cord')


def missal(m,open_book):
    """Gilt parchment edges, clasps, markers and a pair of damaged binding boards."""
    if not open_book:
        m.box((0,.083,0),(.476,.101,.551),'ivory')
        m.box((-.237,.086,0),(.089,.146,.582),'black')
        for h in (.019,.151):
            m.box((0,h,0),(.543,.037,.593),'oak')
        m.box((.013,.177,0),(.443,.014,.512),'crimson')
        for x in (-.221,.237):
            for z in (-.244,.244):
                m.box((x,.177,z),(.071,.032,.073),'gold')
        for z in (-.161,.161):
            m.box((.231,.189,z),(.136,.028,.049),'copper')
            m.box((.273,.106,z),(.037,.134,.051),'gold')
        return
    m.box((0,.014,0),(.871,.037,.523),'port')
    for s in (-1,1):
        m.box((s*.213,.059,0),(.411,.061,.477),'gold')
        def sheet(x,z,dy=0):
            return s*x,.097+.03*sin(x*7)+dy,z
        for i in range(5):
            x0,x1=.081*i,.081*(i+1)
            p=(sheet(x0,-.238),sheet(x0,.238),sheet(x1,.238),sheet(x1,-.238))
            m.face(p[::s],'ivory')
            for j in (-1,1):
                u,v=sheet(x0,j*.238),sheet(x1,j*.238)
                m.face([(u[0],.086,u[2]),(v[0],.086,v[2]),v,u][::j*s],'ivory')
        for i in range(10):
            z=-.174+.037*i
            a=.124 if i<2 else .049
            b=.289 if i==9 else .364
            for u,v in ((a,.219),(.219,b)):
                m.span(sheet(u,z,.006),sheet(v,z,.006),.008,.005,
                       'rust' if i in (0,5) else 'oak')
        m.box((s*.078,.118,-.156),(.064,.021,.062),'port')
    m.box((.006,.113,.188),(.031,.018,.411),'crimson')


def bench(broken,open_book=False):
    """A portable choir stall, wrecked before the tide went out."""
    m=Carver()
    m.box((0,.445,0),(2.938,.127,.894),'boards')
    for s in (-1,1):
        x=s*1.418
        m.box((x,.439,0),(.103,.926,.924),'oak')
        m.box((x,.887,0),(.131,.128,.967),'gold')
        m.box((x,.166,0),(.167,.25,.993),'black')
        m.lathe(x,.366,[(.828,.117,'gold'),(.959,.124,'copper'),
                (1.049,.099,'oak'),(1.101,.039,'gold')],6)
    m.box((0,.216,-.296),(2.791,.159,.079),'black')
    m.box((0,.659,-.416),(2.886,.791,.144),'oak')
    m.box((0,1.113,-.42),(2.989,.157,.21),'black')
    for i in range(-4,5):
        x=.296*i
        if broken and i in (-4,-3,1,2):
            h=.369+.121*sin(i)
            m.span((x,.493,-.327),(x+.142,.512+h,-.411),.123,.091,'oak')
        else:
            m.box((x,.792,-.328),(.107,.595,.079),'copper' if i%2 else 'black')
    if broken:
        stole(m,-.811,'port')
        m.span((-1.247,.843,-.33),(.996,.071,.751),.178,.079,'boards')
        m.span((.908,.497,.224),(-1.183,.141,.571),.119,.067,'oak')
    else:
        for i in range(-2,3):
            candle(m,i*.106+1,.511,.071,.3+.106*cos(i*2))
        u=-.451 if open_book else -.368
        stole(m,u,'silk' if open_book else 'crimson')
        with m.at(u,.519,.019,.136 if open_book else -.094):
            missal(m,open_book)
    return m


def remnants():
    """A broken capital, loose coping and blackened beams."""
    m=Carver()
    m.pipe((-1.322,.189,.126),(.574,.268,-.048),.341,'moss',8,tip=.259)
    m.pipe((-1.061,.193,.094),(-.924,.215,.085),.399,'stone',8)
    m.pipe((.37,.251,-.032),(.467,.263,-.05),.321,'gold',8)
    m.span((.746,.174,-.423),(1.142,.119,.479),.527,.236,'stone')
    m.span((1.139,.311,-.322),(1.386,.027,.257),.226,.466,'shadow')
    m.span((-.263,.436,-.343),(.022,.195,.508),.306,.203,'shadow')
    m.span((-1.134,.043,.642),(.679,.112,.522),.129,.098,'oak')
    for i in (-1,0,1):
        m.span((i*.467,.076,.544),(.469+i*.497,.127,.249),.054,.049,'copper')
    return m


def furnish(s,place):
    place(s,'seal',lambda:medallion(True),0,.956,109)
    for x,z in ((0,63),(-39,60),(39,60),(-40,25),(40,25),(0,25)):
        place(s,'dial',medallion,x,-2,z)
    for x,z,length,turn,grade in ((0,63,26,0,0),(0,42,16,0,0),(0,25,16,0,0),
                (0,113,30,0,0),(0,87,22,0,3),(0,10.5,13,0,-3),
                (-39,42,34,0,0),(39,42,34,0,0),
                (-20,60,38,pi/2,0),(20,60,38,pi/2,0),
                (-20,25,38,pi/2,0),(20,25,38,pi/2,0)):
        place(s,'inlay'+str(length),lambda:step(length,grade),x,s.elevation(x,z),z,turn)
    things={'pew':(lambda:bench(False),3.119,1.093,1.227),
            'boards':(lambda:bench(True),3.119,1.712,1.227),
            'fall':(remnants,3.257,1.581,.62)}
    for name,x,z,turn in (('pew',-10.59,112.939,1),('pew',-10.59,117.394,1),
                ('boards',10.368,107.762,-1),('fall',10.394,114.314,-1),
                ('fall',-6.012,126.348,2),('boards',-11.762,74.335,2),
                ('fall',-16.239,74.397,2),('pew',19.379,74.611,2),
                ('fall',-27.276,51.689,0),('boards',27.716,51.61,0),
                ('fall',-44.326,45.928,1),('boards',-44.268,37.597,1),
                ('pew',44.594,45.537,-1),('boards',44.297,41.641,-1),
                ('fall',33.734,37.834,1),('fall',-21.639,18.653,0),
                ('boards',24.718,18.632,0),('pew',15.818,32.589,2)):
        mesh,w,d,h=things[name]
        if turn%2:
            w,d=d,w
        if name=='pew' and z in (112.939,45.537):
            place(s,'hymn',lambda:bench(False,True),x,s.elevation(x,z),z,turn*pi/2,1.458)
        else:
            place(s,name,mesh,x,s.elevation(x,z),z,turn*pi/2,1.458 if name=='pew' else 0)
        s.exclude(x,z,w,d,h)
