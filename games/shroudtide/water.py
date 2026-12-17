"""Directional wind waves and the pool trapped above the castle."""
from math import cos, exp, hypot, sin, tau
from random import Random

from relief import Surface, png


def wind(models,n=512):
    # Integer spatial frequencies wrap exactly. Long waves push short ones
    # towards the crest. Slopes, colour and roughness share one crest mask.
    rng=Random(1796)
    table=[]
    for band,count in [(3,6),(7,7),(15,8),(32,7),(65,8),(130,9)]:
        for i in range(count):
            angle=rng.gauss(.26,.64)
            frequency=band*(.79+.68*rng.random())
            u=round(cos(angle)*frequency)
            v=round(sin(angle)*frequency)
            if not u and not v:continue
            k=1/hypot(u,v)
            height=(k**1.16)*(.31+rng.random()**2*.72)
            phase=rng.random()*tau
            table.append((u,v,[height*cos(phase+i*tau/n) for i in range(n)]))
    fields=[]
    for y in range(n):
        row=[]
        for x in range(n):
            row.append(sum(lut[(u*x+v*y)%n] for u,v,lut in table))
        fields.append(row)

    albedo,normals,finish=[],[],[]
    for y in range(n):
        a,b,c=bytearray(),bytearray(),bytearray()
        for x in range(n):
            h=fields[y][x]
            dx=(fields[y][x-1]-fields[y][(x+1)%n])*(1.71+max(0,h))
            dy=(fields[(y+1)%n][x]-fields[y-1][x])*(1.71+max(0,h))
            mag=hypot(dx,dy,1)
            b.extend((round(127.5+127*dx/mag),round(127.5+127*dy/mag),round(127.5+127/mag)))
            breaker=exp(-.65*max(0,1.02-h)*10)
            curl=abs(dx+dy)*.44+abs(h)*.15
            foam=max(0,min(1,(breaker+curl-.39)*4.56))
            cast=min(1,max(0,.52+h*.74+curl*.13))
            a.extend((int(9+20*cast+140*foam),int(29+38*cast+126*foam),int(34+40*cast+126*foam)))
            c.extend((0,int(27+24*cast+77*foam),int(38-33*foam)))
        albedo.append(a);normals.append(b);finish.append(c)
    for name,pixels in zip(("brine","brine_slope","brine_froth"),(albedo,normals,finish)):
        png(models,name,n,n,pixels)


def sea():
    return Surface("brine","brine_slope","brine_froth")


def swell(x,z):
    # A two-sided directional spectrum. The horizontal gradients are used
    # analytically so that adjacent repeats have identical shading.
    y=dx=dz=0
    for u,v,h,phase in ((4,1,.142,.7),(1,-3,.086,1),(6,-3,.062,2.4),
                        (9,4,.059,3.8),(11,-2,.028,5.1),(14,7,.011,.1)):
        k=tau/72
        a=(u*x+v*z)*k+phase
        y+=h*sin(a)
        dx+=u*h*k*cos(a)
        dz+=v*h*k*cos(a)
    return y,(-dx,1,-dz)


def surface(models):
    m=sea()
    n=48
    points=[]
    for i in range(n+1):
        col=[]
        for j in range(n+1):
            x=(i/n-.5)*72
            z=(j/n-.5)*72
            h,normal=swell(x,z)
            col.append(((x,h,z),normal,(x/12,z/12)))
        points.append(col)
    for i in range(n):
        for j in range(n):
            corners=[points[i][j],points[i][j+1],points[i+1][j+1],points[i+1][j]]
            p,no,uv=zip(*corners)
            m.quad(*p,uv=uv,normals=no)
    m.write(models,"outer_swell","Steepening wind waves over the shingle bank")

    # The upper pool grows through the arena flags. Low amplitude makes the
    # soles visible until the pressure changes halfway through the duel.
    m=sea()
    n=96
    def cell(r,i):
        a=tau*i/n
        x=r*cos(a);z=r*sin(a)
        h,normal=swell(x*2,z*2)
        return (x,h*.19,z),(normal[0]*.36,1,normal[2]*.36),(x/7.9,z/7.9)
    for i in range(n):
        for k in range(35):
            r=20.14*k/35;s=20.14*(k+1)/35
            points=[cell(r,i),cell(s,i+1),cell(s,i)]
            if k:points.insert(1,cell(r,i+1))
            p,no,uv=zip(*points)
            if k:m.quad(*p,uv=uv,normals=no)
            else:m.tri(*p,uv=uv,normals=no)
    m.write(models,"cistern","A thin lens of saltwater inside the tower")


def art(models):
    wind(models)
    surface(models)


def place(site,layout):
    height=[.6,.6,18.9,.7][site.index]
    offsets=range(-3,4) if site.index!=2 else range(-1,2)
    rows=range(-6,4) if site.index!=2 else range(-3,1)
    if site.index==3:rows=range(-5,5)
    site.values(dict(sea_lift=0,sea_swirl=0,sea_drift=0))
    site.body(6000,None,(0,height,0),shape="ball .001")
    id=6001
    for i in offsets:
        for j in rows:
            site.lines.extend([
                f"{id}.mount 6000",f"{id}.position {i*72} 0 {j*72}",
                f"{id}.slide x sea_drift y sea_lift z sea_swirl",
                f"{id}.model models/outer_swell.gltf",f"{id}.flow -.031 -.012"])
            id+=1
    if site.index==3:
        site.body(6088,"cistern",(0,29.826,-56),flow=(-.018,-.033),rough=.92)
