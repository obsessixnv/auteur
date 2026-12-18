"""Little Waite. A fishing haven on a shelf east of the wreck.

The chapel has an exposed stone belfry. The low houses shelter inside the
curve of the pier, behind an offshore skerry and two long boat sheds.
"""
import hashlib
from pathlib import Path
from math import sin,cos,pi,atan2
from random import Random

import numpy as np

from castle.stonework import O,Y,X,add,sub,offset,unit,cross,Surface
from castle.pigments import Field,sat,smooth,tint,png,normals
from castle.finishes import texture
from castle.gothic import crown,lancet
from castle.coast import block
from castle.plan import MOTION
from castle import quay

CENTRE=(36.5,0,124.5)
THETA=-atan2(4,3)
START=(20.5,-4.5,136.5)
SPRAY=(20.5,-9.04,136.5)
SKYLINE=6
MATERIALS={
    "wash":Surface("limewash",(3.43,3.53),tint=(1,.964,.922)),
    "ochre":Surface("limewash",(3.62,3.2),tint=(.961,.684,.423)),
    "teal":Surface("oak",(1.27,2.1),tint=(.419,.737,.758)),
    "clay":texture("slate",tint=(1,.475,.288),scale=.87),
    "pitch":texture("slate",tint=(.506,.735,.713),scale=.78),
    "reeds":texture("oak",tint=(.64,.52,.414),scale=.63),
    "bore":Surface("bore",(9.114,1),detail=("emission .753 .954 .983 mask","additive on","flow .197 0","fade hearth_5")),
    "froth":Surface("froth",(7.62,1),detail=("emission .812 1.011 1.136 mask","additive on","flow -.186 0","fade hearth_5")),
    "mist":Surface("froth",(5.88,1),detail=("emission .303 .343 .379 mask","additive on","flow .223 0","fade hearth_5")),
    "chimney":Surface("chimney",(1,1),detail=("emission .361 .346 .329 mask","additive on",
                  "flow 0 .209","fade hearth_5")),
    "glints":Surface("spume",(.693,1.388),detail=("emission 1.79 .669 .132 mask",
                  "additive on","flow .06 -.177","fade hearth_1")),
}
for i in range(SKYLINE):
    MATERIALS["hearth_"+str(i)]=Surface("hearth",(1,1),detail=(
        "emission 17.11 6.61 2.58 mask",f"fade hearth_{i}"))


