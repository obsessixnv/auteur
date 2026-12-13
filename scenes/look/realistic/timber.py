"""Heartwood, old knife cuts, drying cracks and quarter-sawn grain."""
from math import exp, sin, hypot, cos
import random
from craft import Mesh, noise, tint, sat, surface
from stage import shade, local, PAPER, PAGE, PW, PH
from printing import Press


def wood():
    w, h = 1024, 640
    cuts = Press(w,h)
    rng = random.Random(812)
    for _ in range(190):
        x,y = rng.randrange(w),rng.randrange(h)
        cuts.stroke((x,y),(x+rng.uniform(-94,94),y+rng.uniform(-14,14)),
                    rng.choice((.55,1,1.3)),rng.choice(((241,188,121),(40,22,17))),rng.uniform(.13,.5))

    def grain(i,j,u,v):
        x,z = 520*(u-.5),324*(v-.5)
        s = 1.1*x+.12*z
        t = 1.1*z-.12*x+21
        border = t % 75
        board = int(t//75)
        warp = noise(.017*s,.021*t)
        b = t + 2.4*warp + 2*sin(.028*s+.016*t)+.18*noise(.1*s,t*.5)
        a = hypot((s-135)*.42, t-20)
        ring = exp(-a*.065)
        b += 7*ring*sin((t-20)*.093)
        rays = noise(s*.025,b*1.65)
        pore = noise(.22*s,b*2.9)
        band = sin(b*1.63+noise(s*.011,b*.26)*2)
        relief = .5*noise(.01*s,b*.45)+.29*rays+.24*band+.27*pore
        gain = (1+.37*relief+.13*warp+.093*noise(.07*s,.08*t)+.075*board
                -.45*sat((-rays-.5)*3)+ring*(.28*sin(a*2.1)-.5))
        gain *= .38+.62*sat((min(border,75-border)-.08)*1.1)
        rgb = cuts.colour(i,j,tint((145,86,52),gain))
        k = shade(x,z)
        da,db = local(x,z,PAPER,PAGE)
        gap = hypot(max(0,abs(da)-PW/2),max(0,abs(db)-PH/2))
        k *= (1-.6*exp(-gap/2.5))
        return tint(rgb,k),165+55*relief,0,3*rays,18*pore+12*rays+9*band
    surface("timber",w,h,grain)


def bench():
    m = Mesh()
    m.grid(1,1,lambda i,j,u,v: ((780*(u-.5),0,486*(v-.5)),(1.5*u-.25,1.5*v-.25)))
    m.save(1,"bench",(0,0,0),"timber","Weathered hut table with sawn spruce planks")
