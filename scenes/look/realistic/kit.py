"""Soft waxed-canvas case and the pencil used to mark the pass."""
from math import hypot, sin, cos, exp, pi, tau
from craft import Mesh, noise, sat, surface, tint
from printing import Press
from stage import POUCH, SEAM, PENCIL, BARREL, rotate, field_light, support

OX,OZ = POUCH
SNAP = 35,21


def duck():
    w,h = 416,364
    def pigment(i,j,u,v):
        x,z = (u-.5)*144, (v-.5)*126
        h = noise(x*.52,z*.96)
        n = noise(3.4*x,3.8*z)
        worn = noise(.091*x,.11*z)+h*.4+n*.23
        t = sin(i*2.7+j*.14+n*.5)
        b = sin(j*2.9+i*.12)
        weave = t*b
        fold = min(abs(66-abs(x)), abs(35-z),abs(49-z))
        k = (.93+.095*worn+.066*weave+.084*n+.041*t-.23*exp(-fold/1.1))
        k *= .58+.42*sat((64-z)/19)
        k *= 1-.34*exp(-max(0,abs(x-SNAP[0])-12)/2.8)
        c = tint((133,131,95),k*field_light(OX+x,OZ+z)**.54)
        if abs(35-z)<2.2 or abs(49-z)<2.1:
            c = tint((97,86,59),k)
        if ((abs(32-z)<.48 and x%3.8<2.8) or (abs(63-abs(x))<.55 and z%4<3)):
            c = tint((197,174,132),k)
        return c,194+7*weave,0,19*weave,13*t
    surface("canvas",w,h,pigment)


def hide():
    def pigment(i,j,u,v):
        rim = min(u,1-u)*26
        n = noise(.32*i,.37*j)
        age = n+.64*noise(.073*i,.045*j)
        dim = .62+.38*sat((1-v)*5)
        d = hypot((u-.5)*26,(v-.5)*126-SNAP[1])
        dim *= 1-.6*exp(-max(0,d-6.3)*.51)
        c = tint((104,47,24), (.8+.38*sat(rim/3))*(.96+.12*age))
        if abs(rim-1.6)<.72:
            c = tint(c,.63)
        if abs(rim-1.6)<.36 and 1<j%14<12:
            c = tint((202,160,103),.86+.25*sin(j*pi/14))
        if rim<.56:
            c = tint((207,142,82),.92+.19*age)
        return tint(c,dim*.82),127+28*n,0,9*age,8*n
    surface("leather",104,504,pigment)


def canvas_kit():
    def fabric(x,y):
        z = max(-40,min(40,y))
        t = abs(y)-40
        f = (abs(x)/72)**8
        k = sat((72-abs(x))/9)**.53
        if t > 0:
            z += (1 if y>0 else -1)*(7*sin(min(pi,t*.135)))
        z *= 1-.18*f
        z += 1.7*sin(x*.13+y*.066)+sin(y*.17+x*.053)
        top = 27.1+2.6*sin(.082*x+.028*y)+1.54*cos(.18*x-.045*y)+sin(.11*y)
        top -= 1.6*exp(-abs(y-35)*.67)+1.3*exp(-abs(y-49)*.63)
        h = top-23*sat(t/23)-6*f
        h = 3+(h-3)*k
        a,b = rotate(x,z,SEAM)
        return a,max(h,support(OX+a,OZ+b)),b

    m = Mesh()
    def canvas(i,j,u,v):
        return fabric(144*u-72,126*v-63),(.002+.996*u,.002+.996*v)
    m.grid(88,80,canvas)
    m.save(30,"pouch",(OX,0,OZ),"canvas","Waxed canvas with a folded stitched mouth")

    m = Mesh()
    def strap(i,j,u,v):
        x,y = SNAP[0]+26*(u-.5),126*(v-.5)
        a,h,b = fabric(x,y)
        d = min(1,min(u,1-u)*32)
        lip = 1.9*d-.2
        a += sin(-SEAM)*sat((y-39)/6)*lip
        b += cos(SEAM)*sat((y-39)/6)*lip
        return (a,h+lip,b),(.001+.998*u,.001+.998*v)
    m.grid(32,84,strap)
    m.save(31,"strap",(OX,0,OZ),"leather","Stitched oxhide strap")
    a,h,b = fabric(*SNAP)
    m = Mesh()
    m.lathe([(7,-2,.05),(7,.5,.16),(6.75,1,.28),(6.25,1.3,.41),(6,1,.47),(5.8,1.3,.63),
             (5.4,1.6,.72),(4,1.98,.81),(2,2.1,.88),(.035,2.1,.98)],48)
    m.save(32,"snap",(OX+a,h+1.6,OZ+b),"brass","Brass dome snap")


def lacquer():
    w,h = 168,464
    p = Press(w,h)
    for i in range(6):
        x = i*28+14
        if i%2==0:
            p.text("COL DE BRUME 2B",x,201,10,(236,182,89),1.26,pi/2,11)
        else:
            p.stroke((x,112),(x,273),1,(224,159,92),.54)
            p.stroke((x+4,112),(x+4,273),1,(224,159,92),.54)
    def sample(i,j,u,v):
        n = noise(i*.36,j*.49)
        r = 126
        if j<13:
            c,r = (44,43,43),62
        elif j < 56+6*cos(u*tau*6)+2*n:
            c = tint((222,169,102),1+.077*n+.09*noise(i*.76,j*.074))
        elif j>415 and j<451:
            c = tint((188,157,92),.8+.2*sin(j*1.6))
            r = 72
        elif j>=451:
            c = (167,89,82)
        else:
            c = p.colour(i,j,(159,34,21))
            if abs((u*6)%1-.5)>.445 and n>.14:
                c = (221,133,67)
        return tint(c,1+.07*n),r,15,n*3,0
    surface("lacquer",w,h,sample)


def pencil():
    m = Mesh()
    # The long axis is tilted down to rest against the wood off the paper.
    def axis(x,y,z):
        a,b = rotate(y,x,BARREL)
        return a,z+4.1*cos(pi/6)+.0495*(138-y),b
    profile = [(.15,0,.001),(1,4,.028),(1.2,5,.037),(3.8,16,.116),(4,18,.13),
               (4,127,.891),(4.1,128,.905),(4.1,138,.97),(3.7,139,.976),(3.7,143,.995)]
    for face in range(6):
        def facet(i,j,u,v):
            radius, length, t = profile[j]
            a = pi/6+tau*((i+face)%6)/6
            return axis(radius*sin(a),length,-radius*cos(a)),((i+face)/6,t)
        m.grid(1,len(profile)-1,facet)
    m.save(40,"pencil",(PENCIL[0],0,PENCIL[1]),"lacquer","Sharpened scarlet graphite pencil")