def prepare(dest):
    """Oiled panes, dark leading, and the irregular fall of lamplight indoors."""
    folder=Path(dest)/"models"/"stone"
    folder.mkdir(exist_ok=True,parents=True)
    names=("hearth","limewash","bore","froth","chimney")
    outputs=[folder/(name+"_"+k+".png") for name in names for k in "anf"]
    stamp=Path(dest)/".hearth.stamp"
    source=Path(__file__)
    digest=hashlib.sha256(source.read_bytes()+source.with_name("pigments.py").read_bytes()).hexdigest()
    if stamp.exists() and digest==stamp.read_text() and all(path.exists() for path in outputs):
        return
    f=Field(384,384,6837)
    a=f.fbm(11,14,6,.71)
    b=f.fbm(23,9,4,.63)
    c=f.fbm(3,5,5,.59)
    u=f.u+.017*b
    v=f.v+.027*c
    d=(u-.51)**2+(v-.63)**2
    rim=smooth(.03,.136,np.minimum(np.minimum(u,1-u),np.minimum(v,1-v)))
    blaze=sat(.27+.116*rim+.042*np.cos(4*v)+.51*np.exp(-d*12)+.04*a+.083*c)
    # Tiny bubbles catch in the glass either side of the leaded diagonal.
    df=abs(2*(u+v)-np.rint(2*(u+v)))
    dg=abs(2*(u-v)-np.rint(2*(u-v)))
    lead=smooth(.012,.036,np.minimum(df,dg))
    depth=.32*a+.36*c+.17*b+.077*f.grain()
    glow=sat(.27+.62*blaze+.11*rim+.018*c+.026*a-.32*(1-lead))
    colour=tint((76,61,44),(184,153,94),sat(.48+.43*blaze+.061*a))
    colour=tint((28,27,24),colour,.66+.34*lead)
    red=sat(.814+.266*depth)
    pack=np.stack([glow,sat(.374+.373*depth),.039*red],axis=-1)*255
    for target,data in zip(outputs,(colour,normals(depth*.0014,1,1,.87),pack)):
        png(target,data)
    def emit(tag,colour,normal,finish):
        for key,data in zip("anf",(colour,normal,finish)):
            png(folder/(tag+"_"+key+".png"),data)
    # A thin coat of limestone lime, worn down through to the dark render.
    f=Field(512,512,13531)
    a=f.fbm(5,6,6,.64)
    b=f.fbm(24,22,4,.72)
    c=f.fbm(49,4,4,.63)
    grain=f.grain()
    age=sat(.49+.113*a+.079*b+.061*c+.043*grain)
    crack0=f.warpnoise(f.u+.014*b,f.v+.026*a,11,8)
    crack=smooth(.03,.003,abs(crack0))*smooth(.19,.678,.6*a+.18*b)
    spall=smooth(.799,1.047,.75*a-.41*b+.28*c+.185*grain)
    colour=tint((119,106,89),(211,204,186),age)
    colour=tint(colour,(75,66,59),sat(.38*crack+.47*spall))
    height=.001*grain+.0031*a+.002*b-.007*spall-.008*crack
    finish=np.stack([age,.77-.1*b,.021*age],axis=-1)*255
    emit("limewash",colour,normals(height,3.43,3.53,.61),finish)
    # Flowing spindrift, wavelets and attenuating crests share a single
    # periodic coordinate along the break. The gutter vanishes on both sides.
    f=Field(512,256,76544)
    a=f.fbm(6,3,6,.73)
    b=f.fbm(18,9,5,.71)
    c=f.fbm(47,22,4,.73)
    d=f.fbm(29,31,5,.67)
    grain=f.grain()
    foam=.58*a+.36*b+.17*c+.14*d+.085*grain
    v=f.v
    def spray(tag,mask):
        rgb=np.empty((f.h,f.w,3),dtype=np.uint8)
        rgb[:]=(229,239,238)
        normal=np.empty_like(rgb)
        normal[:]=(127,127,255)
        packed=np.empty_like(rgb)
        packed[:]=(0,129,0)
        packed[:,:,0]=sat(mask)*255
        emit(tag,rgb,normal,packed)
    border=smooth(.003,.101,v)*smooth(.993,.737,v)
    speed=f.warpnoise(f.u+.17*b,f.v+.037*d,33,19)
    plume=smooth(-.21,.49,.93*foam+.49*speed+.357*grain+.124*c-.21*d-.13)
    # Fine, nearly horizontal tongues wash over darker aerated water.
    foam2=f.fbm(7,21,5,.68)
    speed2=f.warpnoise(f.u+.023*b,f.v+.026*d+.01*c,9,37)
    v2=f.v+.042*foam+.014*b
    crest=np.exp(-((v2-.224)*8.346)**2)
    wash=sat(.364+.277*foam2+.42*speed2+.173*b+.22*grain)
    tail=smooth(.214,.627,.54*foam2+.45*speed2+.37*c)
    spray("bore",border*(1.021*crest*wash+.471*wash*smooth(.91,.18,v)+.471*tail))
    roll=sat(.41+.321*foam+.12*d+.165*speed+.097*grain)
    drift=roll*(.33+.67*plume)*smooth(.133,.736,v+.231*foam)
    sparks=smooth(1.11,1.741,.29*foam+.31*d+.91*grain)*sat(.521+a)
    spray("froth",border*(drift*.819+sparks*.528*smooth(.159,.787,v)))
    column=smooth(.427,.061,np.abs(f.u-.5+.091*b+.039*a))
    spray("chimney",column*sat(.307+.171*a+.341*b+.037*grain+.17*d))
    stamp.write_text(digest)


def plank(g,m,x0,y0,x1,y1,z,thick=.118,depth=.141):
    g.beam(m,(x0,y0,z),(x1,y1,z),thick,depth,omit="nbt")


