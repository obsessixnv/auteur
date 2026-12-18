"""Last approach. A marine chapel over twin discharging spillways."""
from math import cos,sin,pi,tau,sqrt
from random import Random

from castle.plan import BY_NAME
from castle.stonework import O,Y,Z
from castle.gothic import crown,chain,band,lancet,arch_points
from castle.ornament import cascade
from castle.rigging import lantern
from castle.glass import project
from castle.weathering import stain
from castle.foundry import flywheel


def moulding(g,r,rise,spring,*,depth,stone="shell",scale=1):
    """Three receding courses on engaged, bundled columns."""
    k=scale
    with g.frame((0,spring,depth)):
        for dr,width,d0,d1,m,gap in (
            (.021,.185,-.103,.174,"cold",0),
            (.041,.076,.141,.227,"patina",0),
            (.154,.229,-.117,.283,stone,.022),
            (.411,.188,-.093,.393,stone,0),
            (.431,.057,.342,.471,"patina",0),
            (.643,.226,-.139,.467,stone,.023),
            (.841,.097,.083,.526,"patina",0),
        ):
            band(g,m,r,rise,width*k,d0*k,d1*k,steps=12,inset=dr*k,backs=False,gaps=gap*k)
        # One round boss per voussoir. Its mate on the other side falls at
        # the same height because the two hoods share their spring line.
        pts=arch_points(r,rise,.744*k,24)
        for side in (-1,1):
            for i in range(1,24,2):
                dx,dy=pts[i]
                g.pole("bronze",(side*dx,dy,.412*k),(side*dx,dy,.539*k),.068*k,r2=.043*k,sides=6)
        c=(rise*rise-r*r)/(2*r)
        top=sqrt((r+c+.971*k)**2-c*c)
        g.prism("patina",[(-.166*k,rise-.14*k),(.166*k,rise-.14*k),
                         (.337*k,top+.123*k),(-.337*k,top+.123*k)],.267*k,.62*k)
        g.ring(stone,(0,top-.24*k,.66*k),.257*k,.112*k,.119*k,steps=12,back=False)
        g.pole("bronze",(0,top-.24*k,.62*k),(0,top-.24*k,.798*k),.089*k,sides=7)
    for sign in (-1,1):
        for j,(dr,z) in enumerate(((.121,.089),(.385,.197),(.704,.33))):
            x=sign*(r+dr*k)
            a=depth+z*k
            rr=(.1,.139,.161)[j]*k
            g.lathe(stone if j!=1 else "patina",(x,0,a),
                    [(.171,rr*1.32),(.381,rr*1.36),(.451,rr*1.03),
                     (spring-.351,rr),(spring-.251,rr*1.31),(spring-.109,rr*1.52)],
                     sides=7,cap=False)
            for h in (.497,spring*.48,spring-.413):
                g.lathe("bronze",(x,h,a),[(-.033,rr*1.166),(.041,rr*1.166)],sides=7,cap=False)
        x=sign*(r+.474*k)
        for y,w,d,h,m in ((.09,.954,.746,.183,stone),(.241,.896,.673,.111,"patina"),
                          (spring-.113,.89,.756,.203,"patina"),(spring+.043,.941,.847,.146,stone)):
            g.box(m,(x,y,depth+.093*k),(w*k,h,d*k),omit="n")


