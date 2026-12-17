"""Found at different depths. An embalmed leadsman, a bell diver, a powder keeper."""
from math import cos, sin, pi
from random import Random

from foundry import X,Y,Z,angle_at,plus


def crust(m,p,r,rng):
    # A scalloped barnacle, with a chalk lip turned towards the lens.
    x,y,z=p
    t=r*rng.uniform(.46,.79)
    m.pin("tallow",p,(x,y+r*.48,z-r*.97),r,t,n=7,smooth=False)
    m.pin("pitch",(x,y+.39*r,z-r*.94),(x,y+.42*r,z-1.09*r),t*.72,n=6)


def constellation(m,positions,seed):
    rng=Random(seed)
    for x,y,z,r in positions:
        crust(m,(x,y,z),r,rng)
        for i in range(2):
            a=rng.uniform(-pi,pi)
            crust(m,(x+cos(a)*r*1.14,y+sin(a)*r*1.13,z+.006),r*.48,rng)


def skull(m):
    # Pinch the jaw and carve the eyes by embedding the sockets under two
    # separate shelf brows. A brine lens sits inside each black well.
    m.bowl("skin",[
      (.007,.032,.039,0,-.045),(.032,.068,.071,0,-.05),
      (.086,.089,.092,0,-.023),(.13,.109,.106,0,-.012),
      (.175,.1,.104,0,-.009),(.211,.112,.12,0,-.009),
      (.251,.1,.104),(.284,.057,.058)],18)
    for s in (-1,1):
        m.bead("pitch",(.051*s,.16,-.106),(.048,.038,.024),12,5)
        m.bead("brine",(.049*s,.159,-.13),(.017,.0078,.006),10,4)
        m.tube("skin",[(.014*s,.168,-.128),(.06*s,.195,-.121),(.093*s,.192,-.084),
                       (.112*s,.158,-.047)],[.014,.021,.017,.007],7)
        m.tube("tallow",[(.027*s,.111,-.121),(.078*s,.132,-.104),(.103*s,.119,-.066)],
               [.009,.015,.006],8)
        m.bead("skin",(.109*s,.135,.006),(.019,.046,.026),9,4)
        m.torus("brass",(.11*s,.081,.003),Z,.022,.0031,12,5)
    m.pin("tallow",(0,.17,-.124),(0,.105,-.145),.011,.019,n=6,smooth=False)
    m.bead("pitch",(0,.066,-.118),(.064,.036,.021),12,5)
    for i in range(9):
        x=(i-4)/80
        y=.08+(i%3)*.002
        z=-.138+x*x*2
        m.pin("tallow",(x,y,z),(x*.95,y-.011-.009*(i%2),z-.004),.0056,.004,n=5)
        if i not in (2,3,7):
            m.pin("tallow",(x,.041,z),(x,.052+.006*(i%3),z-.004),.005,.002,n=5)


def lead(m):
    skull(m)
    # Torn knitted cap under the lead weights of the sounding net.
    def fold(j,a,p):
        u=1+(.008 if j>3 else .028)*sin(14*a+.48*j)
        return p[0]*u,p[1]+(.004 if j>3 else .011)*sin(2*a+.41*j),p[2]*u
    m.bowl("indra",[(.207,.126,.136),(.222,.13,.142),(.255,.134,.138),
             (.287,.113,.113,-.008,.021),(.312,.084,.085,-.018,.034),
             (.336,.032,.038,-.023,.047)],34,shape=fold)
    m.torus("linen",(0,.216,0),Y,.13,.012,n=23,oval=1.036)
    for x,z,k in ((-.111,.003,.03),(-.088,.079,.12),(.102,.054,.21),(.03,.104,.18)):
        for i in range(3):
            u=x+.009*i
            m.tube("tar",[(u,.248,z),(u*1.06,.105,z+.01),(u*1.15,.011,z+.033),
                      (u*1.15+.022,.002-k,z+.068)],[.013,.018-.001*i,.011,.0023],6)
    constellation(m,[(-.093,.145,-.068,.022),(-.066,.119,-.102,.015),
                     (.092,.043,-.063,.025),(.049,.22,-.124,.016)],986)


