"""Porcelain, a hinged lower lip, and thirteen cold wicks for the Singer."""
from math import exp, pi, sin, tau

from host_art import Host, add, bead, bezier, path, swing


def porcelain(u,v):
    # A thin fired shell. The cheeks sit proud of the eye sockets
    # and a raised bridge runs down from the brow onto the nose.
    q=2*u-1
    y=-.082+.315*v-.013*q*q*(1-v)
    x=q*(.129+.045*sin(pi*v)+.009*v)
    z=-.101-.141*max(0,1-q*q)**.67+.025*(v-.5)**2
    def dab(a,b,w,h):
        return exp(-((abs(x)-a)/w)**2-((y-b)/h)**2)
    z+=.036*dab(.073,.055,.048,.028)
    z-=.023*dab(.083,.012,.05,.029)
    z-=.041*dab(0,-.013,.028,.061)+.014*dab(0,.086,.018,.091)
    z-=.017*dab(.065,.092,.05,.021)
    z-=.016*dab(.023,-.067,.05,.014)
    return x,y,z


def veil():
    g=Host()
    # Dark silk behind the frozen face. The longer, free pieces are
    # suspended separately from the ears so they can bend in a fall.
    folds=g.pleat([(-.29,.116,.111,.069),(-.231,.152,.118,.053),(-.138,.191,.157,.025),
             (-.093,.218,.179,.037),(-.031,.221,.199,.037),(.044,.219,.213,.043),
             (.115,.229,.226,.036),(.171,.224,.217,.022),(.233,.214,.207,.008),
             (.297,.183,.17,-.009),(.354,.116,.129,.007),(.407,.046,.069,.032)],
            "night",38,depth=.009,lobes=8,twist=.181)
    # The two edges meet at the back under an old silk braid.
    join=[add(row[0],(0,0,.005))for row in folds]
    g.thread(join,.022,"brass",6)
    for s in (-1,1):
        g.thread([add(row[0],(s*.022,0,.003))for row in folds],.007,"gold",5)
        for k in range(3):
            y=.141-.098*k
            g.thread(bezier((s*.19,y,.109),(s*.182,y-.077,.174),
                            (s*.152,y-.148,.248),(s*.016,y-.159,.233)),
                     .006,"gold" if k==1 else "brass",5)
        g.thread(bezier((s*.091,.326,.047),(s*.211,.238,.166),
                         (s*.2,-.11,.204),(s*.087,-.189,.147)),.012,"patina",6)
    g.gem((0,.121,.255),.068,.127,"brass")
    g.gem((0,.122,.277),.048,.095,"patina")
    g.gem((0,.122,.305),.021,.067,"ember")
    for j in (1,2,3,4,8,9):
        x,y,z=join[j]
        bead(g,(0,y,z+.016),.012,"edge")
    g.grid(porcelain,34,21,"china")
    for s in (-1,1):
        # The corner nearest the ear is bound with a strip of gilt.
        edge=path(15,lambda t:porcelain(float(s>0),t))
        g.thread(edge,.012,"brass",6)
        g.wire(edge[0],(s*.142,-.068,-.209),(s*.102,-.031,-.252),
               (s*.056,-.081,-.238),.009,"ivory",8)
        # Each eye is a recess edged with two narrow lids. Chips in the
        # lower rim interrupt its reflection under the leaking tear.
        def lid(t,upper):
            x=.021+.104*t
            y=.043+.024*t+(.023 if upper else -.015)*sin(pi*t)
            z=-.243+.058*t*t-.004*sin(pi*t)
            return s*x,y,z
        g.grid(lambda u,v:add(lid(u,0),(0,(.0014+.037*sin(pi*u))*v,-.001)),
               12,3,"jet",back=True)
        for k in (0,1):
            g.thread(path(11,lambda t:lid(t,k)),
                     [.003+(.006 if k else .003)*sin(pi*j/11)for j in range(12)],
                     "brass" if k else "ivory",5)
        g.thread([(s*.038,.046,-.243),(s*.061,.053,-.242),
                  (s*.082,.056,-.235),(s*.108,.063,-.216)],
                 [.002,.006,.007,.002],"ember",6)
        g.orb((s*.062,.054,-.24),(.01,.012,.007),"fire",8,5)
        g.thread([(s*.061,.038,-.243),(s*.069,.013,-.254),
                  (s*.058,-.014,-.245),(s*.074,-.039,-.221),
                  (s*.082,-.074,-.212)],[.006,.005,.004,.002,.001],"gold",5)
        g.gem((s*.081,-.077,-.215),.006,.015,"ember")
        g.thread([(s*.021,.091,-.258),(s*.052,.104,-.252),
                  (s*.103,.102,-.222),(s*.151,.092,-.167)],
                 [.004,.013,.011,.002],"ivory",6)
        g.orb((s*.014,-.025,-.278),(.008,.003,.006),"jet",6,4)
        g.thread([(s*.002,-.059,-.252),(s*.017,-.057,-.252),
                  (s*.047,-.076,-.247),(s*.083,-.081,-.215)],
                 [.006,.009,.006,.001],"gold",5)
        # A split in the glaze. One side was mended. The other has
        # lost a strip of the foil entirely.
        pts=[(.92,.961),(.801,.902),(.729,.702),(.634,.673),(.671,.561)]
        if s<0:pts=[(.958,.492),(.867,.409),(.844,.285),(.776,.219)]
        g.thread([add(porcelain(u if s>0 else 1-u,t),(0,0,-.002))for u,t in pts],
                 .003,"gold" if s>0 else "jet",4)
        # Six curved stays hold back the cloth without obscuring
        # the porcelain or the moving wires over the mouth.
        for j in range(3):
            p=bezier((s*.027,.354+j*.009,-.071),
                     (s*(.237+.042*j),.34,-.267+.057*j),
                     (s*(.244+.053*j),-.03,-.176+.046*j),
                     (s*(.142+.031*j),-.21,.006+.053*j),14)
            width=.019 if j==0 else .008
            g.thread(p,[width*(.58+.47*sin(pi*k/14))for k in range(15)],
                     ("ivory","gold","brass")[j],7)
            for k in (5,8,11):
                bead(g,p[k],.011,"edge")
        g.thread([(s*.13,-.049,-.136),(s*.201,-.033,-.027),
                  (s*.257,-.037,.019)],[.042,.059,.034],"brass",9)
        g.circlet((s*.212,-.037,-.051),.043,.009,"gold",n=13,sides=5)
        g.gem((s*.212,-.044,-.074),.021,.067,"ember")
        g.chain(bezier((s*.209,-.054,-.031),(s*.23,-.214,-.089),
                       (s*.176,-.297,-.072),(s*.133,-.177,-.138),7),.0037)
        g.gem((s*.198,-.224,-.077),.013,.047,"gold")
        # A scored band with three small studs sits over the brow.
        g.wire((0,.145,-.256),(s*.068,.171,-.257),(s*.179,.139,-.143),
               (s*.208,.121,-.046),.014,"brass")
        for j in range(3):
            g.gem((s*(.035+j*.046),.179+.014*j,-.254+.022*j*j),
                  .017,.047+.009*j,"gold")
    # The seven wires cross a black opening. The jaw moves behind
    # them, exposing the pale tongue on the first beat of the call.
    g.orb((0,-.111,-.162),(.105,.114,.064),"jet",17,8)
    g.orb((0,-.121,-.205),(.051,.067,.028),"ember",12,7)
    g.gem((0,-.117,-.219),.027,.058,"fire")
    for j in range(-3,4):
        x=j*.021
        g.thread([(x,-.069,-.261+abs(j)*.007),(x,-.122,-.262+.004*abs(j)),
                  (x*.897,-.199+.004*abs(j),-.22)],
                 [.004,.002,.003],"gold" if j%2 else "brass",4)
    g.thread([(.021*j,-.199+.004*abs(j),-.22)for j in range(-3,4)],.005,"brass",5)
    for s in (-1,1):
        g.thread([(s*.064,-.187,-.22),(s*.092,-.132,-.229),(s*.108,-.052,-.185)],
                 [.005,.009,.011],"gold",5)
        g.thread([(s*.233,-.036,.016),(s*.271,-.036,.016),
                  (s*.28,-.036,.016)],[.051,.045,.02],"patina",10)
        g.orb((s*.275,-.036,.016),(.011,.026,.026),"gold",9,5)
        g.gem((s*.28,-.036,.016),.012,.035,"ember")
        g.thread([(s*.179,.131,-.116),(s*.226,.109,.021),(s*.237,.058,.103),
                  (s*.221,-.037,.053)],[.014,.025,.019,.016],"brass",6)
        g.thread([(s*.081,.224,.036),(s*.15,.269,.091),(s*.198,.285,.119),
                  (s*.249,.306,.16)],[.035,.029,.021,.029],"brass",6)
        g.thread([(s*.137,-.074,-.134),(s*.126,-.13,-.112),(s*.098,-.212,-.119)],
                 [.039,.028,.007],"brass",6)
        g.gem((s*.119,-.134,-.14),.014,.046,"gold")
        g.circlet((s*.251,.311,.172),.035,.007,"gold",n=12,sides=5)
        # Gold pins under the ring hold the long veils behind the
        # two instruments, clear of the vibrating strings.
        g.thread([(s*.116,.292,.09),(s*.139,.26,.189),(s*.143,.173,.244)],
                 [.039,.021,.029],"brass",8)
        g.circlet((s*.143,.173,.244),.038,.009,"gold",n=13,sides=6)
        bead(g,(s*.143,.173,.26),.018,"edge")
    for j in range(7):
        x=(j-3)*.039
        top=.404-.014*abs(j-3)
        g.thread([(x,.208,-.238+x*x*4.4),(x*.944,.292,-.161),
                  (x*.645,top,-.044)],[.014,.016,.004],"brass" if j%2 else "gold",5)
    g.gem((0,.224,-.241),.039,.094,"brass")
    g.gem((0,.219,-.269),.021,.062,"patina")
    bead(g,(0,.211,-.284),.012,"fire")
    g.gem((0,.367,-.054),.064,.101,"ivory")
    g.save("veil","A hollow porcelain face with gilt tear tracks and a chime of seven wires")


