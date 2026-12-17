"""Limewash, blackened joinery and stained glass from the bellmaker's yard."""
from math import atan2, ceil, cos, floor, hypot, sin, tau
from pathlib import Path
from random import Random
import shutil

from workshop import art
from keep_houses import Joiner
from keep_joinery import FACINGS, WOOD
from keep_march_stone import Field, ease, install as install_stone
from keep_surface import maps, clouds


SWATCHES={
    'lime':'cfbf99','ochre':'b08254','cinnabar':'975448','grey':'89857a',
    'blue':'698189','oak':'674535','ash':'98694b','pitch':'423234',
    'boards':'79513a','door':'754434','slate':'444955','tiles':'754031',
    'ashlar':'877563','soot':'62514f','stone':'ad9984','amber':'ffae51',
    'moon':'74bac4','red':'ef511e','black':'221b24','ember':'ffbe52',
    'gold':'edb456','iron':'4c4645','lead':'828480','rust':'95432b',
    'ivory':'d8c8a9','bronze':'ac733e','verdigris':'528078','coal':'6e4733',
    'flue':'df5517','damask':'8c2530','malachite':'204750','engraved':'7f592e',
    'moonglass':'73bfd3','umber':'45302a','brass':'d39040','rush':'e8a952'}
TILES=tuple(SWATCHES)
GLASS=('amber','red','moon','black')
CLOTH=('damask','malachite')
LEADED=('moonglass','rush')
GRID=6
PITCH=224


def install(path):
    install_stone(path,'stone')
    for ext in ('','_normal','_finish'):
        filename='keep_ward_lacquer'+ext+'.png'
        shutil.copyfile(Path(__file__).with_name(filename),path/filename)


class Dyer(Joiner):
    """Keep cut timber parallel to the beam, and brick courses close to half a metre."""
    def __init__(self, lean=0, bow=0, shop=False):
        super().__init__(lean,bow)
        self.shop=shop
        self.sheet='keep_ward_lacquer'
        self.mesh=art.Mesh(self.sheet)

    def casing(self,centre,size,mat,*,ends=True):
        """Trim fixed against a wall. Ends of a fitted jamb are buried in the rails."""
        x,y,z=centre
        u,v,w=(q*.5 for q in size)
        a,b,c,d=x-u,x+u,y-v,y+v
        p,q=z-w,z+w
        self.face([(a,c,q),(b,c,q),(b,d,q),(a,d,q)],mat)
        self.face([(a,c,p),(a,c,q),(a,d,q),(a,d,p)],mat)
        self.face([(b,c,q),(b,c,p),(b,d,p),(b,d,q)],mat)
        if ends:
            self.face([(a,c,p),(b,c,p),(b,c,q),(a,c,q)],mat)
            self.face([(a,d,q),(b,d,q),(b,d,p),(a,d,p)],mat)

    def face(self,points,mat='stone',flip=False,normals=None,uvs=None):
        mat={'shadow':'soot','moss':'ashlar'}.get(mat,mat)
        col,row=TILES.index(mat)%GRID,TILES.index(mat)//GRID
        def bend(p):
            x,y,z=art.add(self.offset,art.yaw(self.turn,p))
            high=max(0,y-3.1)
            # At street level the sill and the ironmongery stop inside the curb.
            if self.shop and z>0:
                z*=.72+.28*ease((y-3.13)/.89)
            return x+high*self.lean,y,z+high*self.bow
        def emit(pts,uv):
            coords=[((col+.036+.928*(1-u if flip else u))/GRID,(row+.036+.928*v)/GRID)
                    for u,v in uv]
            self.mesh.face([bend(p) for p in pts],uv=coords,
                           normals=[art.yaw(self.turn,p) for p in normals] if normals else None)

        uv=uvs or [(0,1),(1,1),(1,0),(0,0)]
        if uvs is None and mat not in GLASS+LEADED+CLOTH+FACINGS+('ember','slate','tiles','engraved'):
            p=points[0]
            u=hypot(*art.sub(points[1],p))
            v=hypot(*art.sub(points[-1],p))
            # Tile full-size walls only. A narrow edge of coping takes one fitted piece.
            if mat in ('ashlar','soot') and len(points)==4 and min(u,v)>1.21:
                nx,ny=ceil(u/4.55),ceil(v/3.29)
                if nx*ny>1:
                    def corner(i,j):
                        a,b=i/nx,j/ny
                        return tuple(((1-a)*l+a*r)*(1-b)+((1-a)*s+a*t)*b
                                     for l,r,t,s in zip(*points))
                    for i in range(nx):
                        for j in range(ny):
                            emit([corner(i,j),corner(i+1,j),corner(i+1,j+1),corner(i,j+1)],uv)
                    return
            if mat in WOOD and v>u:
                uv=[(b,a) for a,b in uv]
                u,v=v,u
            su=min(1,u/max(.79,v))
            sv=min(1,v/max(.74,u))
            if mat in WOOD:
                sv=min(1,v/.614)
                su=min(1,u/.913)
            elif mat in ('soot','ashlar'):
                su,sv=min(1,u/3.477),min(1,v/2.865)
            du=(1-su)*(.5+.43*sin(14*p[0]+37*p[1]))
            dv=(1-sv)*(.5+.43*cos(28*p[1]+13*p[2]))
            uv=[(a*su+du,b*sv+dv) for a,b in uv]
        emit(points,uv)


