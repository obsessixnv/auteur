"""Indexed ceremonial garments, in metres in the wearer's local frame."""
from math import cos, pi, sin, sqrt, tau

from cantor_art import Form, art, add, sub, mul, cross, unit, dot, bezier, swing
from scenes.look.rescue.model import export
from host_loom import NAME, paint, uv


def path(n,fn):
    return [fn(i/n) for i in range(n+1)]


def bead(m,p,r,mat="brass"):
    m.orb(p,(r,r,r),mat,6,3)


class Host(Form):
    def __init__(self, *, atlas=NAME, chart=uv):
        self.mesh=art.Mesh(atlas)
        self.chart=chart

    def save(self,name,description):
        # Split only at a material boundary, a deliberate crease or a UV seam.
        index={}
        indices=[]
        for vertex in self.mesh.vertices:
            indices.append((index.setdefault(vertex,len(index)),))
        attributes=[(v[:3],v[3:6],v[6:])for v in index]
        export(art.MODELS,"host_"+name,description,self.mesh.texture,list(zip(*attributes)),
               indices,parts=self.mesh.components())

    def face(self,points,material,uvs=None,normals=None,back=False):
        if uvs is None:
            uvs=[(0,0),(1,0),(1,1),(0,1)][:len(points)]
        for j in range(1,len(points)-1):
            order=(0,j,j+1)
            p=[points[i]for i in order]
            tex=[self.chart(material,*uvs[i])for i in order]
            ns=None
            if normals:
                axis=art.normal(*p)
                ns=[normals[k]if sum(a*b for a,b in zip(normals[k],axis))>.058
                    else axis for k in order]
            self.mesh.face(p,uv=tex,normals=ns)
            if back:
                self.mesh.face(p[::-1],uv=tex[::-1],normals=[mul(d,-1) for d in ns[::-1]] if ns else None)

    def cut(self,levels,mat,sides=10,flutes=0):
        self.lathe([(0,y,z,w,d) for y,w,d,z in levels],mat,sides,
                   (lambda u,v:1+.105*cos(tau*flutes*u+1.8*v)) if flutes else None)

    def thread(self,path,r,mat="gold",sides=5):
        self.tube(path,r,mat,sides)

    def chain(self,points,wire=.0038):
        """Alternating oval links follow a slack cord between two fittings."""
        for j,(a,b) in enumerate(zip(points,points[1:])):
            d=sub(b,a)
            r=sqrt(dot(d,d))*.5
            long=unit(d)
            axis=(0,0,1) if abs(long[2])<.88 else (0,1,0)
            short=unit(cross(long,axis))
            if j%2:
                short=cross(long,short)
            centre=mul(add(a,b),.5)
            def link(u):
                along=mul(long,(r+1.24*wire)*cos(tau*u))
                return add(centre,add(along,mul(short,2.91*wire*sin(tau*u))))
            self.thread(path(8,link),wire,"gold" if j%3 else "brass",4)

    def pleat(self,cuts,material,sides=20,*,depth=.006,lobes=6,twist=.51,warp=None):
        """Shape a wet sleeve or coat through measured sections of the body."""
        def gather(u,v):
            i=round(v*(len(cuts)-1))
            y,w,d,z=cuts[i]
            a=tau*(u-.5)
            b=a*lobes+twist*i+.52*sin(i*.77+a)
            f=depth*(.72*cos(b)+.34*sin(2*b-.7)+.21*cos(3*b+.5*a))
            q=((w+f)*sin(a),y+depth*.89*sin(3*a+1.077*i),z-(d+f)*cos(a))
            return warp(q,a,i) if warp else q
        rows=self.grid(gather,sides,len(cuts)-1,material,wrap=True)
        for end in (0,-1):
            y,_,_,z=cuts[end]
            for i in range(sides):
                pair=rows[end][i:i+2]
                self.face([(0,y,z),*(pair[::-1] if end else pair)],material)
        return rows

    def ring(self,y,w,d,h,mat="sutured",z=0,n=14,edge=None,phase=0):
        def band(u,t):
            a=tau*u
            return w*sin(a),y+(t-.5)*h+.188*h*sin(a+phase),z-d*cos(a)
        self.grid(band,n,1,mat,wrap=True,uv=lambda u,v:(v,u))
        if edge:
            self.thread(path(n,lambda u:band(u,.103)),min(.0031,h*.131),edge,4)

    def strip(self,fn,lo,hi,n,m,material="selvedge",reverse=False):
        self.grid(lambda u,v:fn(lo+(hi-lo)*u,v),m,n,material,reverse=reverse,
                  uv=lambda u,v:(u,1-v),back=True)

    def rag(self,w,h,depth,col,n=14):
        def hem(u,v):
            x=u*2-1
            r=w*(.65+.35*v)
            thread=(.053*sin(17*u+.45)+.033*sin(28*u-.93)+.022*cos(63*u))*v**7
            y=-h*v+v**5*(.051+.048*x*x)+thread
            d=depth*v**1.64+.18*w*sin(14*u+1.43*v)+.04*sin(v*4+u)
            return r*x+.17*w*sin(v*5)*v,y,d+.066*w*cos(28*u+2.7*v)
        self.grid(hem,n,8,col,reverse=True,back=True,uv=lambda u,v:(u,1-v))
        for u in (0,1):
            self.thread(path(8,lambda t:hem(u,t)),.005,"brass",4)
        self.strip(lambda u,v:add(hem(u,v),(0,0,-.004)),.031,.119,8,2,"braid",True)
        for u in (.103,.319,.674,.813):
            p=hem(u,1)
            self.thread([p,add(p,(.006,-.022,.008)),add(p,(.019,-.045,.014))],
                        [.004,.002,.001],"bound",4)


