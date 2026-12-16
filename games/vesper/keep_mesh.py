"""Stone profiles, cut arches, ribs and tracery in metres."""
from contextlib import contextmanager
from math import acos, cos, hypot, pi, sin, tau

from workshop import Part, art
from keep_surface import TILES


def pointed(half, spring, tip, spread=0, n=10):
    """A two-centred arch. Concentric mouldings share the same two centres."""
    c = ((tip-spring)**2-half**2)/(2*half)
    r = c+half+spread
    theta = acos(c/r)
    return [(r*cos(theta*i/n)-c, spring+r*sin(theta*i/n)) for i in range(n+1)]


def radial(x, z, y, radius, angle):
    return x+radius*sin(angle), y, z+radius*cos(angle)


def pigment(mat, u, v):
    x, y = TILES[mat]
    size = 2 if mat == 'rose' else 1
    margin = .006 if size == 2 else .036
    def axis(k, t):
        return (k+size*(margin+(1-2*margin)*t))*.25
    if mat in ('ember','moon'):
        return axis(x,u),(y+.04+.42*v)*.25
    return axis(x, u), axis(y, v)


class Mason(Part):
    def __init__(self, blocks=False):
        self.sheet = 'keep_ashlar' if blocks else 'keep_tracery'
        self.mesh = art.Mesh(self.sheet)
        self.offset = (0,0,0)
        self.turn = 0

    @contextmanager
    def at(self, x, y, z, turn=0):
        pos, a = self.offset, self.turn
        self.offset = art.add(pos, art.yaw(a,(x,y,z)))
        self.turn += turn
        try:
            yield
        finally:
            self.offset, self.turn = pos, a

    def face(self, points, mat='stone', flip=False, normals=None, uvs=None):
        if self.sheet == 'keep_ashlar':
            # Real-world scale and continuous courses, also on the wall returns.
            nx, ny, nz = art.normal(*points[:3])
            if uvs:
                coords=uvs
            elif abs(ny) > .91:
                coords = [(x/5.7,z/4.5) for x,y,z in points]
            else:
                d = hypot(nx,nz)
                coords = [((nz*x-nx*z)/(5.7*d), -y/4.5) for x,y,z in points]
        else:
            corners = uvs or ((0,1),(1,1),(1,0),(0,0))
            # Keep grain from smearing along long, narrow mouldings.
            if uvs is None and mat in ('stone','moss','ivory','iron','shadow','lead','gold'):
                p = points[0]
                u = hypot(*art.sub(p,points[1]))
                v = hypot(*art.sub(p,points[-1]))
                su,sv = min(1,u/max(.47,v)),min(1,v/max(.47,u))
                du = (1-su)*(.5+.43*sin(14*p[0]+37*p[1]))
                dv = (1-sv)*(.5+.43*cos(28*p[1]+13*p[2]))
                corners = [(du+su*a,dv+sv*b) for a,b in corners]
            coords = [pigment(mat, 1-u if flip else u, v) for u,v in corners]
        if self.turn or self.offset!=(0,0,0):
            points = [art.add(self.offset,art.yaw(self.turn,p)) for p in points]
            if normals:
                normals = [art.yaw(self.turn,p) for p in normals]
        self.mesh.face(points, uv=coords, normals=normals)

    def lathe(self, x, z, profile, n=8, phase=None, caps=True):
        """Profile triples are height, radius and finish of the band below."""
        if phase is None:
            phase = -pi/n
        rings = [[radial(x,z,y,r,tau*i/n+phase) for i in range(n)] for y,r,_ in profile]
        for k, (_,_,mat) in enumerate(profile[1:]):
            a,b = rings[k:k+2]
            for j in range(n):
                self.face([a[j-1],a[j],b[j],b[j-1]],mat)
        if caps:
            for k,order in ((0,-1),(-1,1)):
                y,_,mat = profile[k]
                ring = rings[k][::order]
                for j in range(n):
                    self.face([(x,y,z),ring[j-1],ring[j]],mat)

    def arch(self, x, foot, half, spring, tip, bands, n=10):
        """Sweep the profile of an archivolt over its two columns."""
        prev = None
        for spread, z, mat in bands:
            arc = pointed(half,spring,tip,spread,n)
            if spring>foot:
                arc.insert(0,(half+spread,foot))
            edge = [(x-u,y,z) for u,y in arc]+[(x+u,y,z) for u,y in arc[-2::-1]]
            if prev:
                for i in range(len(edge)-1):
                    self.face([prev[i],prev[i+1],edge[i+1],edge[i]],mat)
            prev = edge

    def pane(self, x, z, foot, half, spring, tip, mat, n=8):
        arc = pointed(half,spring,tip,0,n)
        pts = [(-half,foot),(half,foot)]+arc+[(-u,y) for u,y in arc[-2::-1]]
        self.face([(x+u,y,z) for u,y in pts],mat,
                  uvs=[(.5+u*.5/half,(tip-y)/(tip-foot)) for u,y in pts])

    def ring(self, x, y, profile, n=24):
        prev = None
        for radius, z, mat in profile:
            edge = [(x+radius*cos(tau*i/n),y+radius*sin(tau*i/n),z) for i in range(n)]
            if prev:
                for j in range(n):
                    self.face([prev[j-1],edge[j-1],edge[j],prev[j]],mat)
            prev = edge

    def disk(self, x, y, z, r, mat, n=36):
        pts = [(cos(tau*i/n),sin(tau*i/n)) for i in range(n)]
        self.face([(x+r*a,y+r*b,z) for a,b in pts],mat,
                  uvs=[(.5+.5*a,.5-.5*b) for a,b in pts])

    def export(self, name, desc):
        size = len(self.mesh.vertices)//3
        assert size<=20000,(name,size)
        self.mesh.export('keep_'+name,desc,normal_map=self.sheet+'_normal',
                         finish_map=self.sheet+'_finish',assembly=True)