def quarries(u,v,mat):
    """Stained diamonds with a four-petalled seal, amber bosses and broken leads."""
    x,y=u-.5,(v-.51)*1.681
    r,a=hypot(x,y),atan2(y,x)
    petal=.222+.039*cos(a*4)
    h,k=4*x+3.41*y,4*x-3.41*y
    pick=sin(floor(h)*21.317+floor(k)*71.191)
    boss=(pick>.85 or abs(x)>.376)
    paint=('ffce76' if boss else SWATCHES[mat])
    line=min(h%1,1-h%1,k%1,1-k%1)*.201
    lead=min(abs(r-.314),abs(r-.281),abs(r-petal),abs(abs(x)-.386),
             abs(abs(x)-.405),abs(abs(x)-.325))
    if r<.315:
        paint='b43b1e' if mat!='red' else 'af531a'
        if r>petal:
            paint='fbd578' if r>.281 else '692428'
            if r>.281:
                lead=min(lead,r*abs(sin(a*16))*.064)
        if r<=petal:
            paint='b44b20' if mat!='moon' else '366877'
            if r<.131:
                paint='ffc457'
            lead=min(lead,abs(r-.131),abs(r-.081),r*abs(sin(a*4))*.338 if r>.109 else .09)
            if r<.066:
                paint='fbe298'
    else:
        lead=min(lead,line)
    if mat=='black':
        paint='342529' if boss else '1c1c24'
    elif .333<abs(x)<.384:
        paint='77b8b8' if mat=='amber' else 'f3ac52'
    return bytes.fromhex(paint),ease((lead-.004)*153),pick


def wheel(u,v):
    """Embroidered spokes and beaten edge of the foundry guild badge."""
    x,y=u-.5,(v-.467)*1.58
    a=atan2(y,x)
    r=hypot(x,y)
    q=abs(x)+abs(y)
    stitch=min(abs(r-.29),abs(r-.321),abs(r-.116),abs(q-.493))
    if .126<r<.286:
        stitch=min(stitch,abs(sin(a*6))*r/5)
    if r<.062 or .218<r<.273 and cos(12*a)<-.801:
        stitch=0
    if .447<r<.539 and cos(8*a)<-.7:
        stitch=min(stitch,abs(q-.634))
    stitch=min(stitch,abs(abs(x)-.394),abs(abs(x)-.429),abs(v-.073),abs(v-.931))
    return ease((.016-stitch)*107)