def palm(name,side,veil=False):
    """The long fingers are separate at each prominent knuckle."""
    g=Host()
    g.cut([(-.105,.076,.031,-.003),(-.081,.084,.036,-.007),(-.043,.075,.033,0),
           (.011,.056,.029,0),(.054,.039,.037,.002)],"bone",12)
    g.ring(.008,.066,.044,.036,"braid",edge="gold")
    for k in range(4):
        x=(k-1.5)*.039
        s=-side
        d=(.156,.18,.166,.127)[k]
        arch=.062 if veil else .079
        joints=[(.66*x,-.04,.012),(x,-.096,-.003),(1.19*x,-.127-.178*d,-.011),
                ((1.73 if veil else 1.26)*x,-.101-.723*d,-.036),
                ((1.82 if veil else 1.074)*x,-.107-d,-arch),
                ((1.873 if veil else .994)*x,-.117-d,-arch-.024)]
        joints=[(s*a,y,z)for a,y,z in joints]
        g.thread(joints,[.019,.021,.015,.013,.008,.002],"bone",6)
        g.thread([(s*x*.29,.034,-.029),(s*x*.81,-.045,-.039),(s*x,-.098,-.034)],
                 [.005,.009,.006],"ivory",4)
        for j in (2,3):
            bead(g,joints[j],.015 if j==2 else .0135,"ivory")
        if veil:
            g.gem((s*x,-.096,-.027),.011,.027,"gold")
            g.thread([add(p,(0,0,-.008))for p in joints[-3:]],
                     [.011,.009,.004],"brass",5)
            g.thread([joints[-1],add(joints[-1],(.17*s*x,-.013,-.024))],
                     [.008,.002],"ember",5)
    g.thread([(-side*x,y,z)for x,y,z in [(.041,.01,0),(.093,-.018,-.024),
               (.112,-.067,-.057),(.099,-.103,-.081),(.074,-.117,-.092)]],
             [.024,.025,.02,.012,.003],"bone",6)
    if veil:
        g.circlet((0,-.041,-.044),.037,.007,"gold",n=9,sides=4)
        g.gem((0,-.041,-.054),.019,.043,"fire")
        g.circlet((0,-.041,.031),.038,.009,"brass",n=12,sides=5)
        g.gem((0,-.041,.041),.026,.061,"patina")
        bead(g,(0,-.041,.059),.011,"ember")
    g.save(name,"Tapered bones of the hand with four articulated fingers and thumb")
