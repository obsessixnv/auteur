"""A cast votive face inside a lined, hand-bound leather hood."""
from math import asin, cos, exp, pi, sin, sqrt, tau

from pilgrim_mesh import Garment, add, arc, centre, lerp, sample

# Measured from the neck pivot. Each horizontal section gives height,
# width each side of the centre, temple depth and depth at the midline.
FACE = [
    (28,15,-58,-100),(33,29,-54,-112),(40,39,-50,-118),
    (49,46,-46,-121),(59,52,-43,-119),(68,57,-41,-117),
    (77,61,-38,-120),(88,65,-37,-122),(102,71,-34,-119),
    (118,75,-31,-116),(134,80,-30,-116),(149,81,-29,-117),
    (162,81,-28,-118),(175,80,-28,-119),(188,80,-26,-120),
    (209,77,-23,-116),(228,74,-20,-108),(246,63,-17,-91),
    (256,49,-12,-81),(261,34,-8,-65)
]


def plane(y):
    for (a,w1,t1,z1),(b,w2,t2,z2) in zip(FACE,FACE[1:]):
        if y<=b:
            return lerp((w1,t1,z1),(w2,t2,z2),(y-a)/(b-a))
    return FACE[-1][1:]


def bell(x):
    return exp(-x*x)


def point(x,y,bias=0):
    """Sockets, cheek planes, nose bridge, philtrum, lips and chin."""
    w,temple,centre_z=plane(y)
    z=temple+(centre_z-temple)*max(0,1-(x/w)**2)**.45
    a=abs(x)
    slope=y-158-.11*(a-28)
    z+=14*bell((a-32)/20)*bell(slope/12)
    z+=5*bell((a-22)/12)*bell((y-154)/20)
    z-=7*bell((a-30)/22)*bell((slope-16+abs(a-26)*.20)/6)
    z-=12*bell((a-46)/22)*bell((y-136-.34*(a-46))/13)
    z+=5*bell((a-47)/14)*bell((y-106)/16)
    z-=7*bell((a-15)/18)*bell((y-99)/19)
    z-=19*bell(x/9.3)*bell((y-145)/38)
    z-=24*bell(x/11)*bell((y-123)/12)
    z-=11*bell((a-10)/5)*bell((y-117)/6)
    z+=2.6*bell(x/3.3)*bell((y-106)/7)
    line=88+2*bell((a-6)/5)-.14*a
    z-=6.5*bell((y-line-3.1)/3.2)*bell(x/21)
    z-=7*bell((y-line+3.8)/4.3)*bell(x/18)
    z+=1.8*bell((y-line)/1.7)*bell(x/22)
    z+=3.4*bell((y-70)/5)*bell(x/18)
    z-=6.2*bell((y-53)/12)*bell(x/22)
    return (x,y,z-bias)


