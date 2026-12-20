"""Forged supports for the little trained tree on the parapet."""

from math import cos, sin, tau

from authoring.architecture.space import add
from .carve import GILT, lerp, stem
from .offerings import IRON
from .spurs import BRASS, collar

# Seat X, station Z, head X and height. The feet rest on the level capstone.
# Two offset knees at either end take the sideways thrust of the branches.
POSTS = ((.347,-2.548,.322,1.517), (.104,-1.147,.052,1.972),
         (.025,.811,.177,2.053), (-.203,1.854,.294,1.205))


def fleuron(yard, p):
    """Split a short vertical bar into a central thorn and two folded wings."""
    for sign in (-1,1):
        wing = [(.027,.04,.021),(.051,.102,.017),(.086,.126,.024),(.111,.121,.023),
                (.126,.091,.018),(.117,.065,.012),(.094,.057,.003)]
        stem(yard,[(*add(p,(-.011*z,y,sign*z)),r) for z,y,r in wing],5,IRON,
             'folded fleur',step=.039)
    spear = [(0,.048),(.032,.036),(.105,.026),(.167,.051),
             (.209,.047),(.274,.021),(.347,.002)]
    stem(yard,[(*add(p,(0,h,.005*h)),r) for h,r in spear],6,IRON,'bud finial',cap=True)
    collar(yard,p,.049,.0087,GILT,10)
    collar(yard,add(p,(0,.037,0)),.037,.0079,BRASS,10)


def frame(yard):
    nodes = []
    for x,z,head,h in POSTS:
        foot = [(-.041,.083),(.046,.089),(.061,.098),(.083,.098),(.087,.074),
                (.134,.062),(.147,.067),(.16,.049)]
        stem(yard,[(x,y,z,r) for y,r in foot],8,IRON,'footing')
        collar(yard,(x,.087,z),.082,.011,BRASS,10)
        midpoint = .408 + .489*(h-.55)
        path = [(x,.137,z,.047),(x,.174,z,.043),
                (x*.79+head*.21,.213,z,.039),
                (x*.18+head*.82,.308,z,.043),(head,.349,z,.04),
                (head,.411,z,.031),(head,.46,z,.027),(head,midpoint,z,.029),
                (head,h-.132,z,.025),(head,h-.103,z,.044),
                (head,h-.011,z,.042),(head,h+.036,z,.053)]
        stem(yard,path,8,IRON,'stanchion',flutes=.31)
        for y,r in ((.167,.052),(.359,.046),(midpoint,.038),(h-.104,.046)):
            q = x if y<.19 else head
            collar(yard,(q,y,z),r,.0083,BRASS,9)
        # A bent strap returns to the socket to brace the overhang.
        if abs(x-head)>.128:
            bar = [(x,.112,z,.023), (x,.196,z,.016),
                   (x*.84+head*.16,.28,z,.013),
                   (x*.47+head*.53,.365,z,.016),
                   (x*.14+head*.86,.438,z,.014), (head,.536,z,.021)]
            stem(yard,bar,5,IRON,'return brace',step=.083)
        nodes.append((head,h-.044,z))
        fleuron(yard,(head,h+.04,z))
    for i,(p,q) in enumerate(zip(nodes,nodes[1:])):
        sway = (.033,.047,-.045)[i]
        shoulder = []
        for j in range(10):
            t = j/9
            x,y,z = lerp(p,q,t)
            shoulder.append((x+sway*sin(t*3.14),y+.036*sin(t*3.14),z,.016))
        stem(yard,shoulder,6,IRON,'bow rail')
        # A smaller hoop stiffens each shoulder at the post.
        for a,b in ((p,q),(q,p)):
            path = []
            for u,v,r in ((0,-.224,.013),(.033,-.156,.009),(.079,-.101,.012),
                          (.182,-.034,.009),(.286,.023,.014)):
                x,y,z = lerp(a,b,u)
                path.append((x+sway*sin(u*3.14),y+v,z,r))
            stem(yard,path,5,BRASS,'spandrel')


def bind(yard, path):
    """Cross two strips of annealed brass around wood and iron together."""
    forward = path[-1][2]>0
    for _,z,x,_ in (POSTS[2:] if forward else POSTS[:2]):
        i = next(i for i,p in enumerate(path) if (p[2]>=z) == forward)
        a,b = path[i-1:i+1]
        t = (z-a[2])/(b[2]-a[2])
        p = lerp(a,b,t)
        radius = a[3] + t*(b[3]-a[3])
        lo = min(p[0]-radius, x-.031)
        hi = max(p[0]+radius, x+.031)
        for sign in (-1,1):
            vertices = []
            for j in range(15):
                angle = tau*j/14
                u = .5+.5*cos(angle)
                v = sin(angle)
                px = lo+(hi-lo)*u
                py = p[1]+.013*sign+.051*v
                vertices.append((px,py,z+sign*.046*v+.014*cos(angle),.0077))
            stem(yard,vertices,4,BRASS if sign<0 else GILT,'lash')
        # Sheared-off nail in the iron saddle.
        stem(yard,[(lo+.009,p[1],z,.012),(lo-.011,p[1],z,.019),
                   (lo-.022,p[1],z,.009)],7,BRASS,'rivet',cap=True)
