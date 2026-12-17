"""Anatomical sections, flattened bones and the stamped seal of the hunt."""
from math import cos, sin, tau

from cantor_art import offset
from host_art import Host, add, cross, dot, mul, sub, unit
from host_hound_skin import NAME, uv


def patch(name,k,w=.39,h=.91):
    """Select a section of a single chart for a tooth, rib or lock of hair."""
    x=(1-w)*((k*.41287+.181)%1)
    y=(1-h)*((k*.67317+.139)%1)
    return (name,x+w,y,-w,h) if k%2 else (name,x,y,w,h)


def cap(g,rows,centres,mat):
    for k in (0,-1):
        m=mat[k] if isinstance(mat,list) else mat
        for a,b in zip(rows[k],rows[k][1:]):
            g.face([centres[k],b,a] if k else [centres[k],a,b],m)


class Hound(Host):
    def __init__(self,side=1):
        super().__init__(atlas=NAME,chart=uv)
        self.side=side

    def face(self,points,material,uvs=None,normals=None,back=False):
        if self.side<0:
            # Preserve the diagonal, winding and tangent chart when the left
            # leg is reflected across the body's sagittal plane.
            order=[0,*range(len(points)-1,0,-1)]
            def reflect(items):
                return [(-items[j][0],*items[j][1:]) for j in order]
            points=reflect(points)
            if normals:
                normals=reflect(normals)
            if uvs:
                uvs=[uvs[j] for j in order]
        super().face(points,material,uvs,normals,back)

    def barrel(self,cuts,mat,n=16,warp=None):
        """Trace a longitudinal form from nose to tail with its seam below."""
        def sample(u,v):
            j=round(v*(len(cuts)-1))
            z,h,w,d=cuts[j]
            a=tau*(u-.5)
            p=w*sin(a),h+d*cos(a),z
            return warp(p,a,j) if warp else p
        band=(lambda i,j:mat[j]) if isinstance(mat,list) else mat
        rows=self.grid(sample,n,len(cuts)-1,band,wrap=True)
        cap(self,rows,[(0,h,z)for z,h,w,d in cuts],mat)

    def sweep(self,curve,width,depth,mat,n=8,axis=(0,0,1),warp=None):
        """Transport a non-circular section through the curve."""
        frames=[]
        for j,c in enumerate(curve):
            tangent=unit(sub(curve[min(j+1,len(curve)-1)],curve[max(j-1,0)]))
            axis=unit(sub(axis,mul(tangent,dot(tangent,axis))))
            w=width[j] if isinstance(width,(tuple,list)) else width
            d=depth[j] if isinstance(depth,(tuple,list)) else depth
            frames.append((mul(axis,w),mul(cross(axis,tangent),d)))
        def sample(u,v):
            j=round(v*(len(curve)-1))
            x,y=frames[j]
            a=tau*u
            q=offset(curve[j],(x,cos(a)),(y,sin(a)))
            return warp(q,a,j) if warp else q
        band=(lambda i,j:mat[j]) if isinstance(mat,list) else mat
        rows=self.grid(sample,n,len(curve)-1,band,wrap=True)
        cap(self,rows,curve,mat)

    def lock(self,p,bend,tip,w,d,mat,axis=(1,0,0)):
        """An asymmetric clump of wet hair swept back into a fine tip."""
        a=add(p,add(mul(bend,.71),mul(tip,.09)))
        b=add(p,add(mul(bend,.49),mul(tip,.484)))
        self.sweep([p,a,b,add(p,tip)],[w,w*.876,w*.436,w*.047],
                   [d,d*1.04,d*.532,d*.067],mat,4,axis)

    def seal(self,p,normal,r,n=28):
        """An eight-lobed bronze eye with black recesses and a wax centre."""
        z=unit(normal)
        x=unit(cross(z,(0,1,0)))
        y=cross(x,z)
        def local(a,d,h):
            return offset(p,(x,r*d*sin(a)),(y,r*d*cos(a)),(z,r*h))
        levels=[(.052,.274),(.212,.221),(.278,.129),(.312,.219),(.384,.132),
                (.488,.091),(.677,.137),(.701,.206),(.769,.226),(.836,.147),
                (.927,.206),(1,.106),(.987,-.083)]
        mats=["seal","seal","gold","brass","iron","coal","brass","gold",
              "brass","iron","gold","brass"]
        def surface(u,v):
            d,h=levels[round(v*(len(levels)-1))]
            a=tau*u
            return local(a,d,h)
        rows=self.grid(surface,n,len(levels)-1,lambda i,j:mats[j],wrap=True)
        for k in (0,-1):
            c=local(0,0,levels[k][1])
            for a,b in zip(rows[k],rows[k][1:]):
                self.face([c,b,a] if k else [c,a,b],"brass" if k else "seal")
        for i in range(8):
            a=i*tau/8
            diamond=[local(a,.327,.146),local(a-.211,.506,.209),local(a,.711,.191),
                     local(a+.211,.506,.209)]
            bead=local(a,.501,.298)
            for k in range(4):
                self.face([bead,diamond[k-1],diamond[k]],"brass" if k%2 else "gold",back=True)
