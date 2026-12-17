"""The Cantor's keyboard hands, split sleeves and linked scarlet cuffs."""
from math import cos, pi, sin, tau

from cantor_gold import Shrine, path, add, sub, mul, bezier, swing


def _palm():
    m=Shrine()
    m.lathe([(0,y,0,r,d) for y,r,d in ((-.221,.201,.06),(-.203,.233,.07),
             (-.123,.234,.091),(-.042,.213,.093),(.063,.188,.089),(.128,.156,.081),
             (.196,.124,.081),(.236,.114,.071),(.273,.084,.056))],
            ["brass","iron","black","black","lacquer","bone","gold","iron"],16)
    for i in range(4):
        x=(i-1.5)*.117
        for sign in (-1,1):
            wire=bezier((x*.37,.194,sign*.057),(x*.71,.055,sign*.093),
                        (x,-.116,sign*.096),(x,-.181,sign*.044),8)
            m.tube(wire,[.026,.028,.026,.023,.024,.027,.039,.037,.036],
                   "bone" if sign<0 else "ivory",7)
            m.tube([add(p,(.008,0,.026*sign))for p in wire[1:]],.006,"brass",5)
        m.orb((x,-.19,-.018),(.057,.062,.067),"brass",10,6)
        m.circlet((x,-.181,-.078),.031,.006,"edge",n=9,sides=5)
        m.bead((x,-.181,-.079),.016,"garnet")
        m.bead((x,-.181,-.092),.006,"edge")
    for r,z,w,mat in ((.121,-.119,.013,"brass"),(.108,-.127,.007,"edge"),
                      (.082,-.129,.006,"gold")):
        m.circlet((0,-.041,z),r,w,mat,n=21,sides=6)
    for j in range(13):
        a=tau*j/13
        s,c=sin(a),cos(a)
        m.tube([(.088*s,-.041+.088*c,-.128),(.104*s,-.041+.104*c,-.132),
                (.145*s,-.041+.145*c,-.104)],[.005,.011,.003],
               "gold" if j%2 else "silver",5)
    m.setting((0,-.04,-.136),.044,.086,"honey",12,.008)
    m.rose((0,-.04,-.161),.013,.051,.003,"fire",6)
    for s in (-1,1):
        m.wire((s*.128,.087,-.092),(s*.039,.229,-.112),
               (s*.034,.069,-.145),(0,.037,-.126),.007,"edge",8,5)
    m.save("palm","Anatomical keyboard hand and star wheel of captive flame")


