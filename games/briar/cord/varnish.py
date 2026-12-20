"""Gold caught in cloudy layers of resin. The veins split the hard skin."""

from array import array
from math import cos, hypot, sin, sqrt, tau
from pathlib import Path
from random import Random
from shutil import copyfile
from struct import unpack
import subprocess

from authoring.architecture.materials import png
from grove.carve import cubic


def field(rng,n,width,height):
    lattice=[[rng.uniform(-1,1) for _ in range(width)] for _ in range(height)]
    def samples(size):
        for i in range(n):
            j,f=divmod(i*size/n,1)
            yield int(j),f*f*(3-2*f)
    across=list(samples(width))
    for j,f in samples(height):
        low,high=lattice[j],lattice[(j+1)%height]
        row=[a+f*(b-a) for a,b in zip(low,high)]
        row.append(row[0])
        for i,t in across:
            yield row[i]+t*(row[i+1]-row[i])


def byte(value):
    return 0 if value<0 else 255 if value>255 else int(value+.5)


def unit(value):
    return min(1,max(0,value))


def inclusion(n):
    """A pressed cutting seen through half a metre of honey. Each bud
    and leaf has its own depth, with the older parts lost in the cloud."""
    layer=array('f',[0])*(n*n)
    def mark(a,b,r,s,strength,leaf=False):
        x,y=a
        u,v=b
        dx,dy=u-x,v-y
        run=hypot(dx,dy)
        edge=max(r,s)*1.6+.011
        for j in range(int(n*(min(y,v)-edge)),int(n*(max(y,v)+edge))+1):
            for i in range(int(n*(min(x,u)-edge)),int(n*(max(x,u)+edge))+1):
                p,q=(i+.5)/n-x,(j+.5)/n-y
                t=unit((p*dx+q*dy)/run**2)
                w=r+(s-r)*t
                if leaf:
                    c=(p*dy-q*dx)/run
                    profile=sin(t*tau*.5)**.852
                    centre=.28*r*profile*sin(4*t)
                    d=abs(c-centre)
                    veins=sin(43*t-4.1*d/r)
                    w=profile*(w+.0012*veins)
                    colour=.87+.076*veins-.33*unit(1-d*n*.61)
                else:
                    d=hypot(p-dx*t,q-dy*t)
                    colour=1
                hit=unit((w-d)*min(n*.81,219)+.46)
                index=j*n+i%n
                layer[index]=max(layer[index],strength*colour*(.777*hit+
                                 .223*unit((w+.012-d)*39)))
    stem=[(.804,.794),(.816,.689),(.856,.618),(.871,.564),
          (.851,.523),(.847,.473),(.877,.431),(.883,.378)]
    for j,(p,q) in enumerate(zip(stem,stem[1:])):
        prev,nxt=stem[max(0,j-1)],stem[min(len(stem)-1,j+2)]
        before=p
        for i in range(6):
            after=cubic(prev,p,q,nxt,(i+1)/6)
            radius=.0087-.001*(j+i/6)
            mark(before,after,radius,radius-.00017,.793+.096*sin(2*j))
            before=after
    for start,foot,tip,radius,tone in [
            (stem[1],(.791,.618),(.742,.567),.016,.711),
            (stem[2],(.912,.604),(.966,.624),.018,.649),
            (stem[3],(.814,.544),(.764,.457),.023,.861),
            (stem[4],(.913,.491),(.983,.419),.028,.831),
            (stem[5],(.831,.443),(.766,.373),.019,.847),
            (stem[6],(.906,.412),(.954,.351),.016,.712),
            (stem[7],(.875,.344),(.84,.262),.021,.739)]:
        halfway=(.537*start[0]+.463*foot[0],.46*start[1]+.54*foot[1]+.009)
        mark(start,halfway,.0038,.0027,tone)
        mark(halfway,foot,.0027,.0019,tone)
        mark(foot,tip,radius,.65*radius,tone,True)
    return layer