def window(g,rng,c,w,h,group,*,sill=True,shutters=False,iron=False):
    """Set each sash back into the jamb, leaving a luminous depth at the head."""
    a=w*.449
    b=h*.443
    w=2*a
    h=2*b
    m="patina" if iron else "bilge"
    with g.frame(c):
        g.box(m,(0,0,.025),(w+.166,h+.172,.122),omit="n")
        if group is not None:
            k="hearth_"+str(group)
            uv=[(0,1),(1,1),(1,0),(0,0)]
            if rng.random()<.5:
                uv=[(1-u,v) for u,v in uv]
            g.quad(k,(-a,-b,.094),(a,-b,.094),(a,b,.094),(-a,b,.094),uv=uv)
        else:
            g.box("black",(0,0,.071),(w,h,.078),omit="nwebt")
        g.box(m,(0,0,.116),(.052,h,.069),omit="btn")
        g.box(m,(0,.073,.124),(w,.051,.041),omit="wen")
        if sill:
            g.box("stone",(0,-b-.126,.095),(w+.355,.152,.298),omit="n")
            g.box("oak",(0,b+.14,.077),(w+.338,.136,.229),omit="n")
        if shutters:
            for s in (-1,1):
                x=s*a*1.692
                with g.frame((x,0,.082),turn=-s*.129):
                    g.box("teal",O,(w*.473,h+.097,.094),omit="n")
                    for u in (-.32,.32):
                        g.box(m,(0,u*h,.047),(w*.485,.063,.071),omit="n")


