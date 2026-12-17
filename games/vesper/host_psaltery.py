"""The Singer's folding psalteries, one carried on either shoulder."""
from math import cos, sin, pi, tau

from host_art import Host, bead, bezier, path, swing


def harp(s,name):
    g=Host()
    def p(x,y,z=0):
        return s*x,y,z
    # The soundboard is bowed up from the shoulder. Each bridge has
    # a row of tuning pins and a raised strip of yellowed ivory.
    def board(t):
        return .056+.441*t,.057+.188*t-.043*sin(pi*t)
    def crown(t):
        return .111+.357*t,.361+.388*t+.044*sin(tau*t)
    def rib(fn,thickness):
        def row(u,v):
            x,y=fn(u)
            return p(x,y+(v-.5)*thickness,.006-.018*sin(pi*v))
        g.grid(row,14,4,"patina",back=True)
        for q in (0,1):
            g.thread(path(11,lambda t:row(t,q)),.013 if q else .009,"gold",6)
    rib(board,.093)
    rib(crown,.062)
    # A bentwood case rises behind the strings. The long gold stroke
    # turns back inwards at the finial, recalling a crozier.
    g.thread([p(.008,-.018),p(.076,.056),p(.107,.246),p(.095,.396),
              p(.123,.604),p(.202,.692),p(.211,.778)],
             [.069,.046,.026,.041,.018,.024,.002],"ivory",8)
    g.thread([p(.474,.212),p(.513,.382),p(.491,.619),p(.466,.772),
              p(.392,.884),p(.283,.866),p(.253,.784),p(.298,.732)],
             [.057,.039,.037,.026,.019,.017,.013,.024],"ivory",8)
    g.thread(bezier(p(.121,.511),p(.141,.727),p(.433,1.04),p(.468,.753),14),
             .017,"gold",6)
    g.thread([p(.472,.228,-.028),p(.492,.404,-.029),p(.473,.616,-.024),
              p(.439,.776,-.021),p(.392,.879,-.018)],
             [.011,.014,.009,.012,.003],"brass",5)
    g.gem(p(.297,.724,-.007),.026,.061,"gold")
    g.gem(p(.294,.721,-.029),.014,.042,"fire")
    g.gem(p(.407,.887,0),.021,.096,"brass")
    for j in range(7):
        t=(j+.5)/7
        u=.061+.871*t
        a,b=board(u)
        x,y=crown(t)
        start=p(a,b,-.023)
        end=p(x,y,-.021)
        g.thread([p(x,y+.051,.012),p(x,y+.023,-.018),end],
                 [.011,.014,.012],"brass",5)
        bead(g,p(x,y,-.027),.014,"edge")
        bead(g,p(a,b,-.024),.017,"gold")
        if s<0 and j==4:
            g.thread([start,p(a-.018,b+.074,-.034),p(a-.009,b+.12,-.051)],
                     [.005,.004,.002],"gold",4)
            g.thread([end,p(x+.012,y-.093,-.012),p(x+.041,y-.132,.015)],
                     [.005,.004,.001],"brass",4)
        else:
            g.thread([start,end],.006 if j%2 else .004,"brass" if j%2 else "gold",5)
        g.gem(p(a,b-.032,-.023),.012,.036,"ivory" if j%3 else "ember")
    for x,y,r in ((0,0,.071),(.481,.238,.047)):
        g.thread([p(x,y,-.046),p(x,y,.089)],r,"brass",11)
        g.circlet(p(x,y,-.042),r,.009,"gold",n=14,sides=5)
        g.gem(p(x,y,-.052),r*.635,r*.835,"patina")
        bead(g,p(x,y,-.081),.013,"edge")
    # Three little drops hang below the bridge on unequal stays.
    for j in range(3):
        x,y=board(.306+.214*j)
        h=.116+.064*j
        g.thread([p(x,y-.038),p(x,y-h)],.005,"brass",4)
        g.gem(p(x,y-h),.018,.052,"gold")
        bead(g,p(x,y-h,-.008),.013,"ember")
    g.save(name,"A seven-string shoulder psaltery with a pierced ivory frame and graduated tuning pins")


