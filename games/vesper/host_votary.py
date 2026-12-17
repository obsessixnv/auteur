"""The Votary carries a sealed likeness of the voice it gave away."""
from math import cos, exp, pi, sin, sqrt, tau

from host_art import add, path, bead, palm, bezier
from host_vestment import Choir, paint
from host_thurible import fittings
from host_choir import pipes, cope, sleeves, seal
from host_walk import legs


def hood():
    g=Choir()
    # The open front is cut on the bias. Pulling on the two buttons at
    # the collar gives the opening a long hollow fold on the right.
    levels=[
        (-.241,.198,.197,.082,.084),(-.219,.214,.22,.076,.149),
        (-.182,.197,.211,.059,.358),(-.149,.182,.197,.032,.578),
        (-.111,.176,.198,.016,.669),(-.068,.173,.202,.016,.796),
        (-.015,.172,.209,.017,.823),(.047,.171,.221,.018,.783),
        (.094,.167,.226,.018,.684),(.136,.161,.219,.027,.49),
        (.161,.144,.203,.044,.269),(.174,.132,.197,.06,.152),
        (.188,.125,.178,.073,.064),(.213,.1,.152,.093,.028),
        (.239,.072,.126,.126,.023),(.25,.041,.096,.159,.025),
        (.234,.021,.062,.197,.027),(.201,.009,.038,.227,.029)
    ]
    n=len(levels)-1
    def hood_edge(u,t,above=0):
        k=t*n
        j=max(0,min(n-1,int(k)))
        y,w,d,z,gap=[a+(b-a)*(k-j) for a,b in zip(levels[j],levels[j+1])]
        a=gap+(tau-2*gap)*u
        s,c=sin(a),cos(a)
        wrinkle=.0073*sin(10*a+.27*k)+.0053*cos(18*a-.31*k)+.0032*cos(28*a+.34*k)
        fold=.014*cos(5*a+2.18*t+.66*sin(3*a+2*t))
        r=(wrinkle+fold)*(1-.96*t**2)+above
        edge=(max(0,c)**2)*(.73+.27*cos(u*3.1))
        lift=.0087*sin(a*4+.314*k)+.012*sin(a+1.23*t)
        x=(w+r)*s-.036*t**3+.013*cos(k*.51)*edge
        return x,y+lift,z-(d+r)*c-.051*edge*sin(pi*t)
    g.grid(hood_edge,44,n,"cowl",back=True)
    for edge in (0,1):
        g.thread(path(20,lambda t:hood_edge(edge,t,.003)),.009,"pall",6)
        g.strip(lambda u,t:hood_edge(abs(u-edge),t,.0035),.004,.039,n,2,"selvedge",edge==1)
        g.thread(path(15,lambda t:hood_edge(abs(edge-.046),t,.004)),.0029,"bound",4)
        for t in (.089,.198,.327,.604,.753):
            bead(g,hood_edge(abs(edge-.019),t,.007),.0048)
    for u in (.29,.51,.681):
        g.thread(path(n,lambda t:hood_edge(u,t,.003)),.0038,"pall",4)
    for x in (-1,1):
        a,b=hood_edge(.5+.18*x,.07),hood_edge(.5+.068*x,.089)
        g.thread([a,add(a,(-.018*x,-.065,.024)),add(b,(0,-.071,.019)),b],
                 [.011,.008,.006,.003],"bound",4)
    # A dark lining isolates the facial silhouette in every lighting setup.
    g.orb((0,-.004,-.039),(.134,.192,.122),"black",16,8)
    g.orb((0,-.048,-.125),(.096,.089,.05),"jet",14,6)

    # A cracked funerary mask, collapsed at the temples. The cheekbones
    # drop away from the recesses. The lower jaw moves on a separate hinge.
    levels2=[(-.089,.064,-.208),(-.078,.081,-.213),(-.063,.089,-.219),
             (-.048,.108,-.212),(-.037,.117,-.209),(-.023,.113,-.207),
             (-.013,.111,-.202),(.001,.112,-.2),(.014,.112,-.205),
             (.025,.119,-.217),(.043,.124,-.208),(.068,.123,-.193),
             (.088,.116,-.179),(.116,.101,-.162),(.135,.076,-.146),
             (.151,.067,-.122),(.164,.038,-.095),(.17,.007,-.072)]
    def face(u,v):
        j=round(v*(len(levels2)-1))
        y,w,d=levels2[j]
        a=u*2-1
        x=a*w
        cheek=exp(-((y+.039)/.017)**2-((abs(x)-.083)/.023)**2)
        arch=exp(-((y-.029)/.009)**2-((abs(x)-.064)/.052)**2)
        orbit=exp(-((y-.002)/.021)**2-((abs(x)-.053)/.031)**2)
        nose=exp(-((y+.035)/.049)**2-(x/.019)**2)
        z=d+.118*(1-sqrt(1-a*a*.942))-.017*cheek-.015*arch+.028*orbit-.019*nose
        return x,y+.031*a*a*max(0,1-7*v),z
    g.grid(face,32,len(levels2)-1,"china")
    for s in (-1,1):
        p=(s*.054,.006,-.193)
        g.orb(p,(.038,.023,.023),"jet",13,6)
        g.orb(add(p,(0,-.0007,-.021)),(.011,.0135 if s>0 else .0097,.007),"ember",9,6)
        g.orb(add(p,(0,-.0004,-.025)),(.0032,.009,.0038),"fire",6,4)
        g.thread([(s*.021,.002,-.192),(s*.039,-.012,-.207),(s*.059,-.014,-.209),
                  (s*.079,-.009,-.195),(s*.098,.003,-.169)],
                 [.0036,.0032,.005,.006,.003],"bone",6)
        g.thread([(s*.097,.022,-.159),(s*.088,.031,-.184),(s*.061,.028,-.208),
                  (s*.036,.023,-.219),(s*.021,.013,-.214)],
                 [.007,.01,.009,.007,.003],"china",6)
        # A fine staple catches the two loose ceramic cheek plates.
        g.thread([(s*.078,-.027,-.205),(s*.079,-.034,-.205),
                  (s*.09,-.038,-.193),(s*.094,-.046,-.175)],
                 [.0018,.0027,.0025,.0017],"brass",4)
        g.thread([(s*.046,-.007,-.214),(s*.057,-.028,-.215),
                  (s*.052,-.044,-.211),(s*.04,-.069,-.212)],
                 [.0037,.0033,.0021,.0008],"lacquer",4)
        g.thread([(s*.089,-.031,-.184),(s*.072,-.041,-.204),(s*.065,-.073,-.189)],
                 [.0032,.0052,.0009],"bone",4)
        # Chipped incisal edge, set back into the shadow of the lips.
        for j in range(4):
            if j==2 and s<0:continue
            x=s*(.008+.014*j)
            z=-.207+.0011*j*j
            y=-.083+.003*j+.004*sin(17*j+s)
            g.thread([(x,y+.004,z),(x,y-.009,z-.001),
                      (x*.91,y-.016-.004*sin(5*j+s),z-.003)],
                     [.0084,.0068,.0048],"ivory",5)
        g.thread([(s*.003,-.022,-.225),(s*.006,-.044,-.234),(s*.012,-.061,-.23),
                  (s*.014,-.066,-.224)],[.001,.005,.008,.001],"jet",6)
        g.thread([(s*.097,-.018,-.154),(s*.093,-.035,-.169),(s*.089,-.052,-.149),
                  (s*.082,-.071,-.125),(s*.079,-.088,-.122)],
                 [.009,.015,.013,.008,.005],"bone",5)
    g.thread([(-.016,-.016,-.211),(-.008,-.045,-.234),(.013,-.054,-.233),
              (.02,-.067,-.221),(.042,-.081,-.206)],.0014,"patina",4)
    # The burial tape slides down over the sockets. Fine copper wire
    # runs under the binding and disappears into the corners of the eyes.
    def tie(a,b,j):
        x=2*a-1
        tilt=.027*x*(1 if j==0 else -.76)
        return (.115*x,.019+.026*j+.054*b+tilt+.006*sin(8*a+.41*j),
                -.237+.074*x*x+.008*j-.004*sin(b*6.28+.914*j)+.071*abs(x)**6)
    for j in range(3):
        g.grid(lambda u,v:tie(u,v,j),14,3,"bound" if j==1 else "veil",back=True)
        g.thread(path(14,lambda u:tie(u,.041,j)),.0029,"night",4)
    for k in range(5):
        a=.151+.173*k
        p=tie(a,.81,2)
        b=tie(a+.018,.062,0)
        g.thread([p,add(tie(a,.5,1),(0,0,-.014)),add(b,(0,-.011,-.005))],
                 [.0024,.0022,.0014],"brass",4)
    for s in (-1,1):
        for j in range(2):
            x=s*(.094+.021*j)
            g.thread([(s*.11,.007,-.159),(x,-.054,-.187),
                      (s*(.082+.017*j),-.119,-.177),(s*(.074+.014*j),-.173,-.131)],
                     [.008,.011,.007,.002],"bound" if j else "tendon",5)
        g.thread([(s*.061,-.053,-.214),(s*.058,-.085,-.214),
                  (s*.051,-.142,-.197),(s*.032,-.147,-.191)],
                 [.0021,.0031,.0032,.001],"brass",5)
    pipes(g)
    g.save("hood","A torn velvet hood crowned by the broken rank of eleven pipes")


