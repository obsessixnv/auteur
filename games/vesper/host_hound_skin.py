"""Burial ivory, wet guard hairs and harness leather of the hunting hound.

The charts are laid out in 128-pixel cells. Crown and chest have their own
unwraps, with creases baked beneath the eye arches and the ribs. Running
this module offline repaints the three stock PNGs used by the game builder.
"""
from math import cos, exp, sin, sqrt, tau
from pathlib import Path
from random import Random
import shutil

from host_loom import SUFFIX, crackle
from pilgrim_paint import byte
from pilgrim_weave import MARGIN, noise, engraving
from cantor_art import art

HERE=Path(__file__).resolve().parent
NAME="host_hunt"
CELL=128
SIZE=12*CELL

# Location and size, dry colour, roughness, metalness and light.
DYES={
    "crown":((0,0,5,4),"ede1c5",141,3,0),
    "pelt":((5,0,4,4),"3e3840",147,2,0),
    "bone":((9,0,3,4),"bda98b",155,3,0),
    "chest":((0,4,5,4),"392930",147,3,0),
    "sinew":((5,4,4,4),"533038",121,1,0),
    "ivory":((9,4,3,4),"e0d1b3",137,2,0),
    "leather":((0,8,3,2),"482a27",133,3,0),
    "seal":((3,8,3,2),"751923",111,9,0),
    "brass":((6,8,2,2),"9b7042",112,192,0),
    "gold":((8,8,2,2),"d4a961",98,188,0),
    "iron":((10,8,2,2),"514a49",126,163,0),
    "horn":((0,10,2,2),"4a3b36",106,1,0),
    "gum":((2,10,2,2),"3a151e",75,1,0),
    "tendon":((4,10,2,2),"956c52",127,1,0),
    "coal":((6,10,2,2),"211b23",152,1,0),
    "ash":((8,10,2,2),"625655",160,2,0),
    "jet":((10,10,1,1),"09070e",112,0,0),
    "edge":((11,10,1,1),"efd28c",76,196,0),
    "ember":((10,11,1,1),"ff5929",92,15,176),
    "fire":((11,11,1,1),"fff4da",63,14,252)
}


def uv(name,u,v):
    """Subdivide the bone palette so chips do not repeat on every rib."""
    if isinstance(name,tuple):
        name,x0,y0,w,h=name
        u,v=x0+w*u,y0+h*v
    (x,y,w,h),*_=DYES[name]
    return ((x*CELL+MARGIN+u*(CELL*w-2*MARGIN))/SIZE,
            (y*CELL+MARGIN+v*(CELL*h-2*MARGIN))/SIZE)


