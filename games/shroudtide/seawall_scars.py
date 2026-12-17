"""Reefed shrouds, pegged planks and broken futtocks above the first deck."""
from math import cos, sin, tau, pi
from random import Random

from seawall_quays import SEA_BOARDS
from seawall_ships import sea_line, sea_chain, sea_wrap


def sea_board(m,dice,a,b,h,coat,snap,thickness=.123):
    """A sloping plank torn along its grain. Both edges share the fracture."""
    x0,y0,z0=a
    x1,y1,z1=b
    w=thickness*.5
    n=7 if snap else 3
    last=None
    for i in range(n+1):
        t=i/n
        height=(t-.5)*h
        start=dice.uniform(-.027,.023)
        end=1+dice.uniform(-.029,.014)
        if snap<0:
            start+=dice.uniform(.032,.402)
        if snap>0:
            end-=dice.uniform(.052,.396)
        def point(u,v):
            pitch=.028*sin(t*4.51)+.018*u-.017*t
            return (x0+(x1-x0)*u+v+pitch, y0+(y1-y0)*u+height, z0+(z1-z0)*u)
        row=[point(u,v) for u,v in ((start,w),(end,w),(end,-w),(start,-w))]
        if last:
            for j in (0,2):
                rim=(last[j],last[j+1],row[j+1],row[j])
                u0=t-1/n
                m.skin(rim,coat,[(u0,.018),(u0,.971),(t,.971),(t,.018)],both=True)
            if snap or i==n:
                for l,r in ((3,0),(1,2)):
                    m.skin((last[l],last[r],row[r],row[l]),'rib',both=True)
        if i==0 or i==n:
            m.skin(row,'tar',both=True)
        last=row


def sea_shards(m,dice,p,r,tilt):
    """Cross-grain splinters still caught in a broken post head."""
    x,y,z=p
    for i in range(9):
        a=tau*i/9
        dx=r*.68*sin(a)
        dz=r*.68*cos(a)
        h=dice.uniform(.092,.411)
        offset=dice.uniform(.006,.071)
        m.block((x+dx,y-.016+h*.5,z+dz),(r*.468,h,r*.474),dice.choice(SEA_BOARDS),
                taper=.121,shift=(tilt+offset*sin(a),offset*cos(a)))
    m.block((x,y+.042,z),(r,.146,r),'hollow',taper=.523)


def sea_futtocks(m,side):
    dice=Random(58841+side)
    ticks=(-13.32,-12.1,-10.24,-8.22,-6.33,-4.13,-1.78,.41,2.38,4.42,6.27,8.48,
           10.83,12.59,13.07)
    high=((.378,.681,1.37,.645,.591,2.462,1.895,1.798,.673,.757,1.056,.312,.987,.394,.326)
          if side<0 else
          (.627,.483,1.407,.227,.681,1.694,1.107,1.428,2.482,1.998,.521,.341,.872,.667,.321))
    posts=[]
    for i,z in enumerate(ticks):
        h=high[i]
        drift=side*dice.uniform(-.017,.409)
        lean=dice.uniform(-.169,.243)
        radius=dice.uniform(.106,.182)
        x=side*(4.814+.047*sin(z*.51))
        p=(x+drift,h,z+lean)
        posts.append(p)
        m.pipe([(x,-.514,z),(x,-.097,z),p],[radius*1.41,radius*1.22,radius],
               dice.choice(('keel','rib','spar')),sides=6)
        sea_shards(m,dice,p,radius+.011,side*.074)
        for t in ((.232,.68,.921) if h>1.3 else (.773,)):
            a=(x+drift*t,h*t,z+lean*t)
            b=(x+drift*(t+.078),h*t+.086,z+lean*(t+.078))
            r=radius*(1.331-.19*t)
            m.pipe([a,b],[r,r-.017],'iron',sides=8)
        if h>1.24:
            m.ring((p[0],h*.751,p[2]),.194,.197,.033,'iron',n=10,sides=5,tilt=pi*.5)
            if i%2==0:
                sea_wrap(m,(x+.514*drift,.487*h,z+.476*lean),radius*1.416,3,thickness=.036)
    for i,(a,b) in enumerate(zip(posts,posts[1:])):
        span=b[2]-a[2]
        if span<.51:
            continue
        def at(t,offset,rise):
            x0,y0,z0=a
            x1,y1,z1=b
            f=max(.082,min(1,rise/max(y0,y1)))
            x=4.811*side+.67*f*(x0+(x1-x0)*t-4.811*side)+side*offset
            return x,rise,z0+span*t
        high=min(a[1],b[1])
        step=.237 if i%3 else .263
        count=min(6,1+round(high/step))
        for k in range(count):
            if k>1 and dice.random()<.329:
                continue
            h=k*step-.117
            height=dice.uniform(.15,.256)
            offset=.114+.061*sin(k)
            p=at(-.04,offset,h+dice.uniform(-.07,.064))
            q=at(1.02,offset,h+dice.uniform(-.12,.149))
            split=0 if k==0 or dice.random()<.227 else dice.choice((-1,1))
            if k>1 and not split:
                split=-1 if i%2 else 1
            skin=dice.choice(('tar','keel','board','strake','rib'))
            sea_board(m,dice,p,q,height,skin,split)
            if split:
                sign=1 if split<0 else -1
                begin=p if split>0 else q
                end=at(.42+.274*sign,.016,h+.079*sign)
                m.bar(begin,end,.069,.077,'keel',roll=dice.uniform(-.17,.23))
        if high>.934 and i%3:
            sea_board(m,dice,a,b,.149,'tar',-1 if i==5 else 0,.224)
            sea_line(m,(a[0],a[1]-.212,a[2]),(b[0],b[1]-.14,b[2]),.057,.211)
        # Through-fastened wales with loose bands and square iron nails.
        for n in range(3):
            z=a[2]+(.183+n*.271)*span
            x=side*4.638
            m.bar((x,-.241,z),(x+side*.033,.126,z-.042),.047,.082,'iron')
    for i in (0,3,7,10):
        a,b=posts[i],posts[i+1]
        m.bar((a[0]-.126*side,-.491,a[2]),(b[0]-.071*side,b[1]*.824,b[2]),.138,.19,'spar')