def jaw():
    g=Choir()
    # The joint is .064 m below and .112 m ahead of the eye line.
    for s in (-1,1):
        g.thread([(s*.084,.019,.012),(s*.085,-.037,-.004),(s*.063,-.059,-.049),
                  (s*.033,-.074,-.083),(0,-.075,-.094)],
                 [.013,.019,.015,.017,.018],"bone",7)
        for j in range(4):
            if j==1 and s>0:continue
            x=.008+.012*j
            z=-.093+.0014*j*j
            g.thread([(s*x,-.071+.003*j,z),(s*x,-.055+.003*j,z-.004),
                      (s*x,-.039-.006*cos(j+s)+.001*j,z-.003)],
                     [.007,.0065,.0029],"ivory",5)
        g.thread([(s*.076,.047,-.059),(s*.085,.011,-.031),
                  (s*.063,-.039,-.049),(s*.047,-.093,-.064)],
                 [.0034,.0051,.004,.0011],"tendon",4)
    g.orb((0,-.075,-.093),(.039,.022,.023),"china",10,5)
    g.thread([(-.047,-.051,-.089),(-.028,-.092,-.102),(.041,-.059,-.091)],.0024,"brass",4)
    g.save("mandible","Cracked porcelain jaw bound by two thin wires")

def habit():
    g=Choir()
    cuts=[(-.481,.257,.206,.047),(-.444,.249,.197,.038),(-.407,.236,.192,.032),
          (-.373,.219,.171,.025),(-.345,.191,.144,.012),(-.309,.192,.148,.014),
          (-.282,.211,.157,.021),(-.261,.197,.151,.02),(-.23,.209,.154,.012),
          (-.184,.202,.149,.006),(-.111,.198,.155,-.009),(-.051,.235,.176,-.007),
          (.056,.247,.179,.008),(.113,.252,.183,.017),(.204,.261,.191,.014),
          (.243,.243,.185,.002),(.298,.212,.17,-.017),(.341,.151,.137,-.061),
          (.392,.109,.13,-.081),(.452,.095,.106,-.112)]
    def fold(p,a,j):
        x,y,z=p
        slack=.003+.011*exp(-((y+.256)/.16)**2)
        return x,y+.013*cos(3*a+.56*j),z+slack*sin(11*a-.4*j)
    g.pleat(cuts,"habit",28,depth=.0095,lobes=8,twist=.248,warp=fold)
    for k in range(3):
        def cord(a):
            p=tau*a
            return .212*sin(p),-.341+.019*k+.021*sin(2*p+k),-.168*cos(p)+.01
        g.thread(path(21,cord),.012 if k else .018,"bound" if k else "leather",5)
    cope(g)
    for s in (-1,1):
        # The shoulder harness retains the reliquary when the hands let go.
        g.thread([(s*.054,.14,-.209),(s*.139,.173,-.191),(s*.205,.206,-.146),
                  (s*.291,.177,.084),(s*.241,-.056,.174),
                  (s*.112,-.241,.178)],.016,"leather",6)
        g.thread([(s*.034,.141,-.205),(s*.156,.191,-.193),
                  (s*.214,.211,-.151)],.004,"brass",4)
        links=bezier((s*.193,.186,-.197),(s*.228,-.028,-.229),
                     (s*.169,.011,-.317),(s*.088,.107,-.344),11)
        g.chain(links,.0049)
        for end in (links[0],links[-1]):
            g.circlet(end,.018,.005,"brass",n=9,sides=5)
        anchor=(s*.314,.112,-.148)
        chain=bezier((s*.193,.186,-.197),(s*.245,.021,-.231),
                     (s*.332,-.052,-.217),anchor,10)
        g.chain(chain,.0041)
        g.orb(anchor,(.028,.028,.014),"brass",9,4)
        g.gem(add(anchor,(0,0,-.013)),.014,.018,"patina")
        bead(g,(s*.194,.188,-.181),.021,"brass")
        g.gem((s*.194,.181,-.2),.011,.021,"patina")
    # The leather cincture covers the seam where four panels divide.
    g.ring(-.298,.228,.186,.078,"leather",z=.012,n=24,edge="gold")
    g.ring(-.292,.232,.191,.031,"brocade",z=.012,n=24)
    g.circlet((0,-.309,-.185),.059,.011,"brass",n=18,sides=5)
    g.gem((0,-.309,-.193),.034,.061,"gold")
    g.gem((0,-.309,-.216),.016,.031,"patina")
    for s in (-1,1):
        for i in range(5):
            p=.287*i+.439
            bead(g,(s*.234*sin(p),-.292-.007*cos(i),.013-.193*cos(p)),.007,"edge")
    g.save("pilgrim","Funeral habit with gathered waist, crossed harness and a second embroidered collar")


