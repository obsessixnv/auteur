"""Small modelling tools for the clock, its pierced wheels and its mourners."""
from math import cos, dist, hypot, pi, sin, tau

from workshop import art
from keep_mesh import Mason
from oculus_surface import SHEET, TILES


def around(r,a,y=0):
    return r*sin(a),y,r*cos(a)


def bezier(a,b,c,count=8):
    return [art.lerp(art.lerp(a,b,k/count),art.lerp(b,c,k/count),k/count)for k in range(count+1)]


class Cast(Mason):
    """Metres, Y up. Local +Z points out from the centre of the dial."""
    def __init__(self):
        self.sheet=SHEET
        self.mesh=art.Mesh(SHEET)
        self.offset=(0,0,0)
        self.turn=0

    def face(self,points,mat="bronze",flip=False,normals=None,uvs=None):
        row,col=TILES[mat]
        if uvs is None:
            # Adjust the physical grain to the length of the piece, keeping
            # enough variations that neighbouring blocks have different wear.
            x,y,z=points[0]
            du=min(.92,.032+.46*dist(points[0],points[1]))
            dv=min(.92,.032+.46*dist(points[0],points[-1]))
            u=.04+(.92-du)*(.5+.43*sin(14*x+12*y+23*z))
            v=.04+(.92-dv)*(.5+.43*cos(27*x-7*y+19*z))
            uvs=[(u,v),(u+du,v),(u+du,v+dv),(u,v+dv)]
        uv=[((col+(1-u if flip else u))*.25,(row+v)*.25)for u,v in uvs]
        if self.turn or self.offset!=(0,0,0):
            points=[art.add(self.offset,art.yaw(self.turn,p)) for p in points]
            if normals:
                normals=[art.yaw(self.turn,p) for p in normals]
        if len(points)==4 and normals is None:
            # At the ragged end of a fold the two halves of a quad can
            # have very different normals. Preserve each triangle's face.
            a=art.normal(*points[:3])
            b=art.normal(points[0],points[2],points[3])
            if sum(x*y for x,y in zip(a,b))<.42:
                self.mesh.face(points[:3],uv=uv[:3])
                self.mesh.face([points[0],points[2],points[3]],uv=[uv[0],uv[2],uv[3]])
                return
        self.mesh.face(points,uv=uv,normals=normals)

    def save(self,name,description):
        count=len(self.mesh.vertices)//3
        assert 0<count<=20000,(name,count)
        self.mesh.export("oculus_"+name,description,normal_map=SHEET+"_normal",
                         finish_map=SHEET+"_finish",assembly=True)

    def band(self,profile,n=16,begin=-pi/12,end=pi/12):
        """Sweep a stepped radial profile. Each row colours the preceding strip."""
        edge=None
        for r,y,mat in profile:
            ring=[around(r,begin+(end-begin)*j/n,y)for j in range(n+1)]
            if edge:
                for j in range(n):
                    self.face([edge[j],ring[j],ring[j+1],edge[j+1]],mat)
            edge=ring

    def annulus(self,inside,outside,y,mat,n=16,begin=-pi/12,end=pi/12):
        self.band([(inside,y,mat),(outside,y,mat)],n,begin,end)

    def slab(self,outline,y,mat,*,depth=0,edge="bronze",uvs=None):
        """A flat convex profile, optionally edged down to a second height."""
        points=[(x,y,z)for x,z in outline]
        if art.normal(*points[:3])[1]<0:
            points.reverse()
        if uvs is None:
            x0,x1=min(p[0]for p in points),max(p[0]for p in points)
            z0,z1=min(p[2]for p in points),max(p[2]for p in points)
            uvs=[(.05+.9*(x-x0)/(x1-x0),.05+.9*(z-z0)/(z1-z0)) for x,_,z in points]
        self.face(points,mat,uvs=uvs)
        if depth:
            for i,b in enumerate(points):
                a=points[i-1]
                self.face([a,art.add(a,(0,-depth,0)),art.add(b,(0,-depth,0)),b],edge)

    def flatdisk(self,x,z,r,y,mat,n=12):
        self.slab([(x+r*sin(tau*i/n),z+r*cos(tau*i/n))for i in range(n)],y,mat)

    def stroke(self,curve,width,y,mat):
        """A flat mitred ribbon in the horizontal plane."""
        sides=[]
        for i,p in enumerate(curve):
            a=curve[max(0,i-1)]
            b=curve[min(len(curve)-1,i+1)]
            dx,dz=b[0]-a[0],b[1]-a[1]
            scale=(width[i]if isinstance(width,list)else width)*.5/hypot(dx,dz)
            left,right=[(p[0]+s*dz*scale,y,p[1]-s*dx*scale) for s in (-1,1)]
            if sides:
                c,d=sides[-1]
                self.face([c,left,right,d],mat)
            sides.append((left,right))

    def lozenge(self,x,z,width,length,y,mat):
        self.slab([(x-width*.5,z),(x,z+length*.5),(x+width*.5,z),(x,z-length*.5)],y,mat)


def install(s,name,make,description,position=(0,0,0),yaw=0,**options):
    """Build a local asset once, even when it is repeated around the tower."""
    model="oculus_"+name
    if model not in s.keep.built:
        part=Cast()
        make(part)
        part.save(name,description)
        s.keep.built.add(model)
    return s.emit(model,position,yaw=yaw,**options)