def cottage(g,rng,c,w,d,h,*,rise=None,turn=0,wall="wash",roof="slate",cross=False,
            group=1,upper=3,loft=True,shop=False,back=False):
    """A two-bay house. Cross-gables share their posts with the lower floor."""
    x0=-w*.5
    x1=w*.5
    z=.5*d
    two=h>4.06
    if rise is None:
        rise=min(2.94,d*.441 if cross else w*.52)
    rise=min(rise,9.078-h-c[1])
    with g.frame(c,turn=turn),g.shift(rng.random(),rng.random()):
        # Below the sole plate the porphyry wall is scarred by the spring tide.
        g.box("wall",(0,(.41-c[1])*.5-.71,0),(w+.24,c[1]+1.937,d+.23),omit="b")
        g.box("stone",(0,.239,0),(w+.33,.191,d+.319),omit="b")
        g.box(wall,(0,h*.5+.054,0),(w,h-.041,d),omit="bt")
        for u in (x0+.067,x1-.067):
            g.box("bilge",(u,h*.5,z),(.194,h,.24),omit="btn")
            g.box("bilge",(u,h*.5,-z),(.184,h,.21),omit="bts")
        for y in ((.42,2.46,h-.09) if two else (.42,h-.109)):
            g.box("bilge",(0,y,z),(w+.097,.176,.24),omit="n")
        # Rafters on the bay side end in a deep timber fascia.
        with g.frame((0,h,0),turn=pi*.5 if cross else 0):
            a,b=(z,x1) if cross else (x1,z)
            g.prism(wall,[(-a,0),(a,0),(0,rise)],-b,b)
            g.beam("bilge",(0,rise+.039,-b-.369),(0,rise+.039,b+.369),.239,.23,front=X)
            az=a+.276
            for sign in (-1,1):
                bx=az*sign
                g.beam(roof,(0,rise+.043,0),(bx,-.213,0),.18,2*b+.535,omit="tb")
                g.beam("bilge",(bx,-.237,-b-.324),(bx,-.237,b+.322),.157,.179,front=X)
                for s in (-1,1):
                    g.beam("oak",(0,rise+.079,s*(b+.285)),(bx,-.244,s*(b+.285)),.232,.177)
                if cross or back:
                    continue
                plank(g,"bilge",bx*.857,.037,bx*.274,rise*.633,b,.139)
            if not cross:
                g.box("bilge",(0,.49*rise,b),(.119,rise,.24),omit="btn")
                if loft:
                    window(g,rng,(0,rise*.375,b+.093),.584,.65,upper,sill=False)
            # Unequal stacks, clay pots, zinc flashing and a wind cap.
            fx=-rng.choice((-.19,.31,.401))*a
            fz=-rng.uniform(.09,.739)*b
            sy=min(rise+rng.uniform(.49,1.059),9.736-h-c[1])
            g.box("wall",(fx,(sy+.474)*.5,fz),(.551,sy-.474,.56),omit="b")
            g.box("stone",(fx,sy-.03,fz),(.686,.139,.693),omit="b")
            for dx in (-.141,.135):
                g.box("reeds",(fx+dx,sy+.162,fz),(.21,rng.uniform(.313,.61),.259),omit="b")
            if c[0] in (-11.89,-.774,11.398,-5.819,17.607):
                chimney(g,(fx,sy+.317,fz),c[0],cross)
        if cross and not back:
            for j in (-1,1):
                dormer(g,rng,(j*w*.249,h+.811,.728*z),upper if j>0 else None)
        if not back:
            for s in (-1,1):
                g.box("bilge",(s*x1*.871,h-.241,z+.092),(.144,.453,.38),omit="n")
                g.beam("oak",(s*x1*.883,h-.781,z+.043),(s*x1*.88,h-.173,z+.296),.093)
            if two and not cross:
                for s in (-1,1):
                    plank(g,"bilge",s*x1*.941,h-.091,s*x1*.631,h+.617,z+.077,.109)
        if c[0]<-16:
            with g.frame((x0,0,0),turn=-pi*.5):
                for xx in (-.221*d,.221*d):
                    window(g,rng,(xx,1.512,0),1.121,1.18,group,shutters=True)
                g.box("bilge",(0,.491,0),(d,.147,.243),omit="n")
                if cross:
                    window(g,rng,(0,h+.66,.172),.664,.881,upper,sill=False)
            with g.frame((0,0,-z),turn=pi):
                for xx in (-.254*w,.223*w):
                    window(g,Random(672),(xx,1.541,.027),.963,1.106,upper,sill=True)
                g.box("bilge",(0,.437,0),(w,.149,.227),omit="n")
                g.box("bilge",(0,h-.147,0),(w,.164,.227),omit="n")
                if not cross:
                    plank(g,"bilge",x0,h-.087,0,h+rise-.062,.052)
                    plank(g,"bilge",0,h+rise-.062,x1,h-.087,.052)
        # Glazing faces the main lantern walk. Copper mullions shine through
        # gaps in the overhanging slate and the open frames of the shutters.
        with g.frame((0,0,z+.022)):
            if two:
                n=3 if w>=5.74 else 2
                for j in range(n):
                    xx=(j-(n-1)*.5)*w/n
                    yy=(2.51+h)*.5-.062
                    k=upper if rng.random()>.35 else None
                    window(g,rng,(xx,yy,.005),min(.938,w*.214),1.142,k,
                           shutters=w/n>2.077 and j!=1)
                    if j:
                        g.box("bilge",(xx-.5*w/n,yy,.024),(.124,h-2.42,.199),omit="btn")
            if shop:
                for s in (-1,1):
                    x=s*w*.293
                    window(g,rng,(x,1.477,.024),min(1.47,w*.249),1.219,group)
                    g.beam("bilge",(s*x1*.864,1.789,.124),(s*x1*.864,2.082,.948),.075)
                g.beam("linen",(0,2.341,.034),(0,2.106,1.037),w*.944,.118,front=Y)
                for j in range(13):
                    x=(j-6)*w*.071
                    g.box("reeds" if j%2 else "sail",(x,2.039,1.024),(.072*w,.168,.061))
                dx=0
            else:
                s=1 if rng.random()<.5 else -1
                dx=-s*w*.235
                window(g,rng,(s*w*.191,1.456,.057),min(1.313,w*.249),1.177,group,shutters=not back)
            g.box("bilge",(dx,1.153,.016),(1.149,2.208,.216),omit="n")
            g.box("teal",(dx,1.046,.137),(.93,1.834,.068),omit="nweb")
            for y in (.533,1.12):
                g.box("iron",(dx,y,.191),(.884,.086,.057),omit="n")
            window(g,rng,(dx,1.822,.151),.654,.481,group,sill=False)
            g.box("stone",(dx,.203,.264),(1.38,.26,.432),omit="n")
        for s in (-1,1):
            if two and not back:
                g.box("bilge",(x1*s,2.466,0),(.143,.141,d),omit="bt")
                for yy in (1.51,h-.97):
                    with g.frame((s*x1,yy,d*.165),turn=s*pi*.5):
                        window(g,rng,O,1.011,.984,group if yy<2 else upper,sill=False)
            if not two or back:
                continue
            plank(g,"bilge",s*x1*.921,2.617,s*x1*.511,h-.087,z+.042,.105)