def sleeve():
    g=Choir()
    g.pleat([(-.429,.088,.087,0),(-.411,.118,.123,.007),(-.383,.116,.115,.005),
             (-.341,.123,.112,.012),(-.325,.109,.12,.021),(-.283,.122,.121,.011),
             (-.236,.091,.111,.003),(-.198,.111,.103,0),(-.171,.129,.114,0),
             (-.102,.135,.134,0),(-.047,.142,.133,.008),(.011,.13,.124,.006),
             (.064,.101,.112,.001),(.099,.06,.073,0)],
            "habit",20,depth=.009,lobes=6,twist=.428,
            warp=lambda p,a,i:(.871*p[0],p[1],.871*p[2]))
    g.ring(-.35,.124,.129,.047,"selvedge",z=.012,n=18,edge="brass")
    g.ring(-.399,.13,.128,.021,"bound",z=.008,n=15)
    for k in range(4):
        a=tau*(k+.044)/4
        c,s=cos(a),sin(a)
        g.thread([(.127*s,-.397,-.129*c),(.125*s,-.452,-.123*c),
                  (.118*s,-.464-.027*sin(k+.37),-.129*c)],
                 [.007,.005,.002],"bound",4)
    sleeves(g)
    g.save("sleeve","Tapered folds on the upper arm, tacked to a woven cuff")
    g=Choir()
    g.cut([(-.446,.035,.038,0),(-.39,.039,.037,.006),(-.351,.037,.035,.007),
           (-.274,.036,.034,.01),(-.168,.052,.042,.007),(-.103,.058,.053,.011),
           (-.051,.065,.063,.008),(.028,.071,.072,0)],"night",12)
    for s in (-1,1):
        g.thread([(s*.046,-.034,-.009),(s*.044,-.061,-.028),
                  (s*.032,-.137,-.03),(s*.035,-.271,-.016),
                  (s*.026,-.355,-.031),(s*.024,-.397,-.016)],
                 [.033,.037,.022,.015,.021,.029],"bone",7)
        g.thread([(s*.044,-.073,-.049),(s*.028,-.136,-.059),
                  (s*.019,-.268,-.035),(s*.031,-.373,-.044)],
                 [.008,.009,.003,.006],"tendon",4)
    for i in range(2):
        g.ring(-.367+.128*i,.057,.058,.038,"bound",n=12,edge="brass")
    g.save("gaunt","Paired exposed forearm bones, two turns of old cloth and a copper binding")
    palm("writ_l",-1)


