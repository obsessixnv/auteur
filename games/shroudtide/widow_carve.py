"""Small curved surfaces used to carve the Widow, in metres."""
from math import cos as widCos, sin as widSin, pi as widPi, hypot as widHypot
from relief import Surface as widSurface
from widow_dye import widMaps, widUV


def widAdd(a,b):
    return a[0]+b[0], a[1]+b[1], a[2]+b[2]


def widSub(a,b):
    return a[0]-b[0], a[1]-b[1], a[2]-b[2]


def widMul(a,t):
    return a[0]*t, a[1]*t, a[2]*t


def widMix(a,b,t):
    return widAdd(widMul(a,1-t),widMul(b,t))


def widDot(a,b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]


def widCross(a,b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def widUnit(p):
    return widMul(p,1/widHypot(*p))


def widAlong(a,b,t):
    return widAdd(a,widMul(b,t))


def widBasis(d,guide):
    right = widCross(d,guide)
    if widDot(right,right)<.00001:
        right = widCross(d,(0,1,0) if abs(d[1])<.9 else (0,0,1))
    right = widUnit(right)
    return widCross(right,d), right


def widArc(p,q,r,steps):
    return [widMix(widMix(p,q,i/steps),widMix(q,r,i/steps),i/steps) for i in range(steps+1)]


class widCarving(widSurface):
    def __init__(self):
        super().__init__(*widMaps)

    def mesh(self, kind, rows, *, uv=None, closed=False, double=False, smooth=True, flip=False, tear=None):
        """Join open sheets or closed contours, with real positions at each UV seam."""
        w,h = len(rows[0]),len(rows)
        across = w if closed else w-1
        if uv is None:
            uv = [[(i/across,j/(h-1)) for i in range(across+1)] for j in range(h)]
        values = [[widUV(kind,*a) for a in strip] for strip in uv]
        if smooth:
            normals = []
            for j,strip in enumerate(rows):
                outer = []
                for i in range(w):
                    a,b = ((i-1)%w,(i+1)%w) if closed else (max(i-1,0),min(i+1,w-1))
                    u = widSub(strip[b],strip[a])
                    v = widSub(rows[min(j+1,h-1)][i],rows[max(j-1,0)][i])
                    outer.append(widUnit(widCross(v,u) if flip else widCross(u,v)))
                normals.append(outer)
        for j in range(h-1):
            for i in range(across):
                if tear and tear(i,j):
                    continue
                k = (i+1)%w
                p = (rows[j][i],rows[j][k],rows[j+1][k],rows[j+1][i])
                tex = (values[j][i],values[j][i+1],values[j+1][i+1],values[j+1][i])
                if smooth:
                    ns = (normals[j][i],normals[j][k],normals[j+1][k],normals[j+1][i])
                for a,b,c in (((0,2,1),(0,3,2)) if flip else ((0,1,2),(0,2,3))):
                    shade = None
                    if smooth:
                        facing = widCross(widSub(p[b],p[a]),widSub(p[c],p[a]))
                        # Inside a very sharp fold, keep the hard knuckle.
                        if min(widDot(ns[t],facing) for t in (a,b,c))>0:
                            shade = ns[a],ns[b],ns[c]
                    self.tri(p[a],p[b],p[c],(tex[a],tex[b],tex[c]),shade,double)

    def cap(self,kind,ring,center,reverse=False):
        n = len(ring)
        tex = [widUV(kind,.5+.48*widCos(i*2*widPi/n),.5+.48*widSin(i*2*widPi/n)) for i in range(n)]
        for i in range(n):
            a,b = (i,(i-1)%n) if reverse else ((i-1)%n,i)
            self.tri(center,ring[a],ring[b],(widUV(kind,.5,.5),tex[a],tex[b]))

    def rod(self,kind,sections,n=8,*,guide=(1,0,0),axis=None,
            smooth=True,ends=True,twist=0,wave=0,mod=0,uv=None):
        """Sweep elliptical sections with a rotation-minimising frame.

        The fourth number is radius along the guide. Optional fifth number
        sets the other radius. An explicit axis holds sections parallel.
        """
        rows = []
        for j,section in enumerate(sections):
            p = section[:3]
            d = axis or widSub(sections[min(j+1,len(sections)-1)],sections[max(j-1,0)])
            guide,side = widBasis(widUnit(d),guide)
            ring = []
            for i in range(n):
                theta = 2*widPi*i/n+twist*j/(len(sections)-1)
                r = 1+wave*widSin(theta*mod+j*.31)
                x = r*widCos(theta)*section[3]
                y = r*widSin(theta)*section[-1]
                ring.append(widAlong(widAlong(p,guide,x),side,y))
            rows.append(ring)
        self.mesh(kind,rows,closed=True,smooth=smooth,uv=uv)
        if ends:
            self.cap(kind,rows[0],sections[0][:3],True)
            self.cap(kind,rows[-1],sections[-1][:3])
        return rows

    def wire(self,kind,path,r,n=5,**kwargs):
        radii = [r]*len(path) if isinstance(r,(int,float)) else r
        self.rod(kind,[(*p,t) for p,t in zip(path,radii,strict=True)],n,**kwargs)

    def oval(self,kind,p,r,n=10,layers=6,*,smooth=True):
        x,y,z = p
        w,h,d = r if isinstance(r,tuple) else (r,r,r)
        sections = []
        for j in range(1,layers):
            a = widPi*j/layers
            sections.append((x,y-h*widCos(a),z,w*widSin(a),d*widSin(a)))
        rings = self.rod(kind,sections,n,smooth=smooth,ends=False)
        self.cap(kind,rings[0],(x,y-h,z),True)
        self.cap(kind,rings[-1],(x,y+h,z))

    def band(self,kind,a,b,r,n=10,*,flare=1.09,guide=(1,0,0),smooth=True):
        rx,ry = r if isinstance(r,tuple) else (r,r)
        self.rod(kind,[(*widMix(a,b,t),rx*m,ry*m) for t,m in ((0,1),(.2,flare),(.8,flare),(1,1))],
                 n,guide=guide,smooth=smooth,ends=False)

    def ring(self,kind,p,axis,r,thickness,n=12,wire=5):
        e,f = widBasis(widUnit(axis),(1,0,0))
        rx,ry = r if isinstance(r,tuple) else (r,r)
        rows = []
        for i in range(n):
            a = i*2*widPi/n
            up = widAdd(widMul(e,widCos(a)),widMul(f,widSin(a)))
            c = widAlong(widAlong(p,e,rx*widCos(a)),f,ry*widSin(a))
            rows.append([widAlong(widAlong(c,up,widCos(j*2*widPi/wire)*thickness),
                                  widUnit(axis),-widSin(j*2*widPi/wire)*thickness)
                         for j in range(wire)])
        self.mesh(kind,rows+[rows[0]],closed=True)

    def thorn(self,kind,p,q,r,size,n=6,*,guide=(1,0,0),ratio=1.):
        self.rod(kind,[(*v,size*t,size*ratio*t) for v,t in
                       ((p,.76),(widMix(p,q,.46),1),(q,.74),(widMix(q,r,.55),.40),(r,.036))],
                 n,guide=guide,smooth=False)

    def limpet(self,p,axis,r,n=7,kind="salt",inside="jet"):
        """Broken salt lip, dark recess, no flat painted dots."""
        d = widUnit(axis)
        rings = self.rod(kind,[(*widAlong(p,d,a*r),b*r) for a,b in
                              ((-.23,1.10),(.22,.96),(.79,.66),(.86,.43))],
                         n,ends=False,smooth=False,wave=.084,mod=3)
        self.cap(inside,rings[-1],widAlong(p,d,.43*r))
