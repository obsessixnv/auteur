"""Materials and curved surfaces for the Cantor's vestments and reliquaries."""
from math import cos, pi, sin, sqrt, tau
from random import Random

from look.stylised import build as art

add, sub, mul, unit, cross, lerp = art.add, art.sub, art.mul, art.unit, art.cross, art.lerp
X, Y, Z = (1,0,0), (0,1,0), (0,0,1)
TILE = 192
# sRGB, roughness, metallic, painted emission
FINISH = {
    "ivory": ("f6ecd7",141,8,0), "bone": ("ccb792",158,19,0),
    "black": ("100e17",172,12,0), "iron": ("403d49",111,174,0),
    "gold": ("dca259",107,186,0), "edge": ("f9d98e",82,169,0),
    "brass": ("996e41",131,183,0), "patina": ("445657",163,140,0),
    "night": ("37354a",190,5,0), "silk": ("681b32",159,11,0),
    "ruby": ("922832",135,31,0), "brocade": ("5d192c",165,15,0),
    "ember": ("ff3b18",109,53,43), "fire": ("ff9450",71,28,241),
    "lacquer": ("611c28",103,83,0), "jet": ("090710",103,39,0),
}
MATS = list(FINISH)


def _grain(rng,columns,rows):
    # Interpolate small, independent fields for hammered metal, vertical
    # streaks, and pits in the glaze. The atlas has gutters around each swatch.
    dots=[[rng.uniform(-1,1) for i in range(columns+1)] for j in range(rows+1)]
    def sample(k,count):
        f=k*count/TILE
        u=f-int(f)
        return int(f),u*u*(3-2*u)
    xs=[sample(x,columns) for x in range(TILE)]
    out=[]
    for y in range(TILE):
        j,v=sample(y,rows)
        a,b=dots[j],dots[j+1]
        m=[l+(r-l)*v for l,r in zip(a,b,strict=True)]
        out.append([m[i]+(m[i+1]-m[i])*u for i,u in xs])
    return out


def _fractures(rng):
    cracks={}
    def draw(x,y,direction,length,depth):
        for i in range(length):
            if i%4==0:
                direction+=rng.uniform(-.45,.45)
            x+=cos(direction)
            y+=sin(direction)
            if not (0<=x<TILE and 0<=y<TILE):
                return
            cracks[round(x),round(y)]=rng.random()
            if depth and rng.random()<.033:
                draw(x,y,direction+rng.choice([-1,1])*1.2,rng.randint(9,24),depth-1)
    for x,y,a in [(6,13,.44),(98,5,1.39),(182,88,3.8),(46,185,-1.23),
                  (5,76,.43),(135,189,-2.14),(148,7,2.1),(180,135,-2.9)]:
        draw(x,y,a,136,2)
    return cracks