def chimney(g,c,phase,cross):
    """The smoke caught in a crosswind tells the tiny houses are in use."""
    with g.frame(c,turn=-pi*.5 if cross else 0),g.shift(0,phase):
        rows=[]
        for t,k in ((0,.194),(.24,.439),(.549,.648),(.76,.849),(1,1.021)):
            x=t*(.87+.28*sin(phase)+1.4*t)
            y=t*(3.816+.817*cos(phase))
            rows.append(((x-k,y,0),(x+k,y,-.021),t))
        for (a,b,u),(c,d,v) in zip(rows,rows[1:]):
            g.quad("chimney",a,b,d,c,uv=((0,1-u),(.961-.871*u*u,1-u),(.961-.871*v*v,1-v),(0,1-v)))


def dormer(g,rng,c,group):
    with g.frame(c):
        g.box("reeds",(0,.263,-.703),(1.386,.969,1.431),omit="b")
        g.prism("bilge",[(-.71,.721),(.71,.721),(0,1.471)],-1.433,.013)
        for side in (-1,1):
            g.beam("slate",(0,1.506,-.621),(.852*side,.61,-.621),.116,1.744)
            g.beam("oak",(0,1.506,.219),(.852*side,.61,.219),.129,.097)
        window(g,rng,(0,.398,.064),.75,.841,group,sill=False)


def belltower(g,rng):
    """Parish church. The copper finial becomes the sole remaining landmark."""
    with g.frame((5.64,1.818,-3.281),turn=-.193):
        # The nave, a second short transept, and the bell tower facing the sea.
        for x,z,w,d,h,r in ((0,-5.411,7.36,8.231,5.19,2.839),(0,-5.22,10.193,3.105,4.223,2.235)):
            with g.frame((x,0,z)):
                g.box("wall",(0,.5*h,0),(w,h,d))
                g.prism("stone",[(-w*.5,h),(w*.5,h),(0,h+r)],-d*.5,d*.5)
                for s in (-1,1):
                    g.beam("pitch",(0,h+r+.059,0),((w*.5+.226)*s,h-.153,0),.265,d+.621)
                g.beam("patina",(0,h+r+.144,-d*.5-.176),(0,h+r+.144,d*.5+.176),.164,.164,front=Y)
        for s in (-1,1):
            for x in (2.53,3.41):
                g.box("stone",(s*x,2.441,-1.099),(.265,4.89,.851))
            lancet(g,(s*2.99,.98,-1.269),.301,2.792,order=1,frame=.153,fill="hearth_4")
        # Deep paired opening, clock dial and flared stone corbels.
        g.box("wall",(0,4.451,0),(3.911,8.922,3.531),omit="b")
        for s in (-1,1):
            x=s*1.724
            for w,h,u in ((.81,1.173,.383),(.571,4.041,2.896),(.391,3.761,6.127)):
                g.box("stone",(x,u,1.82),(w,h,w*1.4),omit="n")
                g.box("stone",(x,u+.5*h,-1.611),(w,.2,w),omit="n")
        for y,w,h in ((.354,4.164,.534),(4.044,4.1,.146),(6.613,4.196,.236),(8.731,4.213,.28),
                      (8.971,4.443,.216)):
            g.box("stone",(0,y,0),(w,h,w-.26),omit="b")
        with g.frame((0,.24,1.786)):
            lancet(g,O,1.109,3.47,fill="black",trim="stone",order=1,frame=.194,depth=.298)
            with g.frame((0,0,.176)):
                lancet(g,O,.789,2.93,fill="hearth_3",trim="patina",order=1,frame=.126,depth=.194)
                g.box("iron",(0,1.069,.084),(.084,2.138,.118),omit="nb")
                for y in (.356,1.439,1.956):
                    g.box("iron",(0,y,.094),(1.443,.082,.093),omit="n")
        g.ring("patina",(0,5.313,1.886),1.023,.196,.329,steps=24,back=False)
        g.ring("bronze",(0,5.313,2.021),.916,.061,.17,steps=24,back=False)
        g.pole("hearth_4",(0,5.313,1.771),(0,5.313,1.974),.904,sides=24)
        for j in range(12):
            u,v=cos(j*pi/6),sin(j*pi/6)
            g.beam("iron",(u*.74,5.313+v*.74,1.987),(u*.911,5.313+v*.911,1.987),.052,.071)
        g.beam("iron",(-.567,5.569,2.044),(.014,5.313,2.044),.103,.061)
        g.beam("iron",(.012,5.32,2.044),(.33,6.124,2.044),.079,.077)
        for yaw,dist in ((0,1.79),(-pi*.5,1.981),(pi*.5,1.981),(pi,1.79)):
            with g.frame(turn=yaw):
                for s in (-1,1):
                    lancet(g,(s*.644,6.829,dist),.442,1.729,fill="hearth_5",trim="stone",
                           frame=.116,order=1)
                    g.box("iron",(s*.644,7.512,dist+.079),(.066,1.343,.087),omit="n")
                for j in range(5):
                    g.box("stone",((j-2)*.767,8.563,dist+.164),(.332,.237,.241))
        # Steep, octagonal, with a folded flared skirt and a copper weathercock.
        crown(g,(0,9.117,0),2.511,5.878,m="pitch",filigree=True)
        for s in (-1,1):
            for j in (-1,1):
                g.box("stone",(s*1.826,9.204,j*1.692),(.429,.681,.423))
                g.pole("pitch",(s*1.826,9.533,j*1.692),(s*1.826,10.494,j*1.692),.329,r2=.033,sides=6)
        g.pole("bronze",(0,14.93,0),(0,16.581,0),.061,r2=.032,sides=6)
        g.pole("patina",(-.699,15.945,0),(.713,15.945,0),.058,sides=6)
        g.prism("bronze",[(.327,15.948),(.586,15.712),(.916,15.923),(.587,16.188)],-.056,.056)
        g.prism("bronze",[(-.899,15.729),(-.388,15.81),(-.388,16.059),(-.817,16.303)],-.042,.042)
        g.lamp((0,1.839,2.091),(1,.513,.212),18400,5.761,bulb=.012)
        for s in (-1,1):
            g.box("patina",(s*1.173,6.374,1.881),(.173,.281,.284))
            for j in range(3):
                g.pole("iron",(s*.644,7.144+j*.387,1.924),(s*1.046,7.144+j*.387,1.924),.033,sides=4)
                g.pole("iron",(s*.644,7.144+j*.387,1.924),(s*.241,7.144+j*.387,1.924),.033,sides=4)


