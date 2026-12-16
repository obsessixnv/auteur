"""Small shared material atlas and wrought ornaments of the household."""
from math import cos, pi, sin, sqrt, tau
from random import Random

from cantor_art import Form, MATS, art, add, bezier, swing


# Use the same UV chart as the Cantor. The household wears cold grey linen,
# bone silk and green bronze in place of the Cantor's reds and gold brocade.
SWATCH = {
    "ivory": ("ede7cd",143,7,0), "bone": ("cbb799",148,6,0),
    "black": ("211f28",187,12,0), "iron": ("524b51",122,172,0),
    "gold": ("dca95e",106,177,0), "edge": ("f1d29a",86,174,0),
    "brass": ("ad7444",129,168,0), "patina": ("476061",155,141,0),
    "night": ("393746",194,5,0), "silk": ("848783",187,7,0),
    "ruby": ("691929",154,34,0), "brocade": ("c1c5cb",177,9,0),
    "ember": ("ff3a21",104,26,135), "fire": ("ffdfb6",96,29,235),
    "lacquer": ("611c28",103,83,0), "jet": ("100f17",105,27,0),
}


def paint():
    n=112
    rng=Random(170023)
    breaks={}
    for _ in range(12):
        x,y,a=rng.uniform(0,n),rng.uniform(0,n),rng.uniform(0,tau)
        for k in range(64):
            if k%4==0:
                a+=rng.uniform(-.51,.51)
            x+=cos(a)
            y+=sin(a)
            if not (0<=x<n and 0<=y<n):
                break
            breaks[round(x),round(y)]=rng.random()
    result=[[],[],[]]
    for j in range(4*n):
        rows=[bytearray(),bytearray(),bytearray()]
        y=j%n
        v=y/n
        for mat in MATS[(j//n)*4:(j//n+1)*4]:
            tint,rough,metal,glow=SWATCH[mat]
            base=bytes.fromhex(tint)
            for x in range(n):
                u=x/n
                rim=min(x,y,n-1-x,n-1-y)-n*.04
                f=rng.gauss(0,1)
                warp=sin(17*u+19*v)+.62*cos(37*u-22*v)+.16*f
                pit=sin(44*u+2*warp+3*cos(32*v))*.74+cos(48*v+3*warp)*.63
                grit=warp+.44*pit
                vein=sin(69*u+1.6*warp+6*v)
                noise=4*grit+3*f
                pigment=base
                r,m,e=rough,metal,glow
                dx,dy=2*f,5*grit
                if mat in ("iron","gold","brass","edge","patina"):
                    noise=9*grit+6*f
                    dx,dy=13*f+18*vein,19*pit+11*warp
                    if rim<2.1+2*pit or grit<-.85:
                        pigment=(74,92,86) if pit<-.28 else (88,60,44)
                        r,m=181,91
                    elif (x,y) in breaks or grit>1.55:
                        pigment,r,m=(211,176,112),92,145
                elif mat in ("silk","night","brocade","ruby"):
                    thread=cos(y*2.7+.61*x)*sin(2.84*x)
                    pleat=sin(24*u+2*v+warp)
                    noise=9*vein+10*pleat+6*f+5*thread+9*grit
                    dx,dy=23*thread+25*vein,17*pit
                    if rim<1.6+pit or grit< -1.32:
                        pigment=tuple(c*.61 for c in base)
                        dx-=17
                    if 5.2<min(x,n-x)<9.7 and sin(y*.83+x*.43)>.16:
                        pigment,r,m=(147,107,68),141,72
                    if mat=="brocade" and abs(abs(u-.5)*2-abs((v*4)%1-.5))<.037:
                        pigment=(159,123,73)
                        dy+=16
                elif mat in ("ivory","bone"):
                    noise=5*pit+7*grit+5*vein
                    if mat=="ivory" and (x,y) in breaks:
                        pigment=(69,47,38)
                        noise+=breaks[x,y]*61
                        dx=-34
                    elif rim<3+pit or grit< -1.31:
                        pigment=(165,129,89)
                        r=178
                    dx+=9*vein
                elif mat=="lacquer":
                    dx+=14*vein
                    noise=8*grit+7*vein+6*f
                elif mat in ("ember","fire"):
                    noise=7*f+25*warp
                    e=max(0,min(255,round(e*(1+.18*grit))))
                scale=127/sqrt(dx*dx+dy*dy+127*127)
                rows[0].extend(max(0,min(255,int(c+noise))) for c in pigment)
                rows[1].extend((128+round(dx*scale),128+round(dy*scale),128+round(127*scale)))
                rows[2].extend((e,min(255,max(0,round(r+4*f))),m))
        for target,row in zip(result,rows,strict=True):
            target.append(row)
    for name,pixels in zip(("host_pall","host_tool","host_leaf"),result,strict=True):
        art.png(name,n*4,n*4,pixels)


class Host(Form):
    def __init__(self):
        self.mesh=art.Mesh("host_pall")

    def save(self,name,description):
        self.mesh.export("host_"+name,description,normal_map="host_tool",
                         finish_map="host_leaf",assembly=True)

    def cut(self,levels,mat,sides=10,flutes=0):
        """Tailored section centred on the presser's spine."""
        self.lathe([(0,y,z,w,d) for y,w,d,z in levels],mat,sides,
                   (lambda u,v:1+.105*cos(tau*flutes*u+1.8*v)) if flutes else None)

    def thread(self,path,r,mat="gold",sides=5):
        self.tube(path,r,mat,sides)

    def rag(self,w,h,depth,col,n=10):
        def hem(u,v):
            x=u*2-1
            r=w*(.65+.35*v)
            return (r*x+.17*w*sin(v*5)*v,-h*v+.082*v**5*(.74+cos(19*u)+.5*sin(29*u)),
                    depth*v**1.64+.23*w*sin(14*u+1.43*v)+.04*sin(v*4+u))
        self.grid(hem,n,6,col,reverse=True,back=True)
        for u in (0,1):
            self.thread([hem(u,i/6) for i in range(7)],.007,"brass",4)


def palm(name,side,veil=False):
    m=Host()
    m.cut([(-.105,.093,.037,0),(-.048,.089,.047,0),(.014,.081,.039,0),(.061,.053,.04,0)],
          ["bone","bone","brass"],8)
    for k in range(5):
        x=(k-1.5)*.043
        if k==4:
            path=[(.06,.018,0),(.101,-.025,-.03),(.13,-.086,-.043),(.12,-.11,-.062)]
        else:
            d=.148-.015*abs(k-1.7)
            path=[(x*.72,-.062,0),(x,-.114,-.01),(x*1.25,-.145-d*.37,-.014),
                  (x*(1.67 if veil else 1.15),-.11-d,-.07),(.93*x,-.128-d,-.102)]
        path=[(-side*x,y,z) for x,y,z in path]
        m.thread(path,[.023,.022,.015,.006] if k==4 else [.024,.021,.014,.012,.004],
                 "ivory" if veil else "bone",5)
    if veil:
        m.circlet((0,-.041,-.044),.037,.009,"gold",n=9,sides=4)
        m.gem((0,-.041,-.054),.019,.043,"fire")
    m.save(name,"A raked votive hand with long stained joints")