def fan(s,name):
    g=Host()
    def p(x,y,z=0):
        return s*x,y,z
    # Three tall, open lancets. The shutters unfold from an axle at
    # the outer end of the bridge as the Singer draws breath.
    g.circlet((0,0,0),.058,.014,"brass",n=15,sides=5)
    g.thread([(0,0,-.038),(0,0,.039)],.031,"iron",9)
    for j in range(3):
        length=.717-.128*j+(.101 if s<0 and j==0 else .015*s)
        angle=.124+.304*j
        def plume(u,v):
            a=angle+.136*(u-.5)*2
            r=.014+v*(length-.179*(2*u-1)**2)
            return p(r*sin(a),r*cos(a),.018*sin(pi*v)+.006*cos(tau*u))
        def point(u,v):
            x,y,z=plume(u,v)
            return x,y,z-.013
        # The bottom half is enamelled metal. Above it the openings
        # are real gaps, each drawn to a point round a suspended reed.
        g.grid(lambda u,v:plume(u,v*.56),6,5,"patina" if j%2 else "night",back=True)
        for a in (0,1):
            pts=[point(a,v)for v in (.048,.242,.413,.567,.843,1)]
            pts+=[point(.5+.269*(2*a-1),.978),point(.5,1)]
            g.thread(pts,[.011,.019,.011,.018,.012,.014,.012,.004],
                     "brass" if a else "ivory",5)
            g.thread([point(a,.57),point(.5,.71),point(.5,.824)],
                     [.008,.011,.003],"gold",5)
        g.thread([point(.5,.046),point(.5,.377),point(.5,.541),
                  point(.5,.738),point(.5,.873)],
                 [.008,.022,.014,.009,.002],"ivory",5)
        g.thread([point(.5,.153),point(.5,.444),point(.5,.612)],
                 [.005,.013,.003],"ember",5)
        bead(g,point(.5,.657),.018,"gold")
        g.thread([point(.5,.867),point(.5,.94),point(.5,1)],
                 [.004,.013,.006],"fire",5)
        for t in (0,.5,1):
            bead(g,point(t,.455),.012,"brass")
    g.gem(p(.035,.073,-.031),.041,.118,"ivory")
    g.gem(p(.035,.073,-.052),.026,.069,"patina")
    bead(g,p(.03,.085,-.067),.013,"fire")
    g.save(name,"An opening shutter of three blue-black lancets, ivory reeds and lit tips")


def chime():
    g=Host()
    # The central weight passes through the hollow of the rib cage.
    # Rings above and below enclose a flame caught in faceted glass.
    g.thread([(0,0,.047),(0,0,-.014)],.026,"brass",9)
    g.circlet((0,0,-.014),.029,.006,"edge",n=12,sides=5)
    g.thread([(0,0,0),(0,-.106,0),(0,-.203,0)],
             [.014,.006,.026],"gold",6)
    g.gem((0,-.173,0),.029,.066,"ivory")
    g.gem((0,-.289,0),.052,.128,"ember")
    g.gem((0,-.285,-.029),.023,.073,"fire")
    for j in range(5):
        x,z=swing(tau*(j+.5)/5)
        g.thread([(x*r,y,z*r) for r,y in
                  ((.009,-.151),(.042,-.189),(.072,-.261),
                   (.061,-.338),(.026,-.417),(.013,-.452))],
                 [.011,.009,.007,.006,.009,.006],"gold" if j%2 else "iron",5)
    g.orb((0,-.427,0),(.026,.028,.026),"brass",8,5)
    g.gem((0,-.477,0),.018,.049,"ivory")
    g.save("chime","A hinged weight with a cold flame inside its cage")


def psalteries():
    for s,k in ((-1,"l"),(1,"r")):
        harp(s,"harp_"+k)
        fan(s,"fan_"+k)
    chime()