def relic():
    g=Choir()
    # The mask has no mouth. Its seam catches the votive flame, making
    # the same red line visible as a distance cue throughout the district.
    g.orb((0,0,.007),(.136,.212,.119),"china",20,12)
    def shell(u,v):
        a=tau*u
        d=.123+.019*sin(pi*v)
        x=d*sin(a)
        y=(d+.074)*cos(a)
        return x,y,-.089+.146*v+.011*sin(7*a)*sin(pi*v)
    g.grid(shell,32,5,"brass",back=True)
    for t,mat in ((.049,"gold"),(.831,"iron")):
        g.thread(path(32,lambda u:shell(u,t)),.008,mat,6)
    for k in range(12):
        bead(g,shell((k+.5)/12,.051),.009,"patina" if k%3 else "gold")
    def front(x,y,lift=0):
        z=.007-.119*sqrt(max(.001,1-(x/.136)**2-(y/.212)**2))
        return x,y,min(z,-.09 if abs(y)>.165 else 0)-lift
    for s in (-1,1):
        g.orb(front(s*.059,.039),(.036,.024,.012),"jet",9,5)
        g.thread([front(s*x,y,h)for x,y,h in ((.09,.038,.007),(.07,.059,.011),
                  (.045,.058,.013),(.021,.03,.004))],
                 [.006,.009,.008,.003],"ivory",5)
        g.thread([front(s*x,y,.009)for x,y in ((.057,.029),(.043,-.004),(.049,-.022),
                  (.034,-.047),(.043,-.065),(.039,-.118))],
                 [.009,.007,.006,.005,.003,.001],"lacquer",4)
        g.thread([front(s*(.012+.006*sin(17*t)),.153-.303*t,.006)
                  for t in (0,.157,.29,.43,.58,.7,.82,1)],
                 [.002,.004,.006,.007,.007,.005,.004,.001],"gold",4)
    g.thread([front(.004*sin(12*t),.17-.33*t,.005)for t in [i/16 for i in range(17)]],
             [.003+.009*sin(pi*i/16)for i in range(17)],"ember",6)
    g.thread([front(.005*sin(14*t),.12-.249*t,.016)for t in [i/11 for i in range(12)]],
             .0027,"fire",4)
    g.gem((0,.218,-.044),.024,.049,"brass")
    g.circlet((0,.243,-.017),.029,.006,"brass",n=12,sides=4)
    seal(g,front)
    g.save("relic","Fractured porcelain death mask sealed in a pierced brass ovoid")


