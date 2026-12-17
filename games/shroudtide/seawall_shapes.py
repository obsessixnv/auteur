"""Small-scale construction in metres for the sea fortress.

Keep the order of the corners around a course or cross-section consistent.
All lengths and positions are supplied by the architectural drawing.
"""
from math import cos, sin, tau

from relief import Surface, face, unit
from seawall_fittings import SEA_PLATES


def sea_add(p, q):
    return p[0]+q[0], p[1]+q[1], p[2]+q[2]


def sea_diff(p, q):
    return p[0]-q[0], p[1]-q[1], p[2]-q[2]


def sea_along(p, direction, length):
    return tuple(a+length*b for a,b in zip(p,direction))


def sea_cross(p, q):
    a,b,c = p
    x,y,z = q
    return b*z-c*y, c*x-a*z, a*y-b*x


def sea_pair(normal):
    u = unit(sea_cross((0,0,1) if abs(normal[2])<.87 else (0,1,0), normal))
    return u, sea_cross(normal,u)


def sea_turn(angle):
    return (0,sin(angle/2),0,cos(angle/2))


def sea_crop(skin, uv):
    """The wreck scan occupies the left two thirds, with fittings on the right."""
    if skin in SEA_PLATES:
        row,col = divmod(SEA_PLATES.index(skin),2)
        return [((4+col+.012+.976*a)/6, (row+.012+.976*b)/4) for a,b in uv]
    if skin == 'oak':
        x,y = .008,.992
    else:
        lane = ('spar','rib','board','strake','keel','stave').index(skin)
        x,y = ((.032,.137),(.174,.292),(.334,.439),(.472,.579),
               (.626,.716),(.76,.851))[lane]
    return [((x+(y-x)*a)*2/3, .011+.978*b) for a,b in uv]


class SeaJoin:
    """A local frame and a material. Linked frames share the underlying mesh."""
    def __init__(self, kind, cloth=None, origin=(0,0,0), yaw=0):
        self.kind = kind
        self.cloth = cloth
        if cloth is None:
            base = 'sea_'+kind
            self.cloth = Surface(base, base+'_n', base+'_f')
        self.p = origin
        self.yaw = yaw
        self.c, self.s = cos(yaw), sin(yaw)

    def point(self, x, y, z):
        a,b,d = self.p
        return a+self.c*x+self.s*z, b+y, d-self.s*x+self.c*z

    def frame(self, p, yaw=0):
        return SeaJoin(self.kind,self.cloth,self.point(*p),self.yaw+yaw)

    def skin(self, pts, coat=None, uv=None, both=False):
        if uv is None:
            if self.kind == 'wreck':
                uv = ((0,1),(1,1),(1,0),(0,0))[:len(pts)]
            else:
                x,y,z = map(abs,face(*pts[:3]))
                pitch = 3.32 if self.kind == 'lime' else 4.67
                if y>=x and y>=z:
                    uv = [(a/pitch,c/pitch) for a,b,c in pts]
                elif x>z:
                    uv = [(c/pitch,-b/pitch) for a,b,c in pts]
                else:
                    uv = [(a/pitch,-b/pitch) for a,b,c in pts]
        if self.kind == 'wreck':
            uv = sea_crop(coat or 'oak', uv)
        draw = self.cloth.tri if len(pts)==3 else self.cloth.quad
        draw(*(self.point(*p) for p in pts), uv=uv, double=both)

    def close(self, ring, coat=None, uv=None):
        for i in range(1,len(ring)-1):
            guide = None if uv is None else (uv[0],uv[i],uv[i+1])
            self.skin((ring[0],ring[i],ring[i+1]),coat,guide)

    def between(self, left, right, coat=None):
        for k in range(len(left)):
            self.skin([left[k-1],left[k],right[k],right[k-1]],coat)

    def hull(self, left, right, coat=None, lids=True):
        self.between(left,right,coat)
        if lids:
            self.close(left[::-1],coat)
            self.close(right,coat)

    def block(self, p, extent, coat=None, *, taper=1, shift=(0,0), lids=True):
        x,y,z = p
        w,h,d = (n*.5 for n in extent)
        rims = []
        for v,r,s,t in ((-h,1,0,0),(h,taper,*shift)):
            rims.append([(x+s+a*r,y+v,z+t+b*r)
                         for a,b in ((-w,d),(w,d),(w,-d),(-w,-d))])
        self.hull(*rims,coat,lids)

    def bar(self, a, b, breadth, depth, coat=None, roll=0, lids=True):
        """Beam of rectangular section, with the long grain following its length."""
        axis = unit(sea_diff(b,a))
        u,v = sea_pair(axis)
        c,s = cos(roll),sin(roll)
        sides = []
        for i,j in ((-1,-1),(1,-1),(1,1),(-1,1)):
            x,y = i*breadth*.5,j*depth*.5
            sides.append(tuple((c*x-s*y)*m+(s*x+c*y)*n for m,n in zip(u,v)))
        self.hull([sea_add(a,d) for d in sides],[sea_add(b,d) for d in sides],coat,lids)

    def drum(self, p, tiers, sides, coat=None, *, angle=0, lids=True):
        """A battered or moulded circular profile from paired height and radius."""
        x,y,z = p
        rays = [(sin(angle+tau*i/sides),cos(angle+tau*i/sides)) for i in range(sides)]
        for index,(h,r) in enumerate(tiers):
            rim = [(x+r*a,y+h,z+r*b) for a,b in rays]
            if index:
                self.between(before,rim,coat)
            elif lids:
                self.close(rim[::-1],coat)
            before = rim
        if lids:
            self.close(rim,coat)

    def pipe(self, path, radius, coat=None, *, sides=5, closed=False, lids=True, guide=None):
        """Extrude a polygon perpendicular to the local path of a rib or cable."""
        first = None
        for i,p in enumerate(path):
            if closed or 0<i<len(path)-1:
                axis = unit(sea_diff(path[(i+1)%len(path)],path[i-1]))
            elif i==0:
                axis = unit(sea_diff(path[1],p))
            else:
                axis = unit(sea_diff(p,path[-2]))
            if guide is None:
                u,v = sea_pair(axis)
            else:
                v = unit(sea_cross(axis,guide))
                u = sea_cross(v,axis)
            guide = u
            r = radius[i] if isinstance(radius,(tuple,list)) else radius
            rim = []
            for j in range(sides):
                a = tau*j/sides
                rim.append(sea_along(sea_along(p,u,r*cos(a)),v,r*sin(a)))
            if first is None:
                first = rim
            else:
                self.between(last,rim,coat)
            last = rim
        if closed:
            self.between(last,first,coat)
        elif lids:
            self.close(first[::-1],coat)
            self.close(last,coat)

    def ring(self,p,rx,ry,r,coat=None,*,n=18,sides=5,tilt=0):
        x,y,z=p
        path=[]
        for i in range(n):
            angle=tau*i/n
            u,v=rx*cos(angle),ry*sin(angle)
            path.append((x+u,y+v*cos(tilt),z+v*sin(tilt)))
        self.pipe(path,r,coat,sides=sides,closed=True,guide=(0,-sin(tilt),cos(tilt)))
