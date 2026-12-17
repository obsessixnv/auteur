"""Slate courses, oxidised fittings, smoked glass and battered stone trim."""
from math import cos, floor, hypot, pi, sin, tau
from pathlib import Path
from random import Random

from workshop import art
from keep_mesh import Mason
from keep_march_stone import ease
from keep_surface import maps, clouds


TILES={
    'slate':(0,0,2),'iron':(2,0,1),'copper':(3,0,1),'gold':(2,1,1),'lead':(3,1,1),
    'stone':(0,2,1),'shadow':(1,2,1),'ivory':(2,2,1),'moss':(3,2,1),
    'wood':(0,3,1),'black':(1,3,1),'cloth':(2,3,1),
    'amber':(3,3,.5),'moon':(3.5,3,.5),'ember':(3,3.5,.5),'red':(3.5,3.5,.5)}
COLOURS={
    'stone':(158,147,127),'shadow':(81,76,71),'ivory':(208,194,163),
    'moss':(89,91,65),'iron':(57,52,48),'lead':(115,119,123),'gold':(196,143,72),
    'copper':(91,105,87),'wood':(97,64,43),'black':(26,23,24),'cloth':(151,35,39),
    'amber':(255,157,63),'moon':(87,144,187),'ember':(250,198,85),'red':(213,60,37)}


class Patina(Mason):
    """Stable pigment assignments across all the frontages."""
    def __init__(self,scale=None):
        super().__init__()
        self.scale=scale
        self.sheet='keep_march_patina'
        self.mesh=art.Mesh(self.sheet)

    def pane(self,x,z,foot,half,spring,tip,mat,n=8):
        if mat in ('amber','red','moon') and tip-foot>3.97*half:
            foot=quarries(self,x,z,foot,half,spring,mat)
        super().pane(x,z,foot,half,spring,tip,mat,n)

    def fold(self,points,mat,uvs=((0,1),(1,1),(1,0),(0,0))):
        """Nonplanar folds need an independent normal on each side of the crease."""
        for ids in ((0,1,2),(0,2,3)):
            self.face([points[i] for i in ids],mat,uvs=[uvs[i] for i in ids])

    def face(self,points,mat='stone',flip=False,normals=None,uvs=None):
        ox,oy,k=TILES[mat]
        if uvs is None:
            uvs=((0,1),(1,1),(1,0),(0,0))[:len(points)]
            if mat not in ('slate','amber','moon','red','ember','cloth'):
                x,y,z=points[0]
                u=hypot(*art.sub(points[1],points[0]))
                v=hypot(*art.sub(points[-1],points[0]))
                a,b=min(1,u/max(.67,v)),min(1,v/max(.67,u))
                du=(1-a)*(.5+.47*sin(x*43+y*17+z*13))
                dv=(1-b)*(.5+.47*cos(x*27-y*61-z*19))
                uvs=[(du+i*a,dv+j*b) for i,j in uvs]
        inset=.022 if k>=1 else .043
        uv=[((ox+k*(inset+(1-2*inset)*(1-u if flip else u)))*.25,
             (oy+k*(inset+(1-2*inset)*v))*.25) for u,v in uvs]
        if self.turn or self.offset!=(0,0,0):
            points=[art.add(self.offset,art.yaw(self.turn,p)) for p in points]
            if normals:
                normals=[art.yaw(self.turn,p) for p in normals]
        if self.scale:
            sx,sy,sz=self.scale
            points=[(x*sx,y*sy,z*sz) for x,y,z in points]
            if normals:
                normals=[art.unit((x/sx,y/sy,z/sz)) for x,y,z in normals]
        self.mesh.face(points,uv=uv,normals=normals)


def quarries(m,x,z,foot,half,spring,mat):
    """Split tall openings at their saddle bars to keep each glass diamond small."""
    height=spring-foot-min(.038*half,.015)
    count=max(1,round(height/(2.29*half)))
    for i in range(count):
        a,b=foot+i*height/count,foot+(i+1)*height/count
        m.face([(x-half,a,z),(x+half,a,z),(x+half,b,z),(x-half,b,z)],mat,flip=i%2==1)
        m.face([(x-half,b-.046,z+.009),(x+half,b-.046,z+.009),
                (x+half,b+.014,z+.009),(x-half,b+.014,z+.009)],'iron')
    return spring-min(.038*half,.015)