def lip():
    g=Host()
    # The hinge runs between the ears 34 mm below and 17 mm
    # forwards of the face anchor. The chin drops behind the strings.
    g.cut([(-.198,.011,.019,-.133),(-.182,.043,.039,-.149),
           (-.151,.069,.042,-.168),(-.098,.089,.056,-.174),
           (-.068,.081,.063,-.177),(-.047,.082,.054,-.179),
           (-.044,.05,.039,-.177)],
          ["gold","ivory","china","ivory","china","brass"],19)
    for s in (-1,1):
        g.thread([(s*.051,-.159,-.164),(s*.098,-.091,-.141),(s*.113,-.054,-.106),
                  (s*.129,-.025,-.031),(s*.167,0,.001)],
                 [.022,.033,.026,.027,.039],"ivory",7)
        g.thread([(s*.046,-.186,-.154),(s*.081,-.131,-.167),(s*.127,-.046,-.098),
                  (s*.147,-.014,-.024)],[.006,.011,.009,.012],"gold",6)
        g.thread([(0,-.058,-.249),(s*.03,-.061,-.239),(s*.074,-.059,-.209)],
                 [.011,.009,.003],"gold",5)
        g.gem((s*.062,-.115,-.207),.013,.028,"brass")
        g.thread([(s*.041,-.139,-.204),(s*.076,-.086,-.207),
                  (s*.077,-.055,-.211)],.004,"patina",4)
    g.gem((0,-.174,-.188),.024,.046,"brass")
    g.gem((0,-.172,-.205),.014,.028,"patina")
    bead(g,(0,-.178,-.214),.008,"ember")
    g.save("lip","A porcelain jaw with a gold lip behind the wires")


