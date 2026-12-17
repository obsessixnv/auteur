"""Small-scale lofting, saddlery, and metalwork for the diver."""

from math import cos, sin, tau, pi, hypot, copysign

from relief import Surface
from cutter_dye import CUT_MAPS, CUT_PALETTE

CUT_X = (1., 0., 0.)
CUT_Y = (0., 1., 0.)
CUT_Z = (0., 0., 1.)
CUT_FRONT = (0., 0., -1.)


def cut_sum(a, b, scale=1):
    return (a[0]+scale*b[0], a[1]+scale*b[1], a[2]+scale*b[2])


def cut_mul(a, k):
    return (a[0]*k, a[1]*k, a[2]*k)


def cut_cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def cut_dir(a):
    s = hypot(*a)
    return cut_mul(a, 1/s) if s > 1e-10 else CUT_Y


def cut_mean(pts):
    return tuple(sum(values)/len(pts) for values in zip(*pts))


def cut_circle(centre, u, v, t):
    return cut_sum(cut_sum(centre, u, cos(t)), v, sin(t))


def cut_uv(tile, u, v):
    x, y = CUT_PALETTE[tile]
    return (x + .238*u, y + .238*v)


def cut_arc(y, rx, rz, angle, cx=0., cz=0.):
    return cx+rx*sin(angle), y, cz-rz*cos(angle)


