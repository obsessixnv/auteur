"""Small working craft, moorings and a lantern walk on the tidal steps."""
from math import sin,pi,tau
from random import Random
from functools import lru_cache

from castle.stonework import O,Y,Z,add,offset,lerp
from castle.rigging import line


def firebox(g,c,k=1,*,group=0):
    """Hooded lantern, shut off with the rank of cottages behind it."""
    with g.frame(c):
        for s in (-1,1):
            g.box("bilge",(0,s*.269*k,0),(.492*k,.083*k,.472*k))
        g.box("hearth_"+str(group),O,(.293*k,.494*k,.297*k),omit="bt")
        for a,b in ((1,1),(-1,1),(-1,-1),(1,-1)):
            g.box("iron",(a*.158*k,0,b*.157*k),(.051*k,.521*k,.051*k),omit="bt")
        g.pole("bronze",(0,.302*k,0),(0,.513*k,0),.319*k,r2=.041*k,sides=4)


def cask(g,c,h=.82):
    g.lathe("oak",c,[(0,.33*h),(.5*h,.412*h),(h,.33*h)],sides=7,smooth=False)
    for y in (.16,.84):
        g.lathe("iron",c,[((y-.042)*h,.371*h),((y+.042)*h,.371*h)],sides=7,cap=False)


def jetty(g,rng,c,d,turn,side):
    with g.frame(c,turn=turn):
        for s in (-1,1):
            x=s*1.184
            g.box("bilge",(x,-.263,0),(.178,.306,2*d))
            for j in range(4):
                z=(d-.265)*(j/1.5-1)
                h=rng.uniform(.446,.673)
                g.pole("bilge",(x,-1.879,z),(x,h,z),.154,sides=6)
                g.pole("iron",(x,h-.177,z),(x,h-.076,z),.164,sides=6,cap=False)
                if j==3 and s==side:
                    g.pole("bilge",(x,h-.092,z),(x,2.214,z),.148,sides=6,r2=.113)
                    firebox(g,(x,2.521,z))
                if j and s==side:
                    z0=(d-.265)*((j-1)/1.5-1)
                    line(g,(x,.368,z),(x,.392,z0),.039,sag=.137,segments=5)
            for z in (-d*.631,d*.638):
                g.beam("bilge",(x,-1.09,z),(0,-.179,z),.171)
        g.box("oak",(0,-.175,0),(2.32,.19,2*d))
        count=int(2*d/.327)
        for j in range(count):
            z=d*((j+.5)*2/count-1)
            w=rng.uniform(2.121,2.327)
            with g.shift(rng.random(),rng.random()):
                g.box("oak",(0,-.054,z),(w,.122,2*d/count-.016),omit="b")
        for p,h in (((.529*side,0,.8),.919),((.811*side,0,1.416),.744),((-.631*side,0,-.32),.691)):
            cask(g,p,h)
        # A derrick on one side of the eastern pier. Its hoist holds the
        # empty fish basket in readiness a little above a rowing skiff.
        if side>0:
            with g.frame((-.795,0,-.147)):
                g.pole("bilge",(0,-1.533,0),(0,4.837,0),.169,r2=.117,sides=7)
                g.beam("oak",(.52,3.126,0),(-2.446,4.07,0),.137,.194)
                g.beam("bilge",(0,1.936,0),(-1.618,3.717,0),.126,.131)
                line(g,(0,4.727,0),(-2.241,4.029,0),.039,sag=.067,segments=4)
                line(g,(0,4.727,0),(1.866,.486,0),.036,sag=.07,segments=4)
                g.pole("line",(-2.204,1.567,0),(-2.204,4.014,0),.028,sides=5)
                for a in (-1,1):
                    line(g,(-2.204,1.615,0),(-2.204+a*.39,1.179,0),.027,sag=.047,segments=3)
                g.lathe("line",(-2.204,.78,0),[(0,.221),(.391,.386),(.465,.396)],sides=7,smooth=False)
                g.lathe("iron",(-2.204,.78,0),[(.39,.391),(.448,.399)],sides=7,cap=False)
        else:
            for j in range(3):
                g.box("bilge",(-.862,.027+j*.052,2.353),(.284,.065,.997),turn=rng.uniform(-.234,.179))