def portal(g):
    with g.section("west_portal"):
        with g.frame((-2,23,-18.68)):
            moulding(g,3.015,4.981,3.62,depth=.743)
            # A broad weather ledge on corbels bridges the old opening.
            for x in (-7.81,-5.7,-3.67,-1.47,.65,2.77,4.83,6.91,9.01,11.06):
                g.beam("shell",(x,10.29,.21),(x,10.743,1.311),.396,.379)
            for y,d,h,m in ((10.721,1.518,.157,"shell"),(10.876,1.591,.151,"patina"),
                            (11.074,1.435,.133,"shell")):
                g.box(m,(1.89,y,.687),(21.88,h,d),omit="n")
            for j in range(38):
                x=-8.646+j*.572
                g.box("stone" if j%4 else "shell",(x,10.602,1.288),(.319,.298,.387),omit="tn")
            # Votive lights throw a little gold across the recessed arch.
            for sign in (-1,1):
                foot=sign*3.911
                g.box("stone",(foot,-.189,.593),(1.788,.383,1.407))
                g.box("patina",(foot,-.409,.635),(1.673,.129,1.328))
                for u in (-.475,.475):
                    g.beam("shell",(foot+u,-1.647,.189),(foot+u,-.489,1.149),.352,.381)
                p=(sign*3.786,2.88,1.259)
                g.beam("patina",(sign*3.768,2.24,.961),(p[0],2.467,1.236),.104)
                lantern(g,p,scale=1.073,light=12470,radius=6.9,bracket=.453)
                chain(g,(p[0],3.422,1.219),(p[0],3.871,1.079),.071)
            # Three panels crack the broad flat wall. Narrow cuts keep the
            # heraldic niches dimmer than the guiding lanterns at the door.
            for x in (-6.95,6.87,10.1):
                with g.frame((x,8.514,.97)):
                    g.box("shell",(0,.086,.117),(2.43,.178,.492),omit="n")
                    g.box("patina",(0,.231,.184),(2.16,.093,.438),omit="n")
                    for u in (-.913,.913):
                        g.beam("stone",(u,-.436,-.139),(u,-.007,.219),.154,.193)
                    g.prism("patina",[(-1.073,.245),(1.073,.245),(0,1.011)],-.111,.29)
                    g.prism("shell",[(-.913,.252),(.913,.252),(0,.911)],.261,.394)
                    g.ring("patina",(0,.513,.449),.151,.089,.092,steps=10,back=False)
            # A series of stone tangs support wrought-iron rain chains.
            for x in (-8.417,-5.952,5.507,8.493,11.501):
                g.box("shell",(x,9.993,.795),(.331,1.19,.647))
                g.box("patina",(x,9.404,1.127),(.357,.201,.341))
                chain(g,(x,9.451,1.224),(x+.042,1.99,1.166),.104)
                g.pole("bronze",(x,1.697,1.171),(x,2.046,1.171),.101,r2=.131,sides=7)
        for x,z in ((-6.92,-18.01),(-9.24,-18.06),(5.21,-17.88),(8.41,-18.15)):
            stain(g,"lime",(x,29.24,z),(4.62,7.871),wall=True,opacity=.64,depth=1.687,gain=.213)
        for x in (-5.89,2.03):
            stain(g,"rust",(x,29.87,-17.881),(2.034,6.044),wall=True,depth=1.07,opacity=.41,gain=.64)


def corona(g):
    """Deep stone rays around the mechanical rose and its twin bellows."""
    with g.section("tide_dial_gable"):
        with g.frame((0,38.648,-18.68)):
            g.ring("shell",O,3.603,.318,.772,steps=48,back=False)
            g.ring("cold",O,3.907,.261,.464,steps=48,back=False)
            g.ring("patina",(0,0,.338),3.802,.108,.379,steps=48,back=False)
            g.ring("shell",(0,0,.181),4.043,.114,.331,steps=48,back=False)
            for i in range(36):
                u=cos(tau*i/36)
                v=sin(tau*i/36)
                with g.frame(axes=((u,v,0),(-v,u,0),Z)):
                    g.box("bronze",(3.611,0,.422),(.283,.093,.129),omit="n")
                    if i%3==0:
                        g.prism("patina",[(3.893,-.149),(4.086,-.194),(4.492,0),
                                          (4.086,.194),(3.893,.149)],.137,.487)
                        g.pole("bronze",(4.099,0,.427),(4.099,0,.586),.079,sides=7)
            g.box("stone",(0,-4.213,.316),(1.417,.201,.7))
        for sign in (-1,1):
            with g.frame((0,34.02,-18.641)):
                for j,(x,w,h) in enumerate(((4.963,.641,5.77),(6.527,.583,4.44),
                                          (7.959,.538,3.17),(9.287,.477,2.171))):
                    with g.frame((sign*x,.271,.216)):
                        lancet(g,O,w,h,fill="votive",trim="shell",frame=.127,depth=.197,order=1)
                        if j<3:
                            r=.394*w
                            g.ring("patina",(0,h-w*1.149,.171),r,.062,.093,steps=10,back=False)
                            g.box("patina",(0,.473*(h-w*1.59),.097),(.071,h-w*1.57,.14),omit="btn")
                            g.box("stone",(0,.682,.167),(w*2.282,.157,.219),omit="n")
                # A shallow water table lifts from the two outer pinnacles.
                g.beam("shell",(.463*sign,11.89,.349),(11.149*sign,4.522,.349),.284,.464)
                for j in range(9):
                    x=sign*(1.53+1.106*j)
                    y=12.364-.689*abs(x)
                    g.box("patina",(x,y,.419),(.169,.437,.316),omit="n")
            with g.frame((sign*10.56,16.3,-17.928)):
                g.lathe("wall",O,[(0,.809),(4.84,.723),(8.19,.621),(15.98,.49),(19.48,.46)],
                        sides=8,smooth=False)
                for h,r in ((5.966,.791),(8.436,.683),(14.26,.641),(17.43,.597),(19.457,.571)):
                    g.lathe("shell",(0,h,0),[(0,r),(.217,r*1.064)],sides=8,smooth=False,cap=False)
                for x in (-.321,.321):
                    g.pole("stone",(x,8.27,.438),(x,19.36,.391),.077,sides=6,cap=False)
                crown(g,(0,19.607,0),.736,4.778,facets=7)
                g.pole("bronze",(0,24.241,0),(0,25.223,0),.064,r2=.01,sides=5)
            chain(g,(sign*10.612,35.04,-17.28),(sign*4.033,34.671,-17.42),.074,sag=1.31,style=0)
        # A cool shaft from the circular light falls just outside the portal.
        project(g,(0,38.247,-17.49),(-.12,-1,.736),(5.331,5.331),21.817,1.14,.0081,"opal")