class CutPlate:
    """One opaque actor piece. Grids run down an axis and across a section."""

    def __init__(self):
        self.skin = Surface(*CUT_MAPS)

    def save(self, directory, name, description):
        if self.skin.count > 19980:
            raise ValueError(f"{name} has {self.skin.count} triangles")
        self.skin.write(directory, "cut_"+name, description)

    def triangle(self, material, a, b, c, tex=None, both=False):
        uv = tex or ((.05,.05),(.91,.03),(.36,.88))
        self.skin.tri(a,b,c, tuple(cut_uv(material, u, v) for u, v in uv), double=both)

    def grid(self, material, rows, closed=False, smooth=True, both=False, tex=(0.,0.,1.,1.)):
        """Rows can be closed tubes, partial wraps or individual leaves.

        A list of dyes assigns one material to each lengthwise course.
        The initial course's middle seam is aligned with the model's back.
        """
        m, n = len(rows)-1, len(rows[0])
        last = n if closed else n-1
        u0, v0, u1, v1 = tex
        if smooth:
            field = []
            for j, band in enumerate(rows):
                bottom = rows[max(0, j-1)]
                top = rows[min(m, j+1)]
                normals = []
                for i in range(n):
                    left = i-1 if closed else max(0,i-1)
                    right = (i+1)%n if closed else min(n-1,i+1)
                    tangent = cut_sum(top[i], bottom[i], -1)
                    across = cut_sum(band[right], band[left], -1)
                    normals.append(cut_dir(cut_cross(tangent,across)))
                field.append(normals)
        for j in range(m):
            tile = material if isinstance(material,str) else material[j]
            a, b = rows[j], rows[j+1]
            v = v0+(v1-v0)*j/m
            w = v0+(v1-v0)*(j+1)/m
            for i in range(last):
                k = (i+1)%n
                u = u0+(u1-u0)*i/last
                x = u0+(u1-u0)*(i+1)/last
                uv = (cut_uv(tile,u,v),cut_uv(tile,u,w),cut_uv(tile,x,w),cut_uv(tile,x,v))
                normal = None
                if smooth:
                    normal = (field[j][i],field[j+1][i],field[j+1][k],field[j][k])
                    # A returned lip can fold through ninety degrees in
                    # one course. Split the smoothing group at that crease.
                    edge = cut_sum(b[k],a[i],-1)
                    first = cut_cross(cut_sum(b[i],a[i],-1),edge)
                    last_edge = cut_cross(edge,cut_sum(a[k],a[i],-1))
                    if any(n[0]*h[0]+n[1]*h[1]+n[2]*h[2] <= 0
                           for h in (first,last_edge) for n in normal):
                        normal = None
                self.skin.quad(a[i],b[i],b[k],a[k],uv,normal,double=both)

    def end(self, material, points, centre=None, reverse=False):
        crown = centre or cut_mean(points)
        def pair(j):
            t = j*tau/len(points)
            return .5+.435*cos(t), .5+.435*sin(t)
        for i in range(len(points)):
            a, b = (i,(i+1)%len(points))
            if reverse:
                a, b = b, a
            self.triangle(material,crown,points[a],points[b],((.5,.5),pair(a),pair(b)))

    def loft(self, material, stations, n=20, *, cut=None, power=1., caps=True, smooth=True,
             angle=None, both=False, tex=(0.,0.,1.,1.)):
        """Profile from sole to crown. A tailor may displace any point before sewing."""
        start, stop = angle or (-pi,pi)
        count = n if angle is None else n+1
        rows = []
        for j, station in enumerate(stations):
            y, w, d, x, z = (tuple(station)+(0.,0.))[:5]
            ring = []
            for i in range(count):
                t = start+(stop-start)*i/n
                a, b = sin(t),-cos(t)
                p = (x+w*copysign(abs(a)**power,a), y, z+d*copysign(abs(b)**power,b))
                ring.append(cut(p,t,j) if cut else p)
            rows.append(ring)
        self.grid(material, rows, angle is None, smooth, both, tex)
        if caps and angle is None:
            self.end(material if isinstance(material,str) else material[0],rows[0])
            self.end(material if isinstance(material,str) else material[-1],rows[-1],reverse=True)
        return rows

    def oval(self, material, centre, radii, n=12, m=7):
        x,y,z = centre
        a,b,c = radii
        profile = [(y-b*cos(pi*k/m),a*sin(pi*k/m),c*sin(pi*k/m),x,z) for k in range(1,m)]
        rows = self.loft(material, profile, n, caps=False)
        self.end(material,rows[0],(x,y-b,z))
        self.end(material,rows[-1],(x,y+b,z),True)

    def cord(self, material, path, width, n=7, *, turn=False, hint=CUT_X, caps=True, smooth=True):
        """Bend a pipe or cord using parallel transport of the section frame."""
        rings = []
        axis = hint
        last = len(path)-1
        for i, centre in enumerate(path):
            previous = path[i-1 if turn else max(0,i-1)]
            following = path[(i+1)%(last+1) if turn else min(last,i+1)]
            direction = cut_dir(cut_sum(following,previous,-1))
            perp = cut_cross(axis,direction)
            if hypot(*perp) < 1e-5:
                perp = cut_cross(CUT_Y if abs(direction[1]) < .91 else CUT_Z, direction)
            normal = cut_dir(perp)
            axis = cut_dir(cut_cross(direction, normal))
            a = width[i] if isinstance(width,list) else width
            w,d = a if isinstance(a,tuple) else (a,a)
            u,v = cut_mul(axis,w),cut_mul(normal,d)
            rings.append([cut_circle(centre,u,v,tau*k/n) for k in range(n)])
        self.grid(material, rings+[rings[0]] if turn else rings, True, smooth)
        if caps and not turn:
            self.end(material if isinstance(material,str) else material[0],rings[0])
            self.end(material if isinstance(material,str) else material[-1],rings[-1],reverse=True)
        return rings

    def hawser(self, path, width, turns, hint):
        """Lay three strands round the same curved centre line."""
        bundles = [[],[],[]]
        for j,p in enumerate(path):
            forward = cut_dir(cut_sum(path[(j+1)%len(path)],path[j-1],-1))
            side = cut_dir(cut_cross(hint,forward))
            a = cut_mul(cut_dir(cut_cross(forward,side)),width*.531)
            b = cut_mul(side,width*.531)
            for k,points in enumerate(bundles):
                points.append(cut_circle(p,a,b,tau*(turns*j/len(path)+k/3)))
        for strand in bundles:
            self.cord("hemp",strand,width*.542,5,turn=True,hint=hint)

    def hoop(self, material, centre, u, v, width, n=18, sides=6):
        path = [cut_circle(centre,u,v,tau*i/n) for i in range(n)]
        self.cord(material, path, width, sides, turn=True, hint=cut_dir(cut_cross(u,v)))

    def stud(self, material, p, normal, width, sides=8):
        out = cut_dir(normal)
        rings = self.cord(material,[cut_sum(p,out,h*width) for h in (-.38,.22,.52)],
                          [width,width*.94,width*.68],sides,smooth=False,caps=False)
        self.end(material,rings[-1],cut_sum(p,out,width*.61),True)

    def strip(self, material, path, direction, width, *, both=False):
        e = cut_dir(direction)
        rows = [[cut_sum(p,e,-width*.5),cut_sum(p,e,width*.5)] for p in path]
        self.grid(material,rows,both=both)

    def shield(self, material, origin, right, up, shape, depth, bevel=.12, border=None):
        """Slightly bevel a convex plate with an outward right × up face."""
        outline = list(shape)
        if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(outline,outline[1:]+outline[:1]))<0:
            outline.reverse()
        centre = cut_mean(outline)
        forward = cut_dir(cut_cross(right,up))
        def at(x,y,h):
            return cut_sum(cut_sum(cut_sum(origin,right,x),up,y),forward,h)
        def ring(scale,h):
            return [at(centre[0]+(x-centre[0])*scale,centre[1]+(y-centre[1])*scale,h)
                    for x,y in reversed(outline)]
        rows = [ring(1.,-depth),ring(1.,depth*.55),ring(1-bevel,depth)]
        self.grid((material,border or material),rows,closed=True,smooth=False)
        self.end(material,rows[0])
        self.end(material,rows[-1],reverse=True)

    def lacing(self, material, path, width=.0012):
        for i in range(0,len(path)-1,2):
            self.cord(material,path[i:i+2],width,4,caps=False)