def atlas():
    """Hammer marks, branching hairline fractures and woven gold orphreys."""
    rng=Random(31129)
    cracks=_fractures(rng)
    stain=_grain(rng,12,8)
    pits=_grain(rng,44,41)
    streaks=_grain(rng,52,9)
    result=[[],[],[]]
    for j in range(4*TILE):
        strips=[bytearray(),bytearray(),bytearray()]
        y=j%TILE
        v=y/TILE
        for mat in MATS[(j//TILE)*4:(j//TILE+1)*4]:
            tint,rough,metal,glow=FINISH[mat]
            base=bytes.fromhex(tint)
            for x in range(TILE):
                u=x/TILE
                edge=min(x,TILE-1-x)
                seam=min(edge,y,TILE-1-y)-TILE*.04
                f=rng.gauss(0,1)
                cloud=stain[y][x]
                pit=pits[y][x]
                silk=streaks[y][x]
                relief=cloud+.49*pit+.27*silk+.12*f
                noise=3*f+6*relief
                pigment=base
                r,m,e=rough,metal,glow
                dx,dy=2*f,cloud
                if mat in ("gold","brass","edge","iron","patina"):
                    # Oxide collects at seams and under lifted bits of leaf.
                    groove=seam-4*pit-2*silk
                    noise=21*relief+6*f
                    dx,dy=13*f+21*silk,21*pit+9*cloud
                    if groove<2.8 or relief<-.57:
                        pigment=(74,83,72) if pit<-.36 else (112,86,52)
                        if mat in ("iron","patina"):
                            pigment=(68,46,41)
                        r,m=184,92
                        dx+=23
                        dy-=19
                    elif groove<4.2 or relief>.75 or (x,y) in cracks:
                        if mat not in ("iron","patina"):
                            pigment=(221,189,121)
                        r,m=76,156
                        dy+=31
                    elif pit+.19*f<-.74:
                        pigment,r,m=(83,75,59),171,97
                elif mat in ("night","silk","ruby","brocade"):
                    weave=sin(x*2.7+y*.8)*cos(y*2.55)
                    pleat=sin(43*u+1.6*v+sin(11*v))+.41*sin(93*u-2.6*v)
                    dx,dy=22*weave+26*silk+12*pleat,11*cos(y*2.55)+14*pit
                    noise=2*f+5*weave+6*pleat+10*silk+8*cloud
                    r+=17*relief
                    if seam<3.1+2*pit:
                        pigment=(30,19,28)
                    if mat=="brocade":
                        a,b=abs(u-.5),abs((v*3)%1-.5)
                        arch=abs(a*2.9-(1-b*1.92)**1.5)
                        bead=abs(a-.385)
                        thread=arch<.038 or bead<.015 or (a<.021 and b<.21)
                        if (thread or (a*4+b*1.6<.27)) and relief>-.82:
                            pigment,r,m=(191,145,78),136,141
                            dy+=27
                    elif mat in ("night","silk") and 10+2*pit<edge<14+pit:
                        if sin(89*v+37*u)>.1 and relief>-.48:
                            pigment=(111,83,62)
                            dy+=22
                elif mat=="ivory":
                    if (x,y) in cracks:
                        pigment,r=(70,58,50),192
                        noise+=cracks[x,y]*48
                        dx=-34
                    elif (x+1,y) in cracks or (x,y+1) in cracks:
                        pigment=(181,148,102)
                        dx=22
                    elif seam<7*cloud+4 or relief<-.928:
                        pigment=(197,173,140)
                        r=178
                        dx+=9
                    else:
                        noise+=9*cloud+4*silk
                elif mat=="bone":
                    noise+=9*sin(74*u+3*cos(v*5))+9*silk+3*f
                    dx+=11*cos(74*u+3*cos(v*5))
                    if seam<8+3*silk or relief<-.57:
                        pigment=(161,119,76)
                        r=182
                elif mat=="lacquer":
                    noise+=14*relief+7*silk
                    dx,dy=14*silk+3*f,11*pit
                    if relief<-.54 or (x,y) in cracks:
                        pigment,r,m=(54,33,39),174,31
                    elif seam<3+pit:
                        pigment=(164,111,76)
                elif mat in ("ember","fire"):
                    noise=7*f+32*relief
                    e=max(0,min(255,round(e*(1+.34*relief))))
                strips[0].extend(max(0,min(255,int(c+noise))) for c in pigment)
                scale=127/sqrt(dx*dx+dy*dy+127*127)
                strips[1].extend((128+round(dx*scale),128+round(dy*scale),128+round(127*scale)))
                strips[2].extend((e,min(255,max(0,round(r+4*f))),m))
        for rows,row in zip(result,strips,strict=True):
            rows.append(row)
    for name,rows in zip(("can_vellum","can_chisel","can_leaf"),result,strict=True):
        art.png(name,TILE*4,TILE*4,rows)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def swing(angle):
    return sin(angle),-cos(angle)


def offset(p,*axes):
    return tuple(x+sum(a[i]*t for a,t in axes) for i,x in enumerate(p))


def bezier(a,b,c,d,steps=9):
    def at(t):
        ab,bc,cd=lerp(a,b,t),lerp(b,c,t),lerp(c,d,t)
        return lerp(lerp(ab,bc,t),lerp(bc,cd,t),t)
    return [at(i/steps) for i in range(steps+1)]


class Form:
    """Closed swept profiles and double-sided woven panels, in local metres."""
    def __init__(self):
        self.mesh=art.Mesh("can_vellum")

    def save(self,name,description):
        self.mesh.export("can_"+name,description,normal_map="can_chisel",finish_map="can_leaf",
                         assembly=True)

    def face(self,points,material,uv=None,normals=None,back=False):
        if uv is None:
            uv=[(0,0),(1,0),(1,1),(0,1)][:len(points)]
        row,col=divmod(MATS.index(material),4)
        tile=[((col+.04+.92*u)/4,(row+.04+.92*v)/4) for u,v in uv]
        for j in range(1,len(points)-1):
            order=(0,j,j+1)
            p=[points[i] for i in order]
            tex=[tile[i] for i in order]
            n=[normals[i] for i in order] if normals else None
            if n:
                axis=art.normal(*p)
                if any(dot(d,axis)<0 for d in n):
                    n=None
            self.mesh.face(p,uv=tex,normals=n)
            if back:
                self.mesh.face(p[::-1],uv=tex[::-1],normals=[mul(d,-1) for d in n[::-1]] if n else None)

    def grid(self,point,across,down,mat,*,back=False,wrap=False,reverse=False,flat=False,uv=lambda u,v: (u,v)):
        """Trace a continuous UV chart. Its outward normal is dv cross du."""
        rows=[[point(i/across,j/down) for i in range(across+1)] for j in range(down+1)]
        def direction(i,j):
            row=rows[j]
            prev=(i-1)%across if wrap else max(0,i-1)
            nxt=(i+1)%across if wrap else min(across,i+1)
            du=sub(row[nxt],row[prev])
            dv=sub(rows[min(down,j+1)][i],rows[max(0,j-1)][i])
            return unit(cross(du,dv) if reverse else cross(dv,du))
        ns=None if flat else [[direction(i,j) for i in range(across+1)] for j in range(down+1)]
        for j in range(down):
            for i in range(across):
                ids=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
                if reverse:
                    ids.reverse()
                material=mat(i,j) if callable(mat) else mat
                self.face([rows[y][x] for x,y in ids],material,
                          [uv(x/across,1-y/down) for x,y in ids],
                          [ns[y][x] for x,y in ids] if ns else None,back)
        return rows

    def lathe(self,levels,mat,sides=16,flute=None,flat=False):
        # Each level gives centre x,y,z and x,z radii.
        def point(u,v):
            x,y,z,a,b=levels[round(v*(len(levels)-1))]
            dx,dz=swing(tau*u)
            scale=flute(u,v) if flute else 1
            return x+dx*a*scale,y,z+dz*b*scale
        surface=(lambda i,j: mat[j]) if isinstance(mat,list) else mat
        rows=self.grid(point,sides,len(levels)-1,surface,wrap=True,flat=flat)
        for end in (0,-1):
            row=rows[end]
            centre=levels[end][:3]
            colour=mat[end] if isinstance(mat,list) else mat
            for i in range(sides):
                edge=[row[i],row[i+1]]
                self.face([centre,*(edge[::-1] if end else edge)],colour)

    def orb(self,p,size,mat,n=12,k=7):
        a,b,c=size
        levels=[]
        for i in range(k+1):
            angle=(i/k-.5)*(pi-.14)
            levels.append((p[0],p[1]+b*sin(angle),p[2],a*cos(angle),c*cos(angle)))
        self.lathe(levels,mat,n)

    def tube(self,path,radius,mat,sides=7,flat=False):
        # Parallel transport the section so the gold wire never flips at a bend.
        rings=[]
        side=None
        for i,centre in enumerate(path):
            tangent=unit(sub(path[min(i+1,len(path)-1)],path[max(0,i-1)]))
            if side is None:
                side=unit(cross(tangent,Y if abs(tangent[1])<.9 else Z))
            else:
                side=unit(sub(side,mul(tangent,dot(tangent,side))))
            up=cross(side,tangent)
            a=radius[i] if isinstance(radius,(tuple,list)) else radius
            rings.append([offset(centre,(side,a*cos(tau*j/sides)),(up,a*sin(tau*j/sides)))
                          for j in range(sides)])
        def point(u,v):
            return rings[round(v*(len(path)-1))][round(u*sides)%sides]
        self.grid(point,sides,len(path)-1,mat,wrap=True,flat=flat)
        for end in (0,-1):
            for j in range(sides):
                pair=[rings[end][j-1],rings[end][j]]
                self.face([path[end],*(pair[::-1] if end else pair)],mat)

    def wire(self,a,b,c,d,thick,mat="gold",steps=9,sides=6):
        self.tube(bezier(a,b,c,d,steps),thick,mat,sides)

    def circlet(self,p,r,thick,mat,start=0,end=tau,n=28,sides=6):
        self.tube([add(p,(r*cos(start+(end-start)*i/n),r*sin(start+(end-start)*i/n),0))
                   for i in range(n+1)],thick,mat,sides)

    def gem(self,p,r,h,mat="lacquer"):
        x,y,z=p
        self.lathe([(x,y-h,z,r*.085,r*.06),(x,y-.125*h,z,r,r*.75),
                    (x,y+.26*h,z,r*.84,r*.64),(x,y+h,z,r*.055,r*.045)],mat,7,flat=True)

    def bell(self,p,r):
        x,y,z=p
        levels=[(x,y+r*h,z,r*w,r*w) for h,w in
                ((0,1),(.14,1),(.22,.91),(.36,.79),(1.2,.56),(1.4,.4),(1.52,.11))]
        self.lathe(levels,["edge","gold","brass","gold","edge","brass"],12)
        self.orb((x,y-.062*r,z),(.23*r,.34*r,.23*r),"brass",8,5)