def mask(g,c,size):
    """The stone lip below a cracked copper mask. Flow emerges at the jaw."""
    k=size
    def p(x,y,z):
        return x*k,y*k,z*k
    with g.frame(c):
        g.box("shell",p(0,-.041,-.38),p(2.404,1.937,1.127),omit="n")
        g.box("votive",p(0,.01,.217),p(1.499,1.411,.189),omit="n")
        with g.frame(p(0,-.064,.287)):
            band(g,"cold",.59*k,.647*k,.129*k,-.091*k,.28*k,steps=7,backs=False)
            band(g,"patina",.712*k,.748*k,.135*k,.04*k,.337*k,steps=7,backs=False)
        for s in (-1,1):
            g.beam("patina",p(s*.831,-.644,.273),p(s*.831,.938,.14),.211*k,.379*k)
            g.beam("shell",p(s*1.014,.684,.268),p(s*.178,.434,.658),.267*k,.337*k)
            g.beam("patina",p(s*.929,.861,.341),p(s*.174,.612,.652),.074*k,.136*k)
            g.pole("patina",p(s*.545,.528,.364),p(s*.545,.528,.627),.171*k,sides=8)
            g.pole("bronze",p(s*.545,.528,.619),p(s*.545,.528,.726),.083*k,sides=7)
            g.beam("shell",p(s*.914,.106,.236),p(s*.769,-.719,.527),.213*k,.314*k)
            g.prism("bronze",[(s*x*k,y*k) for x,y in
                    ([(.43,.27),(.63,.27),(.579,-.17)] if s<0 else [(.579,-.17),(.63,.27),(.43,.27)])],
                    .471*k,.614*k)
            g.box("patina",p(s*.618,-.352,.631),p(.164,.46,.789),omit="n")
            g.beam("stone",p(s*.936,-1.177,-.261),p(s*.936,-.638,.591),.228*k,.221*k)
        g.box("shell",p(0,-.724,.446),p(1.982,.244,1.197),omit="n")
        g.box("patina",p(0,-.568,.647),p(1.73,.131,.863),omit="n")
        g.prism("patina",[(-.22*k,.652*k),(0,.288*k),(.22*k,.652*k),(0,.939*k)],.453*k,.748*k)
        # The curved top of the free fall projects far enough to clear the
        # lower support arch, then the stream breaks on the sill below.
        g.box("gate_surge",p(0,-.313,.716),p(1.096,.387,.874),omit="nweb")
        cascade(g,(0,-13.311,1.104*k),1.103*k,13.07,m="gate_surge",lip=1.033,section=12)
        for s in (-1,1):
            g.beam("bronze",p(s*.71,-.492,.482),p(s*.711,-.616,1.047),.122,.096)
        g.lamp((0,-.263,1.133*k),(.45,.75,.91),9120,5.71,bulb=.014)
        g.box("wall",(0,-13.686,1.174),(2.812,1.15,3.37))
        g.box("shell",(0,-13.139,1.473),(2.993,.323,3.316))
        g.box("surf",(0,-12.987,1.813),(2.476,.131,2.25),omit="nweb")
        cascade(g,(0,-25.038,2.951),1.524,12.113,m="sluice",lip=.72,section=10)


def spitters(g):
    with g.section("blind_race"):
        for x,k in ((-8.94,.974),(8.082,.948)):
            mask(g,(x,24.589,-17.906),k)
        # Scars where copper and brine reach the old sea wall.
        for x in (-8.966,8.097):
            stain(g,"leak",(x,19.33,-18.337),(4.74,9.15),wall=True,depth=1.21,opacity=.89,gain=.551)
            stain(g,"salt",(x,21.71,-18.41),(3.78,5.03),wall=True,depth=1.28,opacity=.83,gain=.346)


