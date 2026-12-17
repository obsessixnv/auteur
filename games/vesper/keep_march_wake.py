"""The broken civic funeral on the bridge into the city.

The procession paid a toll for each coffin that passed between the two
galleries. The last shroud snagged on the line. The paper tallies, the
ribbons at the grilles and the cut flowers on the road lead to that point.
"""
from math import cos, sin, tau
from pathlib import Path
from random import Random
import shutil

from workshop import art
from keep_mesh import Mason
from keep_march_loom import PAD, TILES


def bed(z):
    """Top of the first three paving slabs, in world metres."""
    return -2-min(3.,max(0.,(z-116)*3/31))


class Draper(Mason):
    """Draw in street coordinates relative to the existing roadside fixtures."""
    def __init__(self,pos=(0,0,0),angle=0,scale=1.):
        super().__init__()
        self.sheet='keep_march_loom'
        self.mesh=art.Mesh(self.sheet)
        self.scale=scale
        self.turn=-angle
        self.offset=art.yaw(-angle,art.mul(pos,-1))

    def export(self,name,desc):
        for suffix in ('','_normal','_finish'):
            file=self.sheet+suffix+'.png'
            source=Path(__file__).with_name(file)
            if not (art.MODELS/file).exists():
                shutil.copyfile(source,art.MODELS/file)
        super().export(name,desc)

    def face(self,points,mat='stone',flip=False,normals=None,uvs=None):
        mat={'wood':'oak','shadow':'ash','frame':'iron','moss':'copper'}.get(mat,mat)
        x,y,w,h=TILES[mat]
        if uvs is None:
            n=art.normal(*points[:3])
            grain=art.unit(art.cross((0,1,0),n) if abs(n[1])<.95 else art.cross(n,(0,0,1)))
            warp=art.cross(grain,n)
            def scale(axis):
                samples=[sum(i*j for i,j in zip(p,axis)) for p in points]
                lo,hi=min(samples),max(samples)
                extent=hi-lo
                width=1. if mat=='slate' else min(1.,extent/(.85 if mat in ('oak','ash','stone') else .28))
                shift=(1-width)*(.5+.473*sin(27*lo+13*hi))
                return [shift+width*(a-lo)/extent for a in samples]
            uvs=zip(scale(grain),scale(warp))
        uv=[((x+w*(PAD+(1-2*PAD)*(1-u if flip else u)))*.25,
             (y+h*(PAD+(1-2*PAD)*v))*.25) for u,v in uvs]
        points=[art.add(self.offset,art.yaw(self.turn,p)) for p in points]
        if self.scale!=1.:
            points=[art.mul(p,self.scale) for p in points]
        if normals:
            normals=[art.yaw(self.turn,p) for p in normals]
        self.mesh.face(points,uv=uv,normals=normals)

    def billow(self,point,nx,ny,tone,*,holes=(),back=True):
        """One UV island across the creases and each torn interruption."""
        grid=[[point(i/nx,j/ny) for i in range(nx+1)] for j in range(ny+1)]
        for j in range(ny):
            for i in range(nx):
                if (i,j) in holes:
                    continue
                for indices in (((0,0),(0,1),(1,1)),((0,0),(1,1),(1,0))):
                    pts=[grid[j+y][i+x] for x,y in indices]
                    uv=[((i+x)/nx,(j+y)/ny) for x,y in indices]
                    self.face(pts,tone,uvs=uv)
                    if back:
                        self.face(pts[::-1],tone,uvs=uv[::-1])

    def cable(self,point,r,material='cord',n=9,facets=4):
        """Sweep a continuous low-sided cord. The ends enter sockets."""
        curve=[point(i/n) for i in range(n+1)]
        axis=art.unit(art.sub(curve[-1],curve[0]))
        right=art.unit(art.cross((0,1,0) if abs(axis[1])<.93 else (0,0,1),axis))
        for i,knot in enumerate(curve):
            forward=art.unit(art.sub(curve[min(i+1,n)],curve[max(i-1,0)]))
            up=art.unit(art.cross(forward,right))
            right=art.cross(up,forward)
            radius=r(i/n) if callable(r) else r
            ring=[]
            for j in range(facets):
                a=tau*j/facets
                radial=art.add(art.mul(right,radius*cos(a)),art.mul(up,radius*sin(a)))
                ring.append(art.add(knot,radial))
            if i:
                for j in range(facets):
                    self.face([prev[j-1],prev[j],ring[j]],material)
                    self.face([prev[j-1],ring[j],ring[j-1]],material)
            prev=ring


def line(a,b,sag=0.,drift=0.):
    def at(t):
        x,y,z=art.lerp(a,b,t)
        bend=4*t*(1-t)
        return x,y-sag*bend,z+drift*bend
    return at


def swallowtail(m,origin,length,tone,phase,width=.066):
    """A strip twists about its stitched end and divides into points."""
    x,y,z=origin
    def point(u,v):
        t=v-(1-abs(2*u-1))*.14*v**6
        turn=phase+4.51*t
        a=(u-.5)*width
        return (x+a*cos(turn)+length*t*(.14*sin(turn)+.12),
                y-length*t,z+a*sin(turn)+length*t*(.18*cos(6*t+phase)+.12))
    m.billow(point,2,6,tone)


def drape(m,path,length,tone,seed,*,width=14,rows=10,holes=4,wind=.31):
    """Water collects in the folds. Long tears radiate from a missing eyelet."""
    rng=Random(31129+seed)
    tattered=[rng.uniform(-.041,.079) for _ in range(width+1)]
    for _ in range(holes):
        tattered[rng.randrange(1,width)]=rng.uniform(.127,.414)
    gaps={(rng.randrange(1,width-1),rng.randrange(rows//2,rows)) for _ in range(holes)}
    angle=rng.uniform(-1.3,1.3)
    def fall(u,v):
        px,py,pz=path(u)
        t=v-v**6*tattered[round(u*width)]
        spread=.058*sin(12*u+4*t+angle)+.122*sin(23*u-1.6*t)
        pleat=sin(17*u+2.7*t+angle)+.317*sin(51*u-2.46*t)
        return (px+t*(spread+wind*(.593+t)),
                py-length*t+.081*sin(9*u+3*t)*t,
                pz+.118*pleat*min(1.,t*5)+t*(.22*sin(4*t+angle)+.11+spread))
    m.billow(fall,width,rows,tone,holes=gaps)
    for i in range(0,width+1,2):
        x,y,z=path(i/width)
        m.ring(x,y,[(.033,z-.024,'iron'),(.033,z+.019,'gold'),(.061,z+.032,'gold')],6)
    for _ in range(holes+1):
        u=rng.randrange(1,width)/width
        a,b,c=fall(u,1)
        m.pipe((a,b,c),(a+.061,b-rng.uniform(.069,.233),c+.092),.012,'cord',4,tip=.003)
