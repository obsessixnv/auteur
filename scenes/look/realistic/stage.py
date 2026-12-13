"""Positioning and contact shading of the permanent set, in millimetres."""
from math import cos, sin, exp, hypot
from craft import sat

COMPASS = (-12, 17)
CUP = (111, -46)
RING = (-39, -33)
PENCIL = (31, 42)
BARREL = .435
PAPER = (-48, 9)
PAGE = -.265
PW, PH = 230, 174
THICKNESS = .94
POUCH = (-140,-81)
SEAM = .255


def rotate(x, z, angle):
    c,s = cos(angle),sin(angle)
    return c*x-s*z, s*x+c*z


def local(x,z,origin,a):
    return rotate(x-origin[0],z-origin[1],-a)


def global_point(x,z,origin,a):
    i,j = rotate(x,z,a)
    return i+origin[0],j+origin[1]


def field_light(x,z):
    # Indirect light blocked by the frame of a high, narrow hut window.
    u = x-.67*z
    v = z+.38*x
    return ((.48+.52*sat((u+79)/15))*(1-.45*sat((u-123)/27))
            *(.54+.46*sat((v+76)/18))*(1-.43*sat((v-69)/21))
            *(1-.29*sat((11-abs(u+96))/7)))


def shade(x,z):
    def contact(d,r,a):
        return 1-a*exp(-max(0,d)/r)
    k = field_light(x,z)
    for (a,b),radius,strength in ((COMPASS,42,.61),(CUP,37,.79)):
        d = hypot(x-a,z-b)-radius
        k *= contact(d,4,strength)*contact(d,16,.24)
        k *= contact(hypot(x-a+7,z-b+5)-radius,3,.32)
    a,b = RING
    k *= contact(abs(hypot(x-a+2,z-b+1)-10),4,.42)
    a,b = local(x,z,PENCIL,BARREL)
    k *= contact(hypot(max(0,9-a), b+.8)-1.5,2.4,.51)*contact(hypot(max(0,-a), b),2,.36)
    a,b = local(x,z,POUCH,SEAM)
    k *= contact(hypot(max(0,abs(a)-64),max(0,abs(b)-40))-6,6,.71)
    return k


def height(x,z):
    # The paper is held flat by the compass and lifts in the outer panels.
    u,v = local(x,z,PAPER,PAGE)
    rim = sat((hypot(x-COMPASS[0],z-COMPASS[1])-45)/24)
    form = .55+.6*sin(.07*v+.05*u)+1.4*exp(-abs(u+41)*.32)+1.8*exp(-abs(u-14)*.3)
    form += 2.4*sat((-65-v)/22)**2+2.7*sat((v-76)/11)**2+.8*sat((abs(u)-108)/7)
    return THICKNESS + rim*max(0, form)


def support(x, z):
    u,v = local(x,z,PAPER,PAGE)
    return height(x,z) if abs(u)<=PW/2 and abs(v)<=PH/2 else 0
