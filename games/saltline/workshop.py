"""Small rigid hard-surface assemblies. All distances are metres."""
from math import cos, sin, tau
from random import Random
from look.stylised import build as art


# Colour, roughness, metallic, emission mask.
FINISH = {
    "hull": ("d94612", 86, 34, 0), "orange": ("fa6817", 69, 46, 0),
    "stripe": ("efeada", 89, 39, 0), "glass": ("264458", 24, 108, 0),
    "frame": ("1c252c", 116, 121, 0), "tire": ("16191a", 208, 0, 0),
    "pad": ("292927", 161, 11, 0), "alum": ("969e9c", 75, 182, 0),
    "edge": ("c4c6bf", 52, 209, 0), "dark": ("0a0c0f", 205, 0, 0),
    "navy": ("123448", 91, 77, 0), "rust": ("6f3620", 164, 170, 0),
    "lamp": ("ffae38", 67, 55, 247), "tail": ("ff2609", 65, 36, 240),
    "head": ("e7f7ff", 44, 71, 255), "aqua": ("27e8ff", 47, 42, 235),
    "grate": ("22272b", 165, 165, 0), "rib": ("353b3a", 125, 139, 0),
    "chevron": ("e53d10", 82, 36, 0), "ident": ("15222c", 125, 44, 0),
    "label": ("172227", 101, 46, 0), "fuel": ("aa2010", 107, 46, 0),
    "hose": ("ecaa25", 108, 6, 0), "mesh": ("282c30", 92, 175, 0),
    "road": ("514d48", 126, 5, 0), "zinc": ("586469", 114, 173, 0),
    "stone": ("313636", 172, 12, 0), "concrete": ("88847b", 167, 6, 0),
    "yellow": ("dfa92d", 100, 19, 0), "ceramic": ("d7cdb5", 111, 21, 0),
    "tile": ("526b77", 75, 44, 0), "foam": ("bacccc", 115, 0, 5),
    "loom": ("502e21", 144, 67, 0), "rope": ("cb9243", 155, 94, 0),
    "blue": ("1170fa", 53, 38, 225), "red": ("a73326", 121, 37, 0),
}
TILE, COLS = 104, 6
GLYPHS = {
    "0":(14,17,17,17,17,17,14),"7":(31,1,1,2,4,8,8),
    "R":(30,17,17,30,20,18,17),"E":(31,16,16,30,16,16,31),
    "S":(15,16,16,14,1,1,30),"C":(15,16,16,16,16,16,15),
    "U":(17,17,17,17,17,17,14)
}


def lettering(word,x,y):
    i,u=divmod(x,6)
    return 0<=i<len(word) and 0<=y<7 and u<5 and GLYPHS[word[i]][y] & (16>>u)


