"""Tools for modelling the pilgrim's carved metalwork and gathered cloth.
Local dimensions are millimetres. Facing the hood means looking along +Z.
"""
from collections import defaultdict
from math import cos, copysign, dist, hypot, pi, sin, tau

from pilgrim_paint import ATLAS, art, uv
import pilgrim_weave
from scenes.look.rescue.model import export
from scenes.look.rescue.parts import Gear, rounded

X,Y,Z=(1,0,0),(0,1,0),(0,0,1)
AXES=X,Y,Z
add,sub,mul,cross,unit,lerp=art.add,art.sub,art.mul,art.cross,art.unit,art.lerp


def bend(t,p):
    return copysign(abs(t)**p,t)


def transform(origin,axes,point):
    return tuple(origin[i]+sum(point[k]*axes[k][i] for k in range(3)) for i in range(3))


def sample(n,fn):
    return [fn(i/n) for i in range(n+1)]


def arc(a,b,c,n=8):
    return sample(n,lambda t:lerp(lerp(a,b,t),lerp(b,c,t),t))


def oval(c,rx,rz,t,power=1):
    return add(c,(rx*bend(sin(t),power),0,-rz*bend(cos(t),power)))


def polar(p,w,h,t,axes=AXES):
    return transform(p,axes,(w*cos(t),h*sin(t),0))


def centre(points):
    return tuple(sum(axis)/len(points) for axis in zip(*points))