def build(g):
    rng=Random(892735)
    portal(g)
    corona(g)
    spitters(g)
    parapets(g,rng)
    memorials(g,rng)
    winches(g)


def coping(g,x,d,a,b,rng):
    """The cut ends follow the slope of a walk, with individual worn arrises."""
    sharp=rng.uniform(-.041,.039)
    top=rng.uniform(1.165,1.204)
    shoulder=rng.uniform(.219,.304)
    section=[(-.36,1.021),(-.36,1.105),(-shoulder+sharp,top),
             (shoulder+sharp,top),(.364,1.131),(.364,1.018)]
    m=rng.choice(("shell","shell","shell","stone"))
    def points(z):
        return [(x+u,d.height(x,z)+dy,z) for u,dy in section]
    near,far=points(a),points(b)
    with g.shift(rng.random(),rng.random()):
        for i in range(len(near)-1):
            g.quad(m,near[i],far[i],far[i+1],near[i+1])
        g.poly(m,near)
        g.poly(m,list(reversed(far)))


def parapets(g,rng):
    """Tie the corroded posts to a broken line of hand-dressed coping stones."""
    with g.section("pallbearers_road"):
        for name in ("procession","heart_bridge"):
            d=BY_NAME[name]
            for s in (-1,1):
                x=-2+s*3.27
                n=round((d.z1-d.z0)/1.32)
                step=(d.z1-d.z0)/n
                for j in range(n):
                    z=d.z0+j*step
                    coping(g,x,d,z+.014,z+step-.013,rng)
                for j in range(5):
                    z=d.z0+.41+(d.z1-d.z0-.82)*j/4
                    with g.frame((-2+s*3.336,d.height(x,z),z)):
                        g.box("patina",(0,1.471,0),(.683,.178,.683),omit="b")
                        g.box("shell",(0,1.691,0),(.711,.124,.736),omit="b")
                        g.box("patina",(0,1.921,0),(.809,.052,.819),omit="b")
                        for sign in (-1,1):
                            g.pole("bronze",(s*.141,1.486,.301*sign),(s*.141,1.486,.39*sign),.057,sides=6)
                            g.box("iron",(0,1.67,.334*sign),(.089,.361,.057),omit="b")
                        with g.frame((-.364*s,1.456,0),turn=-s*pi*.5):
                            g.ring("patina",O,.118,.043,.081,steps=9,back=False)
                            g.pole("bronze",(0,0,-.093),(0,0,.033),.044,sides=6)
                # A shallow groove carries rainwater off to the sides. Iron
                # straps protect the joints close to the scuppers.
                dx=-2+2.748*s
                g.beam("cold",(dx,d.y0+.006,d.z0),(dx,d.y1+.006,d.z1),.291,.024,front=Y)
                for j in range(4):
                    z=d.z0+(j+.53)*(d.z1-d.z0)/4
                    z+=rng.uniform(-1.1,1.1)
                    g.beam("iron",(dx,d.height(x,z-.311)+.014,z-.311),
                            (dx,d.height(x,z+.311)+.014,z+.311),.319,.043,front=Y)
                    for i in range(-2,3):
                        zz=z+.099*i
                        g.box("patina",(dx,d.height(x,zz)+.046,zz),(.319,.037,.048),omit="b")
                    if j%2:
                        stain(g,"wet",(dx-.441*s,d.height(dx,z),z),(2.723,4.693),
                              turn=rng.uniform(-.314,.314),gain=.47,depth=.519,opacity=.76)
            for j in range(3):
                z=d.z0+(j+.43)*(d.z1-d.z0)/3
                x=-2+rng.uniform(-1.811,1.981)
                stain(g,"salt" if j==1 else "worn",(x,d.height(x,z),z),
                      (rng.uniform(1.864,3.717),3.782),turn=rng.uniform(-1,1),
                      gain=.291 if j==1 else .672,depth=.463,opacity=.614)