def cloth(g,rows,*,m="linen"):
    """Woven cloth, double-faced for sightlines from the high walk."""
    for i in range(len(rows)-1):
        for j in range(len(rows[0])-1):
            p=(rows[i+1][j],rows[i+1][j+1],rows[i][j+1],rows[i][j])
            g.tri(m,p[0],p[1],p[2])
            g.tri(m,p[0],p[2],p[3])
            g.tri(m,p[0],p[1],p[2],flip=True)
            g.tri(m,p[0],p[2],p[3],flip=True)


def cutter(g,rng,c,length,beam,turn,*,mast=False):
    """A clinker-built fishing boat. The low mast carries a furled dipping lug."""
    with g.frame(c,turn=turn):
        def at(t,u,s):
            # Progressive flare to a sheer strake raised at the bow and stern.
            k=abs(2*t-1)
            v=(.098+.902*sin(t*pi)**.731)*(1-.123*t)
            x=(t-.5)*length*(.874+.126*u)
            y=-.551+u*1.297+k**2*(.397+.074*t)
            z=s*.5*beam*v*(.481+.519*u)
            return x,y,z
        for sign in (-1,1):
            for i in range(9):
                a,b=i/9,(i+1)/9
                for m,lo,hi in (("bilge",0,.43),("oak",.43,.779),("teal",.779,.917),("linen",.917,1)):
                    g.quad(m,at(a,lo,sign),at(b,lo,sign),at(b,hi,sign),at(a,hi,sign),flip=sign<0)
                g.beam("bilge",at(a,1,sign),at(b,1,sign),.094,.101)
                g.quad("bilge",at(a,.428,sign),at(b,.428,sign),at(b,1,sign),at(a,1,sign),flip=sign>0)
                if i%2==1:
                    g.beam("oak",at(a,.477,.771*sign),at(a,.99,.959*sign),.071)
                if sign==1:
                    g.quad("oak",at(a,.414,1),at(b,.414,1),at(b,.414,-1),at(a,.414,-1))
        for t in (0,1):
            a=at(t,0,0)
            b=offset(at(t,1,0),Y,.38 if t else .179)
            g.beam("bilge",a,b,.141,.231)
        for t in (.239,.451,.67,.794):
            g.beam("oak",at(t,.835,-1),at(t,.835,1),.213,.081,front=Y)
        for j in range(2):
            g.pole("line",(-1.534,.831,.371+j*.194),(1.66,.983,.27+j*.184),.043,sides=5)
        if not mast:
            return
        top=(-1.493,6.943,-.06)
        g.pole("oak",(-1.196,.08,0),top,.127,r2=.068,sides=8)
        line(g,(-1.487,6.793,0),offset(at(0,1,0),Y,.139),.027,sag=.083,segments=6)
        line(g,(-1.487,6.739,0),offset(at(1,1,0),Y,.293),.026,sag=.119,segments=7)
        for s in (-1,1):
            line(g,(-1.46,6.281,0),at(.435,1,s),.026,sag=.057,segments=7)
        start=(-2.273,4.534,.132)
        end=(2.517,2.966,.264)
        g.pole("bilge",start,end,.078,sides=6)
        rows=[[],[],[]]
        for j in range(15):
            t=.17+.747*j/14
            m=lerp(start,end,t)
            bulge=sin(t*pi)
            p=offset(m,Y,.091)
            q=add(m,(0,-(.141+.18*bulge),.297*bulge))
            r=add(m,(0,-(.249+.839*sin(j*.91)**2)*bulge,-.102))
            for row,pt in zip(rows,(p,q,r)):
                row.append(pt)
            if j%3==0:
                line(g,p,offset(r,Z,.147),.039,sag=.104,segments=3)
        cloth(g,rows,m="sail")
        line(g,end,(1.242,.761,.921),.037,sag=.229,segments=6)
        line(g,end,top,.031,sag=.097,segments=6)
        g.pole("iron",(-1.487,6.741,0),(-1.515,7.127,0),.113,r2=.034,sides=6)
        firebox(g,(2.533,1.271,.071),k=.659)
        cask(g,(.87,.31,0),.799)


