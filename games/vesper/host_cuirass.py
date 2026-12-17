"""Porcelain doors, the release catch and the small bell behind them."""
from math import cos, pi, sin, tau

from host_art import Host, add, bead, bezier, path, swing
from host_vestment import Choir


def gate():
    g=Host()
    # A bronze yoke carries the shoulder bells. Its front carries a
    # recessed case, its back a winding drum and two exposed springs.
    g.cut([(-.611,.401,.323,.016),(-.535,.373,.296,.028),(-.479,.383,.301,.036),
           (-.426,.392,.302,.038),(-.243,.466,.338,.043),(.023,.512,.357,.048),
           (.121,.548,.361,.054),(.266,.583,.349,.064),(.317,.536,.309,.073),
           (.412,.255,.194,.026)],
          ["night","gold","brass","black","iron","brass","iron","brass","iron"],32,8)
    g.orb((0,-.013,-.311),(.333,.365,.078),"jet",24,10)
    g.circlet((0,-.016,-.352),.307,.041,"iron",n=36,sides=8)
    g.circlet((0,-.016,-.383),.291,.013,"brass",n=32)
    g.circlet((0,-.016,-.391),.254,.008,"patina",n=32)
    for k in range(24):
        x,y=swing(tau*k/24)
        g.thread([(.259*x,.259*y-.016,-.393),(.296*x,.296*y-.016,-.393)],
                 [.004,.011],"gold" if k%3==0 else "brass",4)
        if k%3==0:
            bead(g,(.317*x,.317*y-.016,-.398),.017,"edge")
            bead(g,(.246*x,.246*y-.016,-.398),.011,"ember")
    # The rail over the opening takes the sliding shank of the little
    # bell as the guard closes. Two iron jaws hold it to the socket.
    for s in (-1,1):
        g.thread([(s*.082,.285,-.294),(s*.047,.236,-.38),
                  (s*.034,.184,-.408)],[.024,.029,.018],"brass",7)
        bead(g,(s*.042,.216,-.398),.012,"edge")
    g.circlet((0,.202,-.397),.046,.012,"iron",n=18)
    g.ring(-.496,.398,.338,.069,"braid",z=.032,n=24,edge="gold")
    g.ring(-.563,.424,.347,.055,"leather",z=.033,n=24,edge="brass")
    for s in (-1,1):
        for j in range(5):
            y=.238-.103*j
            # The ribs arch over a strip of red leather. A riveted
            # spine at each side receives the hinges on the doors.
            curve=bezier((s*.291,y,-.315),(s*.435,y+.071,-.326),
                         (s*.59,y+.044,-.068),(s*.456,y-.093,.204),8)
            g.thread(curve,.048,"lacquer" if j%2==0 else "night",6)
            g.thread([add(p,(0,.032,-.012))for p in curve],.02,"brass",6)
            bead(g,curve[3],.043,"iron")
            bead(g,add(curve[3],(s*.022,.011,-.03)),.018,"gold")
        g.thread([(s*.34,-.255,-.308),(s*.354,.052,-.311),(s*.343,.247,-.305)],
                 [.037,.041,.046],"iron",8)
        for y in (-.194,.126):
            g.thread([(s*.406,y,-.267),(s*.351,y,-.373)],.041,"brass",7)
            g.thread([(s*.35,y-.044,-.367),(s*.35,y+.051,-.367)],.049,"patina",8)
        # Riveted armour over the two corners of the apron.
        g.thread([(s*.38,-.351,-.127),(s*.26,-.434,-.253),
                  (s*.123,-.462,-.347)],[.044,.053,.019],"brass",7)
        g.gem((s*.202,-.438,-.291),.041,.081,"iron")
        for j in range(3):
            y=.247-j*.173
            g.thread([(s*.452,y,.229),(s*.326,y-.146,.362),
                      (s*.119,y-.256,.382)],[.052,.039,.018],"brass",7)
            g.thread([(s*.411,y-.073,.279),(s*.29,y-.209,.349),
                      (s*.087,y-.301,.356)],[.022,.031,.023],"patina",6)
        g.chain(bezier((s*.384,.107,.296),(s*.537,-.418,.346),
                       (s*.231,-.662,.461),(s*.048,-.363,.385),11),.008)
        g.thread([(s*.219,.33,.238),(s*.153,.062,.374),
                  (s*.144,-.366,.341)],[.071,.058,.032],"iron",8)
        for j in range(8):
            y=-.29+.065*j
            bead(g,(s*.143,y,.417),.015,"edge")
    for k,(r,w,m) in enumerate(((.235,.048,"iron"),(.184,.019,"gold"),(.146,.016,"patina"))):
        g.circlet((0,.026,.376+k*.017),r,w,m,n=27)
    for j in range(12):
        x,y=swing(tau*j/12)
        g.thread([(.082*x,.026+.082*y,.396),(.225*x,.026+.225*y,.417)],
                 [.014,.023],"gold" if j%3==0 else "brass",5)
    g.circlet((0,-.385,-.347),.086,.026,"brass",n=17)
    # A scalloped leather skirt closes the back below the winding drum.
    for j in range(7):
        a=(j-3)*.286
        def flap(u,v):
            angle=a+(u-.5)*.371
            w=.373+.044*v+.023*sin(pi*u)
            y=-.516-v*(.238+.076*sin(pi*u))+.009*cos(3*u)
            return w*sin(angle),y,.038+w*.831*cos(angle)
        g.grid(flap,7,5,"leather" if j%2 else "iron",back=True)
        for e in (0,1):
            g.thread(path(5,lambda t:flap(e,t)),.011,"brass",5)
        g.thread(path(8,lambda t:flap(t,.937)),.008,"gold",5)
        bead(g,flap(.5,.762),.019,"brass")
        bead(g,flap(.5,.178),.014,"patina")
    g.save("gate","The ribbed yoke of the toll keeper, with a round socket for its sacramental bell")


