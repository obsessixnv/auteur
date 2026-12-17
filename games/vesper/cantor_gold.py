"""Chasing, lapidary work and narrow-gauge profiles for the reliquary."""
from math import cos, sin, sqrt, tau

from cantor_art import Form, art, add, sub, mul, cross, unit, dot, bezier, swing
from scenes.look.rescue.model import export
from cantor_glaze import NAME, uv


def path(n,fn):
    return [fn(i/n) for i in range(n+1)]


class Shrine(Form):
    def __init__(self):
        self.mesh=art.Mesh(NAME)

    def save(self,name,description):
        # Split vertices only at intentional creases, the UV seam and edges
        # of different finishes. Narrow specular rims stay separate.
        index={}
        triangles=[(index.setdefault(v,len(index)),) for v in self.mesh.vertices]
        vertex=[(v[:3],v[3:6],v[6:])for v in index]
        export(art.MODELS,"can_"+name,description,NAME,list(zip(*vertex)),
               triangles,parts=self.mesh.components())

    def face(self,points,material,uvs=None,normals=None,back=False):
        if uvs is None:
            uvs=[(0,0),(1,0),(1,1),(0,1)][:len(points)]
        for j in range(1,len(points)-1):
            order=(0,j,j+1)
            p=[points[i]for i in order]
            tex=[uv(material,*uvs[i])for i in order]
            ns=None
            if normals:
                axis=art.normal(*p)
                ns=[normals[k]if dot(normals[k],axis)>.027 else axis for k in order]
            self.mesh.face(p,uv=tex,normals=ns)
            if back:
                self.mesh.face(p[::-1],uv=tex[::-1],normals=[mul(d,-1) for d in ns[::-1]] if ns else None)

    def bead(self,p,r,mat="gold",n=5):
        self.orb(p,(r,r,r),mat,n,3)

    def rose(self,p,w,h,d,mat="garnet",n=9):
        """A rose cut. The steep girdle protects the edges of a low table."""
        x,y,z=p
        loops=[[(x+w*r*sin(tau*(i+a)/n),y+h*r*cos(tau*(i+a)/n),z-d*t)
                for i in range(n)] for r,t,a in ((.73,-.84,0),(1,-.114,0),(.941,.201,0),
                                                 (.637,.714,.5),(.302,.975,0))]
        for j,(inner,outer) in enumerate(zip(loops,loops[1:])):
            for i in range(n):
                shade=mat
                if mat in ("garnet","glass"):
                    if j==0 or (3*i+7*j)%6==0:shade="glass"
                    elif j==2 and i%3==0:shade="lacquer"
                    elif j==3 and i==n-2:shade="silver"
                self.face([inner[i-1],inner[i],outer[i],outer[i-1]],shade)
        for i in range(n):
            self.face([(x,y,z+.92*d),loops[0][i],loops[0][i-1]],"jet")
            self.face([(x,y,z-1.024*d),loops[-1][i-1],loops[-1][i]],mat)

    def setting(self,p,w,h,mat="garnet",n=12,wire=.008):
        x,y,z=p
        self.tube(path(n,lambda t:(x+w*sin(tau*t),y+h*cos(tau*t),z)),wire,"gold",5)
        self.rose((x,y,z-.32*wire),.891*w,.912*h,w*.614,mat,max(6,n-3))
        for i in range(4):
            t=(i+.5)*tau/4
            self.bead((x+w*.803*sin(t),y+h*.803*cos(t),z-wire*1.03),wire*1.13,"edge")

    def gem(self,p,r,h,mat="lacquer"):
        if mat=="lacquer":
            self.rose(p,r,h,r*.73,n=7)
        else:
            super().gem(p,r,h,mat)

    def rope(self,guide,r,mat="brass",n=26):
        """Opposing strands wind about a dark core, in local space."""
        self.tube(path(n,guide),r*.605,mat,6)
        for s in (-1,1):
            self.tube(path(n,lambda t:add(guide(t),(s*r*.581*sin(1.482*n*t),0,
                                                      s*r*.581*cos(1.482*n*t)))),
                      r*.441,"gold" if s>0 else "edge",5)

    def links(self,guide,n,r,mat="brass"):
        chain=path(n,guide)
        for j,(a,b) in enumerate(zip(chain,chain[1:])):
            d=sub(b,a)
            long=unit(d)
            axis=(0,0,1) if abs(long[2])<.88 else (0,1,0)
            short=unit(cross(long,axis))
            if j%2:
                short=cross(long,short)
            centre=mul(add(a,b),.5)
            def loop(t):
                along=mul(long,(.5*sqrt(dot(d,d))+1.01*r)*cos(tau*t))
                return add(centre,add(along,mul(short,2.911*r*sin(tau*t))))
            self.tube(path(8,loop),r,"gold" if j%3 else mat,4)

    def binding(self,fn,lo,hi,n,m=2,material="selvedge",reverse=False):
        self.grid(lambda u,v:fn(lo+(hi-lo)*u,v),m,n,material,reverse=reverse,
                  uv=lambda u,v:(u,1-v),back=True)