def homes(g,rng):
    sectors=(
        # x, floor, z, width, length, height, turn, wall, roof, first floor, second, flags
        (-17.64,1.03,4.61,4.89,5.64,3.24,.488,"ashlar","pitch",0,2,""),
        (-11.89,1.17,2.475,6.22,5.7,4.87,.211,"ochre","slate",1,2,"cross shop"),
        (-5.916,.893,.73,4.83,5.48,4.51,.163,"wash","clay",1,3,""),
        (-.774,.962,-.359,4.816,5.21,3.391,.069,"ochre","pitch",2,3,""),
        (11.398,1.221,.392,6.014,5.54,4.427,-.307,"stone","pitch",2,3,"shop"),
        (17.607,1.26,3.964,5.84,5.99,3.62,-.54,"wash","slate",1,2,"cross"),
        (-18.397,1.917,-2.16,6.06,5.83,3.87,.33,"wash","slate",1,3,"cross back"),
        (-11.752,2.39,-5.246,6.136,6.262,4.411,.013,"stone","pitch",2,4,"back"),
        (-5.819,2.22,-6.788,5.263,5.813,3.23,.338,"wash","slate",2,4,"cross back"),
        (-.072,2.548,-6.898,4.354,6.08,4.326,.149,"stone","clay",2,4,"back"),
        (12.516,2.528,-6.547,6.796,5.744,3.986,-.033,"ochre","slate",2,4,"cross back"),
        (18.936,1.914,-3.361,5.297,5.994,4.591,-.217,"stone","clay",2,3,"back"),
    )
    for x,y,z,w,d,h,yaw,wall,roof,group,upper,flags in sectors:
        cottage(g,rng,(x,y,z),w,d,h,turn=yaw,wall=wall,roof=roof,cross="cross" in flags,
                group=group,upper=upper,shop="shop" in flags,back="back" in flags)
    for x,y,z in ((-9.61,3.037,6.321),(-4.471,2.491,4.441),(9.238,2.977,4.89),(15.46,2.743,6.97)):
        g.box("bilge",(x,y-.342,z-.589),(.114,.129,1.391))
        g.beam("bilge",(x,y-.34,z-.133),(x,y-.831,z-.954),.131)
        quay.firebox(g,(x,y,z),k=1.037,group=1)
        g.lamp((x,y,z+.157),(1,.534,.211),16410,5.396,bulb=.012)