def face():
    g=Garment()
    levels=sorted(set([y for y,*_ in FACE]+list(range(31,259,5))+
                      list(range(74,101,2))+list(range(110,129,2))+list(range(150,181,2))))
    rows=[]
    for y in levels:
        w=plane(y)[0]
        rows.append([point(w*sin(a*1.52),y) for a in (i/32 for i in range(-32,33))])
    g.grid(rows,"mask",flip=True,st=lambda u,v:(
        .5+.483*sin((u-.5)*3.04),(levels[round(v*(len(levels)-1))]-28)/233))
    for s in (-1,1):
        # Pierced eye sockets with a hammered lip and an ember behind the slit.
        def eye(t,h):
            x=11+46*t
            y=158+5*t+1.6*sin(pi*t)
            radius=1.2+5.9*sin(pi*t)**.82
            return point(x*s,y+h*radius,2.1)
        g.grid([sample(20,lambda t:eye(t,h))for h in (-1,-.33,.33,1)],"void",flip=s==1)
        for h in (-1,1):
            g.line(sample(20,lambda t:eye(t,h)),
                   [1.1+.75*sin(pi*j/20) for j in range(21)],"pewter" if h<0 else "silver",6)
        g.line(sample(14,lambda t:add(eye(.13+.72*t,0),(0,0,-1))),
               [.22+.64*sin(pi*j/14)for j in range(15)],"iris",5)
        g.bead(add(eye(.41,0),(0,0,-1.5)),(1.7,2.4,1.3),"glint",8,5)
        g.line(sample(12,lambda t:point(s*(11+48*t),171+9*sin(pi*t)+t*5,1.5)),1.25,"brass",6)
        # Lacrimal grooves cut down the cheeks and sweep towards the jaw.
        for band in range(2):
            line=sample(18,lambda t:point(s*(28+band*6+11*sin(pi*t)-3*t),
                                          151-84*t+band*11,1.1))
            g.line(line,[.3+(1.45 if band==0 else .7)*(1-j/19)for j in range(19)],
                   "bronze" if band==0 else "brass",5)
        g.gem(point(29*s,143,1.8),2.3,5,1.6,"copper",-1,6)
        g.line(sample(12,lambda t:point(s*(5+7*t),112+sin(pi*t)*1.6,1.8)),
               [.4+.57*sin(pi*i/12)for i in range(13)],"void",5)
        # Chased arches over the brow. The asymmetry is confined to the wear.
        for k in range(3):
            g.line(sample(16,lambda t:point(s*(5+(52-7*k)*t),
                        182+k*7+(40-4*k)*(1-t)**2+5*sin(pi*t),2)),1.4 if not k else .85,
                   "gold" if not k else "bronze",5)
        for j in range(5):
            x=21+8*j
            g.bead(point(s*x,202-(j*3.1),1.6),1.7,"gold",6,4)
        g.line(sample(13,lambda t:point(s*(4+17*t),40+12*t,1.2)),1.25,"pewter",5)
    lips=sample(28,lambda t:point(44*t-22,88+2*bell((abs(44*t-22)-6)/5)-.14*abs(44*t-22),1.5))
    g.line(lips,[.22+.86*sin(pi*i/28)**.5 for i in range(29)],"pitch",6)
    # A silver spine terminating in a low-set garnet.
    g.line(sample(13,lambda t:point(0,178+56*t,1.8)),1.85,"brass",6)
    g.gem(point(0,199,3),8.6,15,3.8,"gold",-1)
    g.gem(point(0,199,7),5.2,9,2.5,"gem",-1)
    # A fern beaten into the sides of each cheekbone. The tip is
    # hair-thin and runs out before the small raised tear can touch it.
    for s in (-1,1):
        def vein(u,v):
            x=48+9*u+4*cos(pi*v)
            y=149-42*v-4*u
            return point(x*s,y,1.27)
        g.line(sample(14,lambda t:vein(0,t)),
               [.53+.41*sin(pi*j/14)for j in range(15)],"bronze",5)
        for k in range(4):
            v=.07+.209*k
            for sign in (-1,1):
                g.line(sample(7,lambda t:vein(.82*sin(t*pi*.6)+sign*.16*sin(pi*t),
                       v+.19*t)),[.47,.66,.82,.83,.68,.44,.28,.19],"brass" if sign>0 else "bronze",5)
        for k in range(6):
            a=.124+.149*k
            g.bead(point(s*(45+9*cos(pi*a)),146-41*a,1.1),(1.2,1.8,.89),
                   "pewter",6,4)
        g.line(sample(12,lambda t:point(s*(14+38*t),150-2.7*sin(pi*t)+5*t,1.6)),
               [.22+.63*sin(pi*i/12)for i in range(13)],"bronze",5)
    g.save("visage","Chased and tarnished votive face with garnet and pierced eyes")