def _digit(j,thumb=False,ring=False):
    m=Shrine()
    length=(.286,.211,.165)[j]
    radius=(.052,.044,.038)[j]
    if thumb:
        length=(.204,.165,.148)[j]
        radius*=1.14
    def shape(y):
        return .011*sin(y*pi)+y*.008
    radii=((1,.73),(.917,.907),(.771,.868),(.633,.616),
           (.408,.554),(.307,.591),(.223,.813),(.151,.848),(.084,1.016),(0,.986),(-.078,.696))
    finish=["brass","gold","bone","ivory","bone","ivory","brass","edge","iron","brass"]
    if j==2:
        # A low dome rolls the rim around the pad. The narrow dark
        # channel in its centre sets off the tiny chased gold rosette.
        radii=((1.113,.065),(1.109,.203),(1.095,.378),(1.067,.551),
               (1.034,.671),(1.007,.713)) + radii
        finish=["gold","brass","gold","edge","brass","gold"]+finish
        for k in range(5):
            def ray(t):
                a=tau*k/5+.31*sin(pi*t)
                h=1.114-.053*t*t
                d=radius*(.111+.47*t)
                return d*sin(a),-length*h,shape(h)+.934*d*cos(a)
            m.tube(path(4,ray),[.001,.002,.003,.002,.001],"edge",4)
        m.bead((0,-1.114*length,shape(1.114)),.006,"garnet",7)
    m.lathe([(0,-length*y,shape(y),radius*r,radius*r*.934)for y,r in radii],
             finish,12 if j==2 else 9)
    m.orb((0,0,.003),(radius*.816,radius*.702,radius*.866),"iron",8,5)
    for s in (-1,1):
        m.tube([(s*.67*radius,0,.001),(s*radius,0,.001),
                (s*1.04*radius,0,.001)],[radius*.47,radius*.41,radius*.27],"gold",6)
        if j==0:
            m.tube([(s*radius*.42,-length*y,shape(y)-radius*r)
                    for y,r in ((.233,.686),(.431,.527),(.663,.603),(.833,.737))],
                   [.003,.004,.004,.003],"brass",4)
    if ring:
        m.lathe([(0,-length*y,shape(y),radius*r,radius*r)for y,r in
                ((.664,.715),(.634,.981),(.568,1.005),(.423,.988),(.404,.951),(.38,.724))],
                ["brass","edge","gold","brass","gold"],10)
        m.setting((0,-length*.52,shape(.52)-radius),radius*.69,radius*.87,"garnet",10,.005)
    if j==2:
        # A rounded thimble of old gilt over the end of the last bone.
        r=radius
        def nail(u,v):
            x=2*u-1
            q=.161+.914*v-.089*v**3*x*x
            w=r*(.422+.219*sin(v*pi))
            y=-length*q
            z=shape(q)-r*(.629+.224*v+.239*cos(x*pi*.57))
            return x*w,y,z
        m.grid(nail,7,6,"gold",reverse=True,back=True)
        for u in (0,1):
            m.tube(path(6,lambda v:nail(u,v)),.0037,"brass",5)
        m.tube(path(7,lambda u:nail(u,1)),.0038,"edge",5)
        m.tube(path(5,lambda t:nail(.5,.31+.57*t)),[.002,.003,.004,.003,.002,.001],"silver",4)
        m.rose(nail(.5,.254),.007,.012,.007,"garnet",6)
        for side in (-1,1):
            m.tube(path(6,lambda t:nail(.5+side*.294*sin(pi*t)**.82,.319+.441*t)),
                   [.001,.0017,.002,.0024,.002,.0017,.001],"edge",4)
    key="thumb" if thumb else "signet" if ring else "digit"
    m.save(key+str(j),"Crowned phalanx with ivory tendons and a fluted brass knuckle")


def _wrist():
    m=Shrine()
    for side in (-1,1):
        wire=bezier((side*.084,-.014,0),(side*.179,-.166,-.032),
                    (side*.069,-.927,-.063),(side*.069,-1.398,.015),15)
        m.tube(wire,[.092,.096,.083,.061,.055,.048,.045,.041,.045,
                     .044,.048,.051,.054,.058,.068,.061],"bone",13)
        m.wire((side*.129,-.16,.071),(side*.138,-.471,.129),
               (side*.042,-.824,.092),(side*.079,-1.381,.074),.021,"lacquer")
        edge=[add(p,(-side*.031,0,-.038))for p in wire[2:14]]
        m.tube(edge,.011,"gold",5)
        m.tube([add(p,(side*.021,0,-.009)) for p in edge],.006,"brass",5)
        m.tube(wire[3:5],[.069,.061],"gold",11)
        m.tube(wire[8:10],[.052,.055],"brass",11)
    # Braided tendons are fixed to the wrist before the loose silks begin.
    for j in range(3):
        def spiral(t):
            a=2.04*tau*t+tau*j/3
            return .152*sin(a),-.104-.477*t,-.026-.092*cos(a)
        m.tube(path(17,spiral),.007,"brass" if j else "ruby",5)
    levels=((-1.446,.106),(-1.392,.137),(-1.344,.161),(-1.295,.162),(-1.276,.157),
            (-1.229,.144),(-1.201,.158),(-1.142,.156),(-1.086,.164),(-1.041,.16),(-1.017,.141))
    m.lathe([(0,y,0,r,r*.91) for y,r in levels],
            ["iron","gold","black","brass","ruby","ruby","ruby","brass","edge","iron"],
            21,lambda u,v:1+.023*cos(u*tau*7+.87*v))
    for k in range(7):
        x,z=swing(k*tau/7)
        m.rose((x*.148,-1.216,z*.143),.024,.096,.037,"gold",7)
        m.bead((x*.153,-1.199,z*.155),.022,"garnet",6)
        m.bead((x*.166,-1.199,z*.164),.01,"edge",5)
    for j in range(2):
        m.tube(path(24,lambda t:(.163*sin(tau*t),-1.32+.221*j+.016*sin(7*tau*t),
                                   -.153*cos(tau*t))),.01,"gold",5)
    m.save("radius","Twin forearm bones, scarlet tendons and jewelled wrist cuff")