def bell(m):
    # Rounded caisson with a bolted flange, aperture, gate lens and air pipes.
    m.bowl("patina",[
        (-.038,.171,.172),(.024,.167,.17),(.069,.181,.18),(.164,.181,.183),
        (.217,.17,.176),(.256,.143,.152),(.282,.117,.123),(.308,.054,.052)],27)
    for y,r,t in [(-.033,.176,.022),(.006,.176,.008),(.22,.172,.008)]:
        m.torus("brass",(0,y,0),Y,r,t,28,7)
    m.pin("wrought",(0,.122,-.148),(0,.122,-.231),.134,.129,n=27)
    m.pin("pitch",(0,.122,-.228),(0,.122,-.235),.114,n=23)
    m.torus("brass",(0,.122,-.222),Z,.125,.02,27,9)
    m.torus("edge",(0,.122,-.239),Z,.104,.006,23,6)
    for i in (-1,0,1):
        m.bead("coal",(i*.038,.122,-.238),(.008,.028-.006*abs(i),.006),8,4)
    for i in range(-2,3):
        h=.122+i*.036
        span=(.114**2-(i*.036)**2)**.5
        m.pin("wrought",(-span,h,-.248),(span,h,-.248),.008,n=7)
    for a in angle_at(12):
        p=(cos(a)*.128,.122+sin(a)*.128,-.24)
        m.pin("edge",p,plus(p,Z,-.008),.009,n=6,smooth=False)
    for s in (-1,1):
        m.pin("wrought",(s*.152,.128,0),(s*.215,.128,0),.068,.055,n=12)
        m.torus("brass",(s*.209,.128,0),X,.051,.011,14,7)
        m.tube("tar",[(s*.211,.116,.01),(s*.229,.029,.022),
                  (s*.19,-.022,.114),(s*.111,-.123,.191)],[.036,.031,.034,.027],10)
        m.tube("wrought",[(s*.164,.202,0),(s*.116,.292,0),(.05*s,.307,0),
                     (0,.316,0)],.015,7)
    m.pin("brass",(0,.291,.002),(0,.339,.002),.046,.031,n=11)
    m.torus("wrought",(0,.371,0),Z,.049,.015,18,8)
    constellation(m,[(.092,.228,-.118,.032),(.139,.21,-.066,.019),
                 (-.126,.025,-.111,.025),(-.036,.257,-.116,.016)],331)


def keeper(m):
    # A black felt sou'wester drooping to the wearer's left. The air filter
    # and long brass sight are asymmetric, read in silhouette at night.
    m.bowl("tar",[(.01,.094,.1),(.083,.108,.122),(.136,.117,.128),
                         (.222,.123,.13),(.281,.086,.091)],18)
    for side in (-1,1):
        x=.056*side
        m.pin("pitch",(x,.15,-.082),(x,.15,-.136),.053,n=11)
        m.torus("patina",(x,.15,-.137),Z,.047,.01,n=16)
    m.pin("coal",(-.056,.15,-.134),(-.056,.15,-.142),.019,n=11)
    m.pin("brass",(.056,.15,-.135),(.056,.15,-.214),.042,.035,n=16)
    m.pin("pitch",(.056,.15,-.212),(.056,.15,-.226),.028,n=12)
    m.pin("coal",(.056,.15,-.224),(.056,.15,-.229),.018,n=12)
    m.tube("tallow",[(0,.092,-.088),(0,.073,-.16),(0,.008,-.25),
                        (0,-.052,-.264)],[(.083,.076),(.065,.067),(.029,.031),(.005,.007)],13)
    for i in range(4):
        for s in (-1,1):
            m.bead("pitch",((.063-i*.008)*s,.065-i*.012,-.168-.018*i),.007,7,3)
    def brim(i,a,p):
        return p[0],p[1]+.035*cos(a+.8)-.023*sin(2*a)+.08*p[0],p[2]
    m.bowl("wrought",[(.184,.121,.137),(.19,.254,.283),(.199,.26,.282),
            (.212,.236,.263),(.237,.134,.158),(.283,.112,.139),(.345,.061,.092,.03,.021),
            (.369,.041,.046,.051,.04)],28,shape=brim)
    m.torus("hide",(0,.246,0),Y,.137,.018,n=20,oval=1.08)
    m.tube("brass",[(-.114,.242,-.079),(-.14,.316,-.052),(-.149,.457,.069)],
           [.016,.013,.004],6)
    for i in range(7):
        a=(-.145,.307+i*.019,-.05+i*.016)
        m.tube("tallow",[a,plus(a,Z,.055),plus(plus(a,Y,.051),Z,.115)],[.012,.011,.0019],5)
    constellation(m,[(-.103,.081,-.057,.025),(-.091,.111,-.086,.018)],108)