def pixels(n):
    rng=Random(31652)
    width=n*GRID
    bases={k:bytes.fromhex(v) for k,v in SWATCHES.items()}
    runoff=Field(rng,37,8)
    thread=Field(rng,9,92)
    pit=Field(rng,117,131)
    for i,(a,b,c,d) in enumerate(zip(*(clouds(rng,width,GRID*j) for j in (3,9,26,71)))):
        x,y=i%width,i//width
        u,v=((x%n)+.5)/n,((y%n)+.5)/n
        mat=TILES[x//n+GRID*(y//n)]
        grain=rng.uniform(-1,1)
        edge=min(u,v,1-u,1-v)
        shadow=1-ease((edge-.029)*8.1)
        rain=runoff(u+.009*b+.002*c,v)
        wear=.48*a+.31*b+.223*c+.176*d
        wet=ease(.66*wear+.54*rain+.342)
        salt=ease(1.7*(rain*.581+b*.422+d*.183+grain*.16-.354))
        pore=ease((pit(u+.003*b,v)-.49+.21*grain)*4.7)
        tint=18*a+14*b+15*c+12*d+8*grain-28*wet-15*pore+22*salt
        r,g,z=bases[mat]
        rough=171-78*wet+16*grain+23*salt
        h=.31*b+.19*c+.12*d+.058*grain-.177*pore
        metal=mask=0
        if mat in FACINGS:
            # Thin islands of lime expose the darker, thinly laid brick below.
            tint-=49*shadow+26*ease(.726-v*3.1+rain+.38*c)
            scar=ease((wear+.39*d+.2*grain+.5*shadow-.496)*6)
            if scar:
                row=13.7*v+.084*c+.043*d
                col=u*6.54+.5*floor(row)+.044*c
                joint=1-ease(14*min(row%1,1-row%1,(col%1)*1.84,(1-col%1)*1.84))
                q=96+16*cos(floor(row)*11+floor(col)*35)+18*joint
                r,g,z=(a+scar*(t-a) for a,t in zip((r,g,z),(q,q*.67,q*.51)))
                h-=scar*(.87+.66*joint)
            fault=abs(u-.657-.093*sin(v*8.112)-.027*c-.011*d)
            crack=ease((.008-fault)*139)*ease((v-.329)*3)
            tint-=51*crack
            h-=.824*crack
        elif mat in WOOD:
            xk,yk=(u-.394)*11,(v-.617)*17
            knot=hypot(xk,yk)
            ring=y*.52+a*2.7+.83*b+.26*c+2.17*cos(13*u+1.4*a)
            ray=sin(ring+1.1*cos(ring*.47)+10*yk/(knot*knot+1.2))
            grain2=thread(u,v+.013*ray+.067*a)
            knotline=ease((1.112-knot)*1.42)
            tint+=13*ray+6*sin(3*ring)+17*grain2-(28+21*cos(14*knot))*knotline
            h=h*.66+.071*ray+.092*grain2-knotline*.32
            if mat in ('door','boards'):
                seam=6*v+.014*c
                line=1-ease(min(seam%1,1-seam%1)*16)
                tint+=13*sin(floor(seam)*53)-68*line
                h-=line*.97
            rough-=17
        elif mat in ('slate','tiles'):
            row=9*v+.038*d
            col=u*6+.5*floor(row)+.034*c
            hem=row-.141*(2*(col%1)-1)**2
            lip=min(hem%1,1-hem%1,col%1,1-col%1)
            face=ease(lip*17)
            tint=tint*.62+16*sin(41*floor(row)+.73*floor(col))-43*(1-face)
            h=h*.62+1.061*face+.879*(hem%1)
            rough=93+c*12+d*13
            metal=23
        elif mat in ('ashlar','soot','umber'):
            row=7.519*v+.069*c+.043*d
            col=4.648*u+.036*c+.047*d+.44*floor(row)+.121*cos(6*v+u*13.9)
            x0,y0=min(col%1,1-col%1)*1.56,min(row%1,1-row%1)
            cut=min(x0,y0,x0+y0-.056-.043*grain)
            block=ease((cut-.009)*10)
            h+=block*1.14
            tint+=13*sin(floor(row)*13+floor(col)*57)-45*(1-block)
        elif mat in LEADED:
            # Household panes are cut from less costly, cloudy glass.
            # Narrow repairs of plain amber interrupt the patterned lights.
            u0=4.18*u+5.253*v
            v0=4.18*u-5.253*v
            clear=ease((min(u0%1,1-u0%1,v0%1,1-v0%1)-.027)*23)
            mixed=sin(floor(u0)*12.81+floor(v0)*5.713)
            if mixed<-.878:
                r,g,z=(189,193,143) if mat=='moonglass' else (161,91,67)
            if v>.619 and sin(42*u+3*a)>-.143 and mixed<-.561:
                clear*=.27
            shade=.107+.893*clear*max(.093,.839+.227*b+.211*c+.126*d+.231*mixed-.416*shadow)
            r,g,z=(k*shade for k in (r,g,z))
            h=h*.32+.638*(1-clear)+mixed*.19
            tint*=.146
            rough=69+23*c+41*(1-clear)
            mask=clear*(121 if mat=='moonglass' else 139)
        elif mat in GLASS:
            (r,g,z),glass,quarry=quarries(u,v,mat)
            fade=.086+.914*glass*max(.087,.812+.321*b+.22*c+.157*d+.19*quarry-.467*shadow)
            r,g,z=(q*fade for q in (r,g,z))
            h=h*.27+.893*(1-glass)+quarry*.19
            mask=0 if mat=='black' else (128 if mat=='moon' else 153)*glass
            tint*=.173
            rough=54+19*c+45*(1-glass)
        elif mat in ('ember','coal','flue'):
            p=3.68*v+.26*b+.094*c
            q=u*6+.55*floor(p)+.212*a+.116*d
            groove=min(p%1,1-p%1,q%1,1-q%1)
            spark=1-ease(6*groove)
            heat=ease(1.21*wear+.431*d+.21*grain+.351+.52*spark)
            if mat=='coal':
                heat*=heat
            elif mat=='ember':
                heat=.494+.535*heat
            r,g,z=61+275*heat,24+177*heat**1.6,18+66*heat*heat
            h-=spark*.443
            mask=heat*249
            rough=153+18*b
        elif mat in CLOTH:
            threadline=sin(u*694+.8*b)*sin(v*602+.6*c)
            stitch=wheel(u,v)
            h+=threadline*.06+stitch*.396
            tint+=11*threadline-18*shadow+7*sin(64*u+.843*a)
            r,g,z=(a+stitch*(t-a) for a,t in zip((r,g,z),(218,163,74)))
            rough=171+21*c-68*stitch
            metal=38*stitch
        elif mat not in ('stone','ivory'):
            verdant=mat in ('bronze','brass','gold','lead','verdigris','engraved')
            rust=ease(.711*rain+.421*wear+.356*c+.297*d+.14*grain+.022)
            if mat=='gold':
                rust*=.41
            r,g,z=(a+rust*(t-a) for a,t in zip((r,g,z),(51,98,88) if verdant else (153,73,39)))
            rough=83+78*rust+19*d-24*wet
            metal=186-112*rust
            h*=.404
            tint*=.73
            if mat=='engraved':
                # Twisted leaf band runs round the lip of the bell.
                leaf=.2*cos(u*tau)
                cut=min(abs(abs(v-.5)-.327),abs(abs(v-.5)-.236),
                        abs(abs(v-.5)-abs(leaf)))
                raised=ease((.046-cut)*31)
                tint+=52*raised
                h+=.729*raised
        yield (r+tint,g+tint,z+tint),h,rough,metal,mask


if __name__=='__main__':
    art.MODELS=Path(__file__).parent
    maps('ward_lacquer',pixels(PITCH),GRID*PITCH)