def memorials(g,rng):
    """Brass tally plates surround the anchors. A few have fallen away."""
    with g.section("lost_at_sea"):
        for s in (-1,1):
            with g.frame((s*9.96,23,-29),turn=-s*pi*.5):
                for x in (-6.77,-2.27,2.27,6.77):
                    with g.frame((x,0,0)):
                        g.box("patina",(0,.57,.082),(3.938,.151,.353),omit="n")
                        g.box("bronze",(0,.612,.208),(3.894,.033,.131),omit="n")
                        g.box("patina",(0,1.982,.06),(.173,2.411,.063),omit="n")
                        for y in (.831,1.991,3.644):
                            g.box("iron",(0,y,.048),(3.356,.074,.076),omit="n")
                        chain(g,(0,2.937,.211),(0,3.206,.197),.079,m="bronze")
                        # Long vertical uprights and small votive plates break
                        # the strong circle of the stained glass into narrow bays.
                        for sign in (-1,1):
                            u=sign*1.223
                            g.box("patina",(u,1.927,.054),(.071,2.38,.096),omit="n")
                            for j in range(4):
                                y=1.061+j*.482
                                if rng.random()<.19:
                                    continue
                                v=rng.uniform(-.051,.051)
                                g.box("patina",(u+v,y,.109),(.601,.361,.076),omit="n")
                                g.box("votive",(u+v,y,.146),(.532,.319,.03),omit="n")
                                g.box("bronze",(u+v,y+.117,.173),(.331,.036,.034),omit="n")
                            g.box("patina",(1.721*sign,2.07,.152),(.098,2.633,.131),omit="n")
                            for y in (1.017,2.016,3.33):
                                g.pole("bronze",(sign*1.721,y,.201),(sign*1.721,y,.257),.067,sides=6)
                for x in (-4.51,0,4.51):
                    g.box("patina",(x,2.313,.156),(.693,.133,.261),omit="n")
                    g.box("shell",(x,2.407,.154),(.721,.067,.271),omit="n")
                    g.box("patina",(x,3.021,.187),(.064,1.205,.122),omit="n")
                    if x==0:
                        g.box("shell",(x,4.52,.181),(.71,.151,.316),omit="n")
            for z in (-22,-36):
                with g.frame((8*s,23,z)):
                    g.lathe("patina",O,[(.532,.713),(.649,.712),(.781,.604)],sides=8,cap=False)
                    g.lathe("shell",O,[(4.391,.587),(4.533,.741),(4.737,.744),(4.949,.873)],
                            sides=8,cap=False)
                    for h in (1.047,3.689):
                        g.lathe("bronze",O,[(h,.576),(h+.06,.576)],sides=8,cap=False)
        for x,z in ((-5.931,-33.818),(7.613,-29.808),(4.313,-23.249)):
            stain(g,"worn",(x,23,z),(3.676,4.656),turn=x,gain=.419,opacity=.51)
        stain(g,"wet",(-.018,23,-36.451),(7.492,4.717),gain=.632,opacity=.71)


def winches(g):
    """Two battered windlasses transom the final portcullis."""
    with g.section("keeper_windlasses"):
        with g.frame((0,23,-38.704)):
            moulding(g,4.015,5.59,5.2,depth=.137,scale=.719)
            for s in (-1,1):
                x=s*6.37
                with g.frame((x,0,.064)):
                    lancet(g,(0,.327,0),1.427,6.184,frame=.216,fill="votive",trim="shell",depth=.204)
                    for u in (-1.279,1.279):
                        g.beam("patina",(u,.391,.089),(u,4.607,.084),.147,.174)
                    for h in (.48,2.297,3.25):
                        g.box("iron",(0,h,.067),(2.701,.152,.147),omit="n")
                        g.box("bronze",(0,h-.031,.133),(2.689,.033,.064),omit="n")
                    g.box("shell",(0,.113,.013),(3.471,.221,.371),omit="n")
                    g.pole("iron",(0,4.683,-.114),(0,4.683,.549),.721,sides=10)
                    flywheel(g,(0,4.683,.509),1.231,m="patina")
                    chain(g,(-s*2.311,5.8,.401),(0,5.831,.421),.107,sag=.093)
                    chain(g,(s*1.133,4.841,.429),(s*1.131,2.969,.236),.104)
                    # Flat iron counterweight in its guide, just proud of the wall.
                    with g.frame((s*1.117,2.638,.229)):
                        g.box("patina",O,(.437,.906,.196),omit="n")
                        for y in (-.351,.344):
                            g.box("bronze",(0,y,0),(.483,.074,.216),omit="n")
                    g.ring("patina",(0,2.488,.13),.624,.074,.063,steps=13,back=False)
                    g.prism("shell",[(-.179,2.529),(0,1.563),(.179,2.529),(0,2.872)],.134,.221)
                    g.pole("bronze",(0,2.493,.176),(0,2.493,.243),.097,sides=7)
        for x in (-6.37,6.37):
            stain(g,"rust",(x,26.984,-38.5),(3.581,7.416),wall=True,opacity=.66,depth=.856,gain=.67)