class Piece(Gear):
    """Reuse the indexed topology and tube sweep of the equipment builder."""
    sheet=ATLAS
    coord=staticmethod(uv)

    def __init__(self):
        self.offset=(0,0,0)
        self.vertices={}
        self.indices=[]
        self.edges=defaultdict(list)

    def face(self,points,tex,normals=None,flip=False):
        # Folded sheets need the same diagonal on the cloth and its lining.
        # At a sharp crease give each side its own normals.
        for i in range(1,len(points)-1):
            order=(0,i,i+1)
            pts=[points[k] for k in order]
            ns=None
            if normals:
                normal=unit(cross(sub(pts[1],pts[0]),sub(pts[2],pts[0])))
                ns=[normals[k] for k in order]
                for j,n in enumerate(ns):
                    if sum(x*y for x,y in zip(n,normal))<.035:
                        ns[j]=normal
            super().face(pts,[tex[k] for k in order],ns,flip)

    def save(self,name,description):
        unseen=set(self.edges)
        parts=0
        while unseen:
            stack=[unseen.pop()]
            parts+=1
            while stack:
                for q in self.edges[stack.pop()]:
                    if q in unseen:
                        unseen.remove(q)
                        stack.append(q)
        count=len(self.indices)//3
        assert 0<count<=20000,(name,count)
        export(art.MODELS,"pil_"+name,description,self.sheet,list(zip(*self.vertices)),self.indices,parts=parts)

    def grid(self,rows,mat,*,closed=False,flip=False,flat=False,loop=False,back=None,st=None,repeat=(1,1)):
        height=len(rows)-1
        width=len(rows[0])-int(not closed)
        cols,levels=repeat
        assert width%cols==0 and height%levels==0
        span,depth=width//cols,height//levels
        normals=[]
        if not flat:
            for j,row in enumerate(rows):
                ns=[]
                for i,p in enumerate(row):
                    a=row[i-1] if i or closed else p
                    b=row[(i+1)%len(row)] if closed or i<width else p
                    c=rows[j-1 if j or not loop else height-1][i] if j or loop else p
                    d=rows[j+1 if j<height else 1][i] if j<height or loop else p
                    ns.append(unit(cross(sub(b,a),sub(d,c))))
                normals.append(ns)
        for j in range(height):
            for i in range(width):
                order=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
                points=[rows[y][x%len(rows[y])] for x,y in order]
                ns=None if flat else [normals[y][x%len(rows[y])] for x,y in order]
                # Split UVs where the same weave crosses a chart boundary,
                # retaining the smooth geometric normals at the seam.
                coords=[((x-i+i%span)/span,(y-j+j%depth)/depth)for x,y in order]
                if st:coords=[st(*t)for t in coords]
                self.face(points,[self.coord(mat,*t)for t in coords],ns,flip)
                if back:
                    self.face(points,[self.coord(back,*t)for t in coords],ns,not flip)

    def cap(self,origin,rim,mat,flip=False,coords=None):
        if coords is None:
            coords=[(.5+.475*cos(tau*i/len(rim)),.5+.475*sin(tau*i/len(rim))) for i in range(len(rim))]
        for j in range(len(rim)):
            self.face([origin,rim[j-1],rim[j]],
                      [self.coord(mat,.5,.5),self.coord(mat,*coords[j-1]),self.coord(mat,*coords[j])],flip=flip)

    def loft(self,cuts,mat,n=24,*,power=1,warp=None,ends=True,offset=pi,repeat=(1,1)):
        """Ascending height, radii, optional X and Z offsets."""
        rows=[]
        for j,profile in enumerate(cuts):
            y,rx,rz,cx,cz=(*profile,0,0)[:5]
            row=[]
            for i in range(n):
                t=tau*i/n+offset
                p=oval((cx,y,cz),rx,rz,t,power)
                row.append(warp(p,t,j) if warp else p)
            rows.append(row)
        self.grid(rows,mat,closed=True,flip=True,repeat=repeat)
        if ends:
            self.cap(centre(rows[0]),rows[0],mat)
            self.cap(centre(rows[-1]),rows[-1],mat,True)
        return rows

    def oval_band(self,p,w,d,height,mat,n=24,*,power=1,warp=None,back=None):
        def fn(i,j):
            a=pi+tau*i/n
            q=oval(add(p,(0,(j-.5)*height,0)),w,d,a,power)
            return warp(q,a) if warp else q
        self.grid([[fn(i,j) for i in range(n)] for j in [0,1]],mat,
                  flip=True,closed=True,back=back,st=lambda u,v:(v,u))

    def bead(self,p,r,mat,n=10,m=5,axes=AXES):
        w,h,d=r if isinstance(r,tuple) else (r,r,r)
        rows=[]
        for j in range(1,m):
            t=pi*(j/m-.5)
            rows.append([transform(p,axes,(w*cos(t)*sin(tau*i/n),h*sin(t),-d*cos(t)*cos(tau*i/n)))
                         for i in range(n)])
        self.grid(rows,mat,closed=True,flip=True)
        self.cap(sub(p,mul(axes[1],h)),rows[0],mat)
        self.cap(add(p,mul(axes[1],h)),rows[-1],mat,True)

    def box(self,p,size,mat,*,axes=AXES,radius=0,bevel=0,front=None,facets=2):
        w,h,d=(v*.5 for v in size)
        assert bevel<min(w,h,d)
        cuts=[(-d,bevel),(-d+bevel,0),(d-bevel,0),(d,bevel)] if bevel else [(-d,0),(d,0)]
        rows=[]
        for z,b in cuts:
            xy=rounded(0,0,w-b,h-b,max(radius-b,.25*radius),facets)
            rows.append([transform(p,axes,(x,y,z)) for x,y in xy])
        self.grid(rows,mat,closed=True,flat=True)
        for j in [0,-1]:
            self.cap(centre(rows[j]),rows[j],(front or mat) if j else mat,j==0)

    def line(self,points,r,mat,n=6,loop=False):
        self.tube(points,r,mat,n,loop=loop)

    def ellipse(self,p,w,h,r,mat,n=24,sides=6,axes=AXES):
        self.line([polar(p,w,h,tau*i/n,axes) for i in range(n)],r,mat,sides,True)

    def gem(self,p,w,h,d,mat,side=1,n=8,axes=AXES):
        rows=[]
        for z,t in [(-d*.36,.84),(0,1),(d,.57)]:
            q=add(p,mul(axes[2],side*z))
            rows.append([polar(q,w*t,h*t,tau*i/n,axes) for i in range(n)])
        self.grid(rows,mat,closed=True,flat=True,flip=side<0)
        self.cap(centre(rows[-1]),rows[-1],mat,side<0)
        self.cap(centre(rows[0]),rows[0],mat,side>0)

    def ribbon(self,points,width,mat,side=X,*,back=None,flip=False,strips=2):
        radii=width if isinstance(width,list) else [width]*len(points)
        def row(i,p):
            axis=side[i] if isinstance(side,list) else side
            return [add(p,mul(axis,(k/strips-.5)*radii[i])) for k in range(strips+1)]
        rows=[row(i,p) for i,p in enumerate(points)]
        self.grid(rows,mat,back=back,flip=flip)
        return rows



class Garment(Piece):
    """The pilgrim has its own cloth, worn metal and relief maps."""
    sheet=pilgrim_weave.NAME
    coord=staticmethod(pilgrim_weave.uv)
