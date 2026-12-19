"""Stock, bearings and measured centres shared by the millwright and the rules."""

from math import atan2, degrees, dist, hypot

from castle.mason import block, piece, turn

ARM = (3.10,1.05,0)
BEAM = (3.20,.46,.54)
LAMP = (4.22,1.47,0)
SPACING = 1.03
LOW = 1.055
HIGH = 6.61
POST_X = .793
POST_Z = .688


def annulus(material, y, inner, outer, height, *, bevel=.009, count=48, at=(0,0),
            start=0,sweep=360):
    """Bevel both lips, and carry the moulded section all around a real bore."""
    r, x, h = (inner+outer)/2,(outer-inner)/2,height/2
    b = min(bevel,x*.71,h*.68)
    section = [(-x,-h+b),(-x+b,-h),(x-b,-h),(x,-h+b),
               (x,h-b),(x-b,h),(-x+b,h),(-x,h-b)]
    return piece('rim',material,(at[0],y,at[1]),orbit=r,profile=section,
                 segments=count,rotate=(90,0,0),start=start,sweep=sweep)


def bolt(at,radius=.026,angle=(90,0,0),material='iron',**kw):
    r = radius
    return turn(material,at,[(r,-r*.31),(r,r*.32),(.62*r,.57*r)],7,
                smooth=False,rotate=angle,**kw)


def brace(material,a,b,width,depth,bevel=.014,wear=.31):
    """Orient the long grain along a timber joining two measured points."""
    x,y,z = (b[i]-a[i] for i in range(3))
    mid = tuple((v+w)/2 for v,w in zip(a,b))
    across = hypot(x,y)
    return block(material,mid,(width,dist(a,b),depth),bevel,wear,
                 rotate=(degrees(atan2(z,across)),0,-degrees(atan2(x,y))))


def plate(material,points,z,depth,edge=.005):
    return piece('panel',material,(0,0,z),points=points,depth=depth,bevel=edge,clip=False)