def corona():
    g=Host()
    # Thirteen scallops, each ending in a little azure flame. Three
    # fins have fractured above their sockets.
    for r,w,m in ((.326,.014,"brass"),(.354,.019,"patina"),(.387,.008,"gold")):
        g.circlet((0,0,0),r,w,m,n=52,sides=6)
    for j in range(13):
        a=tau*j/13
        def spoke(u,r,z=0):
            x,y=swing(a+tau*u/13)
            return x*r,y*r,z
        h=(.408 if j in (1,9,10) else .481)+.013*sin(j*2.83)
        g.thread([spoke(0,.292),spoke(0,.347),spoke(0,.391),spoke(0,h)],
                 [.006,.03,.017,.003],"ivory",6)
        g.gem(spoke(0,.35,-.021),.017,.026,"brass")
        bead(g,spoke(0,.348,-.036),.009,"fire")
        for sign in (-1,1):
            g.thread([spoke(sign*.49,.328),spoke(sign*.286,.397),
                      spoke(0,h-.021)],[.008,.011,.004],"gold",4)
        if h>.43:
            g.thread([spoke(0,.405,-.004),spoke(.044,h,-.007),spoke(.023,h+.026,-.008)],
                     [.002,.014,.002],"ember",5)
    g.save("corona","A ring of thirteen white wicks with three broken tips")
