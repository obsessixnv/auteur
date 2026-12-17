"""Ornament of the Votary's old choir. All dimensions in metres."""
from math import cos, sin, tau

from host_art import add, bead, bezier, path


def pipes(g):
    # The pitch pipes still form a broken fan behind the hood. A mouth
    # cut below each bore faces the same way as the masked singer.
    def arc(a,r,z):
        return r*sin(a),.019+r*cos(a),z+.087*cos(a)
    for r in (.19,.215):
        g.thread(path(28,lambda t:arc((t-.5)*2.616,r,.035)),
                 .012 if r==.19 else .007,"gold",6)
    for j in range(-5,6):
        a=j*.239
        h=(.343,.292,.386,.327,.352,.413,.382,.317,.377,.268,.321)[j+5]
        bore=.013 if j in (-4,4) else .017
        # The lips are folded back into the pipes. One tube is crushed.
        sections=[(.137,.008),(.196,.015),(.212,.022),(.223,bore),
                  (h-.029,bore),(h-.022,bore+.004),(h-.017,bore),
                  (h-.009,bore),(h,bore+.005),(h,bore-.003),(h-.031,bore-.005)]
        def rim(u,v):
            k=round(v*(len(sections)-1))
            radius,thick=sections[k]
            if j==4 and k>=7:
                radius-=.009*sin(tau*u)
                thick*=.706+.248*sin(tau*u)
            d=thick*sin(tau*u)
            return add(arc(a,radius,.022),(cos(a)*d,-sin(a)*d,-thick*cos(tau*u)))
        mats=["iron","brass","edge","gold","brass","edge","brass","gold","edge","jet"]
        g.grid(rim,9,len(sections)-1,lambda i,k:mats[k],wrap=True)
        bead(g,arc(a,h-.031,.021),bore*.76,"jet")
        bead(g,arc(a,.211,-.001),.011,"patina" if j%2 else "gold")
        g.thread([arc(a,.235,.005),arc(a,.249,.004)],[.007,.005],"jet",6)
        g.thread([arc(a,.234,.004),arc(a,.237,.002)],[.011,.008],"ivory",5)
    for s in (-1,1):
        g.thread([(s*.137,-.132,.018),(s*.182,-.034,.021),arc(s*1.167,.215,.014),
                  arc(s*1.295,.259,.004)],[.023,.022,.015,.006],"brass",7)
        g.gem(arc(s*1.234,.216,-.008),.021,.038,"gold")
        g.orb(arc(s*1.234,.216,-.025),(.013,.018,.009),"lacquer",7,4)
        g.chain(bezier(arc(s*.957,.269,.017),(s*.327,.057,.002),
                       (s*.293,-.122,-.03),(s*.175,-.082,-.103),9),.0044)
        g.bell((s*.255,-.103,-.042),.021)


def cope(g):
    # A full round mantle has two layers. The small inner cape carries
    # an unbroken gold edging. The lower layer has lost several teeth.
    def cape(u,v,lift=0):
        a=.096+u*(tau-.192)
        c,s=cos(a),sin(a)
        r=1-(1-v)**3
        f=lift+v*(.015*sin(13*a+.77*v)+.009*cos(23*a+1.617*v))
        w=.123+.269*r+f
        d=.144+.112*r+f
        t=max(0,-c)**4
        y=.386-v*(.069+.28*v)-.13*t*v-.034*s*v+.024*cos(6*a+.44)*v
        y+=v**6*(.017*cos(24*a)+.014*sin(13*a))
        return s*w,y,-.066+.093*v-c*d
    g.grid(cape,56,11,"pall",back=True,uv=lambda u,v:(u,1-v))
    def facing(u,v,h=.011):
        x,y,z=cape(u,.694+.233*v,h)
        return x,y+.008,z
    # Each half repeats the same phrase. Gold wire catches the edge
    # above and below the wound staff.
    for side in (0,1):
        g.grid(lambda u,v:facing(.5*(side+u),v),28,4,
               "silk",back=True,uv=lambda u,v:(u,1-v))
    for k in (0,1):
        g.thread(path(56,lambda t:facing(t,k)),.0043,"gold",5)
    for i in range(24):
        u=(i+.139)/24
        p=facing(u,1)
        if i not in (2,7,10,11,15,18,22):
            y=.025+.017*sin(17*i)
            q=add(p,(.007,-y,.003))
            g.thread([p,q],.0038,"braid",4)
            g.gem(q,.007,.015,"gold")
    def stole(u,v):
        x,y,z=cape(u,.048+.557*v,.015)
        return x,y+.011+.021*v+.013*cos(69*u)*v**4,z
    g.grid(stole,48,6,"brocade",back=True)
    g.thread(path(48,lambda u:stole(u,1)),.008,"edge",6)
    for k in range(14):
        a=(k+.5)/14
        g.thread(path(5,lambda t:stole(a,t)),.0033,"gold",4)
    for s in (-1,1):
        for k in range(3):
            p=cape(.5+s*(.112+k*.017),.861)
            g.thread([p,add(p,(0,-.076,.012)),add(p,(.031*s,-.113-.038*k,.015))],
                     [.008,.006,.002],"braid",4)


def sleeves(g):
    # An ample white surplice is split at the elbow for the forearm.
    # A narrower wine-coloured lining shows at the turned outer edge.
    def bell(u,v,raise_by=0):
        a=tau*u
        crease=.013*cos(8*a+1.7*v)+.007*sin(15*a-.73*v)
        r=.149-.017*v+.024*v**3+.753*crease+raise_by
        y=-.041-.353*v-.014*cos(3*a+5*v)+.017*cos(8*a)*v**4
        return r*sin(a),y,.011-r*cos(a)
    g.grid(bell,32,8,"shroud",wrap=True,back=True)
    g.grid(lambda u,v:bell(u,.623+.269*v,.007),32,3,"silk",back=True,
           uv=lambda u,v:(u,1-v))
    for t in (.628,.886):
        g.thread(path(32,lambda u:bell(u,t,.008)),.0043,"gold",4)
    for j in range(12):
        p=bell((j+.48)/12,.903,.007)
        q=add(p,(.001,-.027+.009*cos(j),.003))
        g.thread([p,q,add(q,(-.003,-.02,.007))],[.008,.006,.001],"braid",4)
        if j%2:bead(g,q,.009,"gold")


def seal(g,front):
    # A gilded grille over the sealed voice. Each strand comes down to
    # a different length, picking up the same beat as the pipes above.
    for side in (-1,1):
        for k in range(3):
            x=side*(.028+.017*k)
            a=front(x,.134-.027*k,.011)
            b=front(x,-.143+.015*k,.009)
            g.thread([a,front(x,.048,.019),front(x,-.081,.018),b],
                     [.003,.004,.002,.001],"gold",5)
            bead(g,b,.008,"brass")
        g.thread([front(side*x,y,.009) for x,y in
                  ((.009,.12),(.053,.102),(.092,.066),(.097,.021),(.081,-.022))],
                 [.006,.009,.011,.007,.002],"bone",6)
    for k in range(8):
        a=(k+.5)*tau/8
        g.gem((.128*sin(a),.195*cos(a),-.081),.011,.021,"gold")