def leaves():
    # The break wanders right across the axis. Give the two lips the
    # same set of points so they meet again when the shutters close.
    cuts=(0,.011,-.006,.018,.009,.027,.012,-.019,-.007,-.021,.003,-.012,
          .014,.002,-.018,.008,-.007,.006,0)
    n=len(cuts)-1
    def seam(t):
        k=min(n-1,max(0,int(t*n)))
        return cuts[k]+(cuts[k+1]-cuts[k])*(t*n-k)
    for s,name in ((-1,"cuirass_l"),(1,"cuirass_r")):
        g=Choir()
        # Positions relative to the hinge pin at (+/-350,-18,-367) mm.
        def curve(u,v,rise=0):
            w=.284+.096*sin(pi*v)+.033*cos(2*pi*v)
            x=(seam(v)+s*.007)*(1-u)+s*w*u
            y=.318-.674*v+.047*sin(pi*u)*cos(pi*v)-.049*u**3*cos(pi*v)
            outside=.011*cos(5.3*v+u*2.7)+.008*sin(1.47+u*5.2)
            z=-.178-.039*sin(pi*v)+.154*u**1.91+outside
            return x-s*.35,y,z-rise
        def rail(pts,width,metal,depth=.009,k=5):
            g.thread([curve(x,y,depth)for x,y in pts],width,metal,k)
        g.grid(curve,15,n,"china",reverse=s>0)
        g.grid(lambda u,v:curve(u,v,-.033),15,n,"iron",reverse=s<0)
        for edge in (0,1):
            g.grid(lambda u,v:curve(edge,v,-.033*u),1,n,"brass",
                   reverse=(s>0)==(edge==1),back=True)
            g.grid(lambda u,v:curve(u,edge,-.033*v),15,1,"edge",
                   reverse=(s>0)==(edge==0),back=True)
            g.thread(path(15,lambda t:curve(t,edge)),.014,"brass",7)
            g.thread(path(n,lambda t:curve(edge,t)),.011,"gold" if edge else "iron",6)
            g.thread(path(n,lambda t:curve(abs(edge-.046),t,.005)),.004,"edge",4)
        # The raised rim doubles as a stop at the two hinge pins.
        for y in (-.221,-.077,.098,.219):
            g.thread([(0,y-.039,0),(0,y+.031,0)],.037,"brass",8)
            bead(g,(0,y+.032,0),.026,"edge")
        g.thread([(0,-.259,0),(0,.259,0)],.015,"iron",7)
        for t in (.129,.307,.653,.867):
            p=curve(.963,t,.008)
            g.thread([p,(0,p[1],0)],.026,"iron",7)
            bead(g,p,.022,"gold")
        # A paired relief of gilded ribs, with the original red enamel
        # surviving in a few of the recesses. Keep the centre pale.
        for j in range(3):
            shift=.104*j
            rail([(.142,.217+shift),(.264,.164+shift),(.421,.132+shift),
                  (.631,.163+shift),(.847,.273+shift)],
                 [.006,.009,.012,.014,.006],"brass")
        rail([(.196,.738),(.227,.614),(.321,.507),(.461,.43),
              (.642,.489),(.743,.611),(.765,.722)],
             [.008,.011,.016,.018,.016,.011,.008],"brass")
        for j in range(4):
            u=.231+.167*j
            rail([(u,.716),(u,.741),(u,.827-.082*abs(.5-u))],
                 [.011,.014,.005],"gold")
        p=curve(.494,.621,.024)
        g.gem(p,.048,.118,"brass")
        g.gem(add(p,(0,0,-.027)),.031,.083,"lacquer")
        bead(g,add(p,(0,.057,-.038)),.011,"patina")
        rail([(.086,.851),(.259,.867),(.508,.913),(.691,.872),(.941,.804)],
             [.006,.013,.022,.012,.007],"gold")
        for u in (.149,.387,.618,.849):
            bead(g,curve(u,.932-.06*u,.008),.013,"brass")
        # Thin undercuts and a few bright wire staples in the glaze.
        cracks=(
            ((0,.307),(.201,.346),(.286,.462),(.337,.411),(.524,.437)),
            ((.965,.317),(.896,.334),(.858,.422),(.744,.404),(.72,.527)),
            ((0,.667),(.157,.723),(.101,.775),(.182,.826),(.236,.967)),
        )
        for j,branch in enumerate(cracks):
            pts=[(x,1-y if s<0 and j!=1 else y)for x,y in branch]
            rail(pts,[.0047,.0041,.0032,.0027,.0011],"jet",.003,4)
            x,y=pts[2]
            rail([(x-.04,y+.011),(x-.027,y-.006),(x+.038,y-.02)],
                 .005,"gold",.005,5)
        for y in (.187,.771):
            p=curve(.176,y,.009)
            bead(g,p,.012,"brass")
        # On the inside two weathered braces join each hinge to the lip.
        for h in (.172,.828):
            rail([(.035,.46 if h<.5 else .59),(.241,.438 if h<.5 else .611),(.606,.353 if h<.5 else .689),
                  (.748,h),(.932,h)],[.013,.018,.024,.017,.029],"brass",-.039,6)
            for u in (.074,.835):
                bead(g,curve(u,h,-.046),.014,"gold")
        g.save(name,"One hinged leaf of a cracked ivory cuirass repaired with golden wire")


