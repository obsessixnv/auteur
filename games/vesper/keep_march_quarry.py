"""Near masonry. Keep long courses on metre-scale joints, even on a soffit."""
from math import cos, floor, hypot, sin
from random import Random

from workshop import art
from keep_mesh import Mason, pointed
from keep_march_course import TILES


def sections(vertices,axis):
    """Cut a convex face at each atlas repeat. Edges interpolate in object space."""
    index=floor(min(p[axis] for p in vertices))
    while vertices:
        cut=index+1
        low=[]
        high=[]
        for i,b in enumerate(vertices):
            a=vertices[i-1]
            if min(a[axis],b[axis])<cut<max(a[axis],b[axis]):
                p=art.lerp(a,b,(cut-a[axis])/(b[axis]-a[axis]))
                low.append(p)
                high.append(p)
            if b[axis]<=cut:
                low.append(b)
            if b[axis]>=cut:
                high.append(b)
        if len(low)>=3:
            yield index,low
        if not high or max(p[axis] for p in high)<=cut:
            return
        vertices=high
        index=cut


def dot(p,q):
    return p[0]*q[0]+p[1]*q[1]+p[2]*q[2]


class Quarry(Mason):
    """The exposed stone is individual, the broad wall behind it is coursed."""
    def __init__(self,seed=851):
        super().__init__()
        self.sheet='keep_march_course'
        self.mesh=art.Mesh(self.sheet)
        self.rng=Random(seed)

    def courses(self,points):
        n=art.normal(*points[:3])
        u=art.unit(art.cross((0,1,0),n) if abs(n[1])<.86 else art.cross(n,(0,0,1)))
        v=art.cross(u,n)
        projected=[(*p,dot(p,u)/3.92+.418,-.117+dot(p,v)/3.26) for p in points]
        for x,slab in sections(projected,3):
            for y,polygon in sections(slab,4):
                uv=[(p[3]-x,p[4]-y) for p in polygon]
                # Avoid drawing a zero-area triangle if a corner lands on a cut.
                for j in range(1,len(uv)-1):
                    a,b,c=(uv[i] for i in (0,j,j+1))
                    if abs((b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]))>2e-8:
                        self.face([polygon[i][:3] for i in (0,j,j+1)],
                                  'rubble',(x+y)%2==1,uvs=(a,b,c))

    def face(self,points,mat='rubble',flip=False,normals=None,uvs=None):
        if not mat or mat=='frame':
            mat='rubble'
        if mat=='rubble' and uvs is None:
            self.courses(points)
            return
        if uvs is None:
            # Follow gravity on an upright return. Preserve the grain scale
            # through small facets instead of stretching a whole square over it.
            n=art.normal(*points[:3])
            u=art.unit(art.cross((0,1,0),n) if abs(n[1])<.86 else art.cross(n,(0,0,1)))
            v=art.cross(u,n)
            xx=[dot(p,u) for p in points]
            yy=[dot(p,v) for p in points]
            a,b=min(xx),min(yy)
            w,h=max(xx)-a,max(yy)-b
            x,y,z=points[0]
            du=1/max(w,1.24)
            dv=1/max(h,.36 if mat in ('stain','sill') else 1.04)
            dx=(1-w*du)*(.5+.473*sin(27*x+35*y+49*z))
            dy=(1-h*dv)*(.5+.473*cos(31*x+17*y+19*z))
            if mat in ('stain','sill'):
                dy=0
            uvs=[((x-a)*du+dx,(y-b)*dv+dy) for x,y in zip(xx,yy)]

        if self.turn or self.offset!=(0,0,0):
            points=[art.add(self.offset,art.yaw(self.turn,p)) for p in points]
            if normals:
                normals=[art.yaw(self.turn,p) for p in normals]
        x,y=TILES[mat]
        size,pad=(2,.011) if mat=='rubble' else (1,.024)
        uv=[((x+size*(pad+(1-2*pad)*(1-u if flip else u)))*.25,
             (y+size*(pad+(1-2*pad)*v))*.25) for u,v in uvs]
        self.mesh.face(points,uv=uv,normals=normals)

    def plate(self,outline,z,depth,bevel,mat,edge='shadow',flat=False):
        """Dress a convex stone face. The buried tail keys into its bedding."""
        x,y=(sum(a)/len(a) for a in zip(*outline))
        if sum(outline[i-1][0]*v-outline[i-1][1]*u for i,(u,v) in enumerate(outline))<0:
            outline=outline[::-1]
        w=max(abs(u-x) for u,v in outline)
        h=max(abs(v-y) for u,v in outline)

        def ring(d,r=0):
            points=[(u+(x-u)*r/w,v+(y-v)*r/h,z-d) for u,v in outline]
            return [(a,c,-b) for a,b,c in points] if flat else points

        front=ring(0,bevel)
        rim=ring(bevel)
        tail=ring(depth)
        self.face(front,mat)
        for i in range(len(rim)):
            self.face([rim[i-1],rim[i],front[i],front[i-1]],mat)
            self.face([tail[i-1],tail[i],rim[i],rim[i-1]],edge)

    def stone(self,x,y,z,width,height,depth,mat='stone',bevel=.014,*,flat=False,chip=.068,edge='shadow'):
        """One or two bruised corners on a rectangular dressed block."""
        w,h=width*.5,height*.5
        corners=[(x-w,y-h),(x+w,y-h),(x+w,y+h),(x-w,y+h)]
        first=self.rng.randrange(4)
        outline=[]
        for i,p in enumerate(corners):
            if chip and (i==first or (i==(first+2)%4 and self.rng.random()<.39)):
                for j in (i-1,(i+1)%4):
                    q=corners[j]
                    dist=hypot(q[0]-p[0],q[1]-p[1])
                    bite=min(.27*dist,chip*self.rng.uniform(.39,1.13))
                    outline.append(art.lerp(p,q,bite/dist))
            else:
                outline.append(p)
        self.plate(outline,z,depth,bevel,mat,edge,flat)

    def wedges(self,x,half,spring,tip,inner,outer,z,depth,n,bevel=.008,gap=.021):
        """Splayed voussoirs follow the same two centres as the mouldings."""
        inside=pointed(half,spring,tip,inner,n)
        outside=pointed(half,spring,tip,outer,n)
        for sign in (-1,1):
            for i in range(n):
                def arc(path):
                    return [art.lerp(*path[i:i+2],t) for t in (gap,1-gap)]
                corners=[(x+sign*u,v) for u,v in arc(inside)+arc(outside)[::-1]]
                face=z+self.rng.uniform(-.31,.91)*bevel
                mat=self.rng.choice(('stone','stone','stone','sill','ivory','moss'))
                self.plate(corners,face,depth,bevel,mat)


def stretchers(m,x0,x1,y,z,h,depth,n,mats,*,gap=.015,flat=False,bevel=.015,chip=.05):
    """A broken bond. The two end stones abut the return."""
    seams=[x0+(x1-x0)*(i+m.rng.uniform(-.22,.22))/n for i in range(1,n)]
    for left,right in zip([x0]+seams,seams+[x1]):
        m.stone(.5*(left+right),y,z-m.rng.uniform(0.,bevel),right-left-gap,h,depth,
                m.rng.choice(mats),bevel,flat=flat,chip=chip)
