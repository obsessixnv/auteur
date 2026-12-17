"""Incense cage and bindings carried by the fallen chorister."""
from math import cos, sin, tau

from host_art import add, bead, path, swing
from host_vestment import Choir


def shackle():
    g=Choir()
    # The palm is bound to the bail. Four knuckles sit over a short
    # handle, with the thumb crossing the tips of the first two fingers.
    g.cut([(-.117,.063,.029,.001),(-.082,.076,.031,.009),
           (-.041,.071,.036,.007),(.013,.052,.034,.003),
           (.056,.043,.039,.001)],"bone",15)
    for k in range(4):
        x=(k-1.5)*.034
        j=.007*cos(k*1.1)
        joints=[(.49*x,-.018,.021),(.93*x,-.088+j,.016),
                (1.07*x,-.142+j,.004),(1.05*x,-.163+j,-.036),
                (.967*x,-.139+j,-.071),(.829*x,-.112+j,-.059)]
        g.thread(joints,[.012,.019,.016,.014,.011,.005],"bone",7)
        for i in (1,2,3):
            bead(g,joints[i],.018 if i==1 else .015,"ivory")
        g.thread([(.73*x,.037,.029),(.9*x,-.043,.038),joints[1]],
                 [.004,.006,.003],"ivory",5)
    g.thread([(-.035,-.009,-.007),(-.072,-.05,-.015),
              (-.073,-.1,-.068),(-.026,-.126,-.08),(.008,-.132,-.074)],
             [.027,.023,.02,.016,.007],"bone",7)
    g.thread([(-.097,-.109,-.041),(.093,-.109,-.041)],.021,"iron",9)
    for s in (-1,1):
        g.orb((s*.092,-.109,-.041),(.014,.028,.028),"gold",9,5)
        g.thread([(s*.092,-.109,-.041),(s*.073,-.031,-.059),
                  (s*.042,.003,-.036)],[.012,.009,.014],"brass",6)
    g.ring(.004,.069,.056,.064,"brocade",n=18)
    for y in (-.023,.014,.039):
        g.ring(y,.071,.06,.012,"gold" if y!=.014 else "iron",n=18)
    g.orb((.065,-.015,-.034),(.027,.028,.023),"brass",9,5)
    g.thread([(.067,-.007,-.033),(.097,-.011,-.041),(.107,-.029,-.058)],
             [.019,.016,.014],"iron",7)
    g.thread([(.087,-.098,-.041),(.108,-.069,-.057)],.011,"gold",6)
    # The first moving link pivots at the centre of this welded eye.
    g.circlet((.122,-.048,-.058),.026,.009,"edge",n=14,sides=6)
    g.save("writ_r","Five crooked fingers locked around a bail riveted to the wrist shackle")


def chain():
    g=Choir()
    # Four alternating links in each 180 mm section. The overlapping
    # eyelets hide the joints when the heavy end draws the chain taut.
    for j in range(4):
        a=.49+(j%2)*tau/4
        def oval(t):
            r=.0181*sin(t*tau)
            return (r*cos(a),-.045*(j+.5)+.0327*cos(t*tau),r*sin(a))
        g.thread(path(12,oval),.0069,"brass" if j==2 else "edge",6)
        g.thread(path(3,lambda t:oval(.18+.115*t)),.008,"gold",5)
    # A thin hot cord can still be followed in silhouette at play distance.
    g.thread(path(12,lambda t:(.0084*sin(t*tau),-.18*t,.0084*cos(t*tau))),.0062,"fire",5)
    g.save("censer_chain","Four welded oval links threaded with the last burning red cord")