def paints():
    """Weathering and stamped lettering on the original sheet-metal atlas."""
    rng=Random(1704)
    textures=[[],[],[]]
    materials=list(FINISH)
    assert len(materials)==COLS*COLS
    for row in range(COLS):
        for y in range(TILE):
            albedo, bump, finish = bytearray(),bytearray(),bytearray()
            for mat in materials[row*COLS:row*COLS+COLS]:
                paint,r,m,e=FINISH[mat]
                base=bytes.fromhex(paint)
                for x in range(TILE):
                    fine=rng.gauss(0,5)
                    rim=min(x,y,TILE-x-1,TILE-y-1)
                    grain=sin(x*.69+sin(y*.19)) + .7*cos(.15*x+.38*y)
                    noise=fine+grain*3
                    pigment=base
                    metal=m
                    wear=0
                    dx,dy=0,0
                    if e:
                        noise=3 if min(x%6,y%7)==0 else -6
                    elif mat=="glass":
                        noise=49*(1-y/TILE)**2 - 16 + fine*.07 + 5*sin(.07*(x+.6*y))
                    elif mat=="mesh":
                        noise=fine+(22 if (x+y)%11<3 or (x-y)%11<3 else -22)
                        dx=22 if (x-y)%11==3 else 0
                    elif mat=="rib":
                        noise=fine+8*sin(x*.81)
                        dx=32*cos(x*.81)
                    elif mat=="grate":
                        noise=fine+(11 if y%12<4 else -21)
                        dy=31 if y%12==1 else -24 if y%12==4 else 0
                    else:
                        if mat=="label" and lettering("RESCUE",(x-16)//2,(y-45)//2):
                            pigment=(252,222,140)
                        if mat=="ident" and lettering("07",(x-19)//6,(y-24)//8):
                            pigment=(245,224,175)
                        if mat=="chevron" and ((abs(x-52)+y*.5)%20)<9:
                            pigment=(255,209,91)
                        if mat in ("stone","road","concrete"):
                            noise*=2.6
                            dx,dy=noise,-fine
                        elif mat in ("tire","pad","dark"):
                            noise*=.63
                        elif rim<11:
                            wear=(11-rim)*rng.random()*2.9
                            noise-=wear
                            if wear>15 and fine>4:
                                pigment=(133,125,109)
                                metal=163
                                dx=24
                            if rim==6:
                                dx+=24*((x>85)-(x<15))
                                dy+=24*((y<15)-(y>85))
                    albedo.extend(min(255,max(0,round(v+noise))) for v in pigment)
                    bump.extend((128+round(max(-125,min(125,dx))),128+round(max(-125,min(125,dy))),255))
                    finish.extend((e,min(255,max(0,round(r+wear+fine*1.4))),metal))
            for data,line in zip(textures,(albedo,bump,finish)):
                data.append(line)
    for name,rows in zip(("enamel","relief","wear"),textures):
        art.png(name,TILE*COLS,TILE*COLS,rows)


def uv(mat,u,v):
    y,x=divmod(list(FINISH).index(mat),COLS)
    if mat=="label":
        v=.394+.212*v
    return (x+.045+.91*u)/COLS,(y+.045+.91*v)/COLS


def shift(p,*offsets):
    return tuple(a+sum(v[i]*t for v,t in offsets) for i,a in enumerate(p))


X,Y,Z=(1,0,0),(0,1,0),(0,0,1)


class Part:
    def __init__(self):
        self.mesh=art.Mesh("enamel")

    def face(self,points,mat,flip=False,normals=None,uvs=None):
        coords=uvs or [(0,1),(1,1),(1,0),(0,0)]
        self.mesh.face(points,uv=[uv(mat,1-u if flip else u,v) for u,v in coords[:len(points)]],
                       normals=normals)

    def box(self,p,size,mat="frame",axes=(X,Y,Z)):
        for dim in range(3):
            i,j=(dim+1)%3,(dim+2)%3
            if dim==0:
                i,j=j,i
            for sign in (-1,1):
                u=axes[i]
                if (dim==0)==(sign==1):
                    u=art.mul(u,-1)
                points=[shift(p,(axes[dim],sign*size[dim]/2),(u,a*size[i]/2),(axes[j],b*size[j]/2))
                        for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
                self.face(points,mat)

    def span(self,a,b,width,depth,mat="frame"):
        axis=art.unit(art.sub(b,a))
        side=art.unit(art.cross(Y if abs(axis[1])<.98 else Z,axis))
        up=art.cross(axis,side)
        self.box(art.lerp(a,b,.5),(width,depth,sum(t*t for t in art.sub(b,a))**.5),mat,(side,up,axis))

    def pipe(self,a,b,radius,mat="alum",n=10,*,tip=None):
        axis=art.unit(art.sub(b,a))
        side=art.unit(art.cross(Y if abs(axis[1])<.98 else Z,axis))
        up=art.cross(axis,side)
        norms=[art.add(art.mul(side,cos(tau*i/n)),art.mul(up,sin(tau*i/n))) for i in range(n)]
        lo=[shift(a,(p,radius)) for p in norms]
        hi=[shift(b,(p,tip or radius)) for p in norms]
        for j in range(n):
            i=j-1
            self.face([lo[i],lo[j],hi[j],hi[i]],mat,normals=[norms[i],norms[j],norms[j],norms[i]])
            self.face([a,lo[j],lo[i]],mat)
            self.face([b,hi[i],hi[j]],mat)

    def tube(self,points,radius,mat="alum",n=10):
        for a,b in zip(points,points[1:]):
            self.pipe(a,b,radius,mat,n)

    def shell(self,profiles,finish,front,back):
        # Profiles run from -Z to +Z, counterclockwise as seen from behind.
        for a,b,color in zip(profiles,profiles[1:],finish,strict=False):
            for i in range(len(a)):
                p,q,r,s=a[i-1],a[i],b[i],b[i-1]
                self.face([p,q,r],color)
                self.face([p,r,s],color,uvs=[(0,1),(1,0),(0,0)])
        for ring,mat in ((profiles[0][::-1],front),(profiles[-1],back)):
            center=tuple(sum(v)/len(v) for v in zip(*ring))
            for i in range(len(ring)):
                self.face([center,ring[i-1],ring[i]],mat)

    def export(self,name,description):
        self.mesh.export(name,description,normal_map="relief",finish_map="wear",assembly=True)