def tatters():
    g=Choir()
    def fringe(u,t):
        x=2*u-1
        width=.138+.029*t+.038*sin(t*pi)
        dent=.034*cos(16*u)+.021*sin(23*u)+.024*cos(53*u)
        end=t**5*(.052*x*x+dent)
        fold=.021*cos(12*u+2.86*t)+.015*sin(21*u-.82*t)+.011*cos(34*u+1.8*t)
        pz=.037-.064*t-.096*t*t+fold-.027*sin(pi*t)
        return x*width+.019*sin(5*t)*t,-.691*t+end,pz
    for distal in (False,True):
        g=Choir()
        def hem(t):
            return .464+.536*t if distal else .55*t
        def piece(u,t):
            x,y,z=fringe(u,hem(t))
            return (x,y+.3455,z+.046) if distal else (x,y,z)
        g.grid(piece,27,9,"shroud",back=True,reverse=True,uv=lambda u,v:(u,hem(1-v)))
        for u in (0,1):
            g.thread(path(6,lambda t:piece(u,t)),.0043,"pall",4)
        g.strip(lambda u,t:add(piece(u,t),(0,0,-.005)),.061,.235,9,4,"selvedge",True)
        g.strip(lambda u,t:add(piece(u,t),(0,0,-.006)),.777,.922,9,3,"brocade",True)
        g.thread(path(6,lambda t:piece(.23,t)),.0032,"braid",4)
        if distal:
            def lappet(u,v):
                return add(piece(u,.527+.32*v),(0,0,-.008))
            g.grid(lappet,24,4,"silk",back=True,reverse=True,uv=lambda u,v:(u,1-v))
            for v in (.04,.92):
                g.thread(path(24,lambda u:lappet(u,v)),.0036,"gold",4)
            for k in (1,3,4,7,9,10,12,13,14,15):
                p=piece(k/16,1)
                g.thread([p,add(p,(.006,-.029,.003)),add(p,(-.004,-.043-.014*sin(3*k),.011))],
                         [.004,.0024,.0008],"bound",4)
            g.save("fringe","The knee braid carries the old weight of a frayed silk fringe")
        else:
            def cuff(u,v):
                return add(piece(u,.816+.158*v),(0,0,-.008))
            g.grid(cuff,16,2,"selvedge",back=True,reverse=True,uv=lambda u,v:(v,u))
            for v in (.04,.911):
                g.thread(path(16,lambda u:cuff(u,v)),.0039,"braid",4)
            g.save("tatters","Overlapping panels of a split dalmatic with a heavy braid over the knee")
    g=Choir()
    def drape(u,t):
        a=(2*u-1)*(1.43+.139*t)
        w=.25+.206*t
        z=.167+.207*t
        d=t**4*(.078*abs(sin(6*a+1.4))+.034*cos(13*a)+.019*sin(23*a))
        r=.014*sin(11*a+1.63*t)+.018*cos(16*a-.91*t)
        return (w+r)*sin(a),-.733*t+d,.039+(z+r)*cos(a)
    g.grid(drape,46,13,"cowl",back=True,uv=lambda u,v:(u,1-v))
    for i in range(2):
        def orphrey(u,v):
            t=.5*(u+i)
            a=(2*t-1)*1.547
            return add(drape(t,.641+.169*v),(.009*sin(a),0,.009*cos(a)))
        g.grid(orphrey,23,4,"silk",back=True,uv=lambda u,v:(u,1-v))
        g.thread(path(23,lambda u:orphrey(u,1)),.0052,"gold",5)
    for i in range(7):
        u=(i+1)/8
        g.thread(path(10,lambda t:drape(u,t)),.0048,"night",4)
        g.gem(drape(u,.89),.007,.019,"brass")
    g.save("train","Fluted and ragged return of the long habit")


def votary():
    paint()
    fittings()
    legs(False)
    habit()
    hood()
    jaw()
    sleeve()
    relic()
    tatters()
