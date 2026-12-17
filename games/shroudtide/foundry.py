"""Pattern cutting, hammered curves and lathed castings for sea-worn fittings."""
from math import cos, sin, hypot, pi, tau

from relief import Surface, unit
from saltern import swatch


X=(1,0,0)
Y=(0,1,0)
Z=(0,0,1)


def plus(p,d,k=1):
    return p[0]+k*d[0],p[1]+k*d[1],p[2]+k*d[2]


def minus(p,d):
    return plus(p,d,-1)


def dot(a,b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]


def cross(a,b):
    x,y,z=a;u,v,w=b
    return y*w-z*v,z*u-x*w,x*v-y*u


def mix(a,b,k):
    return plus(a,minus(b,a),k)


def normal_to(p,prefer=X):
    proj=plus(prefer,p,-dot(prefer,p))
    if hypot(*proj)<.00001:
        return normal_to(p,Y if abs(p[1])<.9 else Z)
    return unit(proj)


def angle_at(n):
    return [tau*i/n for i in range(n)]


def radial(p,a,r):
    return p[0]+cos(a)*r,p[1],p[2]+sin(a)*r


class Cast:
    def __init__(self):
        self.m=Surface("watch_enamel","watch_slope","watch_bloom")

    def save(self,models,name,description):
        self.m.write(models,name,description)
        return self.m.count

    def sheet(self,name,*points,uv=None,normals=None,double=False):
        if uv is None:
            uv=[(0,1),(1,1),(1,0),(0,0)][:len(points)]
        paint=[swatch(name,x,y) for x,y in uv]
        emit=self.m.quad if len(points)==4 else self.m.tri
        emit(*points,uv=paint,normals=normals,double=double)

    def skin(self,name,rings,smooth=True,closed=True,caps=False,double=False):
        # Each ring runs from local +X towards +Z. Adjacent ring rows run
        # along +Y. Rings need not be planar, round or even concentric.
        count=len(rings);n=len(rings[0])
        last=n if closed else n-1
        normals=[]
        if smooth:
            for j,row in enumerate(rings):
                band=[]
                for i in range(n):
                    a,b=((i-1)%n,(i+1)%n) if closed else (max(0,i-1),min(n-1,i+1))
                    tangent=minus(row[b],row[a])
                    rise=minus(rings[min(j+1,count-1)][i],rings[max(0,j-1)][i])
                    band.append(unit(cross(rise,tangent)))
                normals.append(band)
        for j in range(count-1):
            t=1-j/(count-1);s=1-(j+1)/(count-1)
            for i in range(last):
                h=(i+1)%n
                a=i/last;b=(i+1)/last
                ids=[(j,i),(j+1,i),(j+1,h),(j,h)]
                points=[rings[y][x] for y,x in ids]
                ns=[normals[y][x] for y,x in ids] if smooth else None
                self.sheet(name,*points,uv=[(a,t),(a,s),(b,s),(b,t)],normals=ns,double=double)
        if caps:
            for j in (0,-1):
                row=rings[j]
                center=tuple(sum(v)/n for v in zip(*row))
                for i in range(n):
                    a,b=(i,(i+1)%n) if not j else ((i+1)%n,i)
                    self.sheet(name,center,row[a],row[b],
                               uv=[(.5,.5)]+[(.5+.49*cos(t*tau/n),.5+.49*sin(t*tau/n)) for t in (a,b)])

    def bowl(self,name,sections,n=18,*,smooth=True,caps=True,shape=None):
        # height, lateral radius, depth radius [, centre X, centre Z]
        rings=[]
        for j,s in enumerate(sections):
            y,rx,rz,*c=s
            x,z=c if c else (0,0)
            row=[]
            for a in angle_at(n):
                p=x+rx*cos(a),y,z+rz*sin(a)
                row.append(p if shape is None else shape(j,a,p))
            rings.append(row)
        self.skin(name,rings,smooth=smooth,caps=caps)

    def bead(self,name,p,r,n=10,ranks=6,*,smooth=True):
        x,y,z=p
        u,h,d=(r,r,r) if isinstance(r,(float,int)) else r
        sections=[]
        for i in range(ranks+1):
            a=(i/ranks-.5)*(pi-.13)
            sections.append((y+h*sin(a),u*cos(a),d*cos(a),x,z))
        self.bowl(name,sections,n,smooth=smooth)

    def tube(self,name,path,r,n=8,*,caps=True,smooth=True,cycle=False,prefer=X):
        rings=[]
        radii=[r]*len(path) if isinstance(r,(float,int)) else r
        for i,p in enumerate(path):
            a,b=((i-1)%len(path),(i+1)%len(path)) if cycle else (max(0,i-1),min(len(path)-1,i+1))
            axis=unit(minus(path[b],path[a]))
            right=normal_to(axis,prefer)
            prefer=right
            forward=cross(right,axis)
            width,depth=(radii[i],)*2 if isinstance(radii[i],(float,int)) else radii[i]
            rings.append([plus(plus(p,right,width*cos(phi)),forward,depth*sin(phi)) for phi in angle_at(n)])
        if cycle:rings.append(rings[0])
        self.skin(name,rings,smooth=smooth,caps=caps and not cycle)

    def pin(self,name,p,q,r,end=None,n=9,*,smooth=True):
        self.tube(name,[p,q],[r,r if end is None else end],n,smooth=smooth)

    def torus(self,name,p,axis,r,stock,n=23,m=7,oval=1):
        a=unit(axis)
        x=normal_to(a)
        z=cross(x,a)
        points=[plus(plus(p,x,r*cos(t)),z,r*oval*sin(t)) for t in angle_at(n)]
        self.tube(name,points,stock,m,cycle=True,prefer=a)

    def beam(self,name,p,q,wide,deep,prefer=X,*,cut=.17):
        axis=unit(minus(q,p))
        x=normal_to(axis,prefer)
        z=cross(x,axis)
        inset=1-cut
        corners=[(1,inset),(inset,1),(-inset,1),(-1,inset),
                 (-1,-inset),(-inset,-1),(inset,-1),(1,-inset)]
        rings=[[plus(plus(c,x,u*wide/2),z,v*deep/2) for u,v in corners] for c in (p,q)]
        self.skin(name,rings,smooth=False,caps=True)

    def wrap(self,name,p,q,r,stock,turns=4,*,begin=0,steps=12,n=5):
        d=unit(minus(q,p))
        x=normal_to(d)
        z=cross(x,d)
        path=[]
        for i in range(steps*turns+1):
            t=i/(steps*turns)
            a=t*turns*tau+begin
            path.append(plus(plus(mix(p,q,t),x,r*cos(a)),z,r*sin(a)))
        self.tube(name,path,stock,n,prefer=d)

    def ribbons(self,name,edge,widths,normal,*,double=True):
        rings=[]
        for i,(p,w) in enumerate(zip(edge,widths,strict=True)):
            tangent=minus(edge[min(i+1,len(edge)-1)],edge[max(i-1,0)])
            u=unit(cross(normal,tangent))
            rings.append((plus(p,u,w),plus(p,u,-w)))
        self.skin(name,rings,closed=False,double=double)