def resin(folder,n):
    rng=Random(88237)
    density=field(rng,n,7,6)
    pools=field(rng,n,12,17)
    rain=field(rng,n,74,13)
    fleck=field(rng,n,127,148)
    pits=field(rng,n,257,209)
    body=field(rng,n,3,4)
    height=array('f')
    pigment,finish,normals=bytearray(),bytearray(),bytearray()
    sprig=inclusion(n)
    for i,(a,b,c,d,e,g) in enumerate(zip(density,pools,rain,fleck,pits,body)):
        u,v=(i%n)/n,(i//n)/n
        ripple=sin(tau*(u+2*v+.29*a+.09*b+.032*c+.014*d))
        lamina=sin(9*ripple+.63*a+.52*b+.17*d)
        fracture=.48*(1+.87*lamina)-.06*a+.18*c+.089*d+.023*e
        edge=unit((.037-abs(fracture))*24)*unit(.51+a+.2*d)
        flow=.5+.31*g+.234*a+.139*b+.12*ripple+.083*lamina+.054*c+.079*d
        fossil=unit(6*(.47*e+.41*d+.19*a-.66))
        front=(.5+.5*cos(tau*(u-.865)))**4
        centre=(.5-.5*cos(tau*(v-.018)))**2
        core=front*centre
        fire=unit((flow-.65)*1.51+.77*core+.16*lamina)
        skin=unit(.53+.71*core+.27*a+.16*b+.19*ripple)
        depth=(1-.959*unit(1.47*sprig[i]))*skin
        glaze=unit(.28+.52*core+.49*flow+.21*lamina+.17*d)
        lustre=unit(.53+.45*ripple+.26*c+.34*a-.22*g)
        mottling=3*(rng.random()-.5)+14*d+5*e
        pigment.extend((byte(69+depth*(57+117*flow+42*fire+23*edge)-94*fossil+mottling),
                        byte(17+depth*(17+75*flow+94*fire+45*edge)-41*fossil+.63*mottling),
                        byte(11+depth*(18*flow+88*fire+23*edge)-26*fossil+.43*mottling)))
        height.append(.45+.051*a+.061*ripple+.039*c+.023*d-.011*e-.182*edge-.127*fossil)
        finish.extend((byte(glaze*(.61+.39*depth)*(242-119*fossil-122*edge)),
                       byte(81-39*lustre+44*fossil+20*b),0))
    for j in range(n):
        for i in range(n):
            x=(height[j*n+(i-1)%n]-height[j*n+(i+1)%n])*.0027*n
            y=(height[(j+1)%n*n+i]-height[(j-1)%n*n+i])*.0027*n
            k=127.5/sqrt(1+x*x+y*y)
            normals.extend((byte(127.5+x*k),byte(127.5+y*k),byte(127.5+k)))
    for name,pixels in [('albedo',pigment),('normal',normals),('finish',finish)]:
        (folder/f'resin-{name}.png').write_bytes(png(n,n,pixels))


def paint(yard):
    folder=yard.path
    scale='draft' if yard.draft else 'full'
    if 'resin' in yard.want:
        resin(folder,192 if yard.draft else 512)
    # Use the same finishes as the Mother. The glTF loader resolves the maps
    # beside each model. A separate studio bake can generate the same stock.
    grove=folder.parent/'grove'
    missing=[]
    for tile in sorted(yard.want-{'resin'}):
        size={'bark':2048,'lac':256,'leaf':512,'gilt':512,'autumn':512,'crimson':512,
              'mould':512,'straw':256,'honey':512}[tile]//(4 if yard.draft else 1)
        names=['albedo','finish','normal']+(['cavity'] if tile=='bark' else [])
        sources=[grove/f'{tile}-{suffix}.png' for suffix in names]
        if all(p.is_file() for p in sources):
            with sources[0].open('rb') as image:
                width,=unpack('>I',image.read(20)[16:20])
            if width==size:
                for src in sources:
                    copyfile(src,folder/src.name)
                continue
        missing.append(tile)
    if missing:
        source=Path(__file__).parents[1]/'grove'/'bast.mjs'
        subprocess.run(['node',source,folder,scale,*missing],check=True)