def laundry(g,rng,a,b,colours):
    def p(t):
        return offset(lerp(a,b,t),Y,-1.621*t*(1-t))
    line(g,a,b,.023,sag=.405,segments=8)
    for j,m in enumerate(colours):
        n=len(colours)
        rows=[[],[]]
        length=rng.uniform(.512,1.09)
        for k in range(5):
            t=(j+.093+.779*k/4)/n
            start=p(t)
            roll=.14*sin(k*1.793+j*.691)
            end=add(start,(.21+roll*.37,-length+roll,.263+roll))
            rows[0].append(start)
            rows[1].append(end)
        cloth(g,rows,m=m)


@lru_cache(maxsize=4096)
def surface(x,z):
    # Reconstruct the very same triangulated surface as the periodic ocean.
    y=-.55
    for u,v,amp,phase in ((2,4,.161,.8),(-4,7,.077,1.8),(1,10,.041,.5),(-8,6,.037,2.1),(8,17,.018,1.4)):
        y+=amp*sin(tau*(u*(x+48)+v*(z+48))/96+phase)
    return y


def waterline(x,z):
    a=x//2*2
    b=z//2*2
    u,v=(x-a)*.5,(z-b)*.5
    if u+v>=1:
        return (u+v-1)*surface(a+2,b+2)+(1-v)*surface(a+2,b)+(1-u)*surface(a,b+2)
    return (1-u-v)*surface(a,b)+u*surface(a+2,b)+v*surface(a,b+2)


def streaks(g,rng,x,z,d):
    """Ragged broken strips along windward facets of the harbour water."""
    def on(x,z):
        p,q,r=g.point((x,0,z))
        return x,waterline(p,r)+.026-q,z
    for j in range(41):
        t=rng.random()
        shade=rng.uniform(-.274,.317)
        xx=x+t*shade*5
        zz=z+t*d
        w=rng.uniform(.096,.713)*(1+t*.3)
        dz=rng.uniform(.049,.287)
        skew=rng.uniform(-.104,.137)
        g.quad("glints",on(xx-w,zz+dz),on(xx+w,zz+dz+skew),on(xx+w,zz+skew),on(xx-w,zz),normal=Y)


def build(g):
    rng=Random(21996)
    with g.section("boat_yard"):
        jetty(g,rng,(-12.72,.714,8.1),3.861,.226,-1)
        jetty(g,rng,(13.61,.801,7.725),3.396,-.169,1)
        cutter(g,rng,(-7.321,-.416,9.748),7.52,2.59,-.193,mast=True)
        cutter(g,rng,(7.711,-.447,7.793),5.87,1.863,.314)
        line(g,(-3.472,1.089,10.48),(-2.97,1.415,4.529),.039,sag=.251)
        line(g,(-10.992,.847,8.978),(-11.906,1.211,10.892),.041,sag=.166)
        line(g,(10.673,1.01,6.822),(11.907,1.409,7.913),.046,sag=.194)
        for x,z in ((-3.016,4.742),(-1.364,4.511),(2.371,4.802),(7.305,4.672)):
            g.pole("bilge",(x,-1.31,z),(x,1.463,z),.114,sides=6)
            g.pole("iron",(x,1.27,z),(x,1.389,z),.125,sides=6)
        for x,z in ((2.341,3.079),(7.339,3.046)):
            g.pole("bilge",(x,-.13,z),(x,1.944,z),.087,sides=6)
            firebox(g,(x,2.26,z),k=1.073,group=1)
        for x,y,z in ((-10.811,1.083,6.363),(-5.041,.957,4.21),(-5.6,.951,4.05),
                      (10.917,1.236,4.181),(15.37,1.23,6.6)):
            cask(g,(x,y,z),rng.uniform(.716,1.061))
        laundry(g,rng,(-14.352,5.17,5.851),(-7.629,4.893,4.079),
                ("linen","reeds","linen","sail","teal","linen"))
        laundry(g,rng,(10.278,5.028,3.164),(15.763,4.42,5.964),
                ("linen","sail","linen","teal","linen"))
        laundry(g,rng,(-2.628,4.471,2.116),(2.759,5.088,-.618),("teal","linen","sail","linen"))
    with g.section("lamplight"):
        for x,z,d in ((-13.11,9.167,5.117),(-4.647,5.487,7.47),(-1.709,4.599,5.966),
                      (3.883,5.92,7.924),(6.53,5.137,4.817),(12.48,8.05,5.39),(16.41,8.446,4.733)):
            streaks(g,rng,x,z,d)