def _sleeve():
    m=Shrine()
    # Broad, puckered black and crimson falls at the elbow with a separate
    # free bell. Smaller independent silks are pinned to each wrist.
    for i in range(4):
        h=.778+.269*sin(1.81*i)+.211*(i%2)
        x=(i-1.5)*.09
        def strip(u,v):
            a=2*u-1
            w=.084+.016*sin(v*4+i)
            return (x*(1+.513*v)+a*w+.073*sin(5*v+i),
                    -.042-h*v+.095*v**6*(.57*sin(9*u+i)+.34*sin(22*u-.3)+.537*u),
                    .037+.19*v+.127*sin(2.4*v+i)+.026*cos(8*u+.92*v)+.012*sin(16*u))
        m.grid(strip,10,12,("brocade","night","silk","night")[i],back=True,
               reverse=True,uv=lambda u,v:(u,1-v))
        for u in (0,1):
            m.tube(path(12,lambda t:strip(u,t)),.006,"brass"if u==0 else "gold",5)
    m.links(lambda t:(.021*sin(t*pi),-.783*t,.002-.044*sin(t*pi)),12,.008)
    m.bell((.02,-.992,.022),.139)
    m.circlet((.021,-.782,.022),.027,.007,"gold",n=12,sides=5)
    m.save("sleeve","Split velvet sleeve and small bell on a chain at the elbow")


def _scarlet(upper):
    m=Shrine()
    if upper:
        # A loose knot pressed into the cuff wraps three lengths of silk.
        for j in range(3):
            m.tube(path(16,lambda t:(.119*sin(tau*t)*cos(.38*j),
                -.04+.069*cos(tau*t)+.061*sin(tau*t)*sin(j*2.7),.051*sin(tau*t+j))),
                .032,"ruby" if j else "brocade",7)
        m.setting((0,-.033,-.074),.044,.057,"garnet",9,.008)
        m.setting((0,-.655,.106),.052,.041,"garnet",10,.006)
        m.orb((0,-.655,.147),(.079,.041,.046),"ruby",12,5)
    # Both cuts gather at the same gilt clasp. Its overlap conceals the
    # small dihedral angle between the two lengths when the hand turns.
    for side in (-1,1):
        def panel(u,v):
            t=v*.5+(0 if upper else .5)
            a=2*u-1
            end=0 if upper else v**5
            w=.058+.011*sin(5.83*t+side)
            x=a*w+side*(.064+.082*t+.029*sin(7*t+.953*side))
            x+=.017*sin(t*12)+.027*sin(17*t)*a
            x+=end*(.036*side+.012*cos(13*u+side))
            y=-.655*v+end*(.073+.057*side+.023*sin(11*u+side)+.036*a)
            z=.147*v+.041*sin(9*t+1.231*side)+.019*cos(7*u+2.6*t)
            z+=.015*sin(16*u+.717*t)-.059*sin(6*t)*a
            pinch=(1-abs(2*t-1))**3
            x=x*(1-.879*pinch)+.026*a*pinch
            z=z*(1-.907*pinch)+(.147*v+.006*side)*.907*pinch
            return x,y,z
        m.grid(panel,11,14,"ruby"if side>0 else "brocade",
               reverse=True,back=True,uv=lambda u,v:(u,(1-v)*.5+(0 if upper else .5)))
        for u in (0,1):
            m.tube(path(14,lambda t:panel(u,t)),.0043,"gold" if u else "brass",5)
        if not upper:
            m.tube(path(11,lambda u:panel(u,.954)),.0052,"gold",5)
            for k in range(5):
                p=panel(k*.24+.02,.994)
                tip=add(p,(.021*sin(k),-.066-.033*cos(2.202*k+side),.01))
                m.tube([p,add(mul(add(p,tip),.5),(.011,0,.015)),tip],
                       [.006,.005,.002],"silk" if k%2 else "gold",5)
                if k%2:m.bead(tip,.008,"brass")
    m.save("sashes" if upper else "fringe","Paired bias-cut scarlet silk ribbons with fine gilt selvedges")


def hands():
    _palm()
    for j in range(3):
        _digit(j)
        _digit(j,thumb=True)
    _digit(0,ring=True)
    _wrist()
    _sleeve()
    _scarlet(True)
    _scarlet(False)
