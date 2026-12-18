"""Generate the costume atlas in linear height, roughness and metalness.

Repeated woven bands use the same inset as the UV tool. Metallic trims and
embroidery share a contour, with independent thread and corrosion responses.
"""
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from .geometry import TILES

TAU=math.tau

def clamp(x):
    return np.clip(x,0.,1.)

def smoothstep(a,b,x):
    t=clamp((x-a)/(b-a))
    return t*t*(3.-2.*t)

def paint(a,b,t):
    return np.asarray(a)*(1.-t[...,None])+np.asarray(b)*t[...,None]

def darken(c,t):
    return np.asarray(c)*t[...,None]

def field(rng,u,v,w,h):
    # A toroidal lattice so that the facing and back seam meet.
    z=rng.uniform(-1.,1.,size=(h,w)).astype(np.float32)
    s,t=u*w,v*h
    x,y=np.floor(s).astype(np.int32),np.floor(t).astype(np.int32)
    a,b=smoothstep(0.,1.,s-x),smoothstep(0.,1.,t-y)
    return ((1.-b)*((1.-a)*z[y%h,x%w]+a*z[y%h,(x+1)%w])+
            b*((1.-a)*z[(y+1)%h,x%w]+a*z[(y+1)%h,(x+1)%w]))

def abrasion(n,rng,amount):
    # Fine cuts in three families, some with a deep score and bright lip.
    sheet=Image.new('L',(n,n))
    draw=ImageDraw.Draw(sheet)
    for count, direction, length in [(amount,.62,.22),(amount//2,-.53,.39),(amount*2,2.1,.035)]:
        for i in range(count):
            angle=direction+rng.normal()*.38
            x,y=rng.uniform(-.1*n,1.1*n,size=2)
            d=n*length*rng.exponential()*.5
            draw.line([(x,y),(x+d*math.cos(angle),y+d*math.sin(angle))],fill=int(rng.uniform(45,235)))
    return np.asarray(sheet.filter(ImageFilter.GaussianBlur(.46)),dtype=np.float32)/255.

def jacquard(u,v):
    # The tidal mark, a pair of opposed scallops and a broken ring.
    x,y=(u*12+.5)%1-.5, (v-.5)*.8
    scallop=.21*np.sin(x*TAU)
    interlace=(np.abs(np.abs(y)-np.abs(scallop)))
    medallion=np.abs(np.hypot((np.abs(x)-.245)*.93,y)-.118)
    broken=np.logical_or(y<.075,abs(abs(x)-.245)>.074)
    bead=np.hypot(np.abs(x)-.25,y)
    top=np.abs(np.abs(y)-.32)
    bars=np.minimum(abs(top-.025),top)
    fleur=np.abs((np.abs(x)-.25)*.66)+np.abs(y)
    d=np.minimum.reduce([interlace-.016,medallion-.019+.1*(1.-broken),
                        bars-.008,bead-.031,np.abs(fleur-.053)-.003])
    return 1.-smoothstep(-.009,.008,d)

def make_tile(name,n):
    rng=np.random.default_rng(1284+TILES.index(name))
    t=(np.arange(n,dtype=np.float32)+.5)/n
    u,v=np.meshgrid((t-.025)/.95,(t-.025)/.95)
    def noise(k,z=None):return field(rng,u,v,k,z or k)
    wide=noise(5)
    patch=noise(12)
    vein=noise(39)
    grain=noise(94)
    dust=noise(180)
    fleck=rng.normal(size=(n,n)).astype(np.float32)
    fog=.48*wide+.35*patch+.27*vein+.17*grain+.07*dust
    rim=1.-smoothstep(-.01,.16,np.minimum(v,1.-v)+.03*fog)
    scratch=abrasion(n,rng,190)
    crack=clamp(.65*vein+.28*patch+.38*grain+.23*dust+.18*fleck)
    lume=np.zeros_like(fog)
    coarse=np.sin(32.*TAU*u+patch*1.6+vein)
    if name in ('iron','silver','brass','bronze'):
        base,oxidised,fresh,rough,metal={
            'iron':((73,85,91),(37,44,43),(141,150,155),.40,.77),
            'silver':((144,154,158),(39,44,47),(208,211,198),.339,.819),
            'brass':((164,118,66),(32,76,71),(221,184,111),.351,.792),
            'bronze':((102,69,46),(37,77,74),(163,116,69),.438,.749)
        }[name]
        salt=smoothstep(.32,.68,fog*.75+crack*.62+.25*patch-.13*rim)
        stain=smoothstep(.39,.83,crack*.76+.36*patch+.23*wide)
        hair=noise(8,185)
        wear=clamp(rim*.35+.61*scratch+.6*smoothstep(.3,.7,-fog+.15*dust))
        c=paint(base,oxidised,salt*.849)
        c=paint(c,fresh,wear)
        c=darken(c,1.+.15*fog+.108*grain+.07*fleck-.59*stain+.04*hair)
        h=.95*salt-.81*stain+.21*vein+.22*grain+.13*dust+.052*fleck-.71*scratch+.06*hair
        rough=rough+.32*salt+.21*stain+.08*fog+.04*grain-.15*wear+.04*fleck
        metal=metal-.32*salt-.24*stain+.07*wear
    elif name in ('leather','soot'):
        wax=name=='leather'
        dye=(73,45,34) if wax else (37,34,32)
        rubbed=(133,85,58) if wax else (71,66,59)
        patches=abs(vein*.71+grain*.32+dust*.21+.047*fleck)
        crease=1.-smoothstep(.0,.08,patches)
        polish=clamp((.36 if wax else .18)*rim+.16*abs(wide)+.56*scratch+.15*dust+.21*grain)
        c=paint(dye,rubbed,polish)
        c=darken(c,1.+.26*fog+.20*vein+.145*grain+.08*fleck-.31*crease)
        h=.51*patches+.41*grain+.20*dust+.08*fleck-.18*crease-.17*scratch
        rough=.54+.17*fog+.19*crease+.10*grain-.18*polish
        metal=.06+.06*polish
    elif name in ('red','wool','teal','pall','trim','frieze'):
        # Bias-woven yarn has broad scuffed fibres and a finer normal field.
        dye,fray={
            'red':((119,13,28),(186,47,37)), 'wool':((37,44,51),(84,91,93)),
            'teal':((40,72,76),(86,118,116)), 'pall':((183,178,151),(225,215,188)),
            'trim':((101,13,22),(182,41,34)), 'frieze':((53,47,43),(96,78,58))
        }[name]
        count=n/5.65
        warp=np.sin(count*TAU*u+.55*vein+.28*grain)
        weft=np.sin(count*TAU*v+.65*vein-.28*grain)
        yarn=np.sin(count*.62*TAU*(u+v)+.62*patch+.15*grain)
        thread=warp*(.72+.48*yarn)+weft*(.72-.48*yarn)
        rub=smoothstep(.01,.61,rim*.38+.45*grain+.34*patch+.39*wide+.12*fleck)
        c=paint(dye,fray,rub*.61)
        c=darken(c,1.+.22*fog+.12*vein+.07*yarn+.075*thread+.07*fleck)
        h=.109*thread+.069*yarn+.31*vein+.18*grain+.06*fleck
        rough=.75+.085*fog+.07*thread-.12*rub
        metal=.01+.02*rub
        if name=='red':
            c=paint(dye,fray,rub*.53)
            c=darken(c,1.+.139*fog+.065*vein+.065*yarn+.071*thread+.049*fleck)
            rough=.629+.053*fog+.068*thread-.094*rub
        if name in ('trim','frieze'):
            # A narrow printed band keeps the pauldrons' horizontal grain
            # when the long circumference narrows to a few pixels on screen.
            chart=(v-.179)/.821 if name=='frieze' else (v-.366)/.628
            shape=jacquard(u,chart)
            if name=='frieze':
                y=(v-.075)/.112
                x=(u*12+.5)%1-.5
                outline=np.abs(np.abs(x)*.809+np.abs(y)-.318)
                ray=1.-smoothstep(.043,.061,outline)
                stud=1.-smoothstep(.044,.075,np.hypot(x,y))
                rim=1.-smoothstep(.019,.046,np.abs(np.abs(y)-.412))
                crest=clamp(ray+stud+rim)
                shape=np.where(v<.16,crest,shape)
            gold=shape*clamp(.95+.22*grain+.19*vein+.16*fleck)
            raised=(203,150,76) if name=='frieze' else (228,169,102)
            c=paint(c,darken(raised,1.+.22*fog+.08*thread+.06*fleck),gold)
            h+=gold*(1.15+.12*thread)
            rough-=.29*gold
            metal+=gold*(.72 if name=='frieze' else .51)
            if name=='trim':
                region=(v<.343).astype(np.float32)
                long=noise(93,5)
                mass=noise(13,4)
                fibre=.63*long+.37*mass+.25*np.sin(TAU*(u*31+.21*mass))
                ivory=paint((91,76,62),(244,229,199),clamp(.587+.516*fibre+.166*v-.182*patch))
                c=paint(c,ivory,region)
                h=h*(1-region)+(.36*fibre+.13*grain+.03*dust)*region
                metal=metal*(1-region)+(.134+.133*mass)*region
                rough=rough*(1-region)+(.455+.062*mass+.13*fibre)*region
    elif name=='mail':
        band=(u*39+.5)%1-.5
        row=(v*33+.5)%1-.5
        h0=0.; ringlight=0.
        for j in range(2):
            x=(band+.5+.5*j)%1-.5
            y=(row+.5+.5*j)%1-.5
            d=np.abs(np.hypot(x-.23*y,y*1.28)-.365)
            ring=np.sqrt(clamp(1.-(d/.092)**2))
            delta=ring*(2.+.61*y+.34*j)
            h0=np.maximum(h0,delta)
            ringlight=np.maximum(ringlight,ring*(.86+.25*y+.31*x))
        c=paint((26,29,30),(139,142,145),ringlight)
        c=darken(c,1.+.24*fog+.17*vein+.12*fleck)
        h=h0+.22*vein+.09*fleck+.16*grain
        metal=.54+ringlight*.29
        rough=.61-.28*ringlight+.14*fog
    elif name=='salt':
        marble=abs(np.sin((u-v*.45)*9.+patch+wide*3.+vein*.26))
        joint=1.-smoothstep(-.03,.12,marble)
        pit=smoothstep(.47,.86,crack)
        c=paint((194,183,158),(87,75,63),clamp(joint*.35+pit*.39+fog*.19))
        c=darken(c,1.+.09*fog+.04*grain+.03*fleck)
        h=.13*grain+.23*fog-.56*pit-.12*scratch-.11*joint
        metal=.08+.07*fog
        rough=.41+.28*pit+.13*fog
    elif name=='oak':
        strand=noise(133,7)
        grain0=np.sin((u+.014*patch+.003*grain)*43.*TAU+2.*strand)
        knot=smoothstep(.25,.91,strand*1.24+.61*grain0)
        c=paint((71,50,37),(137,102,75),knot)
        c=darken(c,1.+.26*fog+.18*vein+.06*fleck)
        h=.62*strand+.28*grain0+.41*grain+.11*fleck-.65*scratch
        metal=.04+.05*knot
        rough=.57+.13*knot+.1*grain
    else:
        d=np.hypot(u-.5,v-.5)
        band=smoothstep(-.55,.65,wide*.8+patch*.65+vein*.27)
        c=paint((39,123,136),(155,221,205),band)
        c=darken(c,1.+.13*fog+.08*grain+.07*coarse)
        h=.29*fog+.062*grain+.025*fleck
        rough=.17+.12*fog+.042*grain
        metal=.33+.24*band
        lume=clamp(.64+.37*band+.08*grain-.24*d)
        # Painted below the varnish, cool reflected sky above a low point
        # of fire. The domed surface carries the moving specular highlight.
        lens=smoothstep(.494,.506,u)
        gx,gy=(u-.762)/.238,1.-2.*v
        radius=np.hypot(gx,gy)
        horizon=.058-.152*gx**2+.023*patch+.011*vein
        wave=np.exp(-((gy-horizon)/.022)**2)
        band=smoothstep(-.4,.51,gy+.1*wide-.23*gx)
        deep=paint((10,26,34),(35,86,99),band)
        shade=clamp(.17+.5*band+.28*fog+.14*patch)
        deep=darken(deep,1.+.179*vein+.055*dust-.254*scratch)
        surf=clamp(.53+.33*wide+.41*patch+.13*grain+.04*fleck)
        arc=1.-smoothstep(.013,.054,np.abs(radius-.786))
        bevel=(.63+.37*surf)*arc*smoothstep(-.38,.49,gy-.28*gx)
        cloud=clamp(smoothstep(.24,.41,gy+.13*gx+.097*patch)*.36*surf)
        shine=np.exp(-((gx+.475)/.176)**2-((gy-.576)/.074)**2)
        arc2=1.-smoothstep(.005,.023,np.abs(np.hypot(gx+.113,gy-.117)-.523))
        deep=paint(deep,(111,162,165),clamp(.49*bevel+.69*cloud+.5*shine+.12*arc2))
        deep=darken(deep,1.-.63*smoothstep(.739,.97,radius))
        glow=np.exp(-((gx+.008)/.125)**2-((gy-.013)/.107)**2)
        core=np.exp(-(gx/.024)**2-((gy-.033)/.127)**2)
        point=clamp(.62*glow+.79*core+.49*wave*(1.-smoothstep(.06,.68,abs(gx))))
        deep=paint(deep,(249,178,78),point)
        c=paint(c,deep,lens)
        h=h*(1.-lens)+(.031*patch+.013*fog-.027*scratch)*lens
        rough=rough*(1.-lens)+(.151+.024*vein+.099*scratch)*lens
        metal=metal*(1.-lens)+(.41+.072*fog)*lens
        lume=lume*(1.-lens)+clamp(point+.1*wave+.023*cloud)*lens
        # The lower third of the cold glass block is red-hot forge slag.
        # It shares the mask channel with the pilot lights and the censer.
        zone=smoothstep(.668,.701,v)*(1.-lens)
        core=clamp(.65+.16*wide+.29*patch+.23*vein+.17*grain+.04*fleck)
        carbon=smoothstep(.41,.89,.69*crack+.29*wide-.18*patch)
        hot=paint((124,21,5),(248,91,16),core)
        c=paint(c,darken(hot,1.-.68*carbon),zone)
        h+=zone*(.21*grain-.73*carbon+.26*core)
        rough=rough*(1-zone)+(.39+.32*carbon)*zone
        metal=metal*(1-zone)+(.09+.33*carbon)*zone
        lume=lume*(1-zone)+zone*(.33+.67*core)*(1.-.77*carbon)
    # A tangent-space map. Texture V increases down the image.
    dv,du=np.gradient(h)
    normal=np.dstack((-du,-dv,np.ones_like(h)))
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    return [np.rint(a).clip(0,255).astype(np.uint8) for a in
            (c,(normal+1.)*127.5,np.dstack([lume,np.clip(rough,.12,.98),clamp(metal)])*255.)]

def bake(folder:Path,name='loom',n=512):
    maps=[Image.new('RGB',(4*n,4*n)) for _ in range(3)]
    folder.mkdir(exist_ok=True,parents=True)
    for i,mat in enumerate(TILES):
        for atlas,square in zip(maps,make_tile(mat,n)):
            atlas.paste(Image.fromarray(square),((i%4)*n,(i//4)*n))
    for atlas,map_name in zip(maps,('dye','stitch','wax')):
        atlas.save(folder/f'{name}_{map_name}.png',compress_level=2)

if __name__=='__main__':
    import sys
    bake(Path(sys.argv[1]))
