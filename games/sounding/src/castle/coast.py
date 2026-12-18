"""Wave fields and windward beach."""
from math import sin,cos,tau,pi

from castle.stonework import O,Y,unit


def ocean(g):
    # A reusable periodic height patch. The fine wavelets flow obliquely to
    # these longer swells. All normals agree across the nine neighbouring seas.
    width=96
    n=48
    def point(i,j):
        x,z=i/n*width,j/n*width
        a=b=h=0
        for u,v,amp,phase in ((2,4,.161,.8),(-4,7,.077,1.8),(1,10,.041,.5),(-8,6,.037,2.1),(8,17,.018,1.4)):
            t=tau*(u*i+v*j)/n+phase
            h+=amp*sin(t)
            q=tau*amp*cos(t)/width
            a+=u*q
            b+=v*q
        return (x-48,h,z-48),unit((-a,1,-b))
    grid=[[point(i,j) for i in range(n+1)] for j in range(n+1)]
    with g.section("ocean",origin=(0,-.55,0)):
        for j in range(n):
            for i in range(n):
                pts=(grid[j+1][i],grid[j+1][i+1],grid[j][i+1],grid[j][i])
                g.poly("sea",[(x,y-.55,z) for (x,y,z),_ in pts],normals=[q for _,q in pts])
    for j in range(-2,4):
        for i in range(-2,3):
            if i or j:
                g.body("ocean_sea",(i*width,-.55,j*width),"sea")


def horizon(g):
    # The close grid carries displacement. At a great distance only the
    # wind-driven normals remain. Leave the far plane below every wave crest.
    with g.section("sound",origin=(0,-.7,384)):
        g.quad("sea",(-48,-.7,432),(48,-.7,432),(48,-.7,336),(-48,-.7,336))
    for j in range(-4,6):
        for i in range(-4,5):
            if (-2<=i<=2 and -2<=j<=3) or (i==0 and j==4):
                continue
            g.body("sound_sea",(i*96,-.7,j*96),"sea")


from random import Random
from math import hypot,atan2,sqrt
from castle.stonework import add,sub,mul,offset,X,Z,lerp
from castle.gothic import chain


def block(g,rng,m,c,size,*,sides=6,yaw=None,tall=False):
    """Irregular bedded basalt, with a planar split and two eroded shoulders."""
    x,y,z=c
    w,h,d=size
    angle=rng.uniform(-pi,pi) if yaw is None else yaw
    tilt=rng.uniform(-.17,.23)
    slope=rng.uniform(-.2,.17)
    offset_x=rng.uniform(-.17,.14)
    offset_z=rng.uniform(-.16,.19)
    previous=None
    shape=[]
    for i in range(sides):
        t=tau*(i+rng.uniform(-.14,.14))/sides
        r=rng.uniform(.85,1.12)
        shape.append((cos(t)*r,sin(t)*r))
    def ring(y1,s):
        pts=[]
        for a,b in shape:
            amp=s*rng.uniform(.94,1.06)
            u=w*(a*amp+offset_x*y1)
            v=d*(b*amp+offset_z*y1)
            t=h*(y1+(tilt*a+slope*b)*y1)
            pts.append((x+cos(angle)*u+sin(angle)*v,y+t,z-sin(angle)*u+cos(angle)*v))
        return pts
    rows=[(-.09,1),(.72,.89),(1,.58)] if tall else [(-.07,1),(.64,.89)]
    for level,s in rows:
        layer=ring(level,s)
        if previous:
            for i in range(sides):
                j=(i+1)%sides
                g.tri(m,previous[i],layer[i],layer[j])
                g.tri(m,layer[j],previous[j],previous[i])
        previous=layer
    apex=(x+offset_x*w,y+h,z+offset_z*d)
    if tall:
        apex=offset(apex,Y,.027*h)
    for i in range(sides):
        g.tri(m,apex,layer[i],layer[i-1])


def puddle(g,rng,c,a,b,*,material="brine",n=17):
    points=[]
    for j in range(n):
        t=tau*(j+rng.uniform(-.1,.1))/n
        k=rng.uniform(.65,1.12)
        points.append(add(c,(k*a*cos(t),0,k*b*sin(t))))
    for j in range(n):
        g.tri(material,c,points[j],points[j-1],normal=Y)


def grit(g,rng,m,c,r,*,height=.66):
    """A low angular chip small enough to stay under a boot sole."""
    x,y,z=c
    dx,dz=rng.uniform(.61,1.3)*r,rng.uniform(.43,.88)*r
    dy=height*r*rng.uniform(.57,1.13)
    a=(x+dx,y-.016,z+dz*.12)
    b=(x-dx*.23,y-.016,z+dz)
    d=(x-dx,y-.016,z-dz*.43)
    e=(x+dx*.17,y-.016,z-dz)
    p=(x+dx*.14,y+dy,z)
    for u,v in ((a,b),(b,d),(d,e),(e,a)):
        g.tri(m,v,u,p)


def beach_height(x,z):
    # The playable floor stays within two centimetres of the survey.
    bank=max(0,abs(x)-14,z-88,64-z)
    wet=.011*sin(x*1.72+z*.74)+.007*cos(z*2.7-x*.31)
    return wet-bank*(.127+.04*sin(.42*x+.19*z)+.02*cos(.69*z))