def thurible():
    g=Choir()
    g.circlet((0,-.012,0),.026,.008,"edge",n=14,sides=6)
    # Eight narrow vents on each cap keep the coals visible when the
    # lamp swings directly towards the player and hides the lancets.
    def shell(levels,mats,vents):
        def surface(u,v):
            y,r=levels[round(v*(len(levels)-1))]
            x,z=swing(tau*u)
            scale=r*(1+.105*cos(tau*8*u+1.8*v))
            return x*scale,y,z*scale
        def alloy(i,j):
            return "ember" if i%4==1 and j in vents else mats[j]
        rows=g.grid(surface,32,len(levels)-1,alloy,wrap=True)
        for end in (0,-1):
            centre=(0,levels[end][0],0)
            for a,b in zip(rows[end],rows[end][1:]):
                g.face([centre,b,a] if end else [centre,a,b],mats[end])
    shell([(-.122,.132),(-.111,.131),(-.107,.11),(-.096,.107),(-.079,.088),
           (-.065,.054),(-.048,.033),(-.04,.042),(-.032,.03)],
          ["gold","iron","brass","patina","brass","brass","edge","gold"],(3,4,5))
    shell([(-.313,.017),(-.304,.027),(-.289,.026),(-.279,.049),(-.267,.083),
           (-.248,.107),(-.231,.117),(-.218,.135),(-.207,.13)],
          ["gold","brass","iron","gold","patina","iron","brass","edge"],(3,4,5))
    g.gem((0,-.317,0),.024,.033,"fire")
    g.orb((0,-.165,0),(.096,.083,.096),"ember",18,9)
    def radial(a,r,y):
        x,z=swing(a)
        return x*r,y,z*r
    for j in range(8):
        a=tau*j/8
        edge=[radial(a,r,y)for r,y in ((.035,-.041),(.066,-.066),
              (.103,-.088),(.132,-.118),(.138,-.161),(.141,-.204),
              (.137,-.221),(.106,-.26),(.046,-.286),(.026,-.306))]
        g.thread(edge,[.006,.007,.009,.013,.011,.015,.013,.01,.007,.005],"brass",7)
        for i in (3,6):
            bead(g,edge[i],.014,"gold")
            bead(g,radial(a,.149,edge[i][1]),.007,"patina")
        # Paired lancets with a dark pointed arch and a small pierced
        # lozenge. Each wick is visible behind the grille on both sides.
        m=a+tau/16
        for sign in (-1,1):
            g.thread([radial(m+sign*d,r,y)for d,r,y in
                      ((.333,.131,-.208),(.319,.13,-.171),(.283,.129,-.152),
                       (.172,.124,-.137),(0,.121,-.123))],
                     [.008,.007,.009,.009,.006],"gold",5)
        p=radial(m,.127,-.19)
        g.gem(p,.011,.023,"iron")
        g.gem(radial(m,.091,-.177),.021,.052+.021*sin(j*2.7),"fire")
        g.thread([radial(m,.064,-.049),radial(m,.095,-.074),
                  radial(m,.111,-.098)],[.002,.01,.005],"gold",5)
        g.thread([radial(m,.129,-.237),radial(m,.101,-.262),
                  radial(m,.039,-.287)],[.004,.012,.003],"gold",5)
        bead(g,radial(m,.119,-.107),.007,"fire")
    for y,r in ((-.116,.133),(-.213,.134),(-.232,.119),(-.287,.038)):
        g.thread(path(32,lambda t:radial(t*tau,r,y)),.0047,"gold",5)
    g.save("thurible","A brass thurible with eight open lancets exposing the coals")


def maniple():
    g=Choir()
    # A folded strip of the anthem hangs over the outside of the left
    # elbow. The shorter leaf has a jagged edge where the gold tore away.
    def fold(u,v,loose,raise_by=0):
        x=u*2-1
        width=.064+.028*v+.019*sin(v*4.732)
        wave=.009*sin(x*5+.91*v)+.012*cos(8*x-1.459*v)
        y=-v*(.369 if loose else .514)+v**6*(.052*abs(x)+.014*sin(u*39))
        z=.011+wave-.097*v*v+(.048+.067*v if loose else 0)
        return x*width-.043*v-.026*sin(v*5),y,z+raise_by
    for loose in (False,True):
        def ribbon(u,v):
            return fold(u,v,loose)
        g.grid(ribbon,13,9,"brocade" if loose else "silk",back=True,
               uv=lambda u,v:(v,u))
        for u in (0,1):
            g.thread(path(9,lambda t:ribbon(u,t)),.0043,"gold",4)
        g.grid(lambda u,v:fold(u,.78+.125*v,loose,-.005),13,2,
               "selvedge",back=True,uv=lambda u,v:(v,u))
        for k in range(11):
            a=ribbon((.78+k)/12,1)
            p=add(a,(.005*sin(k),-.022,.003))
            b=add(p,(-.006,-.021+.019*cos(k*2),-.013))
            g.thread([a,p,b],[.005,.004,.001],"braid" if k%4 else "gold",4)
    g.save("maniple","Two lengths of embroidered chant hanging over the left sleeve")


def fittings():
    shackle()
    chain()
    thurible()
    maniple()