def finish(n):
    rng=Random(4719)
    cells={pos[:2]:label for label,pos in TILES.items()}
    for i,(a,b,c,d) in enumerate(zip(*(clouds(rng,n,j) for j in (17,51,108,311)))):
        x,y=(i%n+.5)*4/n,(i//n+.5)*4/n
        if x<2 and y<2:
            tag='slate'
        elif x>=3 and y>=3:
            tag=cells[floor(2*x)*.5,floor(2*y)*.5]
        else:
            tag=cells[floor(x),floor(y)]
        ox,oy,k=TILES[tag]
        u,v=(x-ox)/k,(y-oy)/k
        p=rng.uniform(-1,1)
        wear=.53*a+.36*b+.23*c+.28*d+.122*p
        grain=.113*d+.09*c+.044*p
        if tag=='slate':
            # Split slates with a sloping hem. Moss takes hold in the laps.
            j=floor(v*11)
            local=u*8+.5*(j%2)+.012*c+.018*d
            x=local%1
            hem=v*11-j-.227*abs(2*x-1)**2+.028*d
            if hem<0:
                j-=1
                local+=.5
                x=local%1
                hem+=1
            local_tint=sin(17.23*floor(local)+21.88*j)
            joint=min(x,1-x,hem)
            edge=ease((joint-.016)*18)
            moss=ease(.78*wear+.22+.23*a+.32*(1-edge))
            val=56+14*local_tint+32*wear-24*(1-edge)+8*hem+5*p
            rgb=(val-6-6*moss,val+6*moss,val+6-13*moss)
            yield rgb,.438*hem+.621*edge+grain,134+31*moss+13*local_tint-19*a,17,0
            continue
        r,g,b0=COLOURS[tag]
        oxid=ease(.52*b+.48*a+.31*c+.28*d+.13*p+.18)
        if tag in ('amber','moon','red','ember'):
            q=(u*3+v*5)%1
            w=(u*3-v*5)%1
            lead=ease((min(q,w,1-q,1-w)-.022)*27)
            pane=sin(floor(u*3+v*5)*17+floor(u*3-v*5)*29)
            value=.87+.31*wear+.106*pane
            if tag=='ember':
                value+=.13*abs(a)
                lead=1
            shade=(.191+.809*lead)*value
            rgb=(r*shade,g*shade,b0*shade)
            yield rgb,.18*(1-lead)+.33*grain,91+18*b,3,(217 if tag=='ember' else 148)*lead*value
            continue
        if tag in ('stone','shadow','moss','ivory'):
            vein=.5+.5*cos(u*21+v*14+4*a+b+grain)
            wash=ease(.75*wear+.54*d+.3*p+.28)
            mark=6*p+12*vein+52*wear-25*wash
            yield (r+mark-11*wash,g+mark,b0+mark-15*wash),grain+.137*a+.157*b-.117*wash,162+31*b+19*p,5,0
            continue
        if tag=='wood':
            fibre=sin(92*v+4.613*a+.153*d+.22*sin(42*v))
            strand=sin(184*v+7.86*a+1.2*b)
            value=28*wear+12*fibre+9*strand+8*p-22*oxid
            yield (r+value,g+value,b0+value),grain+.088*fibre+.081*strand,168+22*a,3,0
            continue
        if tag=='cloth':
            # Brass embroidery on watered silk. A worn solar seal hangs
            # over the three long drops, picked out in thread, never emissive.
            x=u-.5
            y=(v-.344)*1.579
            line=min(u,1-u)
            radius=hypot(x,y)
            fringe=1-ease((abs(line-.092)-.003)*197)
            braid=1-ease((abs(line-.133-.013*sin(v*92))-.003)*116)
            gilt=1-ease((abs(radius-.164)-.004)*119)
            ring=1-ease((abs(radius-.126)-.003)*135)
            trim=max(fringe,braid,gilt,ring)
            for i in range(12):
                angle=tau*i/12
                depth=x*sin(angle)+y*cos(angle)
                lateral=abs(x*cos(angle)-y*sin(angle))
                if .164<depth<.271+.042*cos(i*pi):
                    trim=max(trim,ease((.025-(depth-.164)*.161-lateral)*162))
            for i in (-1,0,1):
                if .15<y<.641+.224*(i==0):
                    trim=max(trim,ease((.013-abs(x-.096*i))*129))
            weave=sin(u*271*pi)*3+sin(v*283*pi)*4
            thread=trim*(1-ease(.61*a+.38*c+.29*d+.34*p-.141))
            dye=1+.34*wear-.207*oxid-.494*(1-ease((radius-.098)*35))
            tone=tuple((a*(1-thread)*dye+gold*thread*(.921+.246*wear))+weave+5*p
                       for a,gold in zip((r,g,b0),(212,164,76)))
            yield tone,grain*.72+.109*thread,197+13*d-81*thread,94*thread,0
            continue
        scar=ease(.31*a+.64*b+.53*c+.32*p+.123)
        oxide=(67,100,84) if tag in ('gold','copper') else (96,57,38)
        fraction=oxid*(.875 if tag=='copper' else .46 if tag!='black' else .16)
        kg=19 if tag=='black' else 38
        sheen=kg*wear+4*p+9*scar
        rgb=tuple(x*(1-fraction)+y*fraction+sheen for x,y in zip((r,g,b0),oxide))
        yield rgb,.63*grain+.119*oxid-.092*scar,91+71*oxid+18*c,206-118*oxid,0


if __name__=='__main__':
    art.MODELS=Path(__file__).parent
    maps('march_patina',finish(1280),1280)