def fleche(m, x, base, z, r, height, mat='slate', n=8):
    """Sloping eaves, ribbed cap, neck and brass thorn."""
    m.lathe(x,z,[(base,r*.72,'shadow'),(base+.035*height,r,'stone'),
                 (base+.06*height,r,'lead'),(base+.21*height,r*.69,mat),
                 (base+.8*height,r*.096,mat),(base+.82*height,r*.16,'gold'),
                 (base+.852*height,r*.105,'gold'),(base+height,r*.016,'iron')],n)
    for i in range(0,n,2):
        a = (i-.5)*tau/n
        m.span(radial(x,z,base+height*.21,r*.693,a),
               radial(x,z,base+height*.8,r*.099,a),r*.045,r*.049,'lead')


def lancet(m, x, z, foot, half, height, glass='amber', divided=True):
    """A leaded light with recessed glass, a sill and hood moulding."""
    top = foot+height
    spring = top-half*1.72
    m.pane(x,z+.008,foot,half,spring,top,glass)
    d = half*.28
    m.arch(x,foot,half,spring,top,[(0,z,'black'),(0,z+d*.68,'black'),
             (.53*d,z+d,'shadow'),(.8*d,z+d,'stone'),(d,z,'shadow')],6)
    m.box((x,foot-.4*d,z+d*.45),(2*half+2.42*d,.88*d,1.53*d),'stone')
    if divided:
        m.box((x,(foot+top)*.5,z+.4*d),(.45*d,height,.55*d),'iron')
        for s in (-1,1):
            m.arch(x+s*half*.48,spring-.08*half,half*.45,spring,spring+half*.77,
                   [(0,z+.04*d,'black'),(0,z+.49*d,'black'),(.36*d,z+.49*d,'shadow'),
                    (.36*d,z+.03*d,'iron')],4)
        m.ring(x,spring+1.01*half,[(.24*half,z,'iron'),(.24*half,z+.52*d,'iron'),
               (.36*half,z+.52*d,'shadow'),(.36*half,z,'iron')],10)