def hairs(w,h,rng,pale):
    """Overlapping locks. Each root grows several curved, tapered hairs."""
    field=[[0.0]*w for _ in range(h)]
    for k in range(w*h//68):
        x=rng.uniform(-7,w+7)
        y=rng.uniform(-18,h+18)
        slope=.27*sin(.047*x+.016*y)+.16*cos(.056*y+.036*x)
        bend=rng.uniform(-.31,.31)
        tuft=rng.uniform(-.8,1.04)
        length=rng.randrange(9,43)
        for j in range(5):
            n=int(length*rng.uniform(.68,1.18))
            lean=slope+rng.uniform(-.153,.153)
            root=x+rng.uniform(-3.9,3.9)
            base=int(y+rng.uniform(-4,4))
            strength=tuft+rng.uniform(-.61,.64)
            if pale and j==1:
                strength+=.52
            for i in range(n):
                b=base+i
                if not 0<=b<h:
                    continue
                t=i/n
                centre=root+i*(lean+bend*t)
                a=int(centre)
                if 0<=a<w-1:
                    tip=(1-t*t)*(.32+.68*min(1,6*t))*strength
                    f=centre-a
                    field[b][a]+=tip*(1-f)
                    field[b][a+1]+=tip*f
    return field


def bake(directory):
    rng=Random(170986)
    color,relief,finish=[bytearray(SIZE*SIZE*3)for _ in range(3)]
    for name,(bounds,tone,rough,metal,glow) in DYES.items():
        xo,yo,w,h=(v*CELL for v in bounds)
        dye=bytes.fromhex(tone)
        ivory=name in ("bone","ivory","crown")
        fur=name in ("pelt","ash","chest")
        hard=metal>90
        leather=name in ("leather","seal")
        scratch=engraving(rng,w,h,hard) if hard or leather else []
        crack=crackle(w,h,rng,name=="crown") if ivory else []
        coat=hairs(w,h,rng,name=="ash") if fur else []
        heights=[]
        layers=zip(*(noise(w,h,k,rng)for k in (3,7,17,45,103)))
        for j,(cloud,dirt,speck,tooth,nap) in enumerate(layers):
            v=(j-MARGIN)/(h-2*MARGIN)
            row=[]
            for i in range(w):
                u=(i-MARGIN)/(w-2*MARGIN)
                a,b,c,d,e=cloud[i],dirt[i],speck[i],tooth[i],nap[i]
                fuzz=rng.random()-.5
                uneven=.39*a+.28*b+.18*c+.097*d+.06*e
                lip=max(0,1-26*min(u,1-u,v,1-v))
                r=rough
                m=metal
                value=1+.184*uneven+.047*fuzz
                height=.098*c+.103*d+.091*e
                pigment=dye
                warmth=0
                if ivory:
                    x=abs(u-.5)
                    line=crack[j][i]
                    pit=max(0,-.619-.532*e-.312*d+.529*fuzz-.1*b)
                    pore=sin(.186*i+2.72*b+.513*c+.815*a+.31*d)
                    grain=sin(.413*i+1.274*pore+2.81*b+.41*c)
                    fleck=max(0,-.671-.32*e-.31*d+.76*fuzz)
                    stain=max(0,-.027-.58*a+.24*d-.34*b)
                    stain+=.121*max(0,1-3.72*abs(pore))
                    if name=="crown":
                        # The bridge is pale where a hand has polished it.
                        # Dust settles inside the temples and alveoli.
                        orbit=exp(-((x-.218)/.054)**2-((v-.441)/.114)**2)
                        base=max(0,x-.228)*2.14
                        nose=max(0,v-.817)*1.59
                        offset=u-.5+.0024*c+.0013*d+.0011*e
                        fissure=max(0,1-abs(offset)*535) if .093<v<.641 else 0
                        brow=exp(-((x-.031)/.02)**2-((v-.58)/.298)**2)
                        stain=stain*.596+.899*orbit+base+nose-.031*brow
                        line=max(line,.761*fissure)
                        value*=1+.083*brow
                        warmth+=.061*nose+.013*orbit
                        r-=26*brow
                    else:
                        # Porous rough ends give way to a compact shaft.
                        end=max(0,1-9*min(v,1-v))
                        stain+=.397*end+.089*lip
                        line*=.746
                        pit+=fleck+.137*end
                    r+=52*stain+97*pit+71*line+14*e+16*fleck
                    height+=.133*fuzz-.897*pit-1.42*line+.071*pore-.24*stain+.047*grain
                    warmth+=.136*stain+.151*line
                    value*=max(.11,1-.634*stain-.968*line-.483*pit+.051*e+.034*grain-.516*fleck)
                elif fur:
                    fibre=max(-1.5,min(2.2,coat[j][i]))
                    strand=sin(i*1.382-.082*j+1.717*b+2.4*a+.436*c)
                    flow=sin(i*.144+.031*j+.559*c+2.171*b+.331*d)
                    wet=max(0,min(1,.273-.731*uneven+.117*flow+.114*c))
                    dust=max(0,.69*c+.48*d+.21*fuzz+.34*b-.581)
                    height+=.419*fibre+.172*strand+.089*flow+.137*fuzz
                    value*=max(.123,1+.391*fibre+.138*strand+.218*flow+.269*dust+
                               .241*b-.284*wet+.164*e)
                    warmth=.069*fibre+.046*b+.147*dust
                    r+=13*e+12*d-46*wet+21*dust+13*fibre
                    if name=="chest":
                        # Compression folds and occlusion under ten rib pairs.
                        x=abs(u-.5)
                        rib=cos((1-v-.169-.151*x)*tau*15.3+1.04*x*x+.48*b+.26*c)
                        narrow=max(0,rib)**3
                        value*=1-.284*narrow-.361*x
                        height+=.301*rib
                elif hard:
                    dent=scratch[j][i]
                    rust=max(0,-.082-.342*a-.542*b-.29*c-.172*e)
                    pit=max(0,-.348-.59*d-.332*e+.321*fuzz)
                    value*=max(.139,1+.38*dent-.413*rust+.116*c+.166*lip-.71*pit)
                    r+=.81*rough*rust+95*pit+16*d-42*dent
                    m-=122*rust+115*pit+17*e
                    height+=.169*fuzz+.095*b-.771*dent-1.14*pit-.283*rust
                    if rust>.442 and name!="edge":
                        pigment=(67,82,73) if name!="iron" else (87,51,32)
                elif leather:
                    dent=scratch[j][i]
                    grain=sin(i*.6+.56*j+.71*c)*cos(j*.712+.51*b)
                    worn=.576*uneven+.36*d+.242*e+.331*lip
                    height+=.381*grain+.244*fuzz-.821*dent
                    value*=max(.197,1+.14*grain+.181*d+.357*dent)
                    r+=24*d-42*dent
                    # A shallow running punch on the oxblood collar.
                    if name=="seal":
                        t=abs(2*v-1)
                        knot=abs((u*16)%1-.5)*2
                        edge=min(abs(t-.827),abs(t-.697))
                        arch=min(abs(t-.59*cos(1.67*knot)),abs(t-.47*sin(1.8*knot)))
                        if min(edge,arch)<.046:
                            value*=.468
                            height-=.971
                            if min(edge,arch)<.021 and worn>-.14:
                                pigment=(204,161,96)
                                m=86
                                value*=1.87
                    if worn>.482:
                        pigment=(121,81,48)
                        height-=.412
                        r+=31
                elif not glow:
                    strand=sin(i*1.631+.082*j+1.116*b+2.127*a+1.127*c+.31*d)
                    band=sin(i*.183+.019*j+2.281*a+1.83*b+.781*c)
                    fibre=max(0,strand+.11*band)**4
                    strength=.197 if name in ("sinew","tendon","horn")else .104
                    wet=max(0,.281-.794*uneven+.139*c)
                    height+=.192*fuzz+.161*strand+strength*fibre+.126*band
                    value*=max(.139,1+strength*(fibre+.72*band)+.171*d-.237*wet)
                    warmth=.086*band
                    r+=18*d-32*wet
                    if name=="horn":
                        stripe=max(0,sin(j*.437+.712*b+.81*c))**6
                        value*=1+.188*stripe
                        height-=.271*stripe
                at=3*((yo+j)*SIZE+xo+i)
                color[at]=byte(pigment[0]*value*(1+warmth))
                color[at+1]=byte(pigment[1]*value)
                color[at+2]=byte(pigment[2]*value*(1-warmth))
                finish[at]=glow
                finish[at+1]=byte(r)&254
                finish[at+2]=byte(m)&254
                row.append(height)
            heights.append(row)

        # Convert the same fibres, chips and pits into a tangent-space normal.
        for j,row in enumerate(heights):
            low=heights[max(0,j-1)]
            high=heights[min(h-1,j+1)]
            for i in range(w):
                dx=.418*(row[max(0,i-1)]-row[min(w-1,i+1)])
                dy=.418*(high[i]-low[i])
                strength=127/sqrt(1+dx*dx+dy*dy)
                at=3*((yo+j)*SIZE+xo+i)
                relief[at]=byte(128+strength*dx)&254
                relief[at+1]=byte(128+strength*dy)&254
                relief[at+2]=byte(128+strength)&254
    previous=art.MODELS
    art.MODELS=Path(directory)
    try:
        for suffix,pixels in zip(SUFFIX,(color,relief,finish)):
            row=SIZE*3
            art.png(NAME+suffix,SIZE,SIZE,[pixels[i:i+row]for i in range(0,len(pixels),row)])
    finally:
        art.MODELS=previous


def paint():
    files=[HERE/(NAME+s+".png")for s in SUFFIX]
    if all(p.is_file() for p in files):
        for p in files:
            shutil.copyfile(p,art.MODELS/p.name)
    else:
        bake(art.MODELS)


if __name__=="__main__":
    bake(HERE)