def shoreline(g):
    rng=Random(786045)
    with g.section("foreshore_sand"):
        width,length=56,54
        pts=[[(i-28,beach_height(i-28,50+j),50+j) for i in range(width+1)] for j in range(length+1)]
        for j in range(length):
            for i in range(width):
                p,q,t,u=pts[j+1][i],pts[j+1][i+1],pts[j][i+1],pts[j][i]
                g.tri("sand",p,q,t)
                g.tri("sand",p,t,u)
        for x,z,w,d in ((-7.9,82,2.1,1.2),(9.83,75,3.8,2.1),(-12.2,75,1.16,4.14),
                         (3.3,69,1.84,.67),(4.83,68.14,1.24,.39),(-4.3,73.2,1.91,.73),
                         (-2.44,86.2,1.3,.51),(11.41,80,2.2,1.51)):
            puddle(g,rng,(x,.014,z),w,d)
            for i in range(5):
                puddle(g,rng,(x+rng.uniform(-w,w),.012+i*.0012,z+rng.uniform(-d,d)),w*rng.uniform(.16,.42),d*rng.uniform(.16,.47))
    with g.section("surf"):
        for i in range(30):
            x=rng.uniform(-20,17)
            z=rng.uniform(89.4,97.3)
            if abs(x)<3:
                continue
            puddle(g,rng,(x,rng.uniform(-.36,-.19),z),rng.uniform(1,4.8),rng.uniform(.13,.74),material="surf",n=19)
        for s in (-1,1):
            for j in range(32):
                z=rng.uniform(60,97)
                x=s*rng.uniform(15.7,22.37)
                puddle(g,rng,(x,rng.uniform(-.38,-.16),z),rng.uniform(.21,.88),rng.uniform(.3,4.3),material="surf",n=16)
    with g.section("broken_coast"):
        for s in (-1,1):
            for i in range(47):
                z=rng.uniform(59.4,94)
                if s<0 and z<80.22:
                    continue
                x=s*rng.uniform(14.75,21.8)
                w=max(.17,min(abs(x)-13.5,rng.uniform(.36,2.55)))
                k=rng.uniform(.27,1.4)*w
                y=beach_height(x,z)-.48
                block(g,rng,"basalt" if k>1.3 else "jet",(x,y,z),(w,.63+k,w*rng.uniform(.53,1.49)),tall=k>.86)
            for i in range(26):
                x=s*rng.uniform(5.5,15.1)
                z=rng.uniform(59.61,62.12)
                w=min(abs(x)-4.5,rng.uniform(.14,1.84))
                block(g,rng,"basalt",(x,-.27,z),(w,rng.uniform(.72,1.66)*w,w*rng.uniform(.67,1.11)),tall=w>1)
            for i in range(18):
                x=s*rng.uniform(4.23,14.4)
                z=rng.uniform(88.35,93.22)
                w=rng.uniform(.18,.79)
                block(g,rng,"jet",(x,-.54,z),(w,rng.uniform(.28,1.26),w*rng.uniform(.81,1.72)))
        for x,z,r,h in ((-27,86,6,6),(-22,83,4,3.7),(-35,84.8,7.5,7.6),
                        (24,64,5,7.3),(29,65,5.9,9.1),(26,74,7.4,4),
                        (36,66,8.5,6),(44,61,8.1,10.4),(-44,64,10,7)):
            g.flush()
            for j in range(6):
                sx,sz=rng.uniform(.31,.77)*r,rng.uniform(.29,.64)*r
                block(g,rng,"basalt",(x+rng.uniform(-.57,.57)*r,-2,z+rng.uniform(-.57,.57)*r),
                      (sx,h*rng.uniform(.58,1.46),sz),sides=rng.randint(5,9),tall=True)
    with g.section("wrack_line"):
        for j in range(29):
            x=rng.uniform(-14.,14.)
            z=rng.uniform(63.9,88.)
            if abs(x)<4.4:
                continue
            for i in range(rng.randrange(6,23)):
                t=rng.random()*tau
                d=rng.random()*1.34
                a,b=x+cos(t)*d,z+sin(t)*d
                r=rng.uniform(.034,.154)
                grit(g,rng,"basalt" if i%5 else "stone",(a,beach_height(a,b)+.012,b),r,height=.59)
            if j%3:
                for i in range(5):
                    a,b=x+rng.uniform(-.36,.36),z+rng.uniform(-.29,.29)
                    h=beach_height(a,b)+.054
                    g.beam("kelp",(a,h,b),(a+rng.uniform(-.2,.54),h+.06,b+rng.uniform(.3,.88)),.079,.023,front=Y)
            if j%5==1:
                g.beam("bilge",(x,.04,z),(x+rng.uniform(-.8,.8),.07,z+rng.uniform(.8,2.4)),.26,.14,front=Y)
    with g.section("door_rocks"):
        for side in (-1,1):
            for i in range(13):
                x=side*rng.uniform(6,13)
                z=rng.uniform(57.55,61.63)
                block(g,rng,"basalt",(x,-.8,z),(rng.uniform(.55,1.9),rng.uniform(1.3,5.73),rng.uniform(.73,2.5)),tall=True)


def distant_stacks(g):
    rng=Random(3934)
    for j,(x,z) in enumerate(((-94,56),(104,25),(-51,163),(79,161),(-104,121),(157,-81),(-87,-75),(7,-144))):
        with g.section(f"stacks_{j}"):
            for i in range(18):
                w=rng.uniform(2.15,10.46)
                xx=x+rng.uniform(-26,26)
                zz=z+rng.uniform(-18,18)
                h=rng.uniform(.62,2.52)*w
                block(g,rng,"basalt",(xx,-2.62,zz),(w,h,rng.uniform(.48,1.42)*w),sides=7,tall=True)
                if i%2==0:
                    block(g,rng,"basalt",(xx+2,-2.31,zz+1),(w*1.54,h*.42,w*1.32),sides=6,tall=True)