def clasp():
    g=Host()
    # A heavy ward pivots down from the centre of the belt.
    g.thread([(-.138,0,0),(.138,0,0)],.036,"iron",9)
    for s in (-1,1):
        g.thread([(s*.091,0,0),(s*.078,.111,-.156),
                  (s*.036,.23,-.224)],[.034,.029,.019],"brass",7)
        bead(g,(s*.118,0,0),.047,"gold")
    g.thread([(0,-.018,.011),(0,.13,-.171),(0,.266,-.232)],
             [.027,.04,.055],"iron",9)
    p=(0,.318,-.232)
    g.orb(p,(.109,.117,.037),"brass",15,7)
    g.circlet(p,.105,.017,"gold",n=18)
    g.circlet(add(p,(0,0,-.032)),.074,.015,"iron",n=17)
    g.gem(add(p,(0,0,-.041)),.052,.089,"lacquer")
    g.gem(add(p,(0,0,-.08)),.018,.044,"ember")
    for j in range(6):
        x,y=swing(tau*j/6)
        bead(g,add(p,(.091*x,.091*y,-.026)),.011,"edge")
    g.save("clasp","The hinged red seal that closes the porcelain leaves")


def sanctus():
    g=Host()
    # The furnace lights the gaps between the ribs of a smaller bell.
    # Its broad bronze bow and round clapper clear the lip of the case.
    g.thread([(0,0,.239),(0,0,.184),(0,0,.039),(0,0,0)],
             [.027,.023,.024,.034],"brass",11)
    g.thread([(0,.026,0),(0,-.067,0)],.029,"gold",9)
    g.circlet((0,.001,0),.037,.009,"gold",n=14)
    g.cut([(-.144,.112,.062,0),(-.129,.118,.066,0),(-.116,.107,.064,0),
           (-.077,.094,.056,0),(-.058,.061,.033,0),(-.046,.044,.031,0)],
          ["brass","edge","brass","gold","brass"],20)
    g.cut([(-.384,.186,.089,0),(-.375,.211,.098,0),(-.358,.214,.097,0),
           (-.341,.185,.091,0),(-.323,.167,.084,0),(-.308,.159,.079,0)],
          ["iron","gold","edge","brass","gold"],28)
    # A thin hot seam shows beneath the gold, right around the casting.
    g.cut([(-.373,.205,.096,0),(-.364,.217,.099,0),(-.361,.212,.096,0)],
          ["ember","brass"],28)
    g.cut([(-.337,.169,.069,0),(-.293,.135,.067,0),(-.247,.111,.063,0),
           (-.206,.099,.056,0),(-.157,.092,.049,0),(-.119,.061,.043,0)],
          ["ember"]*5,16)
    for i in range(10):
        a=tau*(i+.5)/10
        x,z=swing(a)
        g.thread([(.111*x,-.128,.064*z),(.109*x,-.195,.065*z),
                  (.121*x,-.253,.074*z),(.161*x,-.317,.081*z),
                  (.198*x,-.36,.091*z)],
                 [.012,.007,.008,.015,.013],"gold" if i%2 else "iron",5)
        bead(g,(.166*x,-.321,.086*z),.01,"gold")
    g.thread([(0,-.339,0),(0,-.432,0)],.018,"iron",8)
    g.orb((0,-.434,0),(.049,.055,.046),"ember",10,6)
    g.cut([(-.449,.049,.044,0),(-.444,.054,.049,0),(-.429,.053,.048,0),
           (-.424,.049,.044,0)],["edge","brass","gold"],12)
    g.save("sanctus","A small open bell with a tongue of fire just behind the damaged porcelain")


def breastplate():
    leaves()
    clasp()
    sanctus()