def hood():
    g=Garment()
    def rim(t,k):
        # Width, centre height, height, depth and gathering. A low side
        # opening gives way to a peak above the brow and a loose nape.
        cuts=[
            (75,140,109,-41,1),(82,139,112,-78,2),(87,138,116,-95,2),
            (95,135,127,-103,3),(104,135,133,-101,4),(117,134,144,-86,5),
            (128,134,153,-52,7),(130,135,155,-14,8),(128,131,151,24,9),
            (123,129,149,58,8),(114,128,134,91,9),(98,133,109,117,6),
            (71,145,82,135,4),(39,159,47,146,2),(13,176,17,149,1)
        ]
        i=int(k)
        w,y,h,z,r=lerp(cuts[i],cuts[min(i+1,14)],k-i)
        top=max(0,cos(t))
        low=max(0,-cos(t))
        crease=r*(.48*sin(6*t+.38*k)+.49*sin(11*t-.3*k)+.31*sin(17*t+.36*k))
        wave=sin(2*t+.45*k)*r
        nape=low**1.73*min(1,w/83)
        dart=r*(.48*cos(12*t+.89*k)+.33*sin(8*t-.76*k))
        x=(w+crease+dart+36*nape)*sin(t)+r*.46*sin(t*3)+.79*wave
        height=y+(h+crease)*cos(t)+wave+top**8*max(0,12-k)*.62
        depth=z-max(0,1-k*.10)*(top**6*69+low**3*18)+wave+dart
        return (x,height,depth)
    def row(k):return [rim(tau*i/72,k)for i in range(72)]
    rows=[row(k)for k in range(15)]
    for lo,hi,mat in [(0,2,"flock"),(2,3,"welt"),(3,4,"hem")]:
        g.grid(rows[lo:hi+1],mat,closed=True,flip=True,st=(lambda u,v:(v,u)) if hi-lo==1 else None)
    g.grid([row(4+.5*k)for k in range(21)],"hood",closed=True,flip=True,repeat=(2,1))
    g.cap((0,177,150),rows[-1],"hood",True)
    # The dark lining visible behind the metal cheeks.
    g.bead((0,127,-6),(98,127,81),"void",28,16)
    for k,r,mat in [(2,2.3,"brass"),(3,1.4,"gold"),(4,2.4,"hide"),(5,1.7,"welt")]:
        g.line(rows[k],r,mat,6,True)
    for a in (-1,1):
        points=[rim(.24*a, k) for k in range(4,14)]
        g.line(points,2.2,"welt",6)
        for i in range(5):
            p=rim(a*(1.06+i*.29),3)
            g.bead(add(p,(0,0,-2)),3.2,"gold",7,4)
        g.line([rim(a*2.35,k) for k in range(5,14)],1.9,"leather",6)
    # A matched line of saddle stitch above the black velvet facing.
    for s in (-1,1):
        for j in range(23):
            a=s*(.082+j*.103)
            line=[add(rim(a+s*i*.033,4),(s*.9,0,-1.7)) for i in range(3)]
            g.line(line,[.53,.91,.53],"thread",5)
        for j in range(6):
            def wy(t):
                p=rim(s*(1.56-.185*j+.21*t),5+round(t*6))
                return add(p,(s*1.6,.4,0))
            g.line(sample(6,wy),[1.1,1.43,1.67,1.53,1.4,1.07,.6],"hide",5)
    # Reinforcement at the crown. Each arch follows the same leather
    # surface as the stitched binding, even where it folds over itself.
    for s in (-1,1):
        for j in range(2):
            def binding(t):
                k=5+7*t
                a=s*(.39+j*.078+.71*sin(pi*t*.741))
                p=rim(a,k)
                return add(p,(1.83*s,1.63,1.42*t))
            g.line(sample(18,binding),1.31 if j else 2.48,"welt" if j else "hide",5)
            if j:
                for i in range(12):
                    t=.037+.08*i
                    g.line([binding(t),binding(t+.038)],.74,"bronze",5)
    # Folded centre seam on the back of the hood.
    g.line([rim(0,k) for k in range(3,15)]+[(0,186,149)]+[rim(pi,k) for k in range(14,8,-1)],
           2.4,"hide",6)
    # A small pointed brooch draws the leather together above the nape.
    for s in (-1,1):
        path=[rim(s*a,k) for k,a in [(9,.26),(10,.43),(11,.56),(12,.75),(13,1.16)]]
        path.extend([(s*33,170,145),(s*20,147,146),(s*13,130,138)])
        g.line(path,2.65,"welt",6)
        g.line([add(p,(0,1.8,1.7))for p in path],1.15,"brass",5)
        for t in (1,2,3,4,5,6):
            g.bead(add(path[t],(0,0,2.4)),3.1,"bronze",6,4)
    for s in (-1,1):
        for j in range(4):
            p=rim(s*(1.93+.16*j),11.5+.33*j)
            g.bead(add(p,(0,.6,1.6)),3.53,"bronze",7,4)
        g.line(arc((s*5,127,148),(s*18,102,151),(s*43,106,135),13),1.76,"brass",6)
    g.gem((0,142,143),17,31,7,"bronze",1)
    g.gem((0,142,150),10,23,4,"brass",1)
    g.gem((0,143,154),5,12,2,"gem",1)
    g.save("hood","Deep folded leather hood with a lined gilt opening")