def breakwater(g,rng):
    # A stone island with a curved scarp, lower wharf and a stepped slip.
    for x0,x1,z1 in ((-19.055,2.518,4.34),(2.518,7.218,.753),(7.218,19.055,4.34)):
        g.box("wall",((x0+x1)*.5,-.725,(z1-11.96)*.5),(x1-x0,2.914,z1+11.96),omit="b")
    g.box("wall",(-2,.077,-6.669),(37.38,3.443,5.886),omit="b")
    g.box("pave",(5.061,1.178,-5.56),(7.996,1.279,9.112),omit="b")
    for x,z,w,d,y,a in ((-15.06,5.087,11.67,6.44,1.021,.319),(-5.71,2.013,8.62,5.842,.831,.133),
                        (-.693,1.37,5.36,5.349,.969,.069),(13.847,3.363,11.563,5.903,1.116,-.484)):
        with g.frame((x,y,z),turn=a):
            g.box("wall",(0,-1.277,0),(w,2.536,d),omit="b")
            g.box("pave",O,(w+.111,.186,d+.154),omit="b")
            g.box("cold",(0,-.447,d*.5),(w+.173,.171,.144),omit="n")
            for j in range(7):
                u=(j-3)*w/7
                g.box("stone",(u,.037,.5*d+.028),(w/7-.02,.222,.348),omit="nb")
                if j%2==1:
                    g.pole("bilge",(u,-1.633,.5*d+.356),(u,.741,.5*d+.356),.149,sides=6)
                    g.pole("iron",(u,.533,.5*d+.356),(u,.639,.5*d+.356),.167,sides=6,cap=False)
    for j in range(12):
        y=1.863-.212*j
        z=-.791+.574*j
        g.box("stone",(4.868,y-.26,z),(4.441,.527,.61),omit="b")
        for s in (-1,1):
            x=4.859+s*2.345
            g.box("stone",(x,y-.81,z),(.486,2.061,.61),omit="b")
            if j%4==0:
                g.box("stone",(x,y+.471,z),(.612,.591,.581),omit="b")
                g.pole("iron",(x,y+.76,z),(x,y+.987,z),.097,sides=6)
    for xx in (-19.02,-20.71):
        with g.frame((xx,0,-5.431),turn=-1.24):
            g.box("stone",(0,.938,.168),(5.864,.421,1.08),omit="b")
            for u in (-2.28,-.639,.721,2.158):
                g.pole("bilge",(u,-1.62,.769),(u,1.439,.769),.141,sides=6)
    for i in range(58):
        x=rng.choice((-1,1))*rng.uniform(21.3,24.282)
        z=rng.uniform(-9.221,7.69)
        w=rng.uniform(1.039,3.717)
        block(g,rng,"basalt",(x,-1.971,z),(w,w*rng.uniform(.617,1.288),w*.771),sides=6,tall=i%3==0)
    for j in range(48):
        x=rng.uniform(-19.1,20.216)
        z=-11.67+rng.uniform(-1.4,1.977)
        w=rng.uniform(2.19,6.37)
        m="basalt" if j%4 else "jet"
        block(g,rng,m,(x,-2.4,z),(w,rng.uniform(3.094,6.398),w*.799),sides=7,tall=j%2==0)


def rise(g):
    """The crest runs in front of the deep water like a fast tidal bore."""
    # The initial breaker and the water behind it advance together. The
    # latter rises faster, so by the last few frames only the swell remains.
    for layer,name in enumerate(("high_sea","overtopping")):
        with g.section(name,body=MOTION["surge"][layer][0],origin=START),g.frame(START,turn=THETA):
            front(g,layer==1)