def sea_mesh(m,side):
    """Coarse diamond lacing caught at three points on the bulwark."""
    dice=Random(14081+side)
    n=22
    def node(i,j):
        u=i/n
        v=j/9
        z=-1.882+u*6.129+.057*sin(11*u+v)
        gather=.197*sin(12*u+4*v)+.321*v*v
        h=1.044+1.092*u+.65*sin(pi*u)-v*(1.522+.539*sin(8*u))-.093*gather
        x=4.568+.096*sin(11*u+1.3*v)+.076*sin(7*v)-.049*sin(pi*u)
        return x*side,h,z
    for i in range(n+1):
        for j in range(9):
            if (i+j)%2==1 or (i>12 and j>=7) or (i<6 and j>4):
                continue
            for sign in (-1,1):
                if not 0<=i+sign<=n or dice.random()<.104:
                    continue
                a,b=node(i,j),node(i+sign,j+1)
                m.pipe([a,b],.014,'hawser',sides=4,lids=False)
            if i%2==0:
                p=node(i,j)
                m.block(p,(.056,.054,.064),'tar',taper=.727)
    m.pipe([node(i,0) for i in range(n+1)],.057,'hawser',sides=5)
    for k in (3,7,11,15,20):
        x,y,z=node(k,4)
        m.drum((x,y,z),[(-.107,.023),(-.088,.077),(.013,.094),(.074,.042)],6,'board')
        sea_wrap(m,(x,y-.068,z),.088,2,thickness=.016)
    for i in (2,9):
        x,y,z=node(i,4)
        sea_line(m,(x,y,z),(x+.267*side,y-.885,z-.338),.043,.08)


def sea_tackle(m,side):
    dice=Random(6843+side)
    # Three oak deadeyes held in iron straps. The third lanyard has parted.
    for i in range(3):
        z=-7.293+i*.604
        x=4.639*side
        y=.565+.234*i
        f=m.frame((x,y,z),-.5*pi*side)
        for p in (0,.687):
            f.ring((0,p,0),.181,.217,.071,'iron',n=13,sides=5)
            f.block((0,p,0),(.287,.312,.135),'keel',taper=.817)
            for x1 in (-.081,.081):
                f.ring((x1,p+.018,.063),.031,.038,.019,'hawser',n=8,sides=4)
        for dx in (-.102,0,.1):
            sea_line(f,(dx,.047,.067),(dx,.633,.067),.049,.011)
        f.bar((0,-.196,0),(0,-.643,-.055),.111,.131,'iron')
        if i<2:
            top=(6.1*side,5.75,-10.43)
            if side<0:
                top=(-6.631,8.301,-6.431)
            sea_line(m,(x,y+.816,z),top,.061,.16+i*.094)
        else:
            tail=(x+.133*side,.159,z+.467)
            sea_line(m,(x,y+.816,z),tail,.071,.122)
            for j in range(7):
                a=tau*j/7
                m.pipe([tail,(tail[0]+.074*sin(a),.089,tail[2]+.051*cos(a)),
                        (tail[0]+.11*sin(a),-.096+.06*cos(a),tail[2]+.134*cos(a))],
                       [.011,.008,.003],'hawser',sides=4)
    for i in range(5):
        z=-11.491+4.712*i
        h=dice.uniform(.236,.547)
        f=m.frame((side*4.633,h,z),-.5*pi*side)
        f.ring((0,0,.054),.128,.168,.034,'iron',n=10,sides=5,tilt=.164)
        f.bar((-.121,.137,.049),(.118,.137,.049),.091,.129,'iron')
        if i%2:
            sea_chain(f,(0,-.146,.089),(.534,-.461,.051),.311,9)
