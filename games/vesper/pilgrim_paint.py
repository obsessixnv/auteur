"""The pilgrim's sheet of woven, embossed and pitted PBR surfaces."""
from math import cos, sin, tau
from random import Random

from workshop import art

# Pigment, roughness, metallic, light mask. Four larger tiles take the
# filigree and brocade whose patterns run over a whole garment panel.
DYES = {
    "void":("100e16",224,6,0), "flock":("241a24",206,6,0),
    "pants":("292434",208,0,0), "lead":("403c47",112,153,0),
    "vellum":("bb9974",173,20,0),"ash":("52484a",190,0,0),
    "edge":("af8162",135,55,0),"thread":("d1a569",137,45,0),
    "wine":("6f1728",160,14,0), "ruby":("971933",115,20,0),
    "garnet":("441623",171,12,0), "blood":("81122a",163,9,0),
    "scarf":("c72239",137,0,0), "silk":("9a0a23",119,16,0),
    "piping":("e54942",138,8,0), "satin":("45102a",105,16,0),
    "wrap":("3b2932",164,0,0), "hide":("351d24",136,12,0),
    "shoe":("262129",103,13,0),"leather":("46292b",148,10,0),
    "welt":("694438",152,18,0),"sole":("16141c",187,0,0),
    "glove":("221d24",122,32,0),"strap":("53302e",118,9,0),
    "silver":("bdb7b7",93,192,0),"chrome":("dcd5c9",66,186,0),
    "pewter":("7e7983",109,194,0),"iron":("433c43",97,190,0),
    "brass":("c1884a",102,183,0),"gold":("e9b766",84,162,0),
    "bronze":("86512f",112,176,0),"copper":("b96645",105,157,0),
    "opal":("f0c98e",57,145,62),"iris":("ffd179",48,96,158),
    "glint":("fff0b0",53,90,255),"amber":("ff8a2c",63,88,198),
    "ember":("ed3517",88,73,137),"gem":("bb2136",61,138,22),
    "enamel":("0e1a20",62,161,0),"pitch":("1b0c14",84,137,0),
    "emboss":("593139",134,39,0),"chain":("606067",133,152,0),
    "hem":("561526",125,58,0),"band":("282332",128,60,0),
    "leaf":("ac8a65",90,145,0),"stitch":("562c29",127,10,0),
    "rib":("413640",154,18,0),"figured":("a11a28",139,3,0),
    "brocade":("671c2b",155,16,0), "hood":("421c28",124,21,0),
    "damask":("942033",139,11,0), "mask":("d8cfc0",86,159,0)
}
ATLAS = "pil_dye"
RECT = {k: (i%8*128, i//8*128, 128) if i<48 else ((i-48)*256,768,256)
        for i,k in enumerate(DYES)}


def uv(mat,u,v):
    x,y,size = RECT[mat]
    return (x+5+u*(size-10))/1024,(y+5+(1-v)*(size-10))/1024


def byte(x):
    return min(255,max(0,int(x+.5)))


def paint():
    rng=Random(47127)
    images=[bytearray(3*1024*1024) for _ in range(3)]
    for name,(pigment,rough,metal,glow) in DYES.items():
        x0,y0,n=RECT[name]
        rgb=bytes.fromhex(pigment)
        heights=[]
        # Slow dye variation and fine, independent surface grain. Relief is
        # derived afterwards, so tarnish and raised embroidery cast together.
        for j in range(n):
            line=[]
            v=(j-5)/(n-10)
            warp=sin(j*.37)
            for i in range(n):
                u=(i-5)/(n-10)
                h=sin(i*.086+warp)*sin(j*.13-i*.051)*.5
                cloud=sin(i*.074+sin(j*.12))*cos(j*.043+sin(i*.07))
                noise=rng.random()-.5
                tint=rgb
                r,m=rough,metal
                value=1+cloud*.065+noise*.095
                if glow:
                    value=1+cloud*.04+noise*.05
                    h=0
                elif metal>100:
                    pit=sin(i*.6+3*cloud)*sin(j*.28+sin(i*.27))*.45+noise
                    value+=.13*pit+sin(i*.02+j*.017)*.08
                    h+=pit*.64
                    r+=pit*23
                    if pit<-.64 or (cloud<-.55 and noise<-.27):
                        value*=.61
                        m*=.67
                        r+=57
                        h-=2.2
                    if abs(sin(i*.076+j*.13+.38*sin(i*.27)))<.02 and cloud>.32:
                        value*=1.24
                        h+=1.2
                else:
                    # Crossed threads, shallow abrasions and rubbed leather.
                    twill=sin(i*2.7+j*.51)*sin(j*2.8-i*.23)
                    value+=.046*twill
                    h+=noise*1.35+twill*.56
                    r+=noise*28
                    if name in ("hood","leather","hide","wrap","shoe","welt","glove","strap"):
                        pore=sin(i*.41+sin(j*.62))*cos(j*.34+cos(i*.49))
                        value+=.16*pore
                        r+=pore*18
                        h+=1.2*pore
                        if cloud>.55 and noise>.36:
                            value*=1.34
                            h+=1.4
                if name in ("brocade","damask","figured","emboss","leaf"):
                    # Woven paired ogees with a small heart in each spandrel.
                    x=u*(8 if n>128 else 4)
                    y=v*(5 if n>128 else 4)
                    a=abs(x%1-.5)
                    petal=abs(a-.255-.185*cos(tau*y))
                    centre=(a*.9)**2+((y%.5-.25)*.85)**2
                    strand=min(petal,abs(centre-.018)*1.6)
                    if strand<.043:
                        value*=1.14+(.08 if strand<.022 else 0)
                        m+=24
                        h+=2.1-strand*27
                    elif .045<strand<.065:
                        value*=.90
                    if name=="leaf":
                        value*=.82
                if name in ("hem","band","stitch"):
                    # Narrow gold couching, scallops and a central twisted braid.
                    a=min(u,1-u)
                    d=abs(a-.326-.112*sin(tau*5*v))
                    f=abs(a-.326+.112*sin(tau*5*v))
                    stitch=(a<.078 or .109<a<.148 or min(d,f)<.033 or
                            (a>.453 and abs((v*10) % 1-.5)<.225))
                    if name=="stitch":
                        stitch=.105<a<.162 and (v*16)%1 < .65
                    if stitch:
                        tint=(217,165,94) if name!="stitch" else (160,105,73)
                        m=109
                        r=112+noise*27
                        h+=4.5
                        value+=.096*sin(2.5*j)
                    if .079<a<.092:
                        value*=.65
                if name in ("rib","chain"):
                    d=sin(i*.61+sin(j*.061)) if name=="rib" else sin(i*.51+j*.48)*sin(i*.51-j*.48)
                    value+=d*.16
                    h+=d*2.55
                if name=="mask":
                    value+=.085*cos((u-.5)*8)
                    if abs(sin((u+v*.035)*52))<.09 and cloud<-.26:
                        h-=.55
                        value*=.82
                offset=((y0+j)*1024+x0+i)*3
                for c in range(3):
                    images[0][offset+c]=byte(tint[c]*value)
                images[2][offset:offset+3]=bytes((glow,byte(r),byte(m)))
                line.append(h)
            heights.append(line)
        for j,line in enumerate(heights):
            for i in range(n):
                dx=line[max(0,i-1)]-line[min(n-1,i+1)]
                dy=heights[min(n-1,j+1)][i]-heights[max(0,j-1)][i]
                offset=((y0+j)*1024+x0+i)*3
                images[1][offset:offset+3]=bytes((byte(128+8*dx),byte(128+8*dy),255))
    for suffix,data in zip(("","-relief","-finish"),images):
        art.png(ATLAS+suffix,1024,1024,[data[i:i+3072] for i in range(0,len(data),3072)])