def front(g,breaking):
    xs=[-34,-31,-28]+list(range(-26,27))+[28,31,34]
    zs=[-10,-7.2,-5.1,-3.42,-2.84,-2.31,-1.81,-1.3,-.87,-.47,0,.41,.83,1.37,
        1.91,2.51,3.27,4.14,5.61,7.2,8.6,10.21,12.57,14.3,16.87,18.94,21.11,
        23.48,25.79,27.28,29.73,31.81,34.11,36.42,38.94,41,43.25,45.68,48,50.9,53.42,57.94]
    if breaking:
        zs=zs[3:20]
    def p(x,z):
        lip=.64*sin(.286*x+.672)+.32*sin(.961*x-.262)+.34*sin(x*2.183)
        wave=.393*sin(x*.553+z*1.142)+.184*cos(x*1.931-z*.814)+.116*sin(3.456*x+z*2.216)
        curve=-.127*x-.42*lip+1.017*sin(.156*x)
        strength=1/(1+.049*z*z)
        cliff=min(0,z+.849)*1.581
        ripple=.342*sin(x*.391+z*.631)+.194*cos(z*1.348-x*.197)+.114*sin(z*1.581+x*.86)
        y=cliff+.141*wave*strength+.573*ripple
        if breaking:
            y+=(2.996+.273*wave+.187*lip)/(1+.187*z*z)
            y-=max(0,z-4.1)*.747
        y-=max(0,abs(x)-27.21)*2.281
        y-=max(0,z-53.42)*3.017
        return (x,y,z+curve*strength)
    points=[[p(x,z) for x in xs] for z in zs]
    norms=[]
    for j,row in enumerate(points):
        ns=[]
        for i,_ in enumerate(row):
            dx=sub(row[min(i+1,len(row)-1)],row[max(i-1,0)])
            dz=sub(points[min(j+1,len(zs)-1)][i],points[max(j-1,0)][i])
            ns.append(unit(cross(dz,dx)))
        norms.append(ns)
    for j in range(len(zs)-1):
        for i in range(len(xs)-1):
            ij=((j+1,i),(j+1,i+1),(j,i+1),(j,i))
            verts=[points[z][x] for z,x in ij]
            ns=[norms[z][x] for z,x in ij]
            uv=[(xs[x],zs[z]*1.3) for z,x in ij]
            g.poly("sea",verts,normals=ns,uv=uv)
            if breaking and -1.81<=zs[j]<7.2:
                foam=[(xs[x],(zs[z]+1.81)/9.01) for z,x in ij]
                g.poly("bore",[offset(a,n,.046) for a,n in zip(verts,ns)],normals=ns,uv=foam)
    if not breaking:
        return
    # The low lip carries a thin veil where the wave first folds. Leave
    # enough clearance below the periodic sea to hide the entire parked mesh.
    def lip(x):
        c=p(x,.227)
        y=min(c[1]+1.07,3.546-.123*sin(.791*x))
        return offset(c,Y,-.616),(c[0]+.061,y,c[2]-.233)
    for a,b in zip(xs,xs[1:]):
        p0,q0=lip(a)
        p1,q1=lip(b)
        g.quad("froth",p0,p1,q1,q0,uv=((a,1),(b,1),(b,0),(a,0)))
    # The spray emerges from under the surface. Its moving origin keeps
    # every veil submerged until the lock breaks. It overtakes the crest
    # as white water reaches the far side of the harbour.
    with g.joint("spindrift",MOTION["surge"][2][0],SPRAY),g.frame(sub(SPRAY,START)):
        spray(g,p,xs)


def spray(g,p,xs):
    for j,(m,k,delta) in enumerate((("froth",1.743,-.333),("mist",3.419,-.617),("froth",1.717,.331))):
        def veil(x):
            mid=p(x,delta)
            h=k*(.986+.257*sin(.79*x+j)+.319*sin(1.411*x-j))
            return offset(mid,Y,-.616),add(mid,(.24,h,-.847*k))
        for a,b in zip(xs,xs[1:]):
            p0,q0=veil(a)
            p1,q1=veil(b)
            g.quad(m,p0,p1,q1,q0,uv=((a,1),(b,1),(b,0),(a,0)))


def build(g):
    rng=Random(311359)
    g.world.extend(f"value.hearth_{j} 1" for j in range(SKYLINE))
    with g.frame(CENTRE,turn=THETA):
        with g.section("fisherfolk"):
            homes(g,rng)
        with g.section("haven"):
            breakwater(g,rng)
            belltower(g,rng)
        quay.build(g)
    rise(g)
