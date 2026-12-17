"""Small cast fittings in brass, gunmetal and vitreous enamel."""
from math import atan2, cos, hypot, sin, tau
from pathlib import Path
import shutil

from workshop import art
from keep_mesh import Mason
from reliquary_gilt import EDGE, TILES


BELL_SIDES = 32


class Goldsmith(Mason):
    """Use a full panel for decorated surfaces and measured patches for raw metal."""
    def __init__(self):
        super().__init__()
        self.sheet = 'keep_vigil'
        self.mesh = art.Mesh(self.sheet)

    def export(self,name,desc):
        for suffix in ('','_normal','_finish'):
            file = self.sheet+suffix+'.png'
            source = Path(__file__).with_name(file)
            if not (art.MODELS/file).exists() or (art.MODELS/file).read_bytes()!=source.read_bytes():
                shutil.copyfile(source,art.MODELS/file)
        super().export(name,desc)

    def face(self,points,mat='steel',flip=False,normals=None,uvs=None):
        if mat in ('stave','collar'):
            # Preserve the exact bell geometry under the moving coda fretwork.
            # Three panels span eight facets and clear the cast vertical ribs.
            step = BELL_SIDES//4 if mat=='stave' else BELL_SIDES//8
            mat = 'chimes' if mat=='stave' else 'dial'
            a,_,b = points[0]
            i = round(BELL_SIDES*atan2(a,b)/tau+.5)%step
            uvs = [(i/step,1),((i+1)/step,1),((i+1)/step,0),(i/step,0)]
        mat = {'lead':'silver','iron':'steel','shadow':'black'}.get(mat,mat)
        x,y,w,h = TILES[mat]
        if uvs is None:
            uvs = [(0,1),(1,1),(1,0),(0,0)]
            if mat in ('steel','gold','bronze','silver','stone','wax','black'):
                p = points[0]
                u = hypot(*art.sub(points[1],p))
                v = hypot(*art.sub(points[-1],p))
                sx = min(1,u/max(.29,v))
                sy = min(1,v/max(.29,u))
                du = (1-sx)*(.5+.47*sin(31*p[0]+58*p[1]+13*p[2]))
                dv = (1-sy)*(.5+.47*cos(11*p[0]+23*p[1]+44*p[2]))
                uvs = [(du+u*sx,dv+v*sy) for u,v in uvs]
        uv = [((x+w*(EDGE+(1-2*EDGE)*(1-u if flip else u)))*.25,
               (y+h*(EDGE+(1-2*EDGE)*v))*.25) for u,v in uvs]
        if self.turn or self.offset!=(0,0,0):
            points = [art.add(self.offset,art.yaw(self.turn,p)) for p in points]
            if normals:
                normals = [art.yaw(self.turn,p) for p in normals]
        self.mesh.face(points,uv=uv,normals=normals)

    def reed(self,angle,profile,n=5):
        """Draw one continuous rib. The cross sections bisect the bends."""
        sn,cs = sin(angle),cos(angle)
        last = None
        for i,(y,r,d,mat) in enumerate(profile):
            a = profile[max(i-1,0)]
            b = profile[min(i+1,len(profile)-1)]
            dy,dr = b[0]-a[0],b[1]-a[1]
            k = 1/hypot(dy,dr)
            ring = []
            for j in range(n):
                t = tau*j/n
                h = r+cos(t)*d*dy*k
                ring.append((h*sn+d*sin(t)*cs,y-d*dr*k*cos(t),h*cs-d*sin(t)*sn))
            if last:
                for j in range(n):
                    self.face([last[j-1],last[j],ring[j],ring[j-1]],mat)
            if i==0 or i==len(profile)-1:
                end = ring[::-1] if i==0 else ring
                for j in range(1,n-1):
                    self.face([end[0],end[j],end[j+1]],mat)
            last = ring

    def halo(self,x,y,profile,sectors=12,steps=4):
        """One chapter mark per sector on the flat of the annulus."""
        n = sectors*steps
        prev = None
        for radius,z,mat in profile:
            ring = [(x+radius*cos(tau*i/n),y+radius*sin(tau*i/n),z) for i in range(n)]
            if prev:
                for i in range(n):
                    a,b = (i%steps)/steps,(i%steps+1)/steps
                    j = (i+1)%n
                    uv = [(a,1),(a,0),(b,0),(b,1)] if mat=='dial' else None
                    self.face([prev[i],ring[i],ring[j],prev[j]],mat,uvs=uv)
            prev = ring

    def button(self,x,y,z,r,stone='ruby'):
        """A low cabochon with a spun collar facing out along positive Z."""
        self.ring(x,y,[(.62*r,z-.59*r,'bronze'),(.66*r,z+.28*r,'gold'),
                       (.84*r,z+.39*r,'gold'),(r,z+.21*r,'bronze'),
                       (r,z-.55*r,'steel')],8)
        self.disk(x,y,z+.23*r,.72*r,stone,8)
