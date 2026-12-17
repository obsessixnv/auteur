"""Worn material samples for the travelling clothes.

Run this module with the same import path as make.py to bake a new set of
maps beside it. The animated nightingale keeps the original enamel atlas.
"""
from math import cos, exp, floor, sin, tau, sqrt
from pathlib import Path
from random import Random
import shutil

from pilgrim_paint import art, DYES, byte

NAME = "pil_raiment"
SIZE = 1536
MARGIN = 6
SUFFIXES = ("", "-relief", "-finish")

# Lay full garment panels on the loom first. Narrow samples are for
# edging and metal fittings. The tile repeats are built into the mesh.
CHARTS = {
    "hood":(0,0,4,3), "mask":(4,0,3,3), "brocade":(7,0,4,3), "hem":(11,0,1,3),
    "garnet":(0,3,4,2), "blood":(4,3,4,2), "satin":(8,3,2,2), "figured":(10,3,2,2),
    "shoe":(0,5,2,2), "pants":(2,5,2,2), "damask":(4,5,2,2), "wine":(6,5,2,2),
    "glove":(8,5,2,2), "leather":(10,5,2,2), "scarf":(0,7,2,2), "silk":(2,7,4,1),
    "flock":(2,8,4,1), "hide":(6,7,2,2), "iron":(8,7,2,2), "lead":(10,7,2,2),
    "band":(0,9,1,3), "stitch":(1,9,1,3), "chain":(2,9,1,2)
}
FITTINGS = (
    "void","thread","ruby","piping","wrap","welt","sole","silver","chrome",
    "pewter","brass","gold","bronze","copper","opal","iris","glint","amber",
    "ember","gem","enamel","pitch","emboss"
)
for i,tile in enumerate(FITTINGS):
    CHARTS[tile]=((2,11,1,1) if i==0 else (3+(i-1)%9,9+(i-1)//9,1,1))


def uv(name,u,v):
    x,y,width,height=CHARTS[name]
    return ((x*128+MARGIN+u*(width*128-2*MARGIN))/SIZE,
            (y*128+MARGIN+(1-v)*(height*128-2*MARGIN))/SIZE)
# The colour of the dry surface, perceived roughness and conductivity.
CLOTH = {
    "pants": ("38323c", 185, 0), "flock": ("2c2630", 174, 0),
    "wine": ("411f28",152,0), "ruby":("711e2c",147,0),
    "garnet": ("332734",139,0),"blood": ("701c26",144,0),
    "scarf": ("9c2033",123,0), "silk": ("74172a",141,0),
    "piping": ("ad523e",147,0), "satin": ("4d1e2b",143,0),
    "figured": ("771c2e",145,0),
    "brocade": ("43202b",150,0), "damask": ("55212f",156,0),
    "band": ("302836",141,8), "hem": ("442632",144,9),
    "thread":("b59162",151,42)
}
HIDE = {
    "wrap": ("443334",146,0), "hide": ("352a2b",136,0),
    "shoe": ("332d32",123,0), "leather": ("453230",133,0),
    "welt": ("684837",137,0), "sole": ("241f22",179,0),
    "glove": ("30272b",127,0),
    "emboss": ("583a34",136,3), "stitch": ("492f2b",134,0),
    "hood": ("35262b",123,0)
}
METALS = {
    "lead": ("484550",121,181), "iron": ("524e53",100,201),
    "silver": ("b6b0a7",98,208), "chrome": ("d7cdb9",75,202),
    "pewter": ("888484",111,185), "brass": ("b9955d",95,194),
    "gold": ("e0b87d",82,201), "bronze": ("886441",107,184),
    "copper": ("a26748",106,190), "mask": ("cabdab",97,174),
    "chain": ("605962",141,164)
}


def noise(width,height,cells,rng):
    """Continuous, tileable dye washes and leather grain."""
    cols=max(2,round(width*cells/256))
    rows=max(2,round(height*cells/256))
    lattice=[[2*rng.random()-1 for _ in range(cols)]for _ in range(rows)]
    def axis(k,count):
        for i in range(k):
            x=(i-MARGIN)*count/(k-2*MARGIN)
            u=x-floor(x)
            yield (floor(x)%count,(floor(x)+1)%count,u*u*(3-2*u))
    keys=list(axis(width,cols))
    for j,k,u in axis(height,rows):
        vals=[a+(b-a)*u for a,b in zip(lattice[j],lattice[k])]
        yield [vals[i]+(vals[n]-vals[i])*t for i,n,t in keys]


def engraving(rng,width,height,metal):
    """Shallow hooked scratches, scattered and tapering at both ends."""
    grid=[[0.0]*width for _ in range(height)]
    for _ in range(width*height//(104 if metal else 198)):
        x=rng.random()*width
        y=rng.random()*height
        angle=2.1*rng.random()-.97
        length=2+int(rng.random()**3*.139*min(width,height))
        shade=rng.random()
        for k in range(length):
            i=int(x+.18*rng.random())
            j=int(y+.18*rng.random())
            if i<1 or i>=width-1 or j<1 or j>=height-1:
                break
            stroke=shade*sin(k*3.14159/length)
            grid[j][i]=stroke
            grid[j-1][i]=-.42*stroke
            x+=cos(angle)
            y+=sin(angle)
    return grid

def flourish(x,y):
    """Split acanthus leaves framed by a pair of curving lancets."""
    u=abs(x%1-.5)
    v=y%1
    stem=abs(u-.257+.179*cos(tau*v))
    vein=abs(u-.072-.068*sin(tau*v))
    petal=abs(sqrt(((u-.104)*1.28)**2+((v-.524)*.8)**2)-.112)
    return min(stem,vein,petal)


def mask_patina(u,v,mottle):
    """The metal is darkest in the sockets, at the rim and where tears ran."""
    x,y=abs((u-.5)*166),28+233*v
    socket=exp(-((x-34)/24)**4-((y-159-.13*(x-26))/11)**2)
    eyebrow=exp(-((x-35)/24)**4-((y-176-.13*(x-26))/8)**2)
    lip=exp(-((x-8)/18)**4-((y-87+.11*x)/4)**2)
    flute=exp(-((x-38+10*((y-127)/48)**2+1.5*mottle)/4)**2)
    streak=flute*max(0,1.3-abs(y-125)/34)
    edge=max(0,abs(2*u-1)-.67)+max(0,v-.76)+max(0,.176-v)
    return .44*socket+.29*lip+.23*streak+.85*edge-.087*eyebrow


def paint(output=NAME):
    rng=Random(71811)
    diffuse=bytearray(3*SIZE*SIZE)
    relief=bytearray((128,128,255))*(SIZE*SIZE)
    finish=bytearray((0,160,0))*(SIZE*SIZE)
    for name,(tone,rough,metal,glow) in DYES.items():
        if name not in CHARTS:continue
        leather=name in HIDE
        trim=name in ("hem","band","stitch")
        jacquard=name in ("brocade","damask","figured","emboss")
        if leather:
            tone,rough,metal=HIDE[name]
        elif name in CLOTH:
            tone,rough,metal=CLOTH[name]
        elif name in METALS:
            tone,rough,metal=METALS[name]
        x0,y0,width,height=(x*128 for x in CHARTS[name])
        pigment=bytes.fromhex(tone)
        hard=metal>90
        scratch=engraving(rng,width,height,hard) if hard or leather else []
        heights=[]
        samples=zip(*(noise(width,height,k,rng)for k in (4,13,47,105)))
        for j,(cloud,fold,grain,nap) in enumerate(samples):
            v=1-(j-MARGIN)/(height-2*MARGIN)
            line=[]
            for i in range(width):
                u=(i-MARGIN)/(width-2*MARGIN)
                a,b,c,d=cloud[i],fold[i],grain[i],nap[i]
                fuzz=rng.random()-.5
                uneven=.517*a+.27*b+.151*c+.092*d
                weak=max(0,1-18*min(u,1-u,v,1-v))
                r=rough
                m=metal
                value=1+.253*uneven+.074*fuzz
                h=.21*c+.168*d
                tint=pigment
                warmth=0
                if glow:
                    h=.09*c
                elif hard:
                    cut=scratch[j][i]
                    pit=max(0,-.362-.56*c-.37*d-.27*fuzz)
                    stain=max(0,-.076-.57*a-.33*b+.19*d)
                    if name=="mask":
                        drain=abs(sin(tau*(u*27+.12*b+.061*c)))
                        tarnish=max(0,1-drain*2.7)*max(0,.63-v)
                        stain=.63*stain+.611*tarnish+mask_patina(u,v,b)
                        cut*=.74
                        pit*=.56
                    gloss=max(0,.42+cut+.18*c+weak*.47)
                    warmth=-.038*c-.113*stain
                    h+=.17*b+.142*fuzz-.83*cut-1.5*pit-.29*stain
                    value*=max(.11,1+.28*cut+.139*weak-.84*stain-.74*pit+.065*c)
                    r+=.7*rough*stain+91*pit-15*gloss+16*d+9*b
                    m-=135*pit+92*stain+24*fuzz
                    if name=="chain":
                        link=.5*cos(i*.61+j*.47)+.5*cos(i*.61-j*.47)
                        h+=.67*link
                        value+=.21*link
                else:
                    # Water collects along an interrupted vertical path.
                    stripe=sin(i*.247+.83*b+.119*c)
                    wet=max(0,min(1,.315-.713*uneven+.112*stripe+.114*c))
                    dust=max(0,1.31*uneven+.41*d+.22*fuzz-.328)
                    if name in ("brocade","damask","pants","shoe"):
                        dust+=max(0,v-.67)*max(0,.661+.89*c+.8*d)
                    r+=11*b+.22*rough*dust-68*wet+15*d+8*fuzz
                    value*=1+.116*uneven+.082*d+.294*dust-.173*wet
                    warmth=.059*b+.117*dust
                    if leather:
                        cut=scratch[j][i]
                        split=abs(d+.413*c)
                        furrow=max(0,1-6.1*split)
                        rubbed=max(0,b+.54*d+.31*c-.33)
                        crease=sin(j*.151+i*.059+3.1*b+.721*c)
                        value*=1-.14*furrow+.29*rubbed+.58*cut+.224*weak
                        warmth+=.061*cut
                        h+=.43*d+.19*fuzz-.321*furrow+.23*crease-.73*cut
                        r+=.4*rough*furrow-29*rubbed+42*cut
                        if name=="hood":
                            # Vertical rain tracks with a high crest of
                            # reflected light and a scuffed temple seam.
                            trail=max(0,1-7*abs(sin(tau*(u*57+.135*b+.059*c))))
                            trail*=max(0,.73+a-.28*d)
                            rim=exp(-((v-.055)/.037)**2)
                            r-=32*trail
                            h+=.387*trail+.43*rim
                            value*=1-.171*trail+.16*rim
                    else:
                        over=sin(2.943*i+.689*j+.843*c)
                        under=cos(2.971*j-.481*i+.682*b)
                        thread=over*under
                        h+=.18*thread+.133*fuzz+.163*d
                        value+=.043*thread+.083*fuzz
                        if name in ("silk","blood","scarf"):
                            napline=sin(tau*(v*7+.18*a+.071*b))
                            h+=.29*napline
                            r-=12*napline
                            value+=.061*napline
                        if name in ("garnet","flock"):
                            herringbone=sin(i*.90+.63*abs((j%15)-7)+.21*b)
                            h+=.17*herringbone
                            value+=.043*herringbone
                    if jacquard:
                        x=round(width/53)*u+.027*b+.011*c
                        y=round(height/64)*v+.031*a+.008*d
                        strand=flourish(x,y)
                        if strand<.041:
                            h+=.817-.73*strand/.041
                            value+=.209+.047*stripe
                            r-=14
                            if strand<.016 and sin(tau*y*24)>.11:
                                warmth+=.154
                                value+=.302
                                m+=28
                        elif strand<.058:
                            value*=.799
                    if trim:
                        x=min(u,1-u)
                        y=v*6
                        strand=abs(abs(x-.281)-.106*abs(sin(tau*y)))
                        heart=abs((x-.27)**2+(.53*(y%1-.5))**2-.0047)
                        seam=x<.046 or .078<x<.102 or strand<.017 or heart<.0019 or x>.473
                        if name=="stitch":
                            seam=.091<x<.156 and v*18%1<.642
                        if seam:
                            tint=(149,116,75) if name!="stitch"else(142,99,67)
                            m=112
                            h+=.94+.224*sin(v*419)
                            value+=.067*sin(v*321)
                            r=117+25*c
                        if .056<x<.081:
                            value*=.59
                p=((j+y0)*SIZE+i+x0)*3
                diffuse[p]=byte(tint[0]*value*(1+warmth))
                diffuse[p+1]=byte(tint[1]*value)
                diffuse[p+2]=byte(tint[2]*value*(1-warmth))
                finish[p]=glow
                finish[p+1]=byte(r)&254
                finish[p+2]=byte(m)&254
                line.append(h)
            heights.append(line)
        for j,line in enumerate(heights):
            low=heights[max(0,j-1)]
            high=heights[min(height-1,j+1)]
            for i in range(width):
                x=.324*(line[max(0,i-1)]-line[min(width-1,i+1)])
                y=.324*(high[i]-low[i])
                strength=127/sqrt(1+x*x+y*y)
                k=((j+y0)*SIZE+i+x0)*3
                relief[k]=byte(128+x*strength)&254
                relief[k+1]=byte(128+y*strength)&254
                relief[k+2]=byte(128+strength)&254
    stride=SIZE*3
    for suffix,data in zip(SUFFIXES,(diffuse,relief,finish)):
        art.png(output+suffix,SIZE,SIZE,[data[i:i+stride]for i in range(0,len(data),stride)])


def install():
    here=Path(__file__).parent
    if all((here/f"pilgrim_weave{s}.png").exists()for s in SUFFIXES):
        for suffix in SUFFIXES:
            shutil.copyfile(here/f"pilgrim_weave{suffix}.png",art.MODELS/f"{NAME}{suffix}.png")
    else:
        paint()


if __name__=="__main__":
    art.MODELS=Path(__file__).parent
    paint("pilgrim_weave")
