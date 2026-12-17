"""Sixteen related metal, organic and fabric surfaces for the drowned watch.

Colour, slope, emission, wetness and metal masks come from the same
deterministic grain. Sampling leaves space around each cell for mipmaps.
"""
from math import cos, exp, hypot, pi, sin, tau
from random import Random

from relief import png


# sRGB base, roughness and metallic (linear byte values), kind
DYES={
    "wrought":((67,72,74),89,221,"iron"),
    "edge":((159,163,159),58,236,"iron"),
    "brass":((156,108,58),83,200,"bronze"),
    "patina":((55,89,82),111,135,"bronze"),
    "tallow":((193,166,129),156,17,"shell"),
    "skin":((125,130,118),113,0,"flesh"),
    "hide":((82,53,36),121,6,"hide"),
    "tar":((32,36,35),98,29,"hide"),
    "sail":((144,136,108),164,1,"flax"),
    "indra":((38,62,70),172,3,"flax"),
    "ochre":((140,79,33),143,7,"flax"),
    "linen":((88,78,59),179,0,"cord"),
    "oak":((91,59,39),118,0,"oak"),
    "pitch":((21,23,23),185,3,"dark"),
    "coal":((255,153,51),77,12,"flame"),
    "brine":((89,198,218),53,59,"heart")
}


def swatch(kind,u,v):
    at=list(DYES).index(kind)
    return (at%4+.055+.89*u)/4,(at//4+.055+.89*v)/4


def saturate(k):
    return min(1,max(0,k))


def pigment(k):
    return min(255,max(0,int(k+.5)))


def smooth(t):
    return t*t*(3-2*t)


def noise(rng,n,width,height):
    grid=[[rng.uniform(-1,1) for _ in range(width+1)]for _ in range(height+1)]
    xmap=[(int(u*width/n),smooth((u*width/n)%1)) for u in range(n)]
    result=[]
    for v in range(n):
        pos=v*height/n
        row=int(pos)
        f=smooth(pos-row)
        points=[a+(b-a)*f for a,b in zip(grid[row],grid[row+1])]
        result.append([points[x]+(points[x+1]-points[x])*w for x,w in xmap])
    return result


def incision(rng,n,metal):
    cuts=[[0.0]*n for _ in range(n)]
    for _ in range(n if metal else n//3):
        length=6+round(n*rng.random()**4*.25)
        x=rng.random()*n
        y=rng.random()*n
        theta=rng.random()*tau
        ex=cos(theta);ey=sin(theta)
        for k in range(length):
            xi=round(x+k*ex);yi=round(y+k*ey)
            if 0<=xi<n and 0<=yi<n:
                cuts[yi][xi]=sin(k*pi/length)*(.41+.59*rng.random())
    return cuts


def bake(job):
    index,name,n=job
    base,rough,metal,kind=DYES[name]
    rng=Random(index*1381+918)
    grain=rng.random
    warp=noise(rng,n,5,4)
    patch=noise(rng,n,16,19)
    flecks=noise(rng,n,67,61)
    veins=noise(rng,n,13,142) if kind in ("iron","oak","bronze") else noise(rng,n,45,19)
    cuts=incision(rng,n,metal>100)
    colour=[];finish=[];normal=[];height=[]
    for y in range(n):
        out=bytearray();properties=bytearray();relief=[]
        v=y/n
        for x in range(n):
            u=x/n
            a=warp[y][x];b=patch[y][x];c=flecks[y][x];e=veins[y][x]
            px=grain()-.5;nick=cuts[y][x]
            h=.18*c+.075*px+.08*e+.073*b
            shade=1+.18*a+.084*b+.165*c+.104*px+.088*e
            r=rough+int(37*b+28*c+23*px)
            m=metal
            stain=(0,0,0);dye=0;emit=0
            if kind in ("iron","bronze"):
                salt=saturate(2.42*(a*.58+b*.47+e*.29+c*.43+px*.57-.42))
                stain=(126,68,31) if kind=="iron" else (51,119,105)
                dye=salt*.96
                scale=abs(c+e*.63)
                pit=saturate((scale+px-.9)*3)
                h+=.29*salt+.21*e-.31*nick-.31*pit
                shade+=.09*e+.44*nick-.44*pit
                m=m*(1-.83*dye)
                r+=81*dye-46*nick+47*pit
            elif kind in ("flax","cord"):
                angle=1 if (x//7)%2 else -1
                waft=sin((x+y*angle)*1.59)
                weft=cos((x*.65-y)*2.29)
                if kind=="cord":
                    waft=sin((x*.76+y*.62)*.82)
                    weft=cos((x+y*.81)*.121)
                h+=.163*waft+.11*weft
                shade+=.093*waft+.1*weft-.16*nick
                dye=saturate(.58*a+.52*b+.44*c+.32*px-.42)
                stain=(154,153,144)
            elif kind=="oak":
                loop=sin(v*591+13*a+4*b+1.4*e)
                knot=cos(189*hypot((u-.56)*.31,v-.31)+a*.88)
                h+=.24*e+.125*loop+.087*knot
                shade+=.157*e+.1*loop+.059*knot
            elif kind in ("flesh","shell"):
                crease=sin(u*23+v*42+7*a+4*b+c)
                vein=exp(-19*abs(crease))
                h+=.097*a+.11*b-.057*vein
                shade+=.083*c-.139*vein-.074*nick
                dye=saturate(.36+.24*b+.27*a+vein*.68) if kind=="flesh" else saturate(.34*b+.29*c)
                stain=(76,74,63) if kind=="flesh" else (85,70,43)
            elif kind=="hide":
                h+=.31*c+.161*abs(b)-.34*nick
                dye=saturate(.63*c+.16*px+.37*b+.81*nick-.27)
                stain=(133,106,82)
                shade+=.11*c
            elif kind in ("flame","heart"):
                h*=.28
                emit=182+49*c+26*b+110*max(0,1-7*abs(v-.5))
                shade=1.03+.132*b+.164*c
            out.extend(pigment((base[k]+dye*(stain[k]-base[k]))*shade) for k in range(3))
            properties.extend((pigment(emit),pigment(r),pigment(m)))
            relief.append(h)
        colour.append(out);finish.append(properties);height.append(relief)
    gain=.825 if kind in ("flax","cord","iron","bronze","hide") else .517
    for j in range(n):
        row=bytearray()
        for i in range(n):
            x=(height[j][max(0,i-1)]-height[j][min(n-1,i+1)])*gain
            y=(height[min(n-1,j+1)][i]-height[max(0,j-1)][i])*gain
            k=127/hypot(x,y,1)
            row.extend((round(127.5+x*k),round(127.5+y*k),round(127.5+k)))
        normal.append(row)
    return colour,normal,finish


def patina(models,n=384,jobs=1):
    tasks=[(i,name,n) for i,name in enumerate(DYES)]
    if jobs>1:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            dies=list(pool.map(bake,tasks))
    else:
        dies=list(map(bake,tasks))
    for k,name in enumerate(("watch_enamel","watch_slope","watch_bloom")):
        rows=(b"".join(dies[4*row+x][k][y] for x in range(4)) for row in range(4) for y in range(n))
        png(models,name,n*4,n*4,rows)
